#!/usr/bin/env python3
"""pipa 内核 Image 静态自洽校验（替代不可用的 QEMU 门禁）。

为什么不用 QEMU
---------------
verify/qemu_boot_check.sh 在 QEMU virt 上跑 Image，靠 printk 字符串判定启动进度。
实测这个方案对本树**结构性无效**：

  · 原厂 pipa_stock_defconfig 的 console 驱动是高通专有的
    CONFIG_SERIAL_MSM_GENI_CONSOLE=y（SERIAL_MSM_GENI_ELISH），
    而 QEMU virt 的串口是 PL011。
  · CONFIG_SERIAL_AMBA_PL011 与 CONFIG_SERIAL_8250 **都未配置**，
    因此内核在 QEMU virt 上即便正常启动也一个字都打不出来，
    earlycon 同样依赖具体 UART 驱动，一样无效。
  · 实测（2026-12-17，run #88 产物 49,594,064 B）：
      - pmemsave 到 32MB，版本串命中 1 处（证明镜像被正确加载）
      - printk 标志串（Booting Linux / On node 0 totalpages / psci: / …）全 MISS
      - QMP 采样 PC 三次恒定 0xffffff..94294b54，内核在极早期挂死不再推进
      - 原脚本判定表结果 1/10（只有「内核已加载」通过）
    PC 恒定本身也不能证明是内核的缺陷 —— 没有 console 就无法区分
    「正常跑到 init 但静默」与「早期挂死」。

补充（2026-12-17 真机实测，进一步确认 QEMU 不可用）：
原厂内核在真机上同样**没有**串口 console —— /proc/consoles 只有 "pstore-1"，
没有 ttyMSM0（cmdline 虽然传了 console=ttyMSM0，但驱动没注册上）。
原厂唯一的诊断通道是 pstore/ramoops（4MB @ 0xb0000000），
QEMU virt 里不存在这个保留区，因此 QEMU 也拿不到任何内核日志。

结论：QEMU virt 只能验证「arm64 Image 格式合法、能被加载」，
不能验证启动。把它当启动门禁会给出恒假的红色（或靠放宽判据给出假绿）。
真正的启动验证只能上真机：用 `fastboot boot` 临时加载（不写分区），
起不来时从 /sys/fs/pstore/console-ramoops-0 读内核日志。
详见 README-FLASH.md。

本脚本负责 QEMU **不能**覆盖、但静态可判的那部分：镜像结构与关键符号。
"""
from __future__ import annotations

import struct
import sys
from pathlib import Path

ARM64_MAGIC = b"ARMd"
# Image header 结构（arm64, Linux 4.19 arch/arm64/include/asm/image.h）
# offset 0x00 code0 (u32)
# offset 0x04 code1 (u32)
# offset 0x08 text_offset (u64)
# offset 0x10 image_size (u64)
# offset 0x18 flags (u64)
# offset 0x20 res[3] (u64 * 3)
# offset 0x38 magic (u32) == 'ARMd'
HDR_TEXT_OFFSET = 0x08
HDR_IMAGE_SIZE = 0x10
HDR_FLAGS = 0x18
HDR_MAGIC = 0x38
HDR_MIN_LEN = 0x3C

# 4.19 的 flags 语义（arch/arm64/kernel/image.h）：

#   #define __HEAD_FLAG_BE           (CONFIG_CPU_BIG_ENDIAN ? 1 : 0)
#   #define __HEAD_FLAG_PAGE_SIZE    ((PAGE_SHIFT - 10) / 2)
#   #define __HEAD_FLAG_PHYS_BASE    1
#   __HEAD_FLAGS = (BE << 0) | (PAGE_SIZE << 1) | (PHYS_BASE << 3)
#
# 注意：4.19 **没有** 5.x 才引入的 ARM64_IMAGE_FLAG_PAGE_SIZE_4K 之类的独立位。
# 直接照 5.x 语义去判 bit2 == 1 是错的 —— 那会让一份完全正确的 Image 判死。
# （本节曾按 5.x 写错过一版，实测 flags=0xa 被误判为「未声明 4K pages」。）
FLAG_BE_SHIFT = 0
FLAG_PAGE_SIZE_SHIFT = 1
FLAG_PHYS_BASE_SHIFT = 3
PAGE_SIZE_4K_ENCODING = (12 - 10) // 2  # PAGE_SHIFT=12 -> 1

# 这些符号必须出现在 Image 的可见字符串里，否则说明对应功能没编进去。
# 选的都是「一旦缺失必然导致已知功能失效」的，不是随便挑的符号名。
REQUIRED_MARKERS = {
    # 会话/hook 核心
    b"ksu_handle_umount": "KSU umount 钩子",
    b"ksu_install_fd": "KSU fd 安装",
    # 触摸（缺失 = 触摸失灵）
    b"nt36532": "Novatek NT36532 触摸",
    # miev（缺失 = 3 个厂商音频 .ko 加载失败 = 无声）
    b"cdev_tevent_alloc": "miev 事件",
    # 注意：wcd938x / bolero 等音频 codec **不在**必需内建清单里 ——
    # 它们由 /vendor/lib/modules/audio_*.ko 提供，内建反而会导出重复符号
    # 让模块被拒载（真机实证 565 次 "ASoC: no backend DAIs" → 无声）。
    # 见 MUST_NOT_BUILD_IN 与 scripts/exclude_techpack_audio.py。
}

# SUSFS 相关符号。只在 enable_susfs=true 时要求存在 ——
# 关掉 SUSFS 的基线包（用于对照排查早期启动失败）本来就没有这些符号。
OPTIONAL_SUSFS_MARKERS = {
    b"susfs_init": "SUSFS 初始化",
    b"susfs_add_sus_path": "SUSFS sus_path",
}

# 必须**不**内建的驱动：真机 /vendor/lib/modules 已提供同名 .ko，
# 内建会导致重复注册（exfat 挂载 -EBUSY / WLAN 初始化失败）。
MUST_NOT_BUILD_IN = {
    b"qca_cld": "QCA CLD WLAN（应由 qca_cld3_*.ko 提供）",
    b"exfat": "exFAT（应由 exfat.ko 提供）",
    # techpack/audio 整树必须不内建：真机 audio_*.ko 导出同名符号，
    # 内建会导致 verify_export_symbols 判重 → .ko 被 -ENOEXEC 拒载 → 无声。
    # 注意不能用 wcd938x / bolero 这类字符串判 —— DTS 里的
    # "qcom,wcd938x-codec" 也会被编进 Image（实测 175 处），会假阳性。
    # 只用作函数导出符号，DTS 里不会出现。
    b"snd_event_client_deregister": "audio_snd_event.ko 导出（内建会重复符号）",
    b"audio_pdr_deregister": "audio_q6_pdr.ko 导出（内建会重复符号）",
}


def fail(msg: str) -> None:
    print(f"FATAL: {msg}")
    sys.exit(1)


def parse_header(data: bytes) -> dict:
    if len(data) < HDR_MIN_LEN:
        fail(f"文件太小（{len(data)} B），不是 arm64 Image")

    magic = data[HDR_MAGIC:HDR_MAGIC + 4]
    if magic != ARM64_MAGIC:
        fail(f"arm64 Image magic 不符：得到 {magic!r}，期望 {ARM64_MAGIC!r}")

    text_offset, image_size, flags = struct.unpack_from("<QQQ", data, HDR_TEXT_OFFSET)
    return {
        "text_offset": text_offset,
        "image_size": image_size,
        "flags": flags,
        "file_size": len(data),
    }


def main() -> None:
    if len(sys.argv) < 2:
        print("usage: image_sanity.py <Image> [--strict-size] [--no-susfs]")
        print("  --no-susfs  基线包模式：不要求 SUSFS 符号存在")
        sys.exit(2)

    path = Path(sys.argv[1])
    strict = "--strict-size" in sys.argv[2:]

    if not path.is_file():
        fail(f"找不到 {path}")

    data = path.read_bytes()
    h = parse_header(data)

    print("=== arm64 Image 头 ===")
    print(f"  file_size   = {h['file_size']} (0x{h['file_size']:x})")
    print(f"  text_offset = 0x{h['text_offset']:x}")
    print(f"  image_size  = {h['image_size']} (0x{h['image_size']:x})")
    print(f"  flags       = 0x{h['flags']:x}")

    # ---- flags 校验（4.19 语义）----
    be = (h["flags"] >> FLAG_BE_SHIFT) & 1
    page_enc = (h["flags"] >> FLAG_PAGE_SIZE_SHIFT) & 0x3
    phys_base = (h["flags"] >> FLAG_PHYS_BASE_SHIFT) & 1
    page_shift = page_enc * 2 + 10
    print(f"      解码: BE={be} PAGE_SIZE_ENC={page_enc} "
          f"(=> PAGE_SHIFT={page_shift}, 即 {1 << page_shift} B 页) "
          f"PHYS_BASE={phys_base}")

    if be:
        fail("flags 声明为大端（BE=1），本机是小端，不匹配")
    if page_enc != PAGE_SIZE_4K_ENCODING:
        fail(f"flags 的页大小编码为 {page_enc}（PAGE_SHIFT={page_shift}），"
             f"与 CONFIG_ARM64_4K_PAGES=y 应有的 {PAGE_SIZE_4K_ENCODING}"
             f"（PAGE_SHIFT=12）不符")

    if h["text_offset"] != 0x80000:
        # 4.19 的 arm64 Image 默认 text_offset 是 0x80000；
        # 变了一般说明构建参数被改过，值得停下来看一眼。
        fail(f"text_offset=0x{h['text_offset']:x}，期望 0x80000")

    size_ok = h["image_size"] <= h["file_size"]
    if size_ok:
        print("  OK   header.image_size <= file_size")
    else:
        over = h["image_size"] - h["file_size"]
        print(f"  WARN header.image_size 比文件大 {over} B")
        print("       ↑ 已知：KPM 的 patch_linux 在编译后做二进制注入，且不回写头字段。")
        print("       影响：信任 image_size 的使用方会读到文件尾之外。")
        print("       AK3/magiskboot 走 mkbootimg 路径不读 image_size，故不判死；")
        print("       但必须显式记录，否则下次排查会被这个数字误导。")
        if strict:
            fail("--strict-size 下不允许 header.image_size 超出文件（KPM 注入未回写头）")

    # ---- 符号检查 ----
    require_susfs = "--no-susfs" not in sys.argv[2:]

    print("\n=== 功能符号（缺失 = 对应功能必然失效）===")
    missing = []
    req = dict(REQUIRED_MARKERS)
    if require_susfs:
        req.update(OPTIONAL_SUSFS_MARKERS)
    for marker, desc in req.items():
        n = data.count(marker)
        status = "OK  " if n else "MISS"
        print(f"  {status} {marker.decode():26s} ×{n:<5d} ({desc})")
        if not n:
            missing.append((marker.decode(), desc))

    print("\n=== 必须不内建的驱动（应与 vendor .ko 分工）===")
    builtin = []
    for marker, desc in MUST_NOT_BUILD_IN.items():
        n = data.count(marker)
        if n == 0:
            print(f"  OK    {marker.decode():26s} ×0      ({desc})")
        else:
            print(f"  WARN  {marker.decode():26s} ×{n:<5d} ({desc}) —— 疑似被内建")
            builtin.append((marker.decode(), desc))

    # ---- 结论 ----
    print()
    if missing:
        print(f"FATAL: {len(missing)} 个必需符号缺失：")
        for m, d in missing:
            print(f"  · {m} ({d})")
        sys.exit(1)

    if builtin:
        print(f"WARN: {len(builtin)} 个驱动疑似被内建，可能与 /vendor 的 .ko 重复注册：")
        for m, d in builtin:
            print(f"  · {m} ({d})")
        print("  （WARN 不判死：字符串命中可能来自其他上下文，需人工核对 .config）")

    print("=== Image 静态校验通过（注意：这不等于能启动，见文件头说明）===")


if __name__ == "__main__":
    main()

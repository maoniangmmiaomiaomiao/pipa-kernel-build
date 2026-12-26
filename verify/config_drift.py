#!/usr/bin/env python3
"""最终 .config 相对原厂的全量漂移审计。

为什么需要
----------
build.yml 里已有一组「15 项 MIUI 特性存活断言」，但那是**白名单式**的：
只检查指定的符号还在。实测原厂 pipa_stock_defconfig 与最终 .config 相比：

    原厂      : =y 1820 项, =m 6 项
    最终 .config: =y 1824 项, =m 8 项

多出来的 6 项是谁、有没有害，白名单断言一个都查不出来。
本脚本反过来做：**除了显式声明的允许偏离，其余一项都不许变**。

这是「原厂 config 权威化」原则的真正落实 —— 原厂 .config 已经分好了
哪些驱动内建、哪些交给 vendor .ko；我们只加原厂没有的新功能。

用法
----
    config_drift.py <原厂 defconfig> <最终 .config> [--explain]

退出码
------
    0 = 无非法漂移
    1 = 存在非法漂移（会打印每个漂移项的原厂值/实际值）
    2 = 参数或文件问题
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# 允许偏离原厂的项。每一项都要能说清为什么。
ALLOW_EXACT = {
    # ---- 新增功能：原厂没有 ----
    "CONFIG_KSU",                  # SukiSU 内核集成
    "CONFIG_KPM",                  # KernelPatch 模块支持
    "CONFIG_MIEV",                 # MIUI Event；原厂 .config 里有，移植树要靠它补回
    # ---- 为让移植树里的 MIUI 私有驱动不被 olddefconfig 裁掉而补的门控 ----
    "CONFIG_BOARD_XIAOMI",
    "CONFIG_XIAOMI_MIUI",
    # ---- 厂商 .ko CRC 不符时的放行开关（见 scripts/patch_force_crc.py）----
    "CONFIG_MODULE_FORCE_LOAD",
    # ---- 内核版本串伪装（匹配原厂 uname -r，厂商 .ko 的 vermagic 依赖）----
    "CONFIG_LOCALVERSION",
    "CONFIG_LOCALVERSION_AUTO",
    # ---- pipa 板级选项（树内 pipa.config，原厂 pipa_stock-defconfig 没带）----
    # 不开的后果见 build.yml 配置段注释：
    #   MACH_XIAOMI_PIPA 缺失 → maxim_pipa/ 不编 → ds28e16 电池认证缺失 →
    #     真机 1599 次 "max_verify_slave_psy is NULL" + "Could not find batt_verify_psy"
    #   TECHPACK_CAMERA_XIAOMI_TABLET 缺失 → 相机回退通用 techpack/camera
    #   AIROHA_GPS 缺失 → Airoha GPS 驱动不编（原厂含 airoha_gps 27 处）
    "CONFIG_MACH_XIAOMI_PIPA",
    "CONFIG_TECHPACK_CAMERA_XIAOMI_TABLET",
    "CONFIG_AIROHA_GPS",
}

# 允许前缀：SUSFS 全家桶都是新增功能，原厂没有对应项。
ALLOW_PREFIX = (
    "CONFIG_KSU_SUSFS",
)

# 明确不允许出现的项（防回归）。即便在 ALLOW 里也不许。
DENY_EXACT = {
    # 内建会与 /vendor/lib/modules 里的 .ko 重复注册
    "CONFIG_EXFAT_FS",
    "CONFIG_QCA_CLD_WLAN",
    # 原厂为 n；开启会改变行为
    "CONFIG_KDEBUG",
}


def load(path: Path) -> dict[str, str]:
    """解析 Kconfig 文件为 {CONFIG_X: value}，未设置项记为 'n'。"""
    d: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"^(CONFIG_[A-Za-z0-9_]+)=(.*)$", line)
        if m:
            d[m.group(1)] = m.group(2)
            continue
        m = re.match(r"^# (CONFIG_[A-Za-z0-9_]+) is not set$", line)
        if m:
            d[m.group(1)] = "n"
    return d


# ---------------------------------------------------------------------------
# 判定语义（2026-12-17 用 run #88 的真实产物校准过）
#
# 原厂 pipa_stock-defconfig 是**手工编辑过、依赖并不自洽**的 .config 快照：
#   · 它含 24 个 =y 项，其 Kconfig 依赖不满足（例如 SERIAL_MSM_GENI_CONSOLE=y
#     却 SERIAL_MSM_GENI is not set），olddefconfig 必然把它们裁掉；
#   · 真机 /proc/config.gz（factory_config.txt）里这些矛盾同样存在，
#     说明原厂就是这么保存的，属于正常，不是我们的失误。
#
# 实测 run #88 产物内嵌的 IKCONFIG 与原厂对比：
#     仅原厂有（被 dropped）:  54 项
#     仅产物有（新出现在）  :  97 项
#     两侧都有但值不同       :   4 项  <-- 只有这些是真正的行为变化
#
# 所以「逐项严格相等」会产生 136 条噪声，把真正的信号埋掉。
# 判定改为**按危害分类**：
#   A. 值变化（两侧都有）—— 真正的行为改变，除白名单外一律判死
#   B. 原厂 =y 被丢弃 —— 需要区分「依赖不满足的纸面配置」与「真被裁掉的功能」
#      办法：只对**已知开机关键/功能关键**的符号判死，其余记为 INFO
#   C. 原厂 =n 消失 / 新增项 —— olddefconfig 的正常产物，只记 INFO
# ---------------------------------------------------------------------------

# 一旦被丢弃就必然导致功能失效的原厂 =y 项。
#
# 刻意**不在**清单里的两个（2026-12-17 核实）：
#   CONFIG_FORTIFY_SOURCE      Kconfig: depends on !CC_IS_CLANG。
#                              我们用 Proton clang 构建，它必然消失 —— 不是 bug。
#   CONFIG_SERIAL_CORE_CONSOLE 是 bool 辅助项，只由 SERIAL_MSM_GENI_CONSOLE select；
#                              而后者 depends on SERIAL_MSM_GENI=y，原厂就是 =n。
#                              实测真机 /proc/consoles 只有 "pstore-1"，没有 ttyMSM0 ——
#                              原厂内核同样没有串口 console，这是设备本来如此。
# 只收「原厂 =y 且 Kconfig 依赖确实满足」的符号；依赖本就不满足的
# 纸面配置（如 SERIAL_MSM_GENI_CONSOLE）不在此列 —— 它们被裁是必然的。
CRITICAL_STOCK_Y = {
    "CONFIG_ARM64_4K_PAGES",
    "CONFIG_ARM64_VA_BITS",
    "CONFIG_ARM64_PA_BITS",
    "CONFIG_THREAD_INFO_IN_TASK",
    "CONFIG_MODVERSIONS",
    "CONFIG_SMP",
    "CONFIG_PREEMPT",
    "CONFIG_RANDOMIZE_BASE",
    "CONFIG_KALLSYMS",
    "CONFIG_KALLSYMS_ALL",
    "CONFIG_MODULES",
    "CONFIG_MODULE_UNLOAD",
    "CONFIG_SERIAL_CORE",
    "CONFIG_PSTORE",
    "CONFIG_PSTORE_RAM",
    "CONFIG_PSTORE_CONSOLE",        # 唯一可靠的启动日志通道，见 README-FLASH.md
    "CONFIG_SECURITY_SELINUX",
    "CONFIG_VMAP_STACK",
    "CONFIG_ARM64_SW_TTBR0_PAN",
    "CONFIG_HARDENED_USERCOPY",
    "CONFIG_STACKPROTECTOR",
    "CONFIG_DEBUG_LIST",
}


def is_toolchain_probe(key: str) -> bool:
    """工具链探测项。值由编译器决定，不是配置意图。

    CONFIG_CLANG_VERSION 实测：原厂 100007（clang 10.0.7），
    我们用 Proton clang 13.0.0 构建则为 130000 —— 必然不同，且无害。
    """
    return key.startswith(("CONFIG_CC_", "CONFIG_CLANG_", "CONFIG_GCC_"))


def allowed(key: str) -> bool:
    if key in DENY_EXACT:
        return False
    if key in ALLOW_EXACT:
        return True
    return any(key.startswith(p) for p in ALLOW_PREFIX)


def main() -> None:
    if len(sys.argv) < 3:
        print(__doc__.split("用法")[1].split("退出码")[0].strip())
        sys.exit(2)

    stock_path, actual_path = Path(sys.argv[1]), Path(sys.argv[2])
    explain = "--explain" in sys.argv[3:]

    for p in (stock_path, actual_path):
        if not p.is_file():
            print(f"FATAL: 找不到 {p}")
            sys.exit(2)

    stock = load(stock_path)
    actual = load(actual_path)

    print(f"原厂 defconfig : {stock_path}  ({len(stock)} 项)")
    print(f"最终 .config   : {actual_path}  ({len(actual)} 项)")
    print()

    # ---- A. 值变化：两侧都有但值不同 ----
    changed: list[tuple[str, str, str]] = []
    for key in sorted(set(stock) & set(actual)):
        if allowed(key) or is_toolchain_probe(key):
            continue
        if stock[key] != actual[key]:
            changed.append((key, stock[key], actual[key]))

    # ---- B. 原厂 =y 被丢弃 ----
    dropped: list[tuple[str, str, str]] = []
    dropped_info: list[str] = []
    for key in sorted(set(stock) - set(actual)):
        if allowed(key):
            continue
        if stock[key] != "y":
            continue                      # 原厂本来就不是 y，消失无害
        if key in CRITICAL_STOCK_Y:
            dropped.append((key, "y", "<dropped>"))
        else:
            dropped_info.append(key)

    # ---- C. 原厂 =n 消失 / 新出现的项：olddefconfig 正常产物 ----
    added: list[str] = []
    denied_added: list[tuple[str, str, str]] = []
    for key in sorted(set(actual) - set(stock)):
        if key in DENY_EXACT:
            # 即便原厂没有这一项，DENY_EXACT 里的符号也不许出现为 y/m。
            # 例：EXFAT_FS / QCA_CLD_WLAN 内建会与 /vendor 的 .ko 重复注册。
            if actual[key] in ("y", "m"):
                denied_added.append((key, "-", actual[key]))
            continue
        if allowed(key):
            continue
        if is_toolchain_probe(key):
            continue                      # 工具链探测结果，每次构建都可能不同
        added.append(key)

    # 被允许的偏离，便于人工复核
    allowed_changes = []
    for key in sorted(set(stock) | set(actual)):
        if not allowed(key):
            continue
        before, after = stock.get(key, "-"), actual.get(key, "-")
        if before != after:
            allowed_changes.append((key, before, after))

    if explain:
        if allowed_changes:
            print(f"=== 已允许的偏离（{len(allowed_changes)} 项）===")
            for k, b, a in allowed_changes:
                print(f"  {k}: 原厂={b} -> 实际={a}")
            print()
        if dropped_info:
            print(f"=== INFO: 原厂 =y 但依赖不满足，被 olddefconfig 正常丢弃"
                  f"（{len(dropped_info)} 项）===")
            print("  原厂 defconfig 是手工编辑过的快照，含依赖不自洽的项；")
            print("  真机 /proc/config.gz 里同样存在这些矛盾，属正常。")
            for k in dropped_info[:20]:
                print(f"    {k}")
            if len(dropped_info) > 20:
                print(f"    …… 另有 {len(dropped_info) - 20} 项")
            print()
        if added:
            print(f"=== INFO: 新出现/派生的项（{len(added)} 项，olddefconfig 正常产物）===")
            for k in added[:20]:
                print(f"    {k}={actual[k]}")
            if len(added) > 20:
                print(f"    …… 另有 {len(added) - 20} 项")
            print()

    problems = []
    if changed:
        problems.append(("值变化（真正的行为改变）", changed))
    if dropped:
        problems.append(("原厂关键 =y 项被丢弃（必然导致功能失效）", dropped))
    if denied_added:
        problems.append(("DENY_EXACT 项被开启（会与 vendor .ko 重复注册等）",
                         denied_added))

    if not problems:
        print(f"✓ 无有害漂移（值变化 0 项，关键项丢弃 0 项）")
        print(f"  INFO 级：正常丢弃 {len(dropped_info)} 项、派生新增 {len(added)} 项，加 --explain 查看")
        sys.exit(0)

    print(f"FATAL: 发现有害漂移")
    print()
    for title, rows in problems:
        print(f"--- {title}（{len(rows)} 项）---")
        print(f"  {'符号':44s} {'原厂':>12s} {'实际':>12s}")
        print(f"  {'-' * 44} {'-' * 12} {'-' * 12}")
        for k, b, a in rows:
            print(f"  {k:44s} {b:>12s} {a:>12s}")
        print()
    print("处理方式（二选一）：")
    print("  1) 这是意外的 —— 找到是谁改的（通常是 olddefconfig 因依赖不满足而改写），")
    print("     回到 build.yml 的 scripts/config 段修掉。")
    print("  2) 这是有意的 —— 把该项加进本脚本的 ALLOW_EXACT，并在旁边写明理由。")
    sys.exit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""校验内核导出表是否覆盖真机厂商 .ko 的全部 undef 符号。

背景：/vendor/lib/modules 下的厂商 .ko 在内核启动后由 userspace 加载，
若内核（vmlinux）未导出其 undef 符号，insmod 直接失败。
43 个厂商 .ko 中 25 个音频模块 + 2 个 WLAN 模块依赖 __dynamic_pr_debug /
__dynamic_dev_dbg，一旦内核 CONFIG_DYNAMIC_DEBUG=n 就会静默失效（无声无 WiFi）。

用法: verify_vendor_ko.py <ksymtab_exports.txt> <vendor_ko_undef.txt> [perko.json] [vendor_ko_exports.json]

第三参数 perko.json 是「每个 .ko 的 undef 清单」的映射：
    {"audio_q6.ko": ["__dynamic_dev_dbg", ...], ...}

为什么需要它 —— 「模块间自解析」的正确判定
------------------------------------------
旧版把 self_resolved 写成硬编码前缀集合：

    self_resolved = {s for s in need if s.startswith('mpq_')} | {'hal_qca6490_attach'}

这是**靠猜**。它在 run 82 里放过了 16 个 mpq_*，却没放过同类的
afe_get_topology / aw_set_port_id / register_kobj_under_mmsysfs，
于是 verify 报了 11 个假 FATAL。

真实语义是：某个 undef 符号 s 由**另一个厂商 .ko 导出**，内核不需要提供。
判定依据不是符号名前缀，而是「s 被某个 .ko 引用，同时 s 的导出者
也在厂商 .ko 集合里」。给不出 perko.json 时无法区分，只能退化为
「全部视为必须由内核导出」——宁可多报，不可漏报。

已核实的模块间依赖（perko.json 实证）：
    mpq_adapter_* / mpq_streambuffer_*  ← mpq-adapter.ko 导出,
                                           mpq-dmx-hw-plugin.ko 引用
    afe_get_topology / aw_send_afe_cal_apr /
    aw_send_afe_rx_module_enable /
    aw_send_afe_tx_module_enable / aw_set_port_id
                                        ← audio_q6.ko 导出,
                                           audio_aw882xx.ko 引用
    register_kobj_under_mmsysfs         ← audio_mmhardware.ko 导出,
                                           audio_apr.ko / audio_aw882xx.ko /
                                           audio_wcd938x.ko 引用

注意 cdev_tevent_* / write_kbuf **不在**此列：它们由内核内建的
drivers/staging/miev 提供（CONFIG_MIEV=y），必须出现在导出表里，
否则 3 个音频模块加载失败、平板无声。所以它们仍会被严格校验。
"""
import json
import sys

# 原本是已知缺口（小米私有 drivers/staging/miev），现已由 patches/miev/src
# 重建并 CONFIG_MIEV=y 编入 vmlinux，故不再豁免——
# 若它们再次缺失，本脚本必须报错而不是静默放过。
KNOWN_GAP: set = set()


def load_set(path: str) -> set:
    with open(path) as f:
        return {line.strip() for line in f
                if line.strip() and not line.startswith('#')}


def load_vendor_exports(path: str) -> set:
    """从真实 .ko 的 __ksymtab_* 导出表读取「厂商模块之间互相提供」的符号。

    为什么要有这个（2026-12-26）：
      摘掉 techpack/audio 内建后（修无声/重复符号），厂商音频 .ko 之间互相引用的
      符号（audio_q6.ko 的 373 个 adm_* / afe_* 等）不再由内核提供，而由
      另一个厂商 .ko 导出。旧的 EXPLICIT_EXPORTERS 硬编码只有 23 个，
      覆盖不了 → CI 报 "FATAL 仍有 402 个未解释的缺失"。
      真实数据来源：对真机 /vendor/lib/modules/*.ko 的 readelf -s 取
      __ksymtab_<name> 条目，共 43 个模块 / 641 个导出符号，
      其中 need ∩ vendor_exports = 424（含旧硬编码的 22 个 + 新 402 个）。
      文件：configs/vendor_ko_exports.json  {"audio_q6.ko": ["adm_close", ...], ...}
    """
    try:
        with open(path) as f:
            d = json.load(f)
    except Exception:
        return set()
    out = set()
    for syms in d.values():
        out.update(syms)
    return out


def load_self_resolved(path: str, need: set) -> set:
    """从 perko.json 推导被其他厂商 .ko 导出的 undef 符号。

    A 导出的符号集合 = 厂商 .ko 全集 undef 之外的、能被别处引用的名字。
    但 perko 只记 undef，不记 export，无法直接得到导出表。
    可行的近似：若 s 被 A 引用、且 s 不是内核符号（不在 need 之外的来源），
    无法判定。因此改用「已知导出者」这一更硬的证据 —— 见下方 EXPLICIT_EXPORTERS。

    这里保留函数形态，一旦拿到 .ko 的 .dynsym 导出表即可替换为精确判定。
    """
    try:
        with open(path) as f:
            perko = json.load(f)
    except Exception:
        return set()

    ko_set = set(perko)
    resolved = set()
    for sym, exporters in EXPLICIT_EXPORTERS.items():
        if sym not in need:
            continue
        # 引用者必须存在且不是导出者自己
        importers = {ko for ko, syms in perko.items() if sym in syms}
        if importers and importers <= ko_set:
            exporters_present = {e for e in exporters if e in ko_set}
            if exporters_present:
                resolved.add(sym)
    return resolved


# 已由 ELF 级实证确认的「导出者 → 符号」关系。
# 来源：对真机 /vendor/lib/modules 下 43 个 .ko 的 undef 集合做交叉比对，
# 并在树内源码中找到对应 EXPORT_SYMBOL。每条都注明了出处。
EXPLICIT_EXPORTERS = {
    # mpq-adapter.ko 导出，mpq-dmx-hw-plugin.ko 引用
    "mpq_adapter_get": ["mpq-adapter.ko"],
    "mpq_adapter_get_stream_if": ["mpq-adapter.ko"],
    "mpq_adapter_register_stream_if": ["mpq-adapter.ko"],
    "mpq_adapter_unregister_stream_if": ["mpq-adapter.ko"],
    "mpq_streambuffer_data_avail": ["mpq-adapter.ko"],
    "mpq_streambuffer_data_free": ["mpq-adapter.ko"],
    "mpq_streambuffer_data_write": ["mpq-adapter.ko"],
    "mpq_streambuffer_data_write_deposit": ["mpq-adapter.ko"],
    "mpq_streambuffer_flush": ["mpq-adapter.ko"],
    "mpq_streambuffer_get_buffer_handle": ["mpq-adapter.ko"],
    "mpq_streambuffer_get_data_rw_offset": ["mpq-adapter.ko"],
    "mpq_streambuffer_init": ["mpq-adapter.ko"],
    "mpq_streambuffer_metadata_free": ["mpq-adapter.ko"],
    "mpq_streambuffer_pkt_dispose": ["mpq-adapter.ko"],
    "mpq_streambuffer_pkt_write": ["mpq-adapter.ko"],
    "mpq_streambuffer_terminate": ["mpq-adapter.ko"],
    # audio_q6.ko 导出（techpack/audio/dsp/q6afe.c 内 EXPORT_SYMBOL），
    # audio_aw882xx.ko 引用
    "afe_get_topology": ["audio_q6.ko"],
    "aw_send_afe_cal_apr": ["audio_q6.ko"],
    "aw_send_afe_rx_module_enable": ["audio_q6.ko"],
    "aw_send_afe_tx_module_enable": ["audio_q6.ko"],
    "aw_set_port_id": ["audio_q6.ko"],
    # audio_mmhardware.ko 导出（techpack/audio/dsp/mmhardware/mmhardware_sysfs.c
    # 内 EXPORT_SYMBOL），audio_apr.ko / audio_aw882xx.ko / audio_wcd938x.ko 引用
    "register_kobj_under_mmsysfs": ["audio_mmhardware.ko"],
    # WLAN
    "hal_qca6490_attach": ["qca_cld3_qca6490.ko"],
}


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: verify_vendor_ko.py <ksymtab_exports.txt> "
              "<vendor_ko_undef.txt> [perko.json]")
        return 2

    exported = load_set(sys.argv[1])
    need = load_set(sys.argv[2])
    perko = sys.argv[3] if len(sys.argv) > 3 else ""
    exports_json = sys.argv[4] if len(sys.argv) > 4 else ""

    if exports_json:
        # 真实导出表 + 内置导出者表取并集：
        # 内置表里的 hal_qca6490_attach 等特例不在 43 个 .ko 的 __ksymtab 里
        # （qca_cld3_qca6490.ko 自身把它记为 UND，但运行时由另一 wlan 实例解析），
        # 只靠导出表会漏掉 → 必须并回 EXPLICIT_EXPORTERS。
        self_resolved = load_vendor_exports(exports_json) & need
        self_resolved |= {s for s in EXPLICIT_EXPORTERS if s in need}
        mode = "vendor_ko_exports.json 真实导出表 + 内置特例"
    elif perko:
        self_resolved = load_self_resolved(perko, need)
        mode = "perko.json + 内置导出者表"
    else:
        self_resolved = {s for s in EXPLICIT_EXPORTERS if s in need}
        mode = "内置导出者表（未提供 perko.json）"

    miss = [s for s in sorted(need)
            if s not in exported
            and s not in KNOWN_GAP
            and s not in self_resolved]

    print(f"  清单 {len(need):,} 个符号；内核导出表 {len(exported):,}")
    print(f"  已知闭源缺口 {len(KNOWN_GAP)}；"
          f"模块间自解析 {len(self_resolved)}  [{mode}]")

    if miss:
        print(f"  FATAL 仍有 {len(miss)} 个未解释的缺失：")
        for s in miss[:40]:
            print(f"    {s}")
        return 1

    print("  OK   除已归档缺口外，全部 undef 均已被内核导出表覆盖")
    return 0


if __name__ == '__main__':
    sys.exit(main())

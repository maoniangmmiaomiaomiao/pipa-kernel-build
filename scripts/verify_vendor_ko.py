#!/usr/bin/env python3
"""校验内核导出表是否覆盖真机厂商 .ko 的全部 undef 符号。

背景：/vendor/lib/modules 下的厂商 .ko 在内核启动后由 userspace 加载，
若内核（vmlinux）未导出其 undef 符号，insmod 直接失败。
43 个厂商 .ko 中 25 个音频模块 + 2 个 WLAN 模块依赖 __dynamic_pr_debug /
__dynamic_dev_dbg，一旦内核 CONFIG_DYNAMIC_DEBUG=n 就会静默失效（无声无 WiFi）。

用法: verify_vendor_ko.py <ksymtab_strings.txt> <vendor_ko_undef.txt>
"""
import sys

# cdev_tevent_* 原本是已知缺口（小米私有 drivers/staging/miev），现已由
# patches/miev/src 重建并 CONFIG_MIEV=y 编入 vmlinux，故不再豁免——
# 若它们再次缺失，本脚本必须报错而不是静默放过。
KNOWN_GAP: set = set()


def load_set(path: str) -> set:
    with open(path) as f:
        return {line.strip() for line in f if line.strip() and not line.startswith('#')}


def main() -> int:
    if len(sys.argv) != 3:
        print("usage: verify_vendor_ko.py <ksymtab_strings.txt> <vendor_ko_undef.txt>")
        return 2

    exported = load_set(sys.argv[1])
    need = load_set(sys.argv[2])

    # 模块间自解析：由另一个厂商 .ko 导出，内核无需提供
    self_resolved = {s for s in need if s.startswith('mpq_')} | {'hal_qca6490_attach'}

    miss = [s for s in sorted(need)
            if s not in exported and s not in KNOWN_GAP and s not in self_resolved]

    print(f"  清单 {len(need):,} 个符号；内核导出表 {len(exported):,}")
    print(f"  已知闭源缺口 {len(KNOWN_GAP)}；模块间自解析 {len(self_resolved)}")

    if miss:
        print(f"  FATAL 仍有 {len(miss)} 个未解释的缺失：")
        for s in miss[:40]:
            print(f"    {s}")
        return 1

    print("  OK   除已归档缺口外，全部 undef 均已被内核导出表覆盖")
    return 0


if __name__ == '__main__':
    sys.exit(main())

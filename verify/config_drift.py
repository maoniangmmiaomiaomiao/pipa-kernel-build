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

    drift: list[tuple[str, str, str]] = []   # (key, stock, actual)
    for key in sorted(set(stock) | set(actual)):
        if allowed(key):
            continue
        before = stock.get(key, "-")
        after = actual.get(key, "-")
        if before != after:
            drift.append((key, before, after))

    # 单独统计被允许的偏离，便于人工复核
    allowed_changes = []
    for key in sorted(set(stock) | set(actual)):
        if not allowed(key):
            continue
        before = stock.get(key, "-")
        after = actual.get(key, "-")
        if before != after:
            allowed_changes.append((key, before, after))

    if explain and allowed_changes:
        print(f"=== 已允许的偏离（{len(allowed_changes)} 项）===")
        for k, b, a in allowed_changes:
            print(f"  {k}: 原厂={b} -> 实际={a}")
        print()

    if not drift:
        print("✓ 除白名单外，最终 .config 与原厂完全一致")
        sys.exit(0)

    print(f"FATAL: {len(drift)} 项非预期漂移：")
    print()
    print(f"  {'符号':44s} {'原厂':>10s} {'实际':>10s}")
    print(f"  {'-' * 44} {'-' * 10} {'-' * 10}")
    for k, b, a in drift:
        print(f"  {k:44s} {b:>10s} {a:>10s}")
    print()
    print("处理方式（二选一）：")
    print("  1) 这是意外的 —— 找到是谁改的（通常是 olddefconfig 因依赖不满足而改写），")
    print("     回到 build.yml 的 scripts/config 段修掉。")
    print("  2) 这是有意的 —— 把该项加进本脚本的 ALLOW_EXACT，并在旁边写明理由。")
    sys.exit(1)


if __name__ == "__main__":
    main()

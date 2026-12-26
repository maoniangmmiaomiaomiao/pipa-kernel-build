#!/usr/bin/env python3
"""修 drivers/iommu/arm-smmu.c 的重复注册：Driver 'arm-smmu' is already registered。

真机 boot log（pstore console-ramoops）：
    [    0.647040] Error: Driver 'arm-smmu' is already registered, aborting...

原因：
  这棵树把两份 upstream 初始化逻辑合并进来了：
    1. 文件上部的 arm_smmu_init()（subsys_initcall）会注册
       qsmmuv500_tbu_driver 和 arm_smmu_driver；
    2. 文件尾部又保留了一份 arm_smmu_driver_init()（subsys_initcall），
       再次 platform_driver_register(&arm_smmu_driver)。
  于是第二个 initcall 必然返回 -EBUSY，打印上面那行错误。功能不受影响
  （第一个注册已成功），但属于日志噪声 + 死代码。

修法：
  - 删除尾部重复的 arm_smmu_driver_init / arm_smmu_driver_exit 以及它们的
    subsys_initcall / module_exit；
  - 把 #ifdef MODULE 下的 arm_smmu_legacy_bus_init() 调用并回 arm_smmu_init()，
    使模块构建行为与原来等价。

幂等：已删过就跳过。

用法：
  python3 fix_arm_smmu_dup_init.py <KERNEL_ROOT>          # 修复
  python3 fix_arm_smmu_dup_init.py <KERNEL_ROOT> --check  # 只检查
"""
from __future__ import annotations

import sys
from pathlib import Path

TARGET = "drivers/iommu/arm-smmu.c"

# 尾部重复块（含前后空行，原样匹配）
DUP_BLOCK = '''
static int __init arm_smmu_driver_init(void)
{
	int ret;

	ret = platform_driver_register(&arm_smmu_driver);
#ifdef MODULE
	if (!ret)
		arm_smmu_legacy_bus_init();
#endif
	return ret;
}

static void __exit arm_smmu_driver_exit(void)
{
	platform_driver_unregister(&arm_smmu_driver);
}

subsys_initcall(arm_smmu_driver_init);
module_exit(arm_smmu_driver_exit);
'''

# arm_smmu_init 中插入 legacy bus init（仅 MODULE 构建）
INIT_OLD = '''#ifdef CONFIG_MSM_TZ_SMMU
	ret = register_iommu_sec_ptbl();
#endif
	registered = !ret;'''
INIT_NEW = '''#ifdef CONFIG_MSM_TZ_SMMU
	ret = register_iommu_sec_ptbl();
#endif
#ifdef MODULE
	if (!ret)
		arm_smmu_legacy_bus_init();
#endif
	registered = !ret;'''


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1]).resolve()
    check = "--check" in sys.argv[2:]
    p = root / TARGET
    if not p.is_file():
        print(f"[FAIL] 未找到 {p}", file=sys.stderr)
        return 1
    t = p.read_text(encoding="utf-8")

    has_dup = DUP_BLOCK in t
    has_init_new = INIT_NEW in t

    if not has_dup and has_init_new:
        print("[OK] arm-smmu 重复 initcall 已移除（幂等跳过）")
        return 0
    if not has_dup and not has_init_new:
        print("[FAIL] 未找到预期的重复 init 块，树结构已变", file=sys.stderr)
        return 1
    if check:
        print("[FAIL] arm-smmu.c 仍有重复的 arm_smmu_driver_init")
        return 1

    t = t.replace(DUP_BLOCK, "", 1)
    if INIT_OLD in t:
        t = t.replace(INIT_OLD, INIT_NEW, 1)
    p.write_text(t, encoding="utf-8")

    # 复核：重复 initcall 消失，且文件里只剩一处 platform_driver_register(&arm_smmu_driver)
    again = p.read_text(encoding="utf-8")
    if DUP_BLOCK in again:
        print("[FAIL] 重复块未删净", file=sys.stderr)
        return 1
    regs = again.count("platform_driver_register(&arm_smmu_driver)")
    if regs != 1:
        print(f"[FAIL] arm_smmu_driver 注册点应为 1，实际 {regs}", file=sys.stderr)
        return 1
    print(f"[OK] arm-smmu 重复 initcall 已删除；注册点 {regs} 处")
    return 0


if __name__ == "__main__":
    sys.exit(main())

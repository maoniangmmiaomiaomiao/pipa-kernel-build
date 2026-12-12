#!/usr/bin/env python3
"""Nova builtin 分支与 SUSFS v2.3.0 的接口对齐。

Nova 的部分代码仍按 v1.5.x 的 SUSFS 接口编写，这些符号在 v2.3.0 里已不存在：

1. drivers/tty/pty.c 调用 ksu_handle_devpts()
   - Nova 里该函数是 dead code（直接 return 0），且被 #ifdef CONFIG_KSU_SUSFS 包住
   - 直接删除调用点，无助益

2. KernelSU/kernel/selinux/sepolicy.c 调用 susfs_add_sus_avd_allowed_by_type()
   - v1.5.x 的 AVC 记录钩子，v2.3.0 改用 susfs_set_avc_log_spoofing()
   - TxGoldenstar 的 v2.3.0 sepolicy.c 完全没有这个调用
"""
import re
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else '.')

# ---- (1) pty.c：**不要动** ----
# 旧版本这里会删掉 drivers/tty/pty.c 中 ksu_handle_devpts 的声明与调用，
# 理由是「Nova 里该函数是 dead code」。这是错误的：
#   - SUSFS 分支的 sucompat.c 里没有 ksu_handle_devpts 定义（只有非 SUSFS 的
#     #else 分支有），删掉内核侧调用只是掩盖了链接期 undefined symbol；
#   - devpts hook 本身是 KernelSU 在 pty 上识别 su 会话的一环。
# 正确修法见 scripts/fix_nova_419_hooks.py：在 SUSFS 分支内补出该符号。
pty = ROOT / 'drivers/tty/pty.c'
if pty.is_file():
    t = pty.read_text(encoding='utf-8', errors='ignore')
    if 'ksu_handle_devpts' in t:
        print('[OK] pty.c 的 ksu_handle_devpts 钩子保留（由 fix_nova_419_hooks.py 补符号定义）')
    else:
        print('[BAD] pty.c 缺少 ksu_handle_devpts 钩子！该钩子应保留')
        sys.exit(1)
else:
    print(f'[!!] 未找到 {pty}')

# ---- (2) sepolicy.c ----
sep = ROOT / 'KernelSU/kernel/selinux/sepolicy.c'
if sep.is_file():
    t = sep.read_text(encoding='utf-8', errors='ignore')
    if 'susfs_add_sus_avd_allowed_by_type' in t:
        new = re.sub(
            r'#[ \t]*ifdef[ \t]+CONFIG_KSU_SUSFS[ \t]*\n'
            r'[ \t]*susfs_add_sus_avd_allowed_by_type\([^;]*\);[ \t]*\n'
            r'#[ \t]*endif[^\n]*\n',
            '/* susfs_add_sus_avd_allowed_by_type: v1.5.x only; '
            'v2.3.0 uses susfs_set_avc_log_spoofing() */\n',
            t)
        if new == t:
            print('[!!] sepolicy.c 正则未匹配，手工检查')
            sys.exit(1)
        # 同时删掉文件顶部的 extern 声明
        new = re.sub(
            r'^[ \t]*extern[ \t]+int[ \t]+susfs_add_sus_avd_allowed_by_type\([^;]*\);[ \t]*\n',
            '', new, flags=re.M)
        sep.write_text(new, encoding='utf-8')
        print('[OK] sepolicy.c 已移除 v1.5.x AVC 钩子（含 extern 声明）')
    else:
        print('[--] sepolicy.c 无 avd 钩子')
else:
    print(f'[!!] 未找到 {sep}')

# ---- 校验 ----
bad = []
# pty.c 必须**保留** ksu_handle_devpts 钩子（符号定义由 fix_nova_419_hooks.py 补）
if pty.is_file() and 'ksu_handle_devpts' not in pty.read_text(encoding='utf-8', errors='ignore'):
    bad.append('pty.c 丢了 devpts 钩子')
if sep.is_file():
    for ln in sep.read_text(encoding='utf-8', errors='ignore').splitlines():
        st = ln.strip()
        if 'susfs_add_sus_avd_allowed_by_type' in st and not st.startswith('/*') and not st.startswith('*'):
            bad.append('sepolicy.c')
            break
if bad:
    print('[FATAL] 仍未清理:', bad)
    sys.exit(1)
print('[OK] Nova <-> SUSFS v2.3.0 接口对齐完成')

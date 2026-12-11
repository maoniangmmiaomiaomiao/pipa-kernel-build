#!/usr/bin/env python3
"""
把 SUSFS v2.3.0（来自 TxGoldenstar/android_kernel_xiaomi_sm8250-bakasu，同为 4.19 内核）
移植到 liyafe1997/kernel_xiaomi_sm8250_mod (4.19.157)。

做法：
1) 覆盖 fs/susfs.c、include/linux/susfs.h、include/linux/susfs_def.h
   —— susfs.c 自带 4.18/4.19 版本分支，无需改 API。
2) 在 fs/namespace.c 追加 susfs_get_non_sus_mnt_id_from_mnt /
   susfs_get_non_sus_vfsmnt_from_vfsmnt（susfs.c 的 2 个外部依赖）。
3) 钩子点由各 feature 的 ifdef 控制，缺失时只影响对应子特性，不影响整体编译。
"""
import os, sys, re

ROOT = sys.argv[1] if len(sys.argv) > 1 else 'k'
HERE = os.path.dirname(os.path.abspath(__file__))
OVL  = os.path.join(HERE, '..', 'susfs-v2.3.0')

def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(open(src, 'rb').read())
    print(f'  [cp] {os.path.relpath(dst, ROOT)} ({os.path.getsize(dst)} B)')

for f, rel in [('susfs.c','fs/susfs.c'),
               ('susfs.h','include/linux/susfs.h'),
               ('susfs_def.h','include/linux/susfs_def.h')]:
    cp(os.path.join(OVL,f), os.path.join(ROOT,rel))

ver = re.search(r'SUSFS_VERSION\s+"([^"]+)"', open(os.path.join(ROOT,'include/linux/susfs.h')).read())
print(f'  [ver] SUSFS {ver.group(1) if ver else "?"}')

# --- namespace.c ---
p = os.path.join(ROOT, 'fs/namespace.c')
s = open(p, errors='replace').read()
snippet = open(os.path.join(OVL,'namespace_mnt_snippet.c')).read()

if 'susfs_get_non_sus_mnt_id_from_mnt' in s:
    print('  [ns] 已存在, 跳过')
else:
    s = s.rstrip() + '\n' + snippet
    print('  [ns] 追加 2 个 mnt 映射函数')

if '#include <linux/susfs_def.h>' not in s:
    for anchor in ['#include <linux/mnt_namespace.h>',
                   '#include <linux/mount.h>',
                   '#include <linux/fs.h>']:
        if anchor in s:
            s = s.replace(anchor, anchor + '\n#ifdef CONFIG_KSU_SUSFS\n#include <linux/susfs_def.h>\n#endif', 1)
            print(f'  [ns] 在 {anchor} 后加 susfs_def.h')
            break
open(p,'w').write(s)
print('DONE')

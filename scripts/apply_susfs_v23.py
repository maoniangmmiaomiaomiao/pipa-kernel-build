#!/usr/bin/env python3
"""
SUSFS v2.3.0 移植（TxGoldenstar 4.19 树 → liyafe1997 4.19.157 树）

overlay 里的 12 个文件是「已适配好」的成品：
  - fs/susfs.c / include/linux/susfs.h / susfs_def.h → v2.3.0 原样
  - fs/{namei,namespace,stat,statfs,dcache,readdir}.c
    fs/proc/{fd,task_mmu}.c  fs/notify/fdinfo.c
    → v1.5.7 钩子已改写为 v2.3.0 接口（宏/函数名/机制全部对齐）
  - namespace.c 里 v1.5.7 自建的 susfs_mnt_id_ida 机制已剥离，
    v2.3.0 用 fs/susfs.c 内部的 mnt_id 池

直接整文件覆盖即可，因为内核树 commit 固定，不会漂移。
"""
import os, sys, shutil

ROOT = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
OVL  = os.path.join(HERE, '..', 'susfs-v2.3.0', 'files')

n = 0
for dirpath, _, names in os.walk(OVL):
    for nm in names:
        src = os.path.join(dirpath, nm)
        rel = os.path.relpath(src, OVL)
        dst = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        n += 1
        print(f'  [ovl] {rel} ({os.path.getsize(dst)} B)')
print(f'overlay 覆盖 {n} 个文件')

h = open(os.path.join(ROOT, 'include/linux/susfs.h')).read()
import re
m = re.search(r'SUSFS_VERSION\s+"([^"]+)"', h)
print(f'SUSFS_VERSION = {m.group(1) if m else "?"}')

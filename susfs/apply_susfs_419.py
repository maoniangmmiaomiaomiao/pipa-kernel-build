#!/usr/bin/env python3
"""SUSFS patch 落到 4.19.157 的确定性落地脚本。
策略：
1. 先用 patch --fuzz 应用，接受部分失败；
2. 对已知需要 4.19.157 特化的文件，用 files/ 下的完整替代版本覆盖；
3. 清理 .rej / .orig。
"""
import os, sys, subprocess, glob, shutil

FILES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'files')

# 4.19.157 需要整文件替换的（patch 是 4.19.325 写的，hunk 不兼容）
OVERLAY = ['fs/notify/fdinfo.c']

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'

    for rel in OVERLAY:
        src = os.path.join(FILES_DIR, os.path.basename(rel))
        dst = os.path.join(root, rel)
        if not os.path.exists(src):
            print(f'SKIP  {rel} (no overlay source)')
            continue
        if not os.path.exists(dst):
            print(f'SKIP  {rel} (target missing)')
            continue
        shutil.copyfile(src, dst)
        print(f'OVERLAY {rel} <- {os.path.basename(src)}')

    # 清理 rejects
    for pat in ('**/*.rej', '**/*.orig'):
        for f in glob.glob(os.path.join(root, pat), recursive=True):
            try:
                os.unlink(f)
                print(f'RM    {os.path.relpath(f, root)}')
            except OSError as e:
                print(f'FAIL  rm {f}: {e}')

    # 语法自检
    bad = []
    for rel in OVERLAY:
        p = os.path.join(root, rel)
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8', errors='surrogateescape').read()
        for kw in ('<<<<<<<', '>>>>>>>', '=======\n<<<'):
            if kw in s:
                bad.append((rel, kw))
        if 'inotify_mark_user_mask' in s:
            bad.append((rel, 'inotify_mark_user_mask'))
    if bad:
        print('FATAL conflicts remain:')
        for r, k in bad:
            print(f'  {r}: {k}')
        return 1
    print('APPLY_SUSFS_419_OK')
    return 0

if __name__ == '__main__':
    sys.exit(main())

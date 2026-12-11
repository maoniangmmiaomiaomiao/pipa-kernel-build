#!/usr/bin/env python3
"""用 System.map 精确校验 KSU/SUSFS/KPM 与小米私有符号（4.19 kallsyms 是压缩存储，
直接 strings 扫 Image 会误报 MISS）。"""
import sys, os, re

SYSMAP = sys.argv[1] if len(sys.argv) > 1 else 'out/System.map'
IMGPATH = sys.argv[2] if len(sys.argv) > 2 else None

GROUPS = {
    'KSU 核心钩子': [
        'ksu_handle_execveat', 'ksu_handle_faccessat', 'ksu_handle_stat',
        'ksu_handle_vfs_fstat', 'ksu_handle_umount', 'ksu_handle_sys_reboot',
        'ksu_handle_setresuid', '__ksu_is_allow_uid_for_current',
        'ksu_is_init_rc_hook_enabled', 'ksu_su_compat_enabled',
        'ksu_handle_input_hook', 'ksu_susfs_is_allowed_path',
    ],
    'SUSFS v2.x': [
        'susfs_init', 'susfs_set_enabled', 'susfs_add_sus_path',
        'susfs_add_sus_path_loop', 'susfs_sus_kstat_spoof_generic_fillattr',
        'susfs_is_inode_sus_kstat', 'susfs_start_sdcard_monitor_fn',
        'susfs_set_priority_uid_filter', 'susfs_parse_priority_app_strings',
    ],
    'KPM': ['kpm_', 'kpatch'],
    '小米私有': [
        'migt_enable', 'migt_monitor_init', 'game_load_update',
        'glk_maxfreq_break', 'update_pkg_load', 'is_top_app',
        'mi_sched_enable', 'walt_rotation_enable',
    ],
}

def load_symmap(path):
    names = set()
    addrs = {}
    with open(path, 'r', errors='replace') as f:
        for line in f:
            p = line.split()
            if len(p) >= 3:
                names.add(p[2])
                addrs[p[2]] = p[0]
    return names, addrs

def main():
    if not os.path.exists(SYSMAP):
        print(f'FATAL: System.map 不存在: {SYSMAP}')
        print('SYMBOLS_UNKNOWN')
        return 2
    names, addrs = load_symmap(SYSMAP)
    print(f'System.map 符号总数: {len(names)}')
    if IMGPATH and os.path.exists(IMGPATH):
        print(f'Image 大小: {os.path.getsize(IMGPATH)}')
    print()
    hard_fail = 0
    for group, syms in GROUPS.items():
        print(f'--- {group} ---')
        for s in syms:
            if s in names:
                print(f'  OK    {s:44s} @ 0x{addrs[s]}')
            else:
                # 前缀匹配（kpm_ 这类多符号）
                hits = [n for n in names if n.startswith(s)]
                if hits:
                    print(f'  OK    {s:44s} 前缀匹配 {len(hits)} 个, 例: {hits[0]}')
                else:
                    print(f'  MISS  {s:44s}')
                    if group in ('KSU 核心钩子', 'SUSFS v2.x', 'KPM'):
                        hard_fail += 1
        print()
    print('SYMBOLS_OK' if hard_fail == 0 else f'SYMBOLS_INCOMPLETE ({hard_fail} 缺失)')
    return 0 if hard_fail == 0 else 1

if __name__ == '__main__':
    sys.exit(main())

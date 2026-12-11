#!/usr/bin/env python3
"""用 System.map 精确校验 KSU/SUSFS/KPM 与小米私有符号（4.19 kallsyms 是压缩存储，
直接 strings 扫 Image 会误报 MISS）。"""
import sys, os, re

SYSMAP = sys.argv[1] if len(sys.argv) > 1 else 'out/System.map'
IMGPATH = sys.argv[2] if len(sys.argv) > 2 else None

GROUPS = {
    # 名字以 liyafe1997 树 + SukiSU-Nova builtin 分支的实际导出符号为准
    # （实测镜像里 ksu_ 前缀符号 30+ 个；旧版 ksu_handle_execveat 之类在本树不存在）
    'KSU 核心': [
        'ksu_handle_umount', 'ksu_handle_input', 'ksu_supercall_handle_ioctl',
        'ksu_install_fd', 'ksu_set_app_profile', 'ksu_extension_apply_forced',
        'ksu_extension_register_all', 'ksu_sulog', 'ksu_driver_su',
    ],
    'SUSFS v2.x': [
        'susfs_init', 'susfs_set_enabled', 'susfs_add_sus_path',
        'susfs_add_sus_path_loop', 'susfs_sus_kstat_spoof_generic_fillattr',
        'susfs_is_inode_sus_kstat', 'susfs_start_sdcard_monitor_fn',
        'susfs_set_priority_uid_filter', 'susfs_parse_priority_app_strings',
    ],
    # KPM 由 kpatch 在运行期注入，符号不一定进 System.map，故同时用 Image 字符串兜底
    'KPM': ['kpm_control', 'kpm_load_module_path', 'kpm_unload_module', 'kpm_version'],
    '小米私有': [
        'migt_enable', 'migt_monitor_init', 'game_load_update',
        'glk_maxfreq_break', 'update_pkg_load', 'is_top_app',
        'walt_rotation_enable',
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
                    # KPM 由 kpatch 运行期注入，System.map 里可能没有，用 Image 字符串兜底
                    img_hit = False
                    if IMGPATH and os.path.exists(IMGPATH) and group == 'KPM':
                        try:
                            blob = open(IMGPATH, 'rb').read()
                            img_hit = s.encode() in blob
                        except Exception:
                            img_hit = False
                    if img_hit:
                        print(f'  OK    {s:44s} (Image 字符串命中)')
                    else:
                        print(f'  MISS  {s:44s}')
                        # SUSFS 未启用时不算硬失败（由外部 ENABLE_SUSFS 控制）
                        if group == 'KSU 核心' or group == 'KPM':
                            hard_fail += 1
                        elif group == 'SUSFS v2.x' and os.environ.get('ENABLE_SUSFS') == '1':
                            hard_fail += 1
        print()
    print('SYMBOLS_OK' if hard_fail == 0 else f'SYMBOLS_INCOMPLETE ({hard_fail} 缺失)')
    return 0 if hard_fail == 0 else 1

if __name__ == '__main__':
    sys.exit(main())

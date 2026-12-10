#!/usr/bin/env python3
"""检查 Image 内是否含 KSU/SUSFS/KPM 与小米私有符号"""
import sys, gzip, re

WANT = {
    'KSU':       [b'ksu_handle_sys_reboot', b'ksu_handle_execveat', b'ksu_handle_umount', b'ksu_su_compat'],
    'SUSFS':     [b'susfs_init', b'susfs_set_enabled'],
    'KPM':       [b'kpm_', b'kpatch'],
    'Xiaomi':    [b'migt_enable', b'migt_monitor_init', b'game_load_update',
                  b'glk_maxfreq_break', b'update_pkg_load', b'is_top_app'],
    'NoKSU':     [b'kernelSU', b'KernelSU'],
}

def main():
    d = open(sys.argv[1],'rb').read()
    if d[:2] == b'\x1f\x8b':
        d = gzip.decompress(d)
    ok = True
    for group, syms in WANT.items():
        print(f'--- {group} ---')
        for s in syms:
            n = d.count(s)
            mark = 'OK  ' if n else 'MISS'
            if n == 0 and group != 'NoKSU':
                ok = False
            print(f'  {mark} {s.decode():32s} x{n}')
    print()
    print('SYMBOLS_OK' if ok else 'SYMBOLS_INCOMPLETE')

if __name__ == '__main__':
    main()

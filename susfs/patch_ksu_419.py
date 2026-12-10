#!/usr/bin/env python3
"""Minimal 4.19 compat fixes for SukiSU-Ultra.
kernel_compat.h already provides ksu_strncpy_from_user_nofault and ksu_access_ok;
we only redirect callers that use APIs the compat header does not shadow."""
import os, sys

changed = []

def rw(p, fn):
    s = open(p, encoding='utf-8', errors='surrogateescape').read()
    s2 = fn(s)
    if s2 != s:
        open(p, 'w', encoding='utf-8', errors='surrogateescape').write(s2)
        changed.append(p)

# 1) kpm.c: access_ok() signature changed in 5.0
#    kernel_compat.h defines ksu_access_ok(); prefer it.
p = 'drivers/kernelsu/extension/kpm/kpm.c'
if os.path.exists(p):
    def f(s):
        return s.replace(
            'if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))',
            'if (!ksu_access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))'
        )
    rw(p, f)

# 2) sulog/event.c: 4.19 has no strncpy_from_user_nofault; compat provides ksu_*
p = 'drivers/kernelsu/sulog/event.c'
if os.path.exists(p):
    def f(s):
        # only the bare call, not the ksu_ prefixed one
        s = s.replace('strncpy_from_user_nofault(', 'ksu_strncpy_from_user_nofault(')
        s = s.replace('ksuksu_', 'ksu_')
        return s
    rw(p, f)

print('CHANGED:', ', '.join(changed) if changed else 'NONE')

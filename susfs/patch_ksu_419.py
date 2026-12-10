#!/usr/bin/env python3
import os, re
changed = []

def rw(p, fn):
    s = open(p, encoding='utf-8', errors='surrogateescape').read()
    s2 = fn(s)
    if s2 != s:
        open(p, 'w', encoding='utf-8', errors='surrogateescape').write(s2)
        changed.append(p)

p = 'drivers/kernelsu/extension/kpm/kpm.c'
if os.path.exists(p):
    def f(s):
        return s.replace(
            'if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))',
            'if (!ksu_access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))'
        )
    rw(p, f)

p = 'drivers/kernelsu/sulog/event.c'
if os.path.exists(p):
    def f(s):
        # use negative lookbehind so already-prefixed calls are untouched
        return re.sub(r'(?<![A-Za-z0-9_])strncpy_from_user_nofault\(',
                      'ksu_strncpy_from_user_nofault(', s)
    rw(p, f)

print('CHANGED:', ', '.join(changed) if changed else 'NONE')

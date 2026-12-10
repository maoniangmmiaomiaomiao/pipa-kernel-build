#!/usr/bin/env python3
"""Make SukiSU-Ultra's kernel code build on 4.19."""
import re, sys, os

def read(p):
    return open(p, encoding='utf-8', errors='surrogateescape').read()

def write(p, s):
    open(p, 'w', encoding='utf-8', errors='surrogateescape').write(s)

changed = []

# ---- 1) kpm.c: access_ok() 4.19 takes 3 args ----
p = 'drivers/kernelsu/extension/kpm/kpm.c'
if os.path.exists(p):
    s = read(p)
    old = 'if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))'
    new = ('#if LINUX_VERSION_CODE < KERNEL_VERSION(5, 0, 0)\n'
           '    if (!access_ok(VERIFY_WRITE, u64_to_user_ptr(cmd.result_code), sizeof(result)))\n'
           '#else\n'
           '    if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))\n'
           '#endif')
    if old in s:
        s = s.replace(old, new)
        write(p, s)
        changed.append('kpm.c access_ok')

# ---- 2) sulog/event.c: strncpy_from_user_nofault missing on 4.19 ----
p = 'drivers/kernelsu/sulog/event.c'
if os.path.exists(p):
    s = read(p)
    if 'strncpy_from_user_nofault' in s:
        helper = '''
/* 4.19 compat: strncpy_from_user_nofault() does not exist before 5.x */
#if LINUX_VERSION_CODE < KERNEL_VERSION(5, 0, 0)
static inline long ksu_strncpy_from_user_nofault(char *dst, const void __user *src, long count)
{
    long ret;
    if (!access_ok(VERIFY_READ, src, count))
        return -EFAULT;
    pagefault_disable();
    ret = strncpy_from_user(dst, src, count);
    pagefault_enable();
    return ret;
}
#define strncpy_from_user_nofault ksu_strncpy_from_user_nofault
#endif
'''
        # insert after last #include
        idx = 0
        for m in re.finditer(r'^#include .*$', s, re.M):
            idx = m.end()
        if idx:
            s = s[:idx] + '\n' + helper + s[idx:]
        else:
            s = helper + s
        write(p, s)
        changed.append('event.c strncpy_from_user_nofault')

# ---- 3) untagged_addr may be missing on 4.19 ----
for p in ['drivers/kernelsu/sulog/event.c']:
    if os.path.exists(p):
        s = read(p)
        if 'untagged_addr' in s and 'ksu_untagged_addr' not in s:
            helper2 = '''
#if LINUX_VERSION_CODE < KERNEL_VERSION(5, 4, 0) && !defined(untagged_addr)
#define untagged_addr(addr) (addr)
#endif
'''
            s = helper2 + s
            write(p, s)
            changed.append('event.c untagged_addr')

print('CHANGED:', ', '.join(changed) if changed else 'NONE')

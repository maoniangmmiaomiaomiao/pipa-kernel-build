#!/usr/bin/env python3
import re, sys
p = 'fs/proc/task_mmu.c'
s = open(p).read()
inc = '#include <linux/susfs_def.h>\n'
if inc in s:
    print('ALREADY_PRESENT')
    sys.exit(0)
m = re.search(r'#include <linux/ctype\.h>\n', s)
if not m:
    print('ANCHOR_NOT_FOUND')
    sys.exit(1)
s = s[:m.end()] + inc + s[m.end():]
open(p, 'w').write(s)
print('INSERTED_AFTER_ctype.h')

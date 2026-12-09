import os, sys
kp = 'drivers/Kconfig'
s = open(kp).read()
if 'drivers/kernelsu/Kconfig' not in s:
    i = s.rfind('endmenu')
    assert i > 0, 'no endmenu'
    s = s[:i] + 'source "drivers/kernelsu/Kconfig"\n' + s[i:]
    open(kp, 'w').write(s)
    print('[OK] Kconfig injected before last endmenu')
else:
    print('[SKIP] already present')
mk = 'drivers/Makefile'
m = open(mk).read()
if 'kernelsu' not in m:
    open(mk, 'a').write('obj-$(CONFIG_KSU) += kernelsu/\n')
    print('[OK] Makefile appended')
else:
    print('[SKIP] Makefile already has kernelsu')

#!/usr/bin/env python3
import re, sys

def load(p):
    d = {}
    for ln in open(p, errors='replace'):
        ln = ln.strip()
        m = re.match(r'^(CONFIG_[A-Z0-9_]+)=(.*)$', ln)
        if m:
            d[m.group(1)] = m.group(2)
        m2 = re.match(r'^# (CONFIG_[A-Z0-9_]+) is not set$', ln)
        if m2:
            d[m2.group(1)] = 'n'
    return d

new = load(sys.argv[1])
fac = load(sys.argv[2])

onlyf = [k for k in fac if k not in new]
onlyn = [k for k in new if k not in fac]
diff = [(k, fac[k], new[k]) for k in fac if k in new and fac[k] != new[k]]

print(f'ONLY_FACTORY {len(onlyf)}')
for k in sorted(onlyf)[:60]:
    print(f'  F {k}={fac[k]}')
print(f'ONLY_NEW {len(onlyn)}')
for k in sorted(onlyn)[:40]:
    print(f'  N {k}={new[k]}')
print(f'VALUE_DIFF {len(diff)}')
for k, a, b in sorted(diff)[:40]:
    print(f'  D {k}: {a} -> {b}')

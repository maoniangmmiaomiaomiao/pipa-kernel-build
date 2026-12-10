#!/usr/bin/env python3
"""从 Image 提取 vermagic 并判断是否含 modversions（决定 vendor ko 兼容性）"""
import re, sys, gzip

def load(p):
    d = open(p,'rb').read()
    if d[:2] == b'\x1f\x8b':
        d = gzip.decompress(d)
    return d

def main():
    d = load(sys.argv[1])
    # Linux banner
    m = re.search(rb'Linux version ([^\x00\n]{10,200})', d)
    if m:
        print("banner:", m.group(1).decode('ascii','replace'))
    # vermagic 字符串
    hits = set()
    for m in re.finditer(rb'4\.19\.\d+[^\x00\n]{0,120}', d):
        s = m.group(0).decode('ascii','replace')
        if 'SMP' in s or 'mod_unload' in s or 'modversions' in s:
            hits.add(s)
    if hits:
        for h in sorted(hits, key=len, reverse=True)[:5]:
            print("vermagic:", h)
    else:
        print("vermagic: NOT_FOUND")
    print("has_modversions:", b'modversions' in d)
    print("size:", len(d))

if __name__ == '__main__':
    main()

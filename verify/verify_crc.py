#!/usr/bin/env python3
"""对比新内核 Module.symvers 与原厂 43 个 .ko 的 CRC 需求表"""
import json, os, sys, re

EXPECTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'configs', 'factory_crc.json')

def parse_symvers(path):
    """解析 Module.symvers: 0xCRC  symbol  module  EXPORT_TYPE"""
    out = {}
    with open(path, errors='replace') as f:
        for line in f:
            p = line.split()
            if len(p) >= 2:
                try:
                    out[p[1]] = int(p[0], 16)
                except ValueError:
                    pass
    return out

def main():
    if len(sys.argv) < 2:
        print("usage: verify_crc.py Module.symvers")
        return 1
    if not os.path.exists(EXPECTED):
        print(f"FATAL: missing {EXPECTED}")
        return 1
    expected = json.load(open(EXPECTED))
    symvers = parse_symvers(sys.argv[1])
    print(f"new kernel exports : {len(symvers)} symbols")
    print(f"factory needs      : {len(expected)} symbols")

    missing = []
    mismatch = []
    for sym, crc in sorted(expected.items()):
        if sym not in symvers:
            missing.append(sym)
        elif symvers[sym] != crc:
            mismatch.append((sym, crc, symvers[sym]))

    print()
    print("=" * 62)
    if not missing and not mismatch:
        print(f"VERDICT: PASS — all {len(expected)} required symbols match exactly")
        print("=" * 62)
        print("All 43 factory .ko modules will load on this kernel.")
        return 0

    print(f"VERDICT: FAIL — {len(missing)} missing, {len(mismatch)} CRC mismatch")
    print("=" * 62)
    if missing:
        print(f"\n### MISSING SYMBOLS ({len(missing)}) — kernel does not export them:")
        for s in missing[:80]:
            print(f"  - {s}")
        if len(missing) > 80:
            print(f"  ... and {len(missing)-80} more")
    if mismatch:
        print(f"\n### CRC MISMATCH ({len(mismatch)}) — symbol exists but ABI differs:")
        for s, want, got in mismatch[:80]:
            print(f"  ! {s}: want {want:08x}, got {got:08x}")
        if len(mismatch) > 80:
            print(f"  ... and {len(mismatch)-80} more")
    return 1

if __name__ == '__main__':
    sys.exit(main())

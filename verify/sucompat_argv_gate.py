#!/usr/bin/env python3
"""fs/exec.o 级回归门：sucompat 调用前不得把 argv(x2) 置零。

背景（真机 pstore 实证）：
  4.19 fs/exec.c 在 ksu_execveat_hook == false 时调用
      ksu_handle_execveat_sucompat(AT_FDCWD, &filename, NULL, NULL, NULL)
  Nova 命中 su 路径后解引用 argv → NULL 解引用 → oops → panic。
  崩溃点：pc : ksu_handle_execveat_sucompat+0xc4/0x17c，Process http-shell。

本脚本只看编译产物：在 do_execve / compat_do_execve 里找对
ksu_handle_execveat_sucompat 的 bl 调用，检查前 4 条指令有没有
`mov x2, xzr` / `mov x2, #0`（x2 是第 3 个参数 argv）。
有 → 退出码 1；没有 → 退出码 0。

用法：python3 verify/sucompat_argv_gate.py <fs/exec.o> [objdump]
"""
import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: sucompat_argv_gate.py <fs/exec.o> [objdump]", file=sys.stderr)
        return 2
    obj = sys.argv[1]
    objdump = sys.argv[2] if len(sys.argv) > 2 else "objdump"
    try:
        txt = subprocess.run([objdump, "-dr", obj], capture_output=True,
                             text=True, check=False).stdout
    except OSError as e:
        print(f"objdump 执行失败: {e}", file=sys.stderr)
        return 2
    if not txt.strip():
        print("objdump 无输出", file=sys.stderr)
        return 2

    funcs = re.split(r"\n(?=[0-9a-f]+ <)", txt)
    bad = []
    for f in funcs:
        m = re.match(r"[0-9a-f]+ <([^>]+)>:", f)
        if not m or m.group(1) not in ("do_execve", "compat_do_execve"):
            continue
        lines = f.splitlines()
        for i, ln in enumerate(lines):
            if "ksu_handle_execveat_sucompat" not in ln or "bl" not in ln:
                continue
            ctx = lines[max(0, i - 4):i]
            for c in ctx:
                if re.search(r"\bmov\s+x2,\s*(xzr|#0x0|#0)\b", c):
                    bad.append((m.group(1), ln.strip(), c.strip()))

    for fn, call, zero in bad:
        print(f"BAD {fn}: {call}  <- {zero}")
    if bad:
        print(f"FAIL: {len(bad)} 处 sucompat 调用前把 argv(x2) 置零", file=sys.stderr)
        return 1
    print("OK: do_execve / compat_do_execve 的 sucompat 调用未传 NULL argv")
    return 0


if __name__ == "__main__":
    sys.exit(main())

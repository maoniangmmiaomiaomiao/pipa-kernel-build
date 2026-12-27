#!/usr/bin/env python3
"""临时诊断插桩：在 kernel_init() 各步骤 + free_initmem() + free_reserved_area()
循环里打标记，定位 fix4 启动卡在 free_initmem 之前/之内的问题。

定位完成后必须删除本步骤并回滚。
幂等：已插过就跳过。
用法： python3 diag_trace_kernel_init.py <KERNEL_ROOT> [--check]
"""
from __future__ import annotations

import sys
from pathlib import Path

MAIN = "init/main.c"
ARM64 = "arch/arm64/mm/init.c"
PAGEALLOC = "mm/page_alloc.c"

MAIN_OLD = """\tkernel_init_freeable();
\t/* need to finish all async __init code before freeing the memory */
\tasync_synchronize_full();
\tftrace_free_init_mem();
\tjump_label_invalidate_initmem();
\tfree_initmem();
\tmark_readonly();
"""

MAIN_NEW = """\tkernel_init_freeable();
\tpr_err("DIAG-KI: after kernel_init_freeable\\n");
\t/* need to finish all async __init code before freeing the memory */
\tasync_synchronize_full();
\tpr_err("DIAG-KI: after async_synchronize_full\\n");
\tftrace_free_init_mem();
\tpr_err("DIAG-KI: after ftrace_free_init_mem\\n");
\tjump_label_invalidate_initmem();
\tpr_err("DIAG-KI: after jump_label_invalidate_initmem\\n");
\tfree_initmem();
\tpr_err("DIAG-KI: after free_initmem\\n");
\tmark_readonly();
\tpr_err("DIAG-KI: after mark_readonly\\n");
"""

MAIN_TAIL_OLD = """\tsystem_state = SYSTEM_RUNNING;
\tnuma_default_policy();

\trcu_end_inkernel_boot();
"""

MAIN_TAIL_NEW = """\tsystem_state = SYSTEM_RUNNING;
\tnuma_default_policy();

\trcu_end_inkernel_boot();
\tpr_err("DIAG-KI: after rcu_end_inkernel_boot\\n");
"""

ARM64_OLD = """void free_initmem(void)
{
\tfree_reserved_area(lm_alias(__init_begin),
\t\t\t   lm_alias(__init_end),
\t\t\t   0, "unused kernel");
"""

ARM64_NEW = """void free_initmem(void)
{
\tpr_err("DIAG-FI: begin\\n");
\tfree_reserved_area(lm_alias(__init_begin),
\t\t\t   lm_alias(__init_end),
\t\t\t   0, "unused kernel");
\tpr_err("DIAG-FI: after free_reserved_area\\n");
"""

PAGE_OLD = """\t\tfree_reserved_page(page);
\t}

\tif (pages && s)
"""

PAGE_NEW = """\t\tfree_reserved_page(page);
\t\tif (!(pages & 0x3FF))
\t\t\tpr_err("DIAG-FRA: pages=%lu pos=%px\\n", pages, pos);
\t}

\tif (pages && s)
"""


def patch(root: Path, path: str, old: str, new: str, check: bool) -> bool:
    p = root / path
    t = p.read_text(encoding="utf-8")
    if new in t:
        return False  # already patched
    if old not in t:
        print(f"[FAIL] {path}: 未找到预期代码块", file=sys.stderr)
        sys.exit(1)
    if check:
        print(f"[FAIL] {path}: 缺少 DIAG 插桩", file=sys.stderr)
        sys.exit(1)
    anchor = old.split("\n")[0]
    t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
    print(f"[OK] {path}: 已插桩（anchor: {anchor.strip()[:50]}）")
    return True


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    check = "--check" in sys.argv[2:]
    patch(root, MAIN, MAIN_OLD, MAIN_NEW, check)
    patch(root, MAIN, MAIN_TAIL_OLD, MAIN_TAIL_NEW, check)
    patch(root, ARM64, ARM64_OLD, ARM64_NEW, check)
    patch(root, PAGEALLOC, PAGE_OLD, PAGE_NEW, check)
    for p in (MAIN, ARM64, PAGEALLOC):
        t = (root / p).read_text(encoding="utf-8")
        n = t.count("DIAG-")
        print(f"  {p}: DIAG 标记 {n} 处")
        if n == 0:
            print(f"[FAIL] {p}: 无 DIAG 标记", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

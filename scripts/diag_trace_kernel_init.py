#!/usr/bin/env python3
"""临时诊断插桩：定位 fix4 启动卡在 free_initmem()/free_reserved_area() 的哪一步。

实测：DIAG-FI: begin / DIAG-FRA: pages=0 之后无输出（20s 看门狗 bark）。
本版把粒度收紧到 16 页，并在 page 释放链（free_unref_page ->
free_unref_page_commit -> free_pcppages_bulk）上加进/出点 + 自旋计数，
用于区分：逐页 free_pages_prepare / pcp 列表操作 / 批量归还自旋 / zone->lock。

所有 DIAG 打印都受 diag_fi_active 门控（只在整个 free_initmem 期间打开），
以免 initrd 释放与其它页释放路径刷屏。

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

# ---------- init/main.c : kernel_init 各步骤 ----------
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

# ---------- arch/arm64/mm/init.c : free_initmem 窗口 ----------
ARM64_OLD = """void free_initmem(void)
{
\tfree_reserved_area(lm_alias(__init_begin),
\t\t\t   lm_alias(__init_end),
\t\t\t   0, "unused kernel");
"""

ARM64_NEW = """void free_initmem(void)
{
\textern int diag_fi_active;

\tdiag_fi_active = 1;
\tpr_err("DIAG-FI: begin\\n");
\tfree_reserved_area(lm_alias(__init_begin),
\t\t\t   lm_alias(__init_end),
\t\t\t   0, "unused kernel");
\tdiag_fi_active = 0;
\tpr_err("DIAG-FI: after free_reserved_area\\n");
"""

# ---------- mm/page_alloc.c : 全局窗口标记 ----------
FLAG_OLD = """unsigned long totalram_pages __read_mostly;
"""

FLAG_NEW = """unsigned long totalram_pages __read_mostly;
int diag_fi_active;
EXPORT_SYMBOL_GPL(diag_fi_active);
"""

# ---------- mm/page_alloc.c : free_reserved_area 页循环 ----------
PAGE_OLD = """\t\tfree_reserved_page(page);
\t}

\tif (pages && s)
"""

PAGE_NEW = """\t\tfree_reserved_page(page);
\t\tif (diag_fi_active && !(pages & 0xF))
\t\t\tpr_err("DIAG-FRA: pages=%lu pos=%px pfn=%lx flags=%lx\\n",
\t\t\t       pages, pos, page_to_pfn(page), (unsigned long)page->flags);
\t}

\tif (pages && s)
"""

# ---------- mm/page_alloc.c : free_unref_page 入口/出口 ----------
FUP_OLD = """\tif (!free_unref_page_prepare(page, pfn))
\t\treturn;

\tlocal_irq_save(flags);
\tfree_unref_page_commit(page, pfn);
\tlocal_irq_restore(flags);
}
"""

FUP_NEW = """\tif (diag_fi_active && !(pfn & 0xF))
\t\tpr_err("DIAG-FUP: pfn=%lx cpu=%d\\n", pfn, smp_processor_id());

\tif (!free_unref_page_prepare(page, pfn))
\t\treturn;

\tif (diag_fi_active && !(pfn & 0xF))
\t\tpr_err("DIAG-FUP: prepared pfn=%lx flags=%lx\\n",
\t\t       pfn, (unsigned long)page->flags);

\tlocal_irq_save(flags);
\tfree_unref_page_commit(page, pfn);
\tlocal_irq_restore(flags);
}
"""

# ---------- mm/page_alloc.c : commit 调批量归还之前/之后 ----------
FUC_OLD = """\tif (pcp->count >= pcp->high) {
\t\tunsigned long batch = READ_ONCE(pcp->batch);
\t\tfree_pcppages_bulk(zone, batch, pcp);
\t}
}
"""

FUC_NEW = """\tif (pcp->count >= pcp->high) {
\t\tunsigned long batch = READ_ONCE(pcp->batch);

\t\tif (diag_fi_active)
\t\t\tpr_err("DIAG-PCPC: bulk_in high=%d batch=%lu count=%d l=%d%d%d\\n",
\t\t\t       pcp->high, batch, pcp->count,
\t\t\t       list_empty(&pcp->lists[0]),
\t\t\t       list_empty(&pcp->lists[1]),
\t\t\t       list_empty(&pcp->lists[2]));
\t\tfree_pcppages_bulk(zone, batch, pcp);
\t\tif (diag_fi_active)
\t\t\tpr_err("DIAG-PCPC: bulk_out count=%d\\n", pcp->count);
\t}
}
"""

# ---------- mm/page_alloc.c : 批量归还入口/自旋计数/加锁/完成 ----------
BULK_DECL_OLD = """\tint migratetype = 0;
\tint batch_free = 0;
\tint prefetch_nr = 0;
\tbool isolated_pageblocks;
\tstruct page *page, *tmp;
\tLIST_HEAD(head);
"""

BULK_DECL_NEW = """\tint migratetype = 0;
\tint batch_free = 0;
\tint prefetch_nr = 0;
\tbool isolated_pageblocks;
\tstruct page *page, *tmp;
\tLIST_HEAD(head);
\tunsigned long diag_spin = 0;
"""

BULK_HEAD_OLD = """\tcount = min(pcp->count, count);
\twhile (count) {
"""

BULK_HEAD_NEW = """\tcount = min(pcp->count, count);
\tif (diag_fi_active)
\t\tpr_err("DIAG-BULK: enter count=%d pcp_count=%d high=%d batch=%d l=%d%d%d\\n",
\t\t       count, pcp->count, pcp->high, pcp->batch,
\t\t       list_empty(&pcp->lists[0]),
\t\t       list_empty(&pcp->lists[1]),
\t\t       list_empty(&pcp->lists[2]));
\twhile (count) {
"""

BULK_SPIN_OLD = """\t\tdo {
\t\t\tbatch_free++;
"""

BULK_SPIN_NEW = """\t\tdo {
\t\t\tdiag_spin++;
\t\t\tif (diag_fi_active && (diag_spin < 4 || !(diag_spin & 0xFFFF)))
\t\t\t\tpr_err("DIAG-BULKSPIN: spin=%lu mt=%d cnt=%d l=%d%d%d\\n",
\t\t\t\t       diag_spin, migratetype, pcp->count,
\t\t\t\t       list_empty(&pcp->lists[0]),
\t\t\t\t       list_empty(&pcp->lists[1]),
\t\t\t\t       list_empty(&pcp->lists[2]));
\t\t\tbatch_free++;
"""

BULK_LOCK_OLD = """\tspin_lock(&zone->lock);
\tisolated_pageblocks = has_isolate_pageblock(zone);
"""

BULK_LOCK_NEW = """\tif (diag_fi_active)
\t\tpr_err("DIAG-BULK: prelock spin=%lu\\n", diag_spin);
\tspin_lock(&zone->lock);
\tif (diag_fi_active)
\t\tpr_err("DIAG-BULK: locked\\n");
\tisolated_pageblocks = has_isolate_pageblock(zone);
"""

BULK_END_OLD = """\t\t__free_one_page(page, page_to_pfn(page), zone, 0, mt);
\t\ttrace_mm_page_pcpu_drain(page, 0, mt);
\t}
\tspin_unlock(&zone->lock);
}
"""

BULK_END_NEW = """\t\t__free_one_page(page, page_to_pfn(page), zone, 0, mt);
\t\ttrace_mm_page_pcpu_drain(page, 0, mt);
\t}
\tspin_unlock(&zone->lock);
\tif (diag_fi_active)
\t\tpr_err("DIAG-BULK: done spin=%lu count=%d\\n", diag_spin, count);
}
"""


def patch(root: Path, path: str, old: str, new: str, check: bool) -> bool:
    p = root / path
    t = p.read_text(encoding="utf-8")
    if new in t:
        return False  # already patched
    if old not in t:
        print(f"[FAIL] {path}: 未找到预期代码块", file=sys.stderr)
        print(f"  anchor: {old.splitlines()[0][:70]!r}", file=sys.stderr)
        sys.exit(1)
    if check:
        print(f"[FAIL] {path}: 缺少 DIAG 插桩", file=sys.stderr)
        sys.exit(1)
    t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
    print(f"[OK] {path}: 已插桩（anchor: {old.splitlines()[0].strip()[:50]}）")
    return True


def main() -> int:
    root = Path(sys.argv[1]).resolve()
    check = "--check" in sys.argv[2:]
    patch(root, MAIN, MAIN_OLD, MAIN_NEW, check)
    patch(root, MAIN, MAIN_TAIL_OLD, MAIN_TAIL_NEW, check)
    patch(root, ARM64, ARM64_OLD, ARM64_NEW, check)
    patch(root, PAGEALLOC, FLAG_OLD, FLAG_NEW, check)
    patch(root, PAGEALLOC, PAGE_OLD, PAGE_NEW, check)
    patch(root, PAGEALLOC, FUP_OLD, FUP_NEW, check)
    patch(root, PAGEALLOC, FUC_OLD, FUC_NEW, check)
    patch(root, PAGEALLOC, BULK_DECL_OLD, BULK_DECL_NEW, check)
    patch(root, PAGEALLOC, BULK_HEAD_OLD, BULK_HEAD_NEW, check)
    patch(root, PAGEALLOC, BULK_SPIN_OLD, BULK_SPIN_NEW, check)
    patch(root, PAGEALLOC, BULK_LOCK_OLD, BULK_LOCK_NEW, check)
    patch(root, PAGEALLOC, BULK_END_OLD, BULK_END_NEW, check)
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

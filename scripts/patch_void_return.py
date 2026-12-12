#!/usr/bin/env python3
"""
修 techpack/ 下 "void 函数返回了值"（-Wreturn-type）这一类 -Werror 缺陷。

背景
----
换成「原厂 pipa_stock_defconfig」做基底后，编译在 techpack/camera 再次停在：

    ../techpack/camera/drivers/cam_req_mgr/cam_mem_mgr.c:1006:3: error:
        void function 'cam_mem_util_unmap' should not return a value
        [-Wreturn-type]
    （同样报错还有 :1017:3 与 :1079:2）

源码事实（cam_mem_mgr.c:998）：

    static void cam_mem_util_unmap(int32_t idx)
    {
        ...
        if (idx >= CAM_MEM_BUFQ_MAX || idx <= 0) {
            CAM_ERR(CAM_MEM, "Incorrect index");
            return -EINVAL;          // :1006
        }
        ...
            mutex_unlock(&tbl.m_lock);
            return 0;                // :1017
        ...
        return rc;                   // :1079
    }

函数声明为 void，函数体却有 3 处返回整型 → clang 直接 error。
这是上游把「原本该是 int 的返回值」在某个重构里改丢了类型，只在
特定 CONFIG 组合下才会暴露（我们的原厂 config 正好命中）。

为什么改签名而不是加 -Wno-return-type
------------------------------------
- 加 -Wno-return-type 会连真正的「非 void 函数漏写 return」一起掩盖掉。
- 三处调用点（cam_mem_mgr.c:1093 / :1137 / :1203）都是裸调用、忽略返回值，
  C 语言允许忽略返回值 → 改成 int 零副作用。
- 若函数被取地址赋给 void(*)(int32_t) 类型的回调，改签名会破坏类型。
  所以脚本会先扫「同文件内是否有 &NAME / = NAME / (void *)NAME 用法」，
  有则拒绝修改并报 FATAL，交人工判断。

通用性
------
不只修 cam_mem_util_unmap。脚本会遍历指定目录下所有 .c，找
「static void NAME(...) 定义体里出现 return <非空表达式>;」的每一处，
逐个修（同时把同名前置声明一起改）。这样同类缺陷一次清干净，
不用一轮一轮跑 CI 试。

用法：
    ./patch_void_return.py <kernel_tree> [subdir ...]
默认 subdir = techpack
"""

import re
import sys
from pathlib import Path

# 匹配函数定义/声明头部（可能带换行参数列表）
DEF_RE = re.compile(r'(?m)^([ \t]*)static\s+void\s+(\w+)\s*\(')
RET_VAL_RE = re.compile(r'(?m)^\s*return\s+([^;\s][^;]*);')


def find_body(lines, start):
    """从 start 行开始，返回 (body_first_line, body_last_line) 的 0-based 闭区间。

    只在真正的定义上调用（调用方已排除以 ';' 结尾的原型）。
    """
    j = start
    while j < len(lines) and '{' not in lines[j]:
        j += 1
    if j >= len(lines):
        return None
    depth = 0
    k = j
    while k < len(lines):
        depth += lines[k].count('{') - lines[k].count('}')
        if depth == 0 and k >= j:
            return (j, k)
        k += 1
    return None


def is_prototype(lines, i):
    """判断第 i 行开始的 static void 是不是函数原型（以 ';' 结尾且无 '{'）。"""
    head = []
    for j in range(i, min(len(lines), i + 8)):
        head.append(lines[j])
        if '{' in lines[j]:
            return False
        if ';' in lines[j]:
            return True
    return False


def used_as_pointer(src, name):
    """检查函数是否被当函数指针使用（保守判定）。"""
    pats = [
        rf'&\s*{name}\b',
        rf'=\s*{name}\s*[,;)]',
        rf'\(\s*void\s*\*\s*\)\s*{name}\b',
    ]
    for p in pats:
        if re.search(p, src):
            return True
    return False


def process_file(path):
    """返回 (改动条数, 说明列表)"""
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.split("\n")
    changes = []
    notes = []

    # 收集需要改的函数名
    targets = set()
    for i, line in enumerate(lines):
        m = DEF_RE.match(line)
        if not m:
            continue
        name = m.group(2)
        if is_prototype(lines, i):
            continue
        body = find_body(lines, i)
        if not body:
            continue
        b0, b1 = body
        body_text = "\n".join(lines[b0:b1 + 1])
        if not RET_VAL_RE.search(body_text):
            continue
        if used_as_pointer(src, name):
            notes.append(f"SKIP  {name}()：文件内存在函数指针用法，需人工判断")
            continue
        targets.add(name)

    if not targets:
        return 0, notes

    new_lines = []
    for line in lines:
        m = DEF_RE.match(line)
        if m and m.group(2) in targets:
            # static void NAME(  ->  static int NAME(
            line = line.replace("static void " + m.group(2),
                                "static int " + m.group(2), 1)
            changes.append(m.group(2))
            notes.append(f"FIX   {m.group(2)}(): static void -> static int")
        new_lines.append(line)

    if changes:
        path.write_text("\n".join(new_lines), encoding="utf-8")
    return len(set(changes)), notes


def main() -> None:
    if len(sys.argv) < 2:
        print("FATAL: usage: patch_void_return.py <kernel_tree> [subdir ...]")
        sys.exit(1)

    root = Path(sys.argv[1])
    subdirs = sys.argv[2:] or ["techpack"]

    if not root.is_dir():
        print(f"FATAL: kernel tree 不存在: {root}")
        sys.exit(1)

    total = 0
    touched = []
    for sd in subdirs:
        base = root / sd
        if not base.is_dir():
            print(f"[!] 跳过不存在的目录: {base}")
            continue
        for cfile in sorted(base.rglob("*.c")):
            n, notes = process_file(cfile)
            for note in notes:
                print(f"    {cfile.relative_to(root)}  {note}")
            if n:
                total += n
                touched.append(cfile.relative_to(root))

    print()
    if total:
        print(f"[+] 共修 {total} 个函数，涉及 {len(touched)} 个文件：")
        for t in touched:
            print(f"      {t}")
    else:
        print("[=] 未发现 void-return 缺陷")

    # 复核：全树再扫一遍，确认没有残留
    residual = 0
    for sd in subdirs:
        base = root / sd
        if not base.is_dir():
            continue
        for cfile in sorted(base.rglob("*.c")):
            src = cfile.read_text(encoding="utf-8", errors="replace")
            lines = src.split("\n")
            for i, line in enumerate(lines):
                m = DEF_RE.match(line)
                if not m or is_prototype(lines, i):
                    continue
                body = find_body(lines, i)
                if not body:
                    continue
                if RET_VAL_RE.search("\n".join(lines[body[0]:body[1] + 1])):
                    residual += 1
                    print(f"[!] 残留: {cfile.relative_to(root)}:{i+1} {m.group(2)}()")

    if residual:
        print(f"FATAL: 仍有 {residual} 处残留")
        sys.exit(1)

    print("[OK] void-return 修复完成，无残留")


if __name__ == "__main__":
    main()

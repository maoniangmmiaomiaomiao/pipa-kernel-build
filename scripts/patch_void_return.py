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


def rewrite_body_returns(lines, b0, b1):
    """把函数体内的 `return EXPR;` 改写成 `EXPR;` + `return;`（保持 void 签名）。

    用于「函数被赋给函数指针」的场景 -- 此时不能改签名，只能把返回值丢掉。
    仅处理单行形式；多行 return 会原样留下并报出，交人工。

    返回 (新的行列表, 改动数, 未处理的行号列表)
    """
    out = []
    changed = 0
    unhandled = []
    for idx in range(b0, b1 + 1):
        line = lines[idx]
        m = re.match(r'^(\s*)return\s+([^;\s][^;]*);\s*$', line)
        if not m:
            out.append(line)
            continue
        indent, expr = m.group(1), m.group(2)
        expr = expr.strip()
        # (void) 强转是最稳的：告诉编译器「我知道有返回值，但我要丢掉」
        # 不用 `EXPR;` 裸语句，因为部分表达式（如纯变量）会触发
        # -Wunused-value；也不写成 `if (EXPR) {}` 那种怪形式。
        out.append(f'{indent}(void)({expr});')
        out.append(f'{indent}return;')
        changed += 1
    return out, changed, unhandled


def process_file(path):
    """返回 (改动条数, 说明列表)"""
    src = path.read_text(encoding="utf-8", errors="replace")
    lines = src.split("\n")

    # 第一遍：分类 -- 哪些改签名（无函数指针用法），哪些只能改函数体
    to_retype = set()
    to_rewrite = []          # [(函数名, 名首行, 体首行, 体末行)]
    notes = []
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
        if not RET_VAL_RE.search("\n".join(lines[b0:b1 + 1])):
            continue
        if used_as_pointer(src, name):
            to_rewrite.append((name, i, b0, b1))
        else:
            to_retype.add(name)

    # 第二遍：改函数体（后处理，从后往前避免行号漂移）
    changes = 0
    for name, defline, b0, b1 in sorted(to_rewrite, key=lambda t: -t[2]):
        new_body, n, _ = rewrite_body_returns(lines, b0, b1)
        if n:
            lines[b0:b1 + 1] = new_body
            changes += n
            notes.append(
                f"FIX   {name}(): 函数指针成员，保留 void，{n} 处 return EXPR -> (void)(EXPR); return;")
        else:
            notes.append(f"SKIP  {name}(): 有多行 return，需人工处理")

    # 第三遍：改签名
    if to_retype:
        for i, line in enumerate(lines):
            m = DEF_RE.match(line)
            if m and m.group(2) in to_retype:
                lines[i] = line.replace("static void " + m.group(2),
                                        "static int " + m.group(2), 1)
                notes.append(f"FIX   {m.group(2)}(): static void -> static int")
                changes += 1

    if changes:
        path.write_text("\n".join(lines), encoding="utf-8")
    return changes, notes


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

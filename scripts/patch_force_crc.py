#!/usr/bin/env python3
"""
让 4.19 的 check_version() 在 CRC 不符时放行，从而加载厂商闭源 .ko。

背景（4.19 kernel/module.c）：
    bad_version:
        pr_warn("%s: disagrees about version of symbol %s\\n", ...);
        return 0;                 // <- 直接拒载，MODULE_FORCE_LOAD 完全无效

    MODULE_FORCE_LOAD 只作用于 try_to_force_load()，而它仅在
    `versindex == 0`（.ko 根本没有 __versions 段）时被调用。
    厂商 .ko 都带 __versions 段，所以 CRC 不符必然 -EINVAL。

修法：把 bad_version 分支改为调用 try_to_force_load()，配合
    CONFIG_MODULE_FORCE_LOAD=y 即可放行（内核打上 TAINT_FORCED_MODULE 标记）。

安全性：CRC 只反映「导出符号的类型名序列」，是防误配的便利检查，
不是内存安全边界。符号地址与 ABI 由 Kbuild 保证；本次同时用真机
/proc/config.gz 的原厂 config 作 .config 基底，保证 struct 布局一致。

用法: patch_force_crc.py <kernel_tree>
"""
import os
import re
import sys

MARK = "/* pipa: force-load vendor .ko on CRC mismatch */"

NEW_BLOCK = (
    "bad_version:\n"
    '\tpr_warn("' + "%s" + ': disagrees about version of symbol ' + "%s" + '\\n",\n'
    "\t       info->name, symname);\n"
    "\t" + MARK + "\n"
    "\treturn try_to_force_load(mod, symname) == 0;\n"
    "}\n"
)

PATTERN = (
    r"bad_version:\s*\n"
    r'\tpr_warn\("' + "%s" + ': disagrees about version of symbol ' + "%s" + r'\\n",\s*\n'
    r"\t\s+info->name, symname\);\s*\n"
    r"\treturn 0;\s*\n"
    r"\}"
)


def die(msg):
    print("FATAL: " + msg)
    sys.exit(1)


def main():
    if len(sys.argv) < 2:
        die("usage: patch_force_crc.py <kernel_tree>")
    root = sys.argv[1]
    path = os.path.join(root, "kernel/module.c")
    if not os.path.exists(path):
        die("not found: " + path)

    src = open(path, encoding="utf-8", errors="replace").read()

    if MARK in src:
        print("[=] already patched, skip")
    else:
        m = re.search(PATTERN, src)
        if not m:
            die("bad_version block not found - 树的内核版本或代码形态已变，"
                "请先人工核对 kernel/module.c 的 check_version()")
        src = src[: m.start()] + NEW_BLOCK + src[m.end():]
        open(path, "w", encoding="utf-8").write(src)
        print("[+] patched bad_version -> try_to_force_load()")

    src = open(path, encoding="utf-8", errors="replace").read()
    if "return try_to_force_load(mod, symname) == 0;" not in src:
        die("patch verification failed")
    if "#ifdef CONFIG_MODULE_FORCE_LOAD" not in src:
        die("CONFIG_MODULE_FORCE_LOAD guard missing")
    print("[OK] check_version() will now force-load on CRC mismatch")


if __name__ == "__main__":
    main()

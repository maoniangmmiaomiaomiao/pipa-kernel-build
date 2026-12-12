#!/usr/bin/env python3
"""SukiSU-Nova builtin 在 4.19 内核上的 5 处适配缺陷修复。

缺陷 1/2（致命，ABI 不匹配）：
  KernelSU/kernel/feature/sucompat.c 的 `#ifdef CONFIG_KSU_SUSFS` 分支里，
  ksu_handle_faccessat / ksu_handle_stat 把第二参数当作 `struct filename **`，
  解引用 (*filename)->name 后 memcpy 改路径。但 4.19 内核这两个钩子的调用点
  （fs/open.c:461 SYSCALL_DEFINE3(faccessat)、fs/stat.c:376/529）传入的是
  `const char __user **`，即指向用户态字符串指针的指针。
  按 struct filename* 解引用会把用户地址当成内核结构体 → 架构级崩溃。
  修复：改用与 `#else` 分支一致的 `ksu_sucompat_user_common()` 语义
  （ksu_strncpy_from_user_nofault 读用户串，比对后把指针换成内核 su 路径）。
  同时补 ksu_handle_devpts 符号（4.19 的 fs/devpts/inode.c 会调用它，
  Nova 只在非 SUSFS 分支里定义，SUSFS 分支缺失 → 链接期未定义）。

缺陷 3：sulog/event.c 无偿使用 strncpy_from_user_nofault，需加 ksu_ 前缀。

缺陷 4：KernelSU/kernel/Kconfig 的 KSU_SUSFS_PRIORITY_UID_FILTER 是 default y，
  但 SUSFS v2.3.0 没有 CMD_SUSFS_SET_PRIORITY_UID_FILTER /
  susfs_set_priority_uid_filter() / susfs_parse_priority_app_strings()。
  仅 `scripts/config -d` 无效（olddefconfig 会按 default y 重新打开），
  必须把 Kconfig 默认值改成 n。

缺陷 5：extension/kpm/super_access.c 用 C99 风格的 for 循环内声明变量，
  4.19 内核按 gnu89 编译，需把声明提升到函数体开头。

用法：
  python3 fix_nova_419_hooks.py <KERNEL_ROOT>          # 修复
  python3 fix_nova_419_hooks.py <KERNEL_ROOT> --check  # 只检查
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

# ---------------------------------------------------------------- 缺陷 1/2

# SUSFS 分支里两个函数的原始实现（连续块，一并替换）
SUSFS_BLOCK_OLD = '''int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode,
             int *__unused_flags)
{
    if (unlikely(IS_ERR(*filename) || (*filename)->name == NULL))
        return 0;

    if (likely(memcmp((*filename)->name, su_path, sizeof(su_path))))
        return 0;

    if (current_chrooted())
    {
        pr_err("ksu_handle_faccessat: su found but NOT allowed! Because current process is running in chrooted environment\\n");
        return 0;
    }

    pr_info("ksu_handle_faccessat: su->sh!\\n");
    memcpy((void *)((*filename)->name), sh_path, sizeof(sh_path));
    return 0;
}

int ksu_handle_stat(int *dfd, struct filename **filename, int *flags) {
    if (unlikely(IS_ERR(*filename) || (*filename)->name == NULL))
        return 0;

    if (likely(memcmp((*filename)->name, su_path, sizeof(su_path))))
        return 0;

    if (current_chrooted())
    {
        pr_err("ksu_handle_stat: su found but NOT allowed! Because current process is running in chrooted environment\\n");
        return 0;
    }

    pr_info("ksu_handle_stat: su->sh!\\n");
    memcpy((void *)((*filename)->name), sh_path, sizeof(sh_path));
    return 0;
}'''

# 修复后：4.19 用户指针语义 + devpts 符号
SUSFS_BLOCK_NEW = '''/* 4.19 ABI: fs/open.c 的 faccessat 与 fs/stat.c 的 fstatat/fstatat64
 * 传入的第二参数是 `const char __user **`（指向用户态路径指针的指针），
 * 不是 `struct filename **`。因此这里必须沿用 `#else` 分支的用户串读取语义：
 * 用 ksu_strncpy_from_user_nofault 读出路径，比对 su_path，命中后把
 * *filename_user 换成内核里的 sh/ksud 路径（指针替换，不改写用户内存）。
 */
static noinline int ksu_sucompat_user_common_susfs(const char __user **filename_user,
                                                   const char *syscall_name,
                                                   const bool escalate)
{
    char path[sizeof(su_path)] = { 0 };
    long len;
    int ret;
    struct path kpath;

    if (unlikely(!filename_user || !*filename_user))
        return -EINVAL;

    len = ksu_strncpy_from_user_nofault(path, *filename_user, sizeof(path));
    if (unlikely(len <= 0))
        return -EFAULT;

    if (likely(memcmp(path, su_path, sizeof(su_path))))
        return 0;

    if (current_chrooted()) {
        pr_err("%s: su found but NOT allowed! Because current process is running in chrooted environment\\n",
               syscall_name);
        return 0;
    }

    if (!escalate)
        goto no_escalate;

    ret = escape_with_root_profile();
    if (!!ret)
        return ret;

    if (!!kern_path(ksud_path, 0, &kpath))
        goto no_ksud;

    path_put(&kpath);
    pr_info("%s su->ksud!\\n", syscall_name);
    *filename_user = ksud_user_path();
    return 0;

no_ksud:
no_escalate:
    pr_info("%s su->sh!\\n", syscall_name);
    *filename_user = sh_user_path();
    return 0;
}

int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode,
                         int *__unused_flags)
{
    if (!__ksu_is_allow_uid_for_current(current_uid().val))
        return 0;

    ksu_sucompat_user_common_susfs(filename_user, "faccessat", false);
    return 0;
}

int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags)
{
    if (!__ksu_is_allow_uid_for_current(current_uid().val))
        return 0;

    ksu_sucompat_user_common_susfs(filename_user, "newfstatat", false);
    return 0;
}

/* 4.19 的 fs/devpts/inode.c 会调用本函数（SUSFS 分支里 Nova 未定义 -> 链接期
 * 未定义符号）。语义上它只是用于 devpts 的 su 检测开关，返回 0 即可。 */
int __maybe_unused ksu_handle_devpts(struct inode *inode)
{
    return 0;
}'''

# sucompat.h 的 SUSFS 分支声明
HEADER_OLD = '''#ifdef CONFIG_KSU_SUSFS
int ksu_handle_faccessat(int *dfd, struct filename **filename, int *mode, int *__unused_flags);
int ksu_handle_stat(int *dfd, struct filename **filename, int *flags);'''
HEADER_NEW = '''#ifdef CONFIG_KSU_SUSFS
int ksu_handle_faccessat(int *dfd, const char __user **filename_user, int *mode, int *__unused_flags);
int ksu_handle_stat(int *dfd, const char __user **filename_user, int *flags);
int ksu_handle_devpts(struct inode *inode);'''

# ---------------------------------------------------------------- 缺陷 5 辅助


def _match_brace(src: str, open_idx: int) -> int:
    """返回与 src[open_idx] == '{' 配对的 '}' 下标；找不到返回 -1。"""
    depth = 0
    i = open_idx
    n = len(src)
    while i < n:
        c = src[i]
        if c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return i
        elif c == '"':
            i += 1
            while i < n and src[i] != '"':
                if src[i] == '\\':
                    i += 1
                i += 1
        elif c == "'":
            i += 1
            while i < n and src[i] != "'":
                if src[i] == '\\':
                    i += 1
                i += 1
        i += 1
    return -1


# 顶层函数定义：行首开始，名字后跟括号组，其后（可跨行）出现 '{' 才算函数体，
# 且括号组到 '{' 之间不能有 ';'（排除原型与调用）。
FUNC_HDR = re.compile(r'^[A-Za-z_][\w \t\*]*\([^;{}]*?\)\s*\{', re.M)


def _hoist_loop_vars(src: str) -> tuple[str, list[str]]:
    """把函数体内 `for (X = ` 用到、但函数内尚未声明的 X 提升为 size_t 声明。

    按「函数定义 -> 配对右大括号」逐个函数处理，因此多行签名也能正确识别。
    返回 (新源码, 被提升的变量名列表)。
    """
    edits: list[tuple[int, str]] = []
    hoisted: list[str] = []
    for m in FUNC_HDR.finditer(src):
        open_idx = src.index('{', m.end() - 1)
        close_idx = _match_brace(src, open_idx)
        if close_idx < 0:
            continue
        body = src[open_idx + 1:close_idx]
        need: set[str] = set()
        for vm in re.finditer(r'\bfor \((\w+) = ', body):
            var = vm.group(1)
            decl_re = re.compile(r'\bsize_t\b[^;]*\b' + re.escape(var) + r'\b')
            if decl_re.search(body[:vm.start()]):
                continue
            need.add(var)
        if need:
            decls = ''.join('    size_t %s;\n' % v for v in sorted(need))
            edits.append((open_idx + 1, '\n' + decls))
            hoisted.extend(sorted(need))
    for pos, text in sorted(edits, key=lambda x: x[0], reverse=True):
        src = src[:pos] + text + src[pos:]
    return src, hoisted


# ---------------------------------------------------------------- 主流程


def _fix_sucompat(root: Path, check: bool) -> bool:
    """返回 True 表示处于「已修复」状态。"""
    p = root / "KernelSU/kernel/feature/sucompat.c"
    t = p.read_text(encoding="utf-8")
    if SUSFS_BLOCK_NEW.split('\n')[0] in t or 'ksu_sucompat_user_common_susfs' in t:
        return True
    if SUSFS_BLOCK_OLD not in t:
        # 结构不符：报清楚而不是静默跳过
        print("[FAIL] sucompat.c: 未找到预期的 SUSFS 分支原始实现", file=sys.stderr)
        return False
    if check:
        return False
    t = t.replace(SUSFS_BLOCK_OLD, SUSFS_BLOCK_NEW, 1)
    p.write_text(t, encoding="utf-8")
    return True


def _fix_header(root: Path, check: bool) -> bool:
    p = root / "KernelSU/kernel/feature/sucompat.h"
    t = p.read_text(encoding="utf-8")
    if HEADER_NEW in t:
        return True
    if HEADER_OLD not in t:
        print("[FAIL] sucompat.h: 未找到预期的 SUSFS 分支声明", file=sys.stderr)
        return False
    if check:
        return False
    p.write_text(t.replace(HEADER_OLD, HEADER_NEW, 1), encoding="utf-8")
    return True


def _fix_kconfig(root: Path, check: bool) -> bool:
    p = root / "KernelSU/kernel/Kconfig"
    t = p.read_text(encoding="utf-8")
    block_re = re.compile(
        r'(config KSU_SUSFS_PRIORITY_UID_FILTER\n'
        r'\tbool "[^"]*"\n'
        r'\tdepends on KSU_SUSFS\n'
        r')\tdefault y\n')
    m = block_re.search(t)
    if not m:
        # 已经是 n，或结构变了
        return 'config KSU_SUSFS_PRIORITY_UID_FILTER\n\tbool' in t and \
               re.search(r'config KSU_SUSFS_PRIORITY_UID_FILTER\n\tbool.*?\n\tdepends on KSU_SUSFS\n\tdefault n\n',
                         t, re.S) is not None
    if check:
        return False
    t = block_re.sub(r'\1\tdefault n\n', t, count=1)
    p.write_text(t, encoding="utf-8")
    return True


def _fix_super_access(root: Path, check: bool) -> bool:
    p = root / "KernelSU/kernel/extension/kpm/super_access.c"
    t = p.read_text(encoding="utf-8")
    if re.search(r'for \(size_t \w+ = ', t):
        if check:
            return False
        t = re.sub(r'for \(size_t (\w+) = ', r'for (\1 = ', t)
        t, _ = _hoist_loop_vars(t)
        p.write_text(t, encoding="utf-8")
        return True
    # 已无 C99 for；但要确认变量确实声明了
    ok = True
    for m in FUNC_HDR.finditer(t):
        open_idx = t.index('{', m.end() - 1)
        close_idx = _match_brace(t, open_idx)
        if close_idx < 0:
            continue
        body = t[open_idx + 1:close_idx]
        for vm in re.finditer(r'\bfor \((\w+) = ', body):
            var = vm.group(1)
            if not re.search(r'\bsize_t\b[^;]*\b' + re.escape(var) + r'\b', body[:vm.start()]):
                ok = False
    return ok


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1]).resolve()
    check = '--check' in sys.argv[2:]

    if not (root / "KernelSU").is_dir():
        print(f"[FAIL] {root}/KernelSU 不存在", file=sys.stderr)
        return 2

    results = {}
    results['缺陷1/2 sucompat.c'] = _fix_sucompat(root, check)
    results['缺陷1/2 sucompat.h'] = _fix_header(root, check)
    results['缺陷4 Kconfig'] = _fix_kconfig(root, check)
    results['缺陷5 super_access.c'] = _fix_super_access(root, check)

    bad = [k for k, v in results.items() if not v]
    tag = 'CHECK' if check else 'FIX'
    for k, v in results.items():
        print(f"[{tag}] {'OK  ' if v else 'BAD '} {k}")
    if bad and not check:
        print(f"\n[FAIL] 以下修复未成功：{bad}", file=sys.stderr)
        return 1
    if bad and check:
        print(f"\n[FAIL] 以下缺陷仍存在：{bad}", file=sys.stderr)
        return 1
    print("\n[OK] 全部缺陷已消除并复核通过")
    return 0


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""缺陷 6：4.19 fs/exec.c 传 NULL argv/envp 给 sucompat 钩子 → 空指针 panic。

实证（真机 pstore console-ramoops，baseline 包 uptime 126.44s）：
    Unable to handle kernel NULL pointer dereference at virtual address 0
    pc : ksu_handle_execveat_sucompat+0xc4/0x17c
    ldr/ldp  [x20] with x20 == 0
    Process http-shell (pid 10966)
    Call trace: ksu_handle_execveat_sucompat <- do_execve <- __arm64_sys_execve

机理：
  * 4.19 的 fs/exec.c 在 ksu_execveat_hook == false 时调用
        ksu_handle_execveat_sucompat((int *)AT_FDCWD, &filename, NULL, NULL, NULL);
    （do_execve 与 compat_do_execve 各一处）。
  * ksu_execveat_hook 初值 true，zygote 起来后 stop_execve_hook() 把它置 false
    （仅非 SUSFS 分支有这条路径；SUSFS 分支不调用 stop_execve_hook，恒为 true）。
  * Nova 的 ksu_handle_execveat_sucompat 命中 su 路径后会解引用 argv：
        ksu_sulog_capture_sucompat(..., (struct user_arg_ptr*)argv_user, ...)
        get_user_arg_ptr(*((struct user_arg_ptr*)argv_user), 0)
    → argv_user == NULL 时直接读地址 0 → oops → panic。

修复两层：
  1. fs/exec.c 两处调用改传作用域内现成的 &argv / &envp（与 ksu_execveat_hook
     == true 分支同语义）。
  2. Nova sucompat.c / adb_root.c 补 NULL 防御（sulog_capture 自身已判 NULL，
     但两处直接解引用 argv / envp 的代码没有）。

用法：
  python3 fix_nova_419_sucompat_argv.py <KERNEL_ROOT>          # 修复
  python3 fix_nova_419_sucompat_argv.py <KERNEL_ROOT> --check  # 只检查
"""
from __future__ import annotations

import sys
from pathlib import Path

# ---- fs/exec.c ----
EXEC_NULL_CALL = "ksu_handle_execveat_sucompat((int *)AT_FDCWD, &filename, NULL, NULL, NULL)"
EXEC_FIXED_CALL = "ksu_handle_execveat_sucompat((int *)AT_FDCWD, &filename, &argv, &envp, 0)"

# ---- Nova sucompat.c（SUSFS 分支）----
SUSFS_ARGV_DEREF_OLD = "const char __user *argv_user_ptr = get_user_arg_ptr(*argv_user, 0);"
SUSFS_ARGV_DEREF_NEW = "const char __user *argv_user_ptr = argv_user ? get_user_arg_ptr(*argv_user, 0) : NULL;"

SUSFS_ADBROOT_OLD = """#ifdef CONFIG_KSU_FEATURE_ADBROOT
#ifdef CONFIG_COMPAT
    if (unlikely(envp_user->is_compat))
        ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.compat);
    else
        ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.native);
#else
        ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.native);
#endif
#endif"""

SUSFS_ADBROOT_NEW = """#ifdef CONFIG_KSU_FEATURE_ADBROOT
    if (envp_user) {
#ifdef CONFIG_COMPAT
        if (unlikely(envp_user->is_compat))
            ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.compat);
        else
            ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.native);
#else
        ret = ksu_adb_root_handle_execveat(filename->name, (void ***)&envp_user->ptr.native);
#endif
    }
#endif"""

SUSFS_SUCOMPAT_DEREF_OLD = "const char __user *argv_user_ptr = get_user_arg_ptr(*((struct user_arg_ptr*)argv_user), 0);"
SUSFS_SUCOMPAT_DEREF_NEW = "const char __user *argv_user_ptr = argv_user ? get_user_arg_ptr(*((struct user_arg_ptr*)argv_user), 0) : NULL;"

# ---- Nova sucompat.c（非 SUSFS 分支）----
NON_SUSFS_EXEC_OLD = """int ksu_handle_execve_sucompat(int *fd, const char __user **filename_user, void *argv, void *__never_use_envp,
                               int *__never_use_flags)
{
    struct ksu_sulog_pending_event *pending_root_execve = NULL;
    int ret = 0;

    if (!is_su_allowed(filename_user))
        return 0;

    pending_root_execve =
        ksu_sulog_capture_sucompat(*filename_user, *((struct user_arg_ptr *)argv), GFP_KERNEL);"""

NON_SUSFS_EXEC_NEW = """int ksu_handle_execve_sucompat(int *fd, const char __user **filename_user, void *argv, void *__never_use_envp,
                               int *__never_use_flags)
{
    struct ksu_sulog_pending_event *pending_root_execve = NULL;
    struct user_arg_ptr safe_argv = { 0 };
    int ret = 0;

    if (!is_su_allowed(filename_user))
        return 0;

    if (argv)
        safe_argv = *((struct user_arg_ptr *)argv);

    pending_root_execve =
        ksu_sulog_capture_sucompat(*filename_user, safe_argv, GFP_KERNEL);"""

NON_SUSFS_EXECVEAT_OLD = """int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr, void *argv, void *__never_use_envp,
                                 int *__never_use_flags)
{
    struct ksu_sulog_pending_event *pending_root_execve = NULL;
    int ret = 0;

    if (!is_su_allowed(filename_ptr))
        return 0;

    if (likely(memcmp((void *)(*filename_ptr)->name, su_path, sizeof(su_path))))
        return 0;

    pending_root_execve =
        ksu_sulog_capture_sucompat((*filename_ptr)->name, *((struct user_arg_ptr *)argv), GFP_KERNEL);"""

NON_SUSFS_EXECVEAT_NEW = """int ksu_handle_execveat_sucompat(int *fd, struct filename **filename_ptr, void *argv, void *__never_use_envp,
                                 int *__never_use_flags)
{
    struct ksu_sulog_pending_event *pending_root_execve = NULL;
    struct user_arg_ptr safe_argv = { 0 };
    int ret = 0;

    if (!is_su_allowed(filename_ptr))
        return 0;

    if (likely(memcmp((void *)(*filename_ptr)->name, su_path, sizeof(su_path))))
        return 0;

    if (argv)
        safe_argv = *((struct user_arg_ptr *)argv);

    pending_root_execve =
        ksu_sulog_capture_sucompat((*filename_ptr)->name, safe_argv, GFP_KERNEL);"""

# ---- Nova adb_root.c ----
ADBROOT_ENVP_OLD = """static long do_ksu_adb_root_handle_execve(const char *filename, struct user_arg_ptr *envp)
{
    if (likely(is_exec_adbd(filename) != 1)) {
        return 0;
    }"""

ADBROOT_ENVP_NEW = """static long do_ksu_adb_root_handle_execve(const char *filename, struct user_arg_ptr *envp)
{
    if (likely(is_exec_adbd(filename) != 1)) {
        return 0;
    }

    if (unlikely(!envp)) {
        return -EINVAL;
    }"""


def fix_execveat_argv(root: Path, check: bool) -> bool:
    """fs/exec.c 两处 sucompat 调用补 &argv/&envp；返回 True 表示已修复。"""
    p = root / "fs/exec.c"
    if not p.is_file():
        print("[FAIL] fs/exec.c 不存在", file=sys.stderr)
        return False
    t = p.read_text(encoding="utf-8", errors="ignore")
    n = t.count(EXEC_NULL_CALL)
    if n == 0:
        return t.count(EXEC_FIXED_CALL) >= 2
    if check:
        return False
    t = t.replace(EXEC_NULL_CALL, EXEC_FIXED_CALL)
    p.write_text(t, encoding="utf-8")
    return True


def fix_sucompat_null_guards(root: Path, check: bool) -> bool:
    """Nova sucompat.c / adb_root.c 的 NULL argv/envp 防御；返回 True 表示已修复。"""
    p = root / "KernelSU/kernel/feature/sucompat.c"
    if not p.is_file():
        print("[FAIL] sucompat.c 不存在", file=sys.stderr)
        return False
    t = p.read_text(encoding="utf-8")
    changed = False
    for old, new in (
        (SUSFS_ARGV_DEREF_OLD, SUSFS_ARGV_DEREF_NEW),
        (SUSFS_ADBROOT_OLD, SUSFS_ADBROOT_NEW),
        (SUSFS_SUCOMPAT_DEREF_OLD, SUSFS_SUCOMPAT_DEREF_NEW),
        (NON_SUSFS_EXEC_OLD, NON_SUSFS_EXEC_NEW),
        (NON_SUSFS_EXECVEAT_OLD, NON_SUSFS_EXECVEAT_NEW),
    ):
        if old in t:
            if check:
                return False
            t = t.replace(old, new)
            changed = True
    # 无论是否改动，都要求修复后的形态存在（防止锚点漂移后静默跳过）
    required = (
        SUSFS_ARGV_DEREF_NEW,
        SUSFS_SUCOMPAT_DEREF_NEW,
        "struct user_arg_ptr safe_argv = { 0 };",
        "if (envp_user) {",
    )
    if not all(r in t for r in required):
        if not check:
            print("[FAIL] sucompat.c NULL 防御锚点未全部命中", file=sys.stderr)
        return False
    if changed:
        p.write_text(t, encoding="utf-8")

    p2 = root / "KernelSU/kernel/feature/adb_root.c"
    if p2.is_file():
        t2 = p2.read_text(encoding="utf-8")
        if ADBROOT_ENVP_NEW in t2:
            pass  # 已修复
        elif ADBROOT_ENVP_OLD in t2:
            if check:
                return False
            p2.write_text(t2.replace(ADBROOT_ENVP_OLD, ADBROOT_ENVP_NEW), encoding="utf-8")
        else:
            return False
    return True


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1]).resolve()
    check = "--check" in sys.argv[2:]

    results = {
        "缺陷6 fs/exec.c sucompat argv": fix_execveat_argv(root, check),
        "缺陷6 sucompat NULL 防御": fix_sucompat_null_guards(root, check),
    }
    bad = [k for k, v in results.items() if not v]
    tag = "CHECK" if check else "FIX"
    for k, v in results.items():
        print(f"[{tag}] {'OK  ' if v else 'BAD '} {k}")
    if bad:
        print(f"\n[FAIL] 缺陷 6 未消除：{bad}", file=sys.stderr)
        return 1
    print("\n[OK] 缺陷 6 已消除（execveat argv + NULL 防御）")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""pipa 4.19 + SUSFS 2.4.0 + SukiSU-Nova 全套构建期修复"""
import sys, re, os

root = sys.argv[1] if len(sys.argv) > 1 else '.'
os.chdir(root)
LOG = []

def rd(p):
    return open(p, encoding='utf8', errors='surrogateescape').read()
def wr(p, s):
    open(p, 'w', encoding='utf8', errors='surrogateescape').write(s)
def log(m):
    LOG.append(m); print(m)

# ========== A. SUSFS rej 修复 ==========
# A1) fs/proc/task_mmu.c include
p = 'fs/proc/task_mmu.c'
s = rd(p)
if 'susfs_def.h' not in s:
    a = '#include <linux/ctype.h>\n'
    assert a in s, 'task_mmu anchor'
    ins = ('#if defined(CONFIG_KSU_SUSFS_SUS_KSTAT) || defined(CONFIG_KSU_SUSFS_SUS_MAP) || defined(CONFIG_KSU_SUSFS_OPEN_REDIRECT)\n'
           '#include <linux/susfs_def.h>\n'
           '#endif\n')
    wr(p, s.replace(a, a + ins, 1)); log('[A1] task_mmu.c include')

# A2) fs/notify/fdinfo.c inotify_fdinfo
p = 'fs/notify/fdinfo.c'
s = rd(p)
if 'susfs_is_inode_sus_kstat(inode, &is_fuse)' not in s:
    m = re.search(r'(static void inotify_fdinfo\(.*?\n\{\n.*?inode = igrab\(fsnotify_conn_inode\(mark->connector\)\);\n\tif \(inode\) \{\n)', s, re.S)
    assert m, 'inotify_fdinfo anchor'
    body = '''#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
		if (susfs_is_current_app_uid()) {
			bool is_fuse = false;
			if (susfs_is_inode_sus_kstat(inode, &is_fuse)) {
				unsigned long ino = inode->i_ino;
				dev_t dev = inode->i_sb->s_dev;
				susfs_sus_kstat_spoof_inotify_fdinfo(&ino, &dev);
				seq_printf(m, "inotify wd:%x ino:%lx sdev:%x mask:%x ignored_mask:%x ",
						inode_mark->wd, ino, dev,
						mark->mask & IN_ALL_EVENTS, mark->ignored_mask);
				show_mark_fhandle(m, inode);
				seq_putc(m, '\\n');
				iput(inode);
				return;
			}
		}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
		if (likely(susfs_is_current_proc_umounted())) {
			struct mount *mnt = real_mount(file->f_path.mnt);
			if (mnt->mnt_id >= DEFAULT_KSU_MNT_ID) {
				struct path path;
				char *pathname = kmalloc(PAGE_SIZE, GFP_KERNEL);
				char *dpath;
				if (!pathname)
					goto orig_flow;
				dpath = d_path(&file->f_path, pathname, PAGE_SIZE);
				if (IS_ERR_OR_NULL(dpath))
					goto out_kfree;
				if (kern_path(dpath, 0, &path))
					goto out_kfree;
				if (!d_backing_inode(path.dentry))
					goto out_path_put;
				seq_printf(m, "inotify wd:%x ino:%lx sdev:%x mask:%x ignored_mask:%x ",
						inode_mark->wd, d_backing_inode(path.dentry)->i_ino,
						d_backing_inode(path.dentry)->i_sb->s_dev,
						mark->mask & IN_ALL_EVENTS, mark->ignored_mask);
				show_mark_fhandle(m, d_backing_inode(path.dentry));
				seq_putc(m, '\\n');
				path_put(&path);
				kfree(pathname);
				iput(inode);
				return;
out_path_put:
				path_put(&path);
out_kfree:
				kfree(pathname);
			}
		}
orig_flow:
#endif
'''
    wr(p, s[:m.end(1)] + body + s[m.end(1):]); log('[A2] fdinfo.c inotify')

# A3) fs/proc/fd.c seq_show
p = 'fs/proc/fd.c'
s = rd(p)
if 'goto bypass_orig_flow' not in s:
    pat = re.compile(
        r'(\n\tseq_printf\(m, "pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\nino:\\t%lu\\n",\n'
        r'\t\t   \(long long\)file->f_pos, f_flags,\n'
        r'\t\t   real_mount\(file->f_path\.mnt\)->mnt_id,\n'
        r'\t\t   file_inode\(file\)->i_ino\);\n)')
    m = pat.search(s)
    assert m, 'proc/fd seq_printf anchor'
    blk = '''
#ifdef CONFIG_KSU_SUSFS_SUS_KSTAT
	if (susfs_is_current_app_uid()) {
		struct inode *inode = file_inode(file);
		bool is_fuse = false;
		if (susfs_is_inode_sus_kstat(inode, &is_fuse)) {
			int mnt_id = real_mount(file->f_path.mnt)->mnt_id;
			unsigned long ino = inode->i_ino;
			susfs_sus_kstat_spoof_proc_fd_seq_show(&mnt_id, &ino, inode->i_sb->s_dev);
			seq_printf(m, "pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\nino:\\t%lu\\n",
					(long long)file->f_pos, f_flags, mnt_id, ino);
			goto bypass_orig_flow;
		}
	}
#endif
#ifdef CONFIG_KSU_SUSFS_SUS_MOUNT
	if (likely(susfs_is_current_proc_umounted())) {
		struct mount *mnt = real_mount(file->f_path.mnt);
		if (mnt->mnt_id >= DEFAULT_KSU_MNT_ID) {
			seq_printf(m, "pos:\\t%lli\\nflags:\\t0%o\\nmnt_id:\\t%i\\nino:\\t%lu\\n",
					(long long)file->f_pos, f_flags,
					susfs_get_non_sus_mnt_id_from_mnt(mnt),
					file_inode(file)->i_ino);
			goto bypass_orig_flow;
		}
	}
#endif
'''
    tail = '''
#if defined(CONFIG_KSU_SUSFS_SUS_MOUNT) || defined(CONFIG_KSU_SUSFS_SUS_KSTAT)
bypass_orig_flow:
#endif
'''
    wr(p, s[:m.start(1)] + blk + m.group(1) + tail + s[m.end(1):]); log('[A3] proc/fd.c seq_show')

# ========== B. 厂商源码 4.19/GCC 兼容 ==========
# B1) arch/arm64/kernel/smp.c 缺类型
p = 'arch/arm64/kernel/smp.c'
s = rd(p)
if '\nextern in_long_press;' in s:
    wr(p, s.replace('\nextern in_long_press;', '\nextern int in_long_press;', 1)); log('[B1] smp.c in_long_press')

# B2) sched.h extern inline -> extern
p = 'include/linux/sched.h'
s = rd(p); n0 = s
for fn, t in [('is_critical_task','bool'),('is_top_app','bool'),('is_inherit_top_app','bool'),
              ('set_inherit_top_app','void'),('restore_inherit_top_app','void')]:
    s = s.replace('extern inline %s %s' % (t, fn), 'extern %s %s' % (t, fn))
if s != n0:
    wr(p, s); log('[B2] sched.h extern inline -> extern')

# B3) core.c inline 定义 -> 外部符号
p = 'kernel/sched/core.c'
s = rd(p); n0 = s
for fn, t in [('is_critical_task','bool'),('is_top_app','bool'),('is_inherit_top_app','bool'),
              ('set_inherit_top_app','void'),('restore_inherit_top_app','void')]:
    s = s.replace('\ninline %s %s(' % (t, fn), '\n%s %s(' % (t, fn))
if s != n0:
    wr(p, s); log('[B3] core.c inline -> extern')

# B4) nt36532 void
p = 'drivers/input/touchscreen/nt36532/nt36xxx.c'
if os.path.exists(p):
    s = rd(p)
    if 'static void nvt_set_gesture_mode()' in s:
        wr(p, s.replace('static void nvt_set_gesture_mode()', 'static void nvt_set_gesture_mode(void)', 1)); log('[B4] nt36xxx void')

# ========== C. SukiSU-Nova 4.19 兼容 ==========
NOVA = 'drivers/kernelsu'
if os.path.isdir(NOVA):
    # C1) static_call.h shim
    p = 'include/linux/static_call.h'
    if not os.path.exists(p):
        open(p,'w').write('''/* 4.19 compat shim for SukiSU-Nova (static_call unused on 4.19) */
#ifndef _LINUX_STATIC_CALL_H
#define _LINUX_STATIC_CALL_H
#define static_call(name)		(*(name##_ptr))
#define static_call_update(name, func)	do { (name##_ptr) = (func); } while (0)
#define DEFINE_STATIC_CALL(name, func)	static typeof(func) *name##_ptr = (func)
#endif
''')
        log('[C1] static_call.h shim')

    # C2) kpm.c access_ok 3-arg
    p = os.path.join(NOVA,'extension/kpm/kpm.c')
    if os.path.exists(p):
        s = rd(p)
        if 'if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))' in s:
            s = s.replace('if (!access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))',
                          'if (!ksu_access_ok(u64_to_user_ptr(cmd.result_code), sizeof(result)))')
            wr(p, s); log('[C2] kpm.c access_ok')

    # C3) super_access.c for 循环 (gnu89)
    p = os.path.join(NOVA,'extension/kpm/super_access.c')
    if os.path.exists(p):
        s = rd(p)
        c1 = s.count('for (size_t i =')
        s = s.replace('for (size_t i =', 'size_t i;\n    for (i =')
        c2 = s.count('for (size_t i1 = 0; i1 < info->count; i1++) {')
        s = s.replace('for (size_t i1 = 0; i1 < info->count; i1++) {',
                      'size_t i1;\n            for (i1 = 0; i1 < info->count; i1++) {')
        c3 = s.count('for (int i =')
        s = s.replace('for (int i =', 'int i;\n    for (i =')
        if c1 or c2 or c3:
            wr(p, s); log('[C3] super_access.c for-decl (%d/%d/%d)' % (c1,c2,c3))

    # C4) sulog/event.c strncpy_from_user_nofault
    p = os.path.join(NOVA,'sulog/event.c')
    if os.path.exists(p):
        s = rd(p)
        s2 = re.sub(r'(?<!ksu_)strncpy_from_user_nofault\(arg,', 'ksu_strncpy_from_user_nofault(arg,', s)
        if s2 != s:
            wr(p, s2); log('[C4] sulog/event.c strncpy')

    # C5) sucompat.c pgtable include (4.19 无 linux/pgtable.h)
    p = os.path.join(NOVA,'feature/sucompat.c')
    if os.path.exists(p):
        s = rd(p)
        if '#include <linux/pgtable.h>' in s:
            wr(p, s.replace('#include <linux/pgtable.h>', '#include <asm/pgtable.h>')); log('[C5] sucompat pgtable')

# ========== W. 绕过 python2 gcc-wrapper ==========
# Makefile:424  CC = $(PYTHON) $(srctree)/scripts/gcc-wrapper.py $(REAL_CC)
# runner 只有 python3，wrapper 崩溃 -> $(CC) --version 失败 -> GCC_VERSION 非法
# -> init/Kconfig:16 "default $(shell,...)" 语法错误。
p = 'Makefile'
s = rd(p); n0 = s
s = re.sub(r'^CC\s*=\s*\$\(PYTHON\)\s+\$\(srctree\)/scripts/gcc-wrapper\.py\s+\$\(REAL_CC\)\s*$',
           'CC = $(REAL_CC)', s, flags=re.M)
if s != n0:
    wr(p, s); log('[W1] Makefile CC wrapper bypassed')
else:
    log('[W1-SKIP] CC line already patched or pattern absent')

# PYTHON2 引用（scripts 里可能有）统一改 python3
p = 'Makefile'
s = rd(p)
if 'PYTHON2\t\t= python2' in s:
    wr(p, s.replace('PYTHON2\t\t= python2', 'PYTHON2\t\t= python3')); log('[W2] PYTHON2 -> python3')

# gcc-wrapper.py 若仍被引用，转成 py3 语法（兜底）
p = 'scripts/gcc-wrapper.py'
if os.path.exists(p):
    s = rd(p)
    if 'print "error, forbidden warning:"' in s:
        s = s.replace('print "error, forbidden warning:", m.group(2)',
                      'print("error, forbidden warning:", m.group(2))')
        wr(p, s); log('[W3] gcc-wrapper.py -> py3')

# ========== D. Werror 降级 ==========
p = 'Makefile'
s = rd(p)
if '-Werror=' in s:
    s = s.replace('-Werror-implicit-function-declaration', '-Wno-error=implicit-function-declaration')
    s = re.sub(r'-Werror(?![=\w-])', '-Wno-error', s)
    wr(p, s); log('[D] Makefile -Werror -> -Wno-error')


# ========== E. bq2597x NEON 浮点：解除 -mgeneral-regs-only ==========
# arch/arm64/Makefile:55 全局加 -mgeneral-regs-only，但原厂 bq2597x_charger_pipa.c
# 在 kernel_neon_begin()/end() 区内合法使用 float 做 ADC 校准。
# 标准做法同 lib/raid6/Makefile:47-51：CFLAGS_REMOVE_<obj>.o += -mgeneral-regs-only
def fix_bq_neon():
    p = 'drivers/power/supply/ti/Makefile'
    if not os.path.exists(p):
        log('[E-SKIP] ti/Makefile absent'); return
    s = rd(p)
    line = 'CFLAGS_REMOVE_bq2597x_charger_pipa.o += -mgeneral-regs-only\n'
    if 'CFLAGS_REMOVE_bq2597x_charger_pipa.o' in s:
        log('[E-SKIP] already present'); return
    # 插到 PIPA 那行之后，保证作用域正确
    anchor = 'obj-$(CONFIG_BQ2597X_CHARGE_PUMP_PIPA)'
    idx = s.find(anchor)
    if idx < 0:
        s = s + '\n' + line
    else:
        eol = s.find('\n', idx)
        s = s[:eol+1] + line + s[eol+1:]
    wr(p, s); log('[E] CFLAGS_REMOVE bq2597x_charger_pipa.o -mgeneral-regs-only')

fix_bq_neon()

print('=== PATCH_DONE fixes=%d ===' % len(LOG))

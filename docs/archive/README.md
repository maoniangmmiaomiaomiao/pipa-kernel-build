# 归档：历史构建/探针记录

这些文件是不同时期的构建输出与排查记录，**不是当前状态的权威来源**。
当前有效产物以仓库根目录的 `result.txt`（CI 每次构建覆盖）为准。

| 文件 | 来源 | 说明 |
|---|---|---|
| `result-20261210-run76.txt` | run #76 | 早期静态验证输出。当时 Image 53,264,080 B，SUSFS/KSU 多为 MISS —— 早于 `pipa_stock_defconfig` 基线修正 |
| `stage1-20261210.txt` | 手工记录 | 4.19.157-perf-g240e1d0a5f52 vermagic 首次对齐成功；小米私有符号（migt/glk/pkg_stat）确认存在 |
| `probe-20261209-susfs-patch-rejects.txt` | 手工记录 | SUSFS v2.3.0 以 patch 方式应用时的 hunk 失败清单。这份输出正是后来改用**整文件覆盖**的原因，也是当前最大风险点的原始证据：`fs/namespace.c` 2/10 FAILED、`fs/proc/task_mmu.c` 2/7 FAILED、`fs/super.c` 1/2 FAILED、`fs/notify/fdinfo.c` 1/5 FAILED |

## 关于整文件覆盖的风险（重要）

`susfs-v2.3.0/files/` 里的 9 个核心 VFS 文件是**整文件覆盖**，不是 patch。
2026-12-17 用钉死 commit（95509e4e）的上游原始文件做对比，overlay 总量
**比上游少 6,152 字节**，且 `CONFIG_KSU_SUSFS_*` 的守卫数量在多处下降：

```
fs/namespace.c    上游 31  guards -> overlay 16  （少 15）
fs/readdir.c      上游  6  guards -> overlay  1  （少  5）
```

具体已经确认丢失的实现：

- `fs/namespace.c` 的 `susfs_mnt_alloc_id()` / `susfs_mnt_id_ida` 整套 mnt_id
  伪装机制被删除，但 `copy_mnt_ns()` 仍在设 `CL_COPY_MNT_NS` ——
  该 flag 在 overlay 的 `clone_mnt()` 里已无消费者，属死代码。
- `DEFAULT_SUS_MNT_ID` / `DEFAULT_SUS_MNT_ID_FOR_KSU_PROC_UNSHARE` /
  `DEFAULT_SUS_MNT_GROUP_ID` 三个宏在上游 `susfs_def.h:38-40` 有定义，
  overlay 的 `susfs_def.h` 与 `susfs.h` 里都没有。
  （当前不导致编译失败，因为唯一引用点在 `CONFIG_KSU_SUSFS_TRY_UMOUNT`
  块内，而 Nova 的 Kconfig 根本没有这个选项 —— 但那块代码本身也永远不生效。）

这些是「能编译通过、但功能与意图不符」的问题，不是编译错误。
`fs/namei.c` / `fs/dcache.c` 是挂载根文件系统的必经路径，在 `start_kernel`
早期被调用 —— 这是怀疑真机早期启动失败的第一嫌疑点。
详见 `README-FLASH.md` 与 `.github/workflows/build.yml` 里 `KERNEL_COMMIT` 的注释。

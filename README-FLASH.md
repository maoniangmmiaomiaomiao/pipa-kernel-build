# pipa 内核包 — Xiaomi Pad 6 (SM8250 / 4.19.157)

SukiSU Nova（内置模式）+ KPM + SUSFS v2.3.0

> **2026-12-26 修复（NULL argv panic）**：4.19 的 `fs/exec.c` 在
> `ksu_execveat_hook == false` 时调用 `ksu_handle_execveat_sucompat(..., NULL, NULL, NULL)`，
> Nova 命中 `su` 路径后解引用 argv → 读地址 0 → oops → panic。
> 真机 pstore 实证：`pc : ksu_handle_execveat_sucompat+0xc4/0x17c`，
> `Process http-shell (pid 10966)`，call trace `do_execve`，uptime 126.44s。
> 触发条件：任意 allowed uid 进程执行 `su`（面具装完自检、刷脸解锁时管理器探活）。
> 已修：`fs/exec.c` 两处调用补 `&argv/&envp`；Nova `sucompat.c` / `adb_root.c`
> 补 NULL 防御；CI 加 `3a2 sucompat argv 非空回归门`（源级 + fs/exec.o 反汇编级）。
> 新包：`pipa-Nova-KPM-{susfs,nosusfs-BASELINE}-20261226-*.zip`，
> 对应临时启动镜像 `boot_{susfs,baseline}_fix2_20261226.img`。

---

## 这个包是什么

把本 zip 用 KernelSU / SukiSU / APatch 的「刷入内核」或 TWRP sideload 刷进 `boot_a`，
替换掉当前内核。**只改 boot 分区的 kernel，不动 ramdisk / dtb / vendor。**

| 项目 | 值 |
|---|---|
| 目标机型 | Xiaomi Pad 6 (`pipa`, `23043RP3C`) |
| 内核版本 | 4.19.157-perf-g240e1d0a5f52 |
| 目标分区 | `/dev/block/by-name/boot_a`（脚本强制锁 a 槽） |
| 编译工具链 | Proton Clang 20210522 |
| 内核基线 | liyafe1997/kernel_xiaomi_sm8250_mod (lineage15) |

## 刷之前必须做

**备份当前 boot 分区。** 一定要做，没有第二条路能救：

```sh
adb shell su -c 'dd if=/dev/block/by-name/boot_a of=/sdcard/Download/boot_a_backup.img'
adb pull /sdcard/Download/boot_a_backup.img
```

> 注意：`boot_a` 现在装的很可能**不是原厂内核**（如果你之前用过 APatch / KernelSU），
> 备份下来的是「你当前能开机的那份」。这才是你真正需要的回滚点。

出问题时用 fastboot 刷回：

```sh
fastboot flash boot boot_a_backup.img
```

**救砖需要电脑 + fastboot。** pipa 没有 recovery 分区，`misc` 里的 boot_successful
标记也没有被设置，ABL 不会自动回退。刷坏了只能靠 fastboot，请确认手边有电脑。

## 已知限制

1. **厂商 .ko 的 CRC 与本内核不完全匹配。**
   本树（lineage15）与小米原厂 4.19.157 在 `struct page` / `task_struct` 等核心结构体
   定义上不同源（原厂塞了 MI_MEMORY_FREEZE、MIUI_ZRAM 等私有字段），
   genksyms 算出的类型哈希整体不同 —— 实测 1105 个符号里 670 个对不上，
   且 `want ^ got` 无一重复，不是常量偏移，改 config 修不掉。
   依靠 `CONFIG_MODULE_FORCE_LOAD=y` + `kernel/module.c` 里
   `bad_version()` → `try_to_force_load()` 的 patch 放行。
   **内核会带 `TAINT_FORCED_MODULE` 标记**（`cat /proc/sys/kernel/tainted` 可见），
   这是预期行为，不影响功能。
   若某个厂商 .ko 因结构体布局差异真的崩了，表现为对应功能失效
   （无声 / 无 WiFi / 触摸异常），此时刷回备份。

2. **B 槽是死的 —— 而且没有任何办法「刷活」。**

   pipa 报告 `ro.boot.slot_suffix=_a`，分区表里 `boot_b` / `vbmeta_b` /
   `dtbo_b` / `vendor_boot_b` 这些**物理**分区也都在（各 192MB，物理上完好），
   所以看起来像正常的 A/B 设备。但 `super`（/dev/block/sda29）里的
   **逻辑分区只有 A 槽有数据**。

   2026-12-17 从真机读取 super 的 LP metadata 实测：

   ```
   odm_a    num_extents=1        odm_b    num_extents=0
   system_a num_extents=1        system_b num_extents=0
   vendor_a num_extents=1        vendor_b num_extents=0
   product_a num_extents=1       product_b num_extents=0
   system_ext_a num_extents=1    system_ext_b num_extents=0
   mi_ext_a num_extents=1        mi_ext_b num_extents=0
   ```

   **所以「刷到 B 槽当试验田、出问题切回 A」这个思路在本机不成立**：
   切到 B 后 bootloader 会加载 `boot_b` 里的内核，内核去找 `system_b`
   挂载，而 `system_b` 是空的 → 挂载失败 → 起不来。这与内核本身好坏无关。

   现场表现：第一屏停留 1-2 秒 → 直接被踢进 fastboot → **连解锁警告都没有**
   → recovery 也进不去。因为失败发生在 ABL 判断「这个槽能不能引导」的阶段，
   还没轮到内核渲染 `verifiedbootstate`。此时 `fastboot flash boot` 修不回来，
   只能 9008 EDL 全刷（会丢数据）。

   `anykernel.sh` 里因此在两处设了防护：`slot_select=active` 钉死当前槽，
   并对解析出的 `*_b` 直接 `abort`。

   **想要「刷坏了能回滚 + 有日志」的正确做法是 `fastboot boot`：**

   ```sh
   fastboot boot pipa-Nova-KPM-xxx.img   # 临时加载进内存，不写任何分区
   ```

   成功就进系统确认功能；失败断电重进 fastboot，一个字节都没落盘。
   这是不可逆操作之前唯一该做的验证方式。

3. **静态验证通过 ≠ 一定能开机。** 已验证的是：Image 格式、vermagic、
   KSU/SUSFS/KPM 符号存在、15 项开机关键 config 与原厂一致、
   43 个厂商 .ko 的 1513 个 undef 符号全部有导出、触摸驱动已内建、
   音频 techpack 已确认**未**内建（由 /vendor 的 47 个 audio_*.ko 提供）、
   Image 头自洽、config 无白名单外漂移。
   **未验证的是真机启动行为本身。**

   > **CI 不会替你验证能不能开机。** 这一点值得写清楚，因为很容易误会。
   >
   > 仓库里原本有个 `verify/qemu_boot_check.sh`，思路是 QEMU virt + pmemsave
   > 抓 printk，用启动进度字符串判定成败。**这个方案对本树结构性无效**：
   > 原厂 `.config` 的 console 是高通专有的 `CONFIG_SERIAL_MSM_GENI_CONSOLE=y`，
   > 而 QEMU virt 的串口是 PL011，`SERIAL_AMBA_PL011` 和 `SERIAL_8250`
   > **都没配置** —— 内核在 QEMU 上即便正常启动，也是一个字都打不出来。
   >
   > 2026-12-17 用 run #88 的真实产物实测：镜像被正确加载（版本串命中），
   > 但所有 printk 标志串全 MISS，QMP 采样 PC 三次恒定在同一地址，
   > 判定表 **1/10**。这个结果既可能是「内核真的坏了」，也可能是
   > 「没有 console 所以静默」，两者无法区分 —— 所以它**不能当启动门禁**。
   > QEMU 脚本保留在 `verify/` 里仅作参考，CI 不再依赖它。
   >
   > CI 实际做的是 `verify/image_sanity.py`（Image 头 + 功能符号
   > 的静态自洽）和 `verify/config_drift.py`（config 白名单外零漂移）。
   > 这两项能挡住「符号没编进去」「config 被 olddefconfig 静默改写」这类
   > 问题，但**挡不住启动失败**。启动验证只能上真机，用下面的 `fastboot boot`。

## 刷入后怎么确认成功

```sh
adb shell su -c 'cat /proc/version'          # 应含 4.19.157-perf-g240e1d0a5f52
adb shell su -c 'ls /data/adb/ksu'           # SukiSU 工作目录
adb shell su -c 'cat /proc/sys/kernel/tainted'  # 非 0 属正常（强制加载厂商模块）
```

SukiSU 管理器应显示「内置」而非「LKM」。

## 功能自检

刷完逐项确认，任何一项失效就回滚：

- [ ] 声音（外放 + 耳机 + 麦克风）
- [ ] WiFi（能连上且能上网）
- [ ] 触摸（含多点触控）
- [ ] 摄像头（前后 + 录像）
- [ ] 蓝牙
- [ ] 充电（插上能识别快充）
- [ ] 睡眠唤醒

## 起不来时怎么拿到日志（重要）

这台设备**没有可用的串口 console**。2026-12-17 实测原厂内核：

```
/proc/consoles  ->  pstore-1             <- 只有 pstore，没有 ttyMSM0
cmdline         ->  console=ttyMSM0,115200n8   <- 虽然传了，但驱动没注册上
```

原因：`CONFIG_SERIAL_MSM_GENI_CONSOLE` 依赖 `CONFIG_SERIAL_MSM_GENI=y`，
而原厂这一项就是 `is not set`。所以原厂内核本身也没有串口输出 ——
**不是我们的包弄坏的，也不要去修它**（改了反而偏离原厂）。

**唯一的诊断通道是 pstore/ramoops**（4MB @ `0xb0000000`，由
`CONFIG_PSTORE_RAM=y` + cmdline 的 `ramoops_memreserve=4M` 提供）。

只要内核能跑到 `ramoops` 初始化（实测原厂是 `[0.462s]`），
即使随后挂死，下次开机也能从这两个文件读到完整日志：

```sh
adb shell su -c 'cat /sys/fs/pstore/console-ramoops-0'   # 内核 printk 全文
adb shell su -c 'cat /sys/fs/pstore/pmsg-ramoops-0'       # userspace pmsg
```

实测这两个文件在原厂状态下就有 **458 KB / 2 MB**，共 3483 行，
包含从 `Booting Linux on physical CPU` 到 `Freeing unused kernel memory`
的全部启动过程。

**排查早期启动失败的标准动作：**

```sh
# 1. 刷入并重启（如果起不来，等它自己踢进 fastboot）
# 2. 再进一次系统（fastboot 回刷原厂 boot 后），立刻取日志
adb shell su -c 'cat /sys/fs/pstore/console-ramoops-0' > crash.log
adb shell su -c 'rm /sys/fs/pstore/*'      # 取完清掉，避免和下次混淆

# 3. 看日志断在哪里
grep -nE "Freeing unused kernel memory|Kernel panic|Unable to mount|Call trace" crash.log
```

判读要点：

| 日志停在哪 | 说明 |
|---|---|
| 完全没有 `ramoops` 初始化的行 | 内核在 `[0.46s]` 之前就挂了，`start_kernel` 极早期 —— 最可能是 **VFS/内存管理被改坏**（见 `docs/archive/README.md` 里 SUSFS overlay 的分析） |
| 有 `ramoops` 但停在建 mount 前后 | 根文件系统挂载问题 |
| 进到了 `Freeing unused kernel memory` 之后 | 内核已交棒给用户空间，问题在 ramdisk/init，不是内核本体 |

> 注意：ramoops 是**循环缓冲**，每次开机都会覆盖。上次变砖的日志已经
> 找不回来了（2026-12-17 验证时里面是原厂内核的记录）。下次出问题要在
> 下一次正常启动后**第一时间**取。

## 回滚

```sh
fastboot flash boot boot_a_backup.img
```

如果 `fastboot flash boot` 也救不回来（例如 ABL 验证链被破坏），
只能 9008 EDL 全刷，会丢数据。所以**刷之前务必先试 `fastboot boot`**。

---

构建流程见仓库 `.github/workflows/build.yml`，验证脚本见 `verify/`。

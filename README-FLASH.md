# pipa 内核包 — Xiaomi Pad 6 (SM8250 / 4.19.157)

SukiSU Nova（内置模式）+ KPM + SUSFS v2.3.0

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

2. **B 槽是死的。** pipa 虽然报告 `ro.boot.slot_suffix=_a`，但 `super` 里 B 槽的
   extents 全为空，刷到 `_b` 必卡第一屏。`anykernel.sh` 里显式钉了
   `slot_select=active`，并在解析出 `*_b` 时 `abort`。

3. **静态验证通过 ≠ 一定能开机。** 已验证的是：Image 格式、vermagic、
   KSU/SUSFS/KPM 符号存在、15 项开机关键 config 与原厂一致、
   43 个厂商 .ko 的 1513 个 undef 符号全部有导出、触摸/音频驱动已内建。
   未验证的是真机启动行为本身。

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

## 回滚

```sh
fastboot flash boot boot_a_backup.img
```

---

构建流程见仓库 `.github/workflows/build.yml`，验证脚本见 `verify/`。

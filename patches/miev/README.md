# cdev_tevent — 从原厂 Image 逆向重建

## 来源
原厂 `boot_a` 的 `Image`（53,261,152 B，ARM64，`text_offset=0x80000`）。
`ksymtab` 项 = `{s32 value_off; s32 name_off}`（8 字节，均 PREL32 相对自身字段），
数组首项 `0x28ba790`，字符串区 `0x28d3248–0x3290dba`，共 7,931 个导出符号。

## 地址
| 函数 | 文件偏移 |
|---|---|
| `cdev_tevent_alloc`   | `0x00cedf10` |
| `cdev_tevent_add_int` | `0x00cedfe8` |
| `cdev_tevent_add_str` | `0x00cee138` |
| `cdev_tevent_write`   | `0x00cee248` |
| `cdev_tevent_destroy` | `0x00cee308` |

辅助函数（未导出，本次一并重建）：
- `0x00ced690` `tevent_alloc_raw()` — 分配 0x1000 对象 + 链表节点
- `0x00ced8d8` / `0x00ced8f0` — 错误分支日志
- `0x00ced908` `tevent_commit(holder, len, flag)` — 校验后入队（`kfifo_in`）
- `0x00ced898` `tevent_free(holder)` — 释放

## 字符串常量（原厂 0x277375f–0x277394f）
| 地址 | 内容 | 用途 |
|---|---|---|
| `0x2773787` | `EventId %d -t %lld -paraList {` | alloc 头部格式 |
| `0x2773836` | `,"%s":%ld` | add_int（非首个参数） |
| `0x2773837` | `"%s":%ld`  | add_int（首个参数） |
| `0x27738d1` | `,"%s":"%s"` | add_str（非首个） |
| `0x27738d2` | `"%s":"%s"`  | add_str（首个） |
| `0x25e4d06` | `}` | write 收尾 + 提交 |

错误串（`miev:` 前缀，`printk` 输出）：
`miev: miev_alloc:mievent create error` / `miev: miev_alloc:add json head failed` /
`miev: add_int:para over size, %p can not add %s` / `miev: add_int:new para over size, %u can not add %s` /
`miev: add_int:%u add %s failed, len %d` / `miev: add_str:para over size, %p can not add %s` /
`miev: add_str:new para over size, %p can not add %s` / `miev: add_str:%p add %s failed` /
`miev: event_write:event is null %d`

## 归属
`__FILE__` 常量 `drivers/staging/miev/midevice.c` —— 这是小米自研 `miev`
（MIUI Event）子系统，未开源。同栈还导出 `xiaomi_touch_mievent_report_int/str`
（`0x00a6c9f0` / `0x00a6cac8`）。

## 调用者
`audio_machine_kona.ko`、`audio_q6.ko`、`audio_aw882xx.ko` 三个音频模块
undef 引用这 5 个符号 → 缺则加载失败 → 平板无声。

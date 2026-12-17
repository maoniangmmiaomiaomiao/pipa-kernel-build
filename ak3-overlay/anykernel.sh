# AnyKernel3 Ramdisk Mod Script — Xiaomi Pad 6 (pipa)
# Base: osm0sis @ xda-developers / liyafe1997 AnyKernel3

## AnyKernel setup
properties() { '
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=pipa
device.name2=pipa_global
device.name3=pipa_cn
supported.versions=
supported.patchlevels=
'; } # end properties

# shell variables
#
# ⚠️ pipa 虽然被标为 A/B 设备（ro.boot.slot_suffix=_a），但 super 里 B 槽 extents
# 全为空 —— 刷到 _b 必卡第一屏（实测过）。而 ak3-core.sh:765 有这么一段：
#
#   if [ -d /postinstall/tmp -a ! "$slot_select" ]; then
#     slot_select=inactive;          # → 随后把 _a 翻转成 _b
#   fi;
#
# 这是给「OTA 后在已启动系统里给另一槽预刷」设计的。我们绝不能让刷机落到 B 槽，
# 所以显式把 slot_select 钉成 active —— 上面那个 if 的 `! "$slot_select"` 直接
# 不成立，翻转逻辑短路，slot 恒为当前活动槽 _a。
block=/dev/block/by-name/boot;
is_slot_device=auto;
slot_select=active;
ramdisk_compression=auto;
# patch_vbmeta_flag 必须显式钉成 0（不改 vbmeta），不能用 auto。
#
# ak3-core.sh:359-361 的逻辑：
#     auto|"")  [ "$PATCHVBMETAFLAG" ] || export PATCHVBMETAFLAG=false;;
#     1)        export PATCHVBMETAFLAG=true;;
# 即 auto 会**继承环境里已有的 PATCHVBMETAFLAG**。SukiSU 管理器走 BOOTMODE
# 刷入时若外层设了 PATCHVBMETAFLAG=true，magiskboot repack 会把 boot.img
# 内嵌 vbmeta 的所有 disable flags 全部置位 —— 这会改动 AVB 验证链的语义，
# 而这条链正是 ABL 决定「这个槽能不能引导」的依据之一。
#
# pipa 没有 recovery 分区、ABL 也不会自动回退到另一槽（B 槽 super 逻辑分区
# extents 全为 0，见 README-FLASH.md），验证链一旦被改坏，设备表现为
# 「第一屏 1-2 秒后直接进 fastboot、无解锁警告、recovery 也进不去」，
# 只能靠 EDL 全刷 —— 会丢数据。
#
# 所以这里显式设 0：宁可 AVB 报错（可 fastboot 恢复），也不要静默破坏验证链。
patch_vbmeta_flag=0;
no_block_display=1

## AnyKernel methods (DO NOT CHANGE)
. tools/ak3-core.sh;

## 兜底：source 完 ak3-core.sh 时 setup_ak 已跑完，$block 是解析出的真实分区。
## pipa 的 B 槽是死的，一旦解析结果落到 _b 就立刻中止，宁可不刷也不刷进死槽。
case "$block" in
  *_b)
    abort "解析到的分区是 $block —— pipa 的 B 槽为空，刷入必变砖。已中止。";
  ;;
esac
ui_print "  目标分区: $block";

## pipa 专用：引导参数校验，防止刷错机型
ui_print " ";
ui_print "  Xiaomi Pad 6 (pipa) / SM8250 / 4.19";
ui_print "  SukiSU Nova + KPM";
ui_print " ";

# devicecheck=1 已由 ak3-core 做机型匹配；这里对 ro.product.device 再硬校验一次。
# 理由：devicecheck 依赖 ro.product.device / ro.build.product 等属性，
# 精简 recovery 环境里这些属性可能为空 —— 空值时白名单匹配不会「匹配通过」，
# 但也可能被某些实现当成放行。空值无法确认机型，必须判死。
CUR_DEV="$(getprop ro.product.device 2>/dev/null)";
if [ -z "$CUR_DEV" ]; then
  abort "无法读取 ro.product.device（空值）—— 无法确认机型，已中止。";
fi;
case "$CUR_DEV" in
  pipa|pipa_global|pipa_cn)
    ui_print "  机型校验通过: $CUR_DEV";
  ;;
  *)
    abort "当前设备为 $CUR_DEV，不是 pipa —— 已中止（刷错机型会变砖）。";
  ;;
esac;

## 刷入前强制备份当前 boot 分区。
##
## 为什么写在脚本里、而不是只写在 README：
## README 让人手动 dd 备份，但脚本自己不校验 —— 真出问题时没人记得先做。
## 这个备份救不了「ABL 验证链被破坏」那一类砖（那种只能 EDL 全刷），
## 但能救「内核本身有问题」那一类，而那是绝大多数。
## 备份失败必须中止：宁可不刷，也不要在一个没有回滚点的状态下刷。
BACKUP="/sdcard/boot_$(date +%Y%m%d_%H%M%S).img";
ui_print " ";
ui_print "  备份当前 boot 分区 -> $BACKUP";
if dd if="$block" of="$BACKUP" 2>/dev/null && [ -s "$BACKUP" ]; then
  BSZ=$(wc -c < "$BACKUP" 2>/dev/null);
  ui_print "  备份完成: ${BSZ} 字节";
  # 备份必须是有效 boot image（前 8 字节 "ANDROID!"），空文件/读失败都要判死
  MAGIC=$(dd if="$BACKUP" bs=8 count=1 2>/dev/null);
  if [ "$MAGIC" != "ANDROID!" ]; then
    ui_print "  !! 备份内容不是有效 boot image（魔数=$MAGIC）";
    abort "备份校验失败，已中止。请确认 $block 可读后重试。";
  fi;
  ui_print "  恢复方式: fastboot flash boot $BACKUP";
else
  abort "备份失败（无法写入 $BACKUP 或读取 $block）—— 已中止。请确认 /sdcard 可写。";
fi;

## 保留原厂 DTB（硬件描述），只换 kernel
## ak3-core 会在 $home 找 Image；本包 Image 已在根目录，无需 mv

## AnyKernel boot install
split_boot;
flash_boot;
## end boot install

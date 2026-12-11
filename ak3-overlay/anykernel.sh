# AnyKernel3 Ramdisk Mod Script — Xiaomi Pad 6 (pipa)
# Base: osm0sis @ xda-developers / liyafe1997 AnyKernel3

## AnyKernel setup
properties() { '
do.devicecheck=0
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
patch_vbmeta_flag=auto;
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

CUR_DEV="$(getprop ro.product.device 2>/dev/null)";
if [ -n "$CUR_DEV" ] && [ "$CUR_DEV" != "pipa" ]; then
  ui_print "  !! 当前设备为 $CUR_DEV，非 pipa，请确认后再刷";
fi;

## 保留原厂 DTB（硬件描述），只换 kernel
## ak3-core 会在 $home 找 Image；本包 Image 已在根目录，无需 mv

## AnyKernel boot install
split_boot;
flash_boot;
## end boot install

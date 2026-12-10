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
block=/dev/block/by-name/boot;
is_slot_device=auto;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;
no_block_display=1

## AnyKernel methods (DO NOT CHANGE)
. tools/ak3-core.sh;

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

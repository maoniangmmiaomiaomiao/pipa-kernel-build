### AnyKernel3 Ramdisk Mod Script
## osm0sis @ xda-developers
## pipa 4.19.157 · SukiSU-Nova + SUSFS

## Set up environment
properties() { '
kernel.string=pipa 4.19.157 SukiSU-Nova + SUSFS (CRC-verified)
do.devicecheck=0
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
device.name1=
device.name2=
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

## boot shell variables
BLOCK=boot;
IS_SLOT_DEVICE=auto;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

## import functions
. tools/ak3-core.sh;

## boot install
split_boot;
flash_boot;
## end boot install

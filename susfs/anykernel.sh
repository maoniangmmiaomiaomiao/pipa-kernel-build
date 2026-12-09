properties() { '
kernel.string=pipa 4.19 SukiSU-Nova + SUSFS
do.devicecheck=0
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=pipa
supported.versions=
supported.patchlevels=
'; }

block_variables() {
BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=auto;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;
}

. tools/ak3-core.sh;

dump_boot;
write_boot;

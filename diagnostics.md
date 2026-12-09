# Build diagnostics run 48235857512

## Errors
```text
70:CONFIG_EXIT=0
4122: 3513 |                         pr_err("adsprpc: ERROR %d: %s: max concurrent sessions limit (%d) already reached on %s\n",
5656:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
5658:../techpack/display/msm/sde/sde_encoder.c:3972:25: note: in expansion of macro ‘SDE_ERROR’
5659: 3972 |                         SDE_ERROR("invalid qsync settings %b\n",
5671:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
5673:../techpack/display/msm/sde/sde_encoder.c:3972:25: note: in expansion of macro ‘SDE_ERROR’
5674: 3972 |                         SDE_ERROR("invalid qsync settings %b\n",
5708:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
5710:../techpack/display/msm/sde/sde_core_perf.c:140:25: note: in expansion of macro ‘SDE_ERROR’
5711:  140 |                         SDE_ERROR("No BW, planes:%x dpms_mode:%d lpmode:%d\n",
5864:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
5866:../techpack/display/msm/sde/sde_plane.c:43:39: note: in expansion of macro ‘SDE_ERROR’
5867:   43 | #define SDE_ERROR_PLANE(pl, fmt, ...) SDE_ERROR("plane%d " fmt,\
5869:../techpack/display/msm/sde/sde_plane.c:628:33: note: in expansion of macro ‘SDE_ERROR_PLANE’
5870:  628 |                                 SDE_ERROR_PLANE(psde, "%ums timeout on %08X fd %d\n",
5883:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
5885:../techpack/display/msm/sde/sde_plane.c:43:39: note: in expansion of macro ‘SDE_ERROR’
5886:   43 | #define SDE_ERROR_PLANE(pl, fmt, ...) SDE_ERROR("plane%d " fmt,\
5888:../techpack/display/msm/sde/sde_plane.c:2588:25: note: in expansion of macro ‘SDE_ERROR_PLANE’
5889: 2588 |                         SDE_ERROR_PLANE(psde, "mode:%d fb:%d flag:0x%x rc:%d\n",
5989: 1128 |                 DRM_ERROR("invalid dma dspp check rc = %d\n");
5991:../include/drm/drm_print.h:311:17: note: in definition of macro ‘DRM_ERROR’
5995: 1128 |                 DRM_ERROR("invalid dma dspp check rc = %d\n");
6151:  834 |                 DRM_ERROR("invalid buffer size %d, max %d\n",
6153:../include/drm/drm_print.h:311:17: note: in definition of macro ‘DRM_ERROR’
6157:  834 |                 DRM_ERROR("invalid buffer size %d, max %d\n",
6168:  834 |                 DRM_ERROR("invalid buffer size %d, max %d\n",
6170:../include/drm/drm_print.h:311:17: note: in definition of macro ‘DRM_ERROR’
6174:  834 |                 DRM_ERROR("invalid buffer size %d, max %d\n",
6249:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
6251:../techpack/display/msm/sde/sde_hw_rc.c:863:17: note: in expansion of macro ‘SDE_ERROR’
6252:  863 |                 SDE_ERROR("invalid merge_mode, rc:%d\n");
6265:   82 | #define SDE_ERROR(fmt, ...) pr_err("[sde error]" fmt, ##__VA_ARGS__)
6267:../techpack/display/msm/sde/sde_hw_rc.c:944:17: note: in expansion of macro ‘SDE_ERROR’
6268:  944 |                 SDE_ERROR("invalid merge_mode, rc:%d\n");
6412:  309 |         drm_dev_printk(dev, KERN_ERR, "*ERROR* " fmt, ##__VA_ARGS__)
6414:../techpack/display/msm/dsi/dsi_defs.h:48:33: note: in expansion of macro ‘DRM_DEV_ERROR’
6415:   48 | #define DSI_ERR(fmt, ...)       DRM_DEV_ERROR(NULL, "[msm-dsi-error]: " fmt, \
6421:  309 |         drm_dev_printk(dev, KERN_ERR, "*ERROR* " fmt, ##__VA_ARGS__)
6423:../techpack/display/msm/dsi/dsi_defs.h:48:33: note: in expansion of macro ‘DRM_DEV_ERROR’
6424:   48 | #define DSI_ERR(fmt, ...)       DRM_DEV_ERROR(NULL, "[msm-dsi-error]: " fmt, \
6589:  309 |         drm_dev_printk(dev, KERN_ERR, "*ERROR* " fmt, ##__VA_ARGS__)
6591:../techpack/display/msm/dsi/dsi_defs.h:48:33: note: in expansion of macro ‘DRM_DEV_ERROR’
6592:   48 | #define DSI_ERR(fmt, ...)       DRM_DEV_ERROR(NULL, "[msm-dsi-error]: " fmt, \
7379: 1541 |                         "Error creating a generic IBI pool %d\n",
7389: 1541 |                         "Error creating a generic IBI pool %d\n",
7398: 1541 |                         "Error creating a generic IBI pool %d\n",
7410: 1541 |                         "Error creating a generic IBI pool %d\n",
14327:  884 |                         pr_err("Error in connecting battery");
16141:MAKE_EXIT=0
```

## Log tail
```text
      |                                                                               |
      |                                                                               int
  CC      lib/zstd/huf_compress.o
  CC      lib/zstd/compress.o
  CC      drivers/usb_dagu/pd/qpnp-pdphy.o
  AR      drivers/usb_dagu/pd/built-in.a
  CC      drivers/usb_dagu/phy/phy.o
  CC      drivers/usb_dagu/phy/of.o
  CC      drivers/usb_dagu/phy/phy-generic.o
  CC      drivers/usb_dagu/phy/phy-qcom-emu.o
  CC      drivers/usb_dagu/phy/phy-msm-ssusb-qmp.o
  CC      drivers/usb_dagu/phy/phy-msm-snps-hs.o
  AR      drivers/usb_dagu/phy/built-in.a
  CC      drivers/usb_dagu/storage/scsiglue.o
  CC      drivers/usb_dagu/storage/protocol.o
  CC      drivers/usb_dagu/storage/transport.o
  CC      lib/zstd/entropy_common.o
  CC      lib/zstd/fse_decompress.o
  CC      drivers/usb_dagu/storage/usb.o
  CC      lib/zstd/zstd_common.o
  CC      lib/zstd/huf_decompress.o
  CC      drivers/usb_dagu/storage/initializers.o
  CC      drivers/usb_dagu/storage/sierra_ms.o
  CC      lib/zstd/decompress.o
  CC      drivers/usb_dagu/storage/option_ms.o
  CC      drivers/usb_dagu/storage/usual-tables.o
  AR      drivers/usb_dagu/storage/built-in.a
  AR      drivers/usb_dagu/typec/altmodes/built-in.a
  AR      drivers/usb_dagu/typec/fusb302/built-in.a
  AR      drivers/usb_dagu/typec/mux/built-in.a
  CC      drivers/usb_dagu/typec/class.o
  AR      lib/zstd/built-in.a
  HOSTCC  lib/gen_crc32table
  GEN     lib/oid_registry_data.c
  CC      drivers/usb_dagu/typec/mux.o
  CC      lib/lockref.o
  CC      lib/bcd.o
  CC      lib/div64.o
  CC      lib/sort.o
  CC      drivers/usb_dagu/typec/bus.o
  CC      lib/parser.o
  CC      lib/debug_locks.o
  AR      drivers/usb_dagu/typec/built-in.a
  AR      drivers/usb_dagu/built-in.a
  CC      lib/random32.o
  AR      drivers/built-in.a
  AR      virt/lib/built-in.a
  AR      virt/built-in.a
  CC      lib/bust_spinlocks.o
  CC      lib/kasprintf.o
  DTC     arch/arm64/boot/dts/qcom/apq8016-sbc.dtb
  DTC     arch/arm64/boot/dts/qcom/apq8096-db820c.dtb
  DTC     arch/arm64/boot/dts/qcom/ipq8074-hk01.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8916-mtp.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8992-bullhead-rev-101.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8994-angler-rev-101.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8996-mtp.dtb
  CC      lib/bitmap.o
  DTC     arch/arm64/boot/dts/qcom/sdm845-mtp.dtb
  CC      lib/scatterlist.o
  CC      lib/gcd.o
  CC      lib/lcm.o
  CC      lib/list_sort.o
  CC      lib/uuid.o
  CC      lib/flex_array.o
  CC      lib/iov_iter.o
  CC      lib/clz_ctz.o
  CC      lib/bsearch.o
  CC      lib/find_bit.o
  CC      lib/llist.o
  CC      lib/memweight.o
  CC      lib/kfifo.o
  CC      lib/percpu-refcount.o
  CC      lib/rhashtable.o
  CC      lib/reciprocal_div.o
  CC      lib/once.o
  CC      lib/refcount.o
  CC      lib/usercopy.o
  CC      lib/errseq.o
  CC      lib/bucket_locks.o
  CC      lib/string_helpers.o
  CC      lib/hexdump.o
  CC      lib/kstrtox.o
  CC      lib/pci_iomap.o
  CC      lib/iomap_copy.o
  CC      lib/devres.o
  CC      lib/logic_pio.o
  CC      lib/hweight.o
  CC      lib/assoc_array.o
  CC      lib/list_debug.o
  CC      lib/bitrev.o
  CC      lib/rational.o
  CC      lib/crc-ccitt.o
  CC      lib/crc16.o
  CC      lib/libcrc32c.o
  CC      lib/crc8.o
  CC      lib/xxhash.o
  CC      lib/genalloc.o
  CC      lib/textsearch.o
  CC      lib/ts_kmp.o
  CC      lib/ts_bm.o
  CC      lib/ts_fsm.o
  CC      lib/percpu_counter.o
  CC      lib/audit.o
  CC      lib/compat_audit.o
  CC      lib/syscall.o
  CC      lib/dynamic_debug.o
  CC      lib/nlattr.o
  CC      lib/checksum.o
  CC      lib/cpu_rmap.o
  CC      lib/dynamic_queue_limits.o
  CC      lib/glob.o
  CC      lib/strncpy_from_user.o
  CC      lib/strnlen_user.o
  CC      lib/net_utils.o
  CC      lib/sg_pool.o
  CC      lib/asn1_decoder.o
  CC      lib/oid_registry.o
  CC      lib/sbitmap.o
  CC      lib/argv_split.o
  CC      lib/bug.o
  CC      lib/clz_tab.o
  CC      lib/cmdline.o
  CC      lib/cpumask.o
  CC      lib/ctype.o
  CC      lib/dec_and_lock.o
  CC      lib/decompress.o
  CC      lib/decompress_bunzip2.o
  CC      lib/decompress_inflate.o
  CC      lib/decompress_unlz4.o
  CC      lib/decompress_unlzma.o
  CC      lib/dump_stack.o
  CC      lib/earlycpio.o
  CC      lib/extable.o
  CC      lib/fdt.o
  CC      lib/fdt_empty_tree.o
  CC      lib/fdt_ro.o
  CC      lib/fdt_rw.o
  CC      lib/fdt_strerror.o
  CC      lib/fdt_sw.o
  CC      lib/fdt_wip.o
  CC      lib/flex_proportions.o
  CC      lib/idr.o
  CC      lib/int_sqrt.o
  CC      lib/ioremap.o
  CC      lib/irq_regs.o
  CC      lib/is_single_threaded.o
  CC      lib/klist.o
  CC      lib/kobject.o
  CC      lib/kobject_uevent.o
  CC      lib/nmi_backtrace.o
  CC      lib/nodemask.o
  CC      lib/plist.o
  CC      lib/radix-tree.o
  CC      lib/ratelimit.o
  CC      lib/rbtree.o
  CC      lib/seq_buf.o
  CC      lib/sha1.o
  CC      lib/show_mem.o
  CC      lib/siphash.o
  CC      lib/string.o
  CC      lib/timerqueue.o
  CC      lib/vsprintf.o
  CC      lib/win_minmax.o
  GEN     lib/crc32table.h
  CC      lib/crc32.o
  AR      lib/lib.a
  EXPORTS lib/lib-ksyms.o
  AR      lib/built-in.a
  GEN     .version
  CHK     include/generated/compile.h
  AR      built-in.a
  MODPOST vmlinux.o
aarch64-linux-gnu-ld: warning: -z norelro ignored
  KSYM    .tmp_kallsyms1.o
aarch64-linux-gnu-ld: warning: -z norelro ignored
  KSYM    .tmp_kallsyms2.o
  LD      vmlinux
aarch64-linux-gnu-ld: warning: -z norelro ignored
  SORTEX  vmlinux
  SYSMAP  System.map
  OBJCOPY arch/arm64/boot/Image
  Building modules, stage 2.
  MODPOST 7 modules
  CC      drivers/char/rdbg.mod.o
  CC      drivers/fragmention/fragmentize.mod.o
  CC      drivers/media/platform/msm/dvb/adapter/mpq-adapter.mod.o
  CC      drivers/media/platform/msm/dvb/demux/mpq-dmx-hw-plugin.mod.o
  CC      drivers/media/usb/gspca/gspca_main.mod.o
  CC      drivers/soc/qcom/llcc_perfmon.mod.o
  CC      drivers/video/backlight/lcd.mod.o
  LD [M]  drivers/char/rdbg.ko
  LD [M]  drivers/fragmention/fragmentize.ko
  LD [M]  drivers/media/platform/msm/dvb/adapter/mpq-adapter.ko
  LD [M]  drivers/media/platform/msm/dvb/demux/mpq-dmx-hw-plugin.ko
  LD [M]  drivers/media/usb/gspca/gspca_main.ko
  LD [M]  drivers/soc/qcom/llcc_perfmon.ko
  LD [M]  drivers/video/backlight/lcd.ko
make[1]: Leaving directory '/home/runner/work/pipa-kernel-build/pipa-kernel-build/kernel/out'
MAKE_EXIT=0
```

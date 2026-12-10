# run 48494431188

## millet apply log
```text
Applied patch to 'drivers/Kconfig' cleanly.
Applied patch to 'drivers/Makefile' cleanly.
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Falling back to direct application...
Applied patch to 'include/linux/sched.h' cleanly.
Applied patch to 'include/linux/sched/user.h' cleanly.
Falling back to direct application...
Applied patch to 'kernel/sched/Makefile' cleanly.
Applied patch to 'kernel/sched/core.c' cleanly.
Falling back to direct application...
Falling back to direct application...
```

## errors
```text
16774:MAKE_EXIT=0
```

## tail
```text
  CC      lib/sha1.o
  CC      lib/show_mem.o
  CC      lib/siphash.o
  CC      lib/string.o
  CC      lib/timerqueue.o
  CC      lib/vsprintf.o
  CC      drivers/usb_dagu/host/ehci-pci.o
  CC      drivers/usb_dagu/host/ehci-platform.o
  CC      drivers/usb_dagu/host/ohci-hcd.o
  CC      lib/win_minmax.o
  GEN     lib/crc32table.h
  AR      lib/lib.a
  CC      lib/crc32.o
  CC      drivers/usb_dagu/host/ohci-pci.o
  EXPORTS lib/lib-ksyms.o
  AR      lib/built-in.a
  CC      drivers/video/backlight/ktz8866.o
  CC      drivers/usb_dagu/host/ohci-platform.o
  CC      drivers/video/backlight/backlight.o
  CC      drivers/usb_dagu/host/xhci.o
  CC      drivers/video/backlight/generic_bl.o
  CC      drivers/video/backlight/qcom-spmi-wled.o
  CC [M]  drivers/video/backlight/lcd.o
  CC      drivers/usb_dagu/host/xhci-mem.o
  AR      drivers/video/backlight/built-in.a
  CC      drivers/video/fbdev/core/fb_cmdline.o
  CC      drivers/video/fbdev/core/fb_notify.o
  CC      drivers/video/fbdev/core/fbmem.o
  CC      drivers/usb_dagu/host/xhci-ext-caps.o
  CC      drivers/usb_dagu/host/xhci-ring.o
  CC      drivers/video/fbdev/core/fbmon.o
  CC      drivers/video/fbdev/core/fbcmap.o
  CC      drivers/usb_dagu/host/xhci-hub.o
  CC      drivers/video/fbdev/core/fbsysfs.o
  CC      drivers/video/fbdev/core/modedb.o
  CC      drivers/usb_dagu/host/xhci-dbg.o
  CC      drivers/usb_dagu/host/xhci-trace.o
  CC      drivers/video/fbdev/core/fbcvt.o
  CC      drivers/video/fbdev/core/cfbfillrect.o
  CC      drivers/video/fbdev/core/cfbcopyarea.o
  CC      drivers/usb_dagu/host/xhci-pci.o
  CC      drivers/video/fbdev/core/cfbimgblt.o
  CC      drivers/usb_dagu/host/xhci-plat.o
  AR      drivers/video/fbdev/core/built-in.a
  AR      drivers/video/fbdev/omap2/omapfb/displays/built-in.a
  AR      drivers/video/fbdev/omap2/omapfb/dss/built-in.a
  AR      drivers/video/fbdev/omap2/omapfb/built-in.a
  AR      drivers/video/fbdev/omap2/built-in.a
  CC      drivers/video/fbdev/amba-clcd.o
  AR      drivers/usb_dagu/host/built-in.a
  CC      drivers/usb_dagu/isp1760/isp1760-core.o
  CC      drivers/usb_dagu/isp1760/isp1760-if.o
  AR      drivers/video/fbdev/built-in.a
  CC      drivers/video/logo/logo.o
  CC      drivers/usb_dagu/isp1760/isp1760-hcd.o
  LOGO    drivers/video/logo/logo_linux_clut224.c
  LOGO    drivers/video/logo/logo_linux_mono.c
  LOGO    drivers/video/logo/logo_superh_mono.c
  LOGO    drivers/video/logo/clut_vga16.c
  LOGO    drivers/video/logo/logo_linux_vga16.c
  LOGO    drivers/video/logo/logo_superh_vga16.c
  LOGO    drivers/video/logo/logo_dec_clut224.c
  LOGO    drivers/video/logo/logo_mac_clut224.c
  LOGO    drivers/video/logo/logo_parisc_clut224.c
  LOGO    drivers/video/logo/logo_sgi_clut224.c
  LOGO    drivers/video/logo/logo_spe_clut224.c
  LOGO    drivers/video/logo/logo_sun_clut224.c
  LOGO    drivers/video/logo/logo_superh_clut224.c
  CC      drivers/video/logo/logo_linux_clut224.o
  AR      drivers/video/logo/built-in.a
  CC      drivers/video/hdmi.o
  CC      drivers/video/display_timing.o
  CC      drivers/video/videomode.o
  CC      drivers/video/of_display_timing.o
  AR      drivers/usb_dagu/isp1760/built-in.a
  CC      drivers/usb_dagu/misc/ehset.o
  CC      drivers/usb_dagu/misc/lvstest.o
  CC      drivers/video/of_videomode.o
  AR      drivers/video/built-in.a
  AR      virt/lib/built-in.a
  AR      virt/built-in.a
  CC      drivers/usb_dagu/pd/policy_engine_dagu.o
  CC      drivers/usb_dagu/misc/ssusb-redriver-nb7vpq904m.o
../drivers/usb_dagu/pd/policy_engine_dagu.c: In function ‘usbpd_mi_vdm_received_cb’:
../drivers/usb_dagu/pd/policy_engine_dagu.c:202:39: warning: format ‘%d’ expects a matching ‘int’ argument [-Wformat=]
  202 |         ipc_log_string(usbpd_ipc_log, "%s: %s: " fmt, dev_name(dev), __func__, \
      |                                       ^~~~~~~~~~
../drivers/usb_dagu/pd/policy_engine_dagu.c:5282:9: note: in expansion of macro ‘usbpd_dbg’
 5282 |         usbpd_dbg(&pd->dev, "hdlr->svid:0x%x, vdm_hdr:0x%x, num_vdos:%d, cmd:%d\n",
      |         ^~~~~~~~~
In file included from ../include/linux/printk.h:332,
                 from ../include/linux/kernel.h:13,
                 from ../include/linux/list.h:9,
                 from ../include/linux/wait.h:7,
                 from ../include/linux/completion.h:12,
                 from ../drivers/usb_dagu/pd/policy_engine_dagu.c:6:
../drivers/usb_dagu/pd/policy_engine_dagu.c:5282:29: warning: format ‘%d’ expects a matching ‘int’ argument [-Wformat=]
 5282 |         usbpd_dbg(&pd->dev, "hdlr->svid:0x%x, vdm_hdr:0x%x, num_vdos:%d, cmd:%d\n",
      |                             ^~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
../include/linux/dynamic_debug.h:135:53: note: in definition of macro ‘dynamic_dev_dbg’
  135 |                 __dynamic_dev_dbg(&descriptor, dev, fmt,        \
      |                                                     ^~~
../include/linux/device.h:1558:30: note: in expansion of macro ‘dev_fmt’
 1558 |         dynamic_dev_dbg(dev, dev_fmt(fmt), ##__VA_ARGS__)
      |                              ^~~~~~~
../drivers/usb_dagu/pd/policy_engine_dagu.c:204:9: note: in expansion of macro ‘dev_dbg’
  204 |         dev_dbg(dev, fmt, ##__VA_ARGS__); \
      |         ^~~~~~~
../drivers/usb_dagu/pd/policy_engine_dagu.c:5282:9: note: in expansion of macro ‘usbpd_dbg’
 5282 |         usbpd_dbg(&pd->dev, "hdlr->svid:0x%x, vdm_hdr:0x%x, num_vdos:%d, cmd:%d\n",
      |         ^~~~~~~~~
../drivers/usb_dagu/pd/policy_engine_dagu.c:5282:79: note: format string is defined here
 5282 |         usbpd_dbg(&pd->dev, "hdlr->svid:0x%x, vdm_hdr:0x%x, num_vdos:%d, cmd:%d\n",
      |                                                                              ~^
      |                                                                               |
      |                                                                               int
  AR      drivers/usb_dagu/misc/built-in.a
  DTC     arch/arm64/boot/dts/qcom/apq8016-sbc.dtb
  DTC     arch/arm64/boot/dts/qcom/apq8096-db820c.dtb
  DTC     arch/arm64/boot/dts/qcom/ipq8074-hk01.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8916-mtp.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8992-bullhead-rev-101.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8994-angler-rev-101.dtb
  DTC     arch/arm64/boot/dts/qcom/msm8996-mtp.dtb
  DTC     arch/arm64/boot/dts/qcom/sdm845-mtp.dtb
  CC      drivers/vservices/protocol/block/server.o
  CC      drivers/vservices/protocol/block/client.o
  AR      drivers/vservices/protocol/block/built-in.a
  CC      drivers/vservices/protocol/core/server.o
  CC      drivers/usb_dagu/pd/qpnp-pdphy.o
  CC      drivers/vservices/protocol/core/client.o
  AR      drivers/usb_dagu/pd/built-in.a
  CC      drivers/usb_dagu/phy/phy.o
  AR      drivers/vservices/protocol/core/built-in.a
  CC      drivers/vservices/protocol/serial/client.o
  CC      drivers/usb_dagu/phy/of.o
  CC      drivers/usb_dagu/phy/phy-generic.o
  CC      drivers/vservices/protocol/serial/server.o
  CC      drivers/usb_dagu/phy/phy-qcom-emu.o
  AR      drivers/vservices/protocol/serial/built-in.a
  AR      drivers/vservices/protocol/built-in.a
  CC      drivers/usb_dagu/phy/phy-msm-ssusb-qmp.o
  CC      drivers/vservices/transport/axon.o
  CC      drivers/usb_dagu/phy/phy-msm-snps-hs.o
  AR      drivers/usb_dagu/phy/built-in.a
  CC      drivers/usb_dagu/storage/scsiglue.o
  AR      drivers/vservices/transport/built-in.a
  CC      drivers/vservices/session.o
  CC      drivers/usb_dagu/storage/protocol.o
  CC      drivers/vservices/devio.o
  CC      drivers/usb_dagu/storage/transport.o
  CC      drivers/vservices/core_client.o
  CC      drivers/usb_dagu/storage/usb.o
  CC      drivers/vservices/core_server.o
  CC      drivers/usb_dagu/storage/initializers.o
  AR      drivers/vservices/built-in.a
  CC      drivers/usb_dagu/storage/sierra_ms.o
  AR      drivers/usb_dagu/typec/altmodes/built-in.a
  AR      drivers/usb_dagu/typec/fusb302/built-in.a
  AR      drivers/usb_dagu/typec/mux/built-in.a
  CC      drivers/usb_dagu/typec/class.o
  CC      drivers/usb_dagu/storage/option_ms.o
  CC      drivers/usb_dagu/typec/mux.o
  CC      drivers/usb_dagu/storage/usual-tables.o
  AR      drivers/usb_dagu/storage/built-in.a
  CC      drivers/usb_dagu/typec/bus.o
  AR      drivers/usb_dagu/typec/built-in.a
  AR      drivers/usb_dagu/built-in.a
  AR      drivers/built-in.a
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
make[1]: Leaving directory '/home/runner/work/pipa-kernel-build/pipa-kernel-build/k/out'
MAKE_EXIT=0
```

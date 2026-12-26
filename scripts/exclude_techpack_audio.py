#!/usr/bin/env python3
"""把 techpack/audio 从 vmlinux 内建列表里摘除（修「无声 / no backend DAIs」）。

背景（真机 pstore 实证，baseline 包）
------------------------------------
内核日志里 565 次：

    KONA LowLatency: ASoC: no backend DAIs enabled for KONA LowLatency
    TERT_MI2S_TX: ASoC: backend prepare failed -131
    msm_pcm_routing: ASoC: Failed to add route ...

外加 96 行模块加载失败：

    snd_event_dlkm: exports duplicate symbol snd_event_client_deregister (owned by kernel)
    q6_pdr_dlkm:    exports duplicate symbol audio_pdr_deregister (owned by kernel)
    wcd_core_dlkm:  exports duplicate symbol msm_cdc_disable_ondemand_supply
    swr_dlkm:       exports duplicate symbol __devm_regmap_init_swr
    cs35l41_dlkm:   exports duplicate symbol wm_adsp1_event

原因
----
本树 techpack/Kbuild 第 4 行：

    techpack-dirs := $(shell find $(srctree)/techpack -maxdepth 1 -mindepth 1 \
                        -type d -not -name ".*" -not -name "camera*")

会把 techpack/audio 也收进 obj-y（第 16 行 obj-${TECHPACK} += ...），
而 techpack/audio/Makefile 又 `include config/konaauto.conf`（全部 =y）并
`obj-y += soc/ dsp/ ipc/ asoc/` —— 于是整套音频驱动被编进 vmlinux。

但真机上音频是同功能的 /vendor/lib/modules/audio_*.ko（47 个，含
audio_snd_event.ko / audio_q6_pdr.ko / audio_bolero_cdc.ko / audio_wcd_core.ko / ...），
由 vendor 侧独立构建。两边同时导出同名符号 → module.c 的
verify_export_symbols() 判重复 → 这些 .ko 被 -ENOEXEC 拒载 → 音频子系统缺件 → 无声。

原厂 boot_a 内核实测不含 techpack/audio 内建符号（audio_pdr_register=0、
snd_event_client_register=0、bolero_register_macro=0），证实原厂就是模块化。

修法
----
在 techpack/Kbuild 的 techpack-dirs 那行 find 条件加 `-not -name "audio"`，
让 audio 目录不再进入 `obj-${TECHPACK}`。其余 techpack（camera / display /
video / data / stub）保持原样。

验证：techpack 内除 audio 自身外，没有任何代码 include audio 头文件或引用
audio 导出符号（已 grep 全树确认），摘除不会引发链接错误。

幂等：已改过就跳过。

用法：
  python3 exclude_techpack_audio.py <KERNEL_ROOT>          # 修复
  python3 exclude_techpack_audio.py <KERNEL_ROOT> --check  # 只检查
"""
from __future__ import annotations

import sys
from pathlib import Path

NEEDLE = (
    'techpack-dirs := $(shell find $(srctree)/techpack -maxdepth 1 -mindepth 1 '
    '-type d -not -name ".*" -not -name "camera*")'
)
FIXED = (
    'techpack-dirs := $(shell find $(srctree)/techpack -maxdepth 1 -mindepth 1 '
    '-type d -not -name ".*" -not -name "camera*" -not -name "audio")'
)

# 兜底：如果有人用别的写法引入 audio
AUDIO_OBJ = "obj-${TECHPACK} += stub/"


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1]).resolve()
    check = "--check" in sys.argv[2:]
    kb = root / "techpack" / "Kbuild"
    if not kb.is_file():
        print(f"[FAIL] 未找到 {kb}", file=sys.stderr)
        return 1
    t = kb.read_text(encoding="utf-8")
    if FIXED in t:
        print("[OK] techpack/Kbuild 已排除 audio（幂等跳过）")
        return 0
    if NEEDLE not in t:
        print("[FAIL] techpack/Kbuild 的 techpack-dirs 行与预期不符，树结构已变", file=sys.stderr)
        print(f"       期望包含: {NEEDLE}", file=sys.stderr)
        return 1
    if check:
        print("[FAIL] techpack/Kbuild 仍会把 audio 编进 vmlinux")
        return 1
    t = t.replace(NEEDLE, FIXED, 1)
    kb.write_text(t, encoding="utf-8")
    print("[OK] techpack/Kbuild 已排除 audio：不再 obj-y 编进 vmlinux")
    # 复核
    if FIXED not in kb.read_text(encoding="utf-8"):
        print("[FAIL] 补丁复核失败", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

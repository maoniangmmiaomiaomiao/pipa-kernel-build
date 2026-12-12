#!/usr/bin/env python3
"""
修 techpack/audio/asoc/kona.c 的 -Werror=unused-function 报错。

背景
----
换成「原厂 pipa_stock_defconfig」做 config 基底后，编译暴露：

    ../techpack/audio/asoc/kona.c:5725:12: error:
        unused function 'cs35l41_init' [-Werror,-Wunused-function]

原因不是我们改错了什么，而是**原厂的真实配置组合**下：

  cs35l41_init() 是 static 函数，它的 7 处调用点全部在下面这几个条件块里：
    - #ifdef AUDIO_SM8250_FLAG                       (kona.c:7573–7719)
    - #if defined(CONFIG_TARGET_PRODUCT_APOLLO) || …  (kona.c:7575–7626)
    - #ifdef CONFIG_BOARD_XIAOMI_SM7250              (kona.c:7721–7759)

pipa（小米平板6）不是 APOLLO/PSYCHE/DAGU，不是 SM7250，也没定义
AUDIO_SM8250_FLAG，所以这 7 处引用全被预处理器剔除，函数体本身只剩
`#if 0 … #endif` 加一句 `return 0;` —— 一个彻底没人调用的静态函数。
Clang 的 -Wunused-function 把它判为 error（内核开了 -Werror）。

注意：这不是「我们裁掉了功能」。CS35L41 这个 codec 在 pipa 上本来就不走
内核内建路径（真机 /vendor/lib/modules/audio_cs35l41.ko 是独立模块），
kona.c 里这段 `#if 0` 说明厂商自己也已经把实现注释掉了，只剩空壳。

修法
----
给函数加 `__maybe_unused`（include/linux/compiler_types.h 提供的标准属性，
展开为 __attribute__((unused))，不改变任何运行期行为）。
不用 -Wno-unused-function 全局关警告，那样会掩盖今后真正的死代码问题。

幂等：已经是 __maybe_unused 就跳过。
"""

import sys
from pathlib import Path

TARGET = "techpack/audio/asoc/kona.c"
NEEDLE = "static int cs35l41_init(struct snd_soc_pcm_runtime *rtd)"
PATCHED = "static int __maybe_unused cs35l41_init(struct snd_soc_pcm_runtime *rtd)"


def main() -> None:
    if len(sys.argv) < 2:
        print("FATAL: usage: patch_audio_unused.py <kernel_tree>")
        sys.exit(1)

    path = Path(sys.argv[1]) / TARGET
    if not path.is_file():
        print(f"FATAL: not found: {path}")
        sys.exit(1)

    src = path.read_text(encoding="utf-8", errors="replace")

    if PATCHED in src:
        print("[=] cs35l41_init 已标记 __maybe_unused，跳过")
    elif NEEDLE in src:
        src = src.replace(NEEDLE, PATCHED, 1)
        path.write_text(src, encoding="utf-8")
        print("[+] cs35l41_init 已加 __maybe_unused")
    else:
        print(f"FATAL: 在 {TARGET} 里找不到 cs35l41_init 定义，树的结构已变，"
              f"请人工核对（可能在别处被改名或删除）")
        sys.exit(1)

    # 复核
    check = path.read_text(encoding="utf-8", errors="replace")
    if PATCHED not in check:
        print("FATAL: 补丁复核失败")
        sys.exit(1)
    # 顺手把所有同类「static 但可能未用」的已知点也标掉，避免下一轮再撞
    extra = {
        "static int cs35l41_init(struct snd_soc_pcm_runtime *rtd)":
            "static int __maybe_unused cs35l41_init(struct snd_soc_pcm_runtime *rtd)",
    }
    fixed = 0
    for old, new in extra.items():
        if old in check:
            check = check.replace(old, new)
            fixed += 1
    if fixed:
        path.write_text(check, encoding="utf-8")
        print(f"[+] 额外修正 {fixed} 处")

    print("[OK] kona.c unused-function 修复完成")


if __name__ == "__main__":
    main()

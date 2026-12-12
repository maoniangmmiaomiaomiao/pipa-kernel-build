#!/usr/bin/env python3
"""
补 cam_mem_mgr_api.h 里缺失的 cam_mem_put_cpu_buf() 声明。

背景
----
编译在 techpack/camera 继续推进后停在：

    ../techpack/camera/drivers/cam_sensor_module/cam_eeprom/cam_eeprom_core.c:1102:5:
    error: implicit declaration of function 'cam_mem_put_cpu_buf'
    [-Werror,-Wimplicit-function-declaration]
    （同样 :1115 :1124 :1133）

排查结论
--------
- 定义存在且已导出：cam_mem_mgr.c:1097 `void cam_mem_put_cpu_buf(int32_t buf_handle)`
  ，:1148 `EXPORT_SYMBOL(cam_mem_put_cpu_buf);`
- 包含链完整：cam_eeprom_core.c → "cam_eeprom_core.h" → "cam_eeprom_dev.h"
  → <cam_mem_mgr.h> → "cam_mem_mgr_api.h"
- 缺口在 cam_mem_mgr_api.h：它声明了 cam_mem_get_cpu_buf()（:90），
  却漏了成对的 cam_mem_put_cpu_buf()。这是上游头文件的遗漏 ——
  get/put 是一对，只导出 get 的声明显然是笔误。

修法
----
在 cam_mem_get_cpu_buf 声明之后插入：

    void cam_mem_put_cpu_buf(int32_t buf_handle);

签名取自 cam_mem_mgr.c:1097 的真实定义，不是猜的。

幂等：已有声明则跳过。
"""

import sys
from pathlib import Path

TARGET = "techpack/camera/drivers/cam_req_mgr/cam_mem_mgr_api.h"

GET_DECL = """int cam_mem_get_cpu_buf(int32_t buf_handle, uintptr_t *vaddr_ptr,
\tsize_t *len);
"""

PUT_DECL = """
/**
 * @brief: This indicates end of CPU access.
 *         Releases the reference taken by cam_mem_get_cpu_buf().
 *
 * @buf_handle: Handle for the buffer
 */
void cam_mem_put_cpu_buf(int32_t buf_handle);
"""

DECL_ONLY = "void cam_mem_put_cpu_buf(int32_t buf_handle);"


def main() -> None:
    if len(sys.argv) < 2:
        print("FATAL: usage: patch_camera_missing_decl.py <kernel_tree>")
        sys.exit(1)

    path = Path(sys.argv[1]) / TARGET
    if not path.is_file():
        print(f"FATAL: not found: {path}")
        sys.exit(1)

    src = path.read_text(encoding="utf-8", errors="replace")

    if DECL_ONLY in src:
        print("[=] cam_mem_put_cpu_buf 声明已存在，跳过")
        return

    if GET_DECL not in src:
        print(f"FATAL: 在 {TARGET} 里找不到 cam_mem_get_cpu_buf 声明，"
              f"无法确定插入锚点，请人工核对")
        sys.exit(1)

    src = src.replace(GET_DECL, GET_DECL + PUT_DECL, 1)
    path.write_text(src, encoding="utf-8")

    check = path.read_text(encoding="utf-8", errors="replace")
    if DECL_ONLY not in check:
        print("FATAL: 补丁复核失败")
        sys.exit(1)

    print("[+] cam_mem_mgr_api.h 已补 cam_mem_put_cpu_buf 声明")
    print("[OK] 缺失声明修复完成")


if __name__ == "__main__":
    main()

#!/bin/bash
# pipa 内核 QEMU 启动验证 —— 抓到 printk 环形缓冲，检查内核与 Nova 是否初始化成功
# 用法: ./qemu_boot_check.sh /path/to/Image [RAM_MB]
# 原理: QEMU virt + cortex-a72(与原机同核) 跑内核，45s 后 dump 物理内存 0x40000000 起 32MB，
#       4.19 printk 缓冲是字典压缩格式，但静态串与首段明文可读，据此判断启动进度。
set -u
IMAGE="${1:?need Image path}"
RAM="${2:-512}"
OUT="/tmp/qboot"; rm -rf "$OUT"; mkdir -p "$OUT"
QMP="$OUT/qmp.sock"

qemu-system-aarch64 -M virt -cpu cortex-a72 -m "$RAM" -smp 1 \
  -kernel "$IMAGE" \
  -append "console=ttyAMA0 loglevel=8 ignore_loglevel" \
  -display none -serial none -no-reboot \
  -qmp unix:"$QMP",server,nowait > "$OUT/qemu.log" 2>&1 &
QPID=$!
echo "qemu pid=$QPID  ram=${RAM}MB"
sleep 45

python3 - "$QMP" "$OUT" <<'PY'
import socket, json, sys, re
qmp, out = sys.argv[1], sys.argv[2]
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(120)
s.connect(qmp); f = s.makefile("rwb")
rd = lambda: json.loads(f.readline()) if True else None
rd()  # greeting
f.write(json.dumps({"execute":"qmp_capabilities"}).encode()+b"\n"); f.flush(); rd()
f.write(json.dumps({"execute":"pmemsave",
    "arguments":{"val":0x40000000,"size":0x2000000,"filename":out+"/ram.bin"}}).encode()+b"\n"); f.flush()
print("pmemsave:", rd()); s.close()

d = open(out+"/ram.bin","rb").read()
idxs, i = [], 0
while True:
    i = d.find(b"Linux version 4.19.157", i)
    if i < 0: break
    idxs.append(i); i += 1
print(f"版本串 {len(idxs)} 处 -> {[hex(x) for x in idxs]}")
if not idxs:
    print("!! 未找到版本串 —— 内核可能根本没被加载"); sys.exit(2)
base = idxs[-1]
seg = d[max(0,base-0x400): min(len(d), base+0x1800000)]
lines = [f"{m.start():08x} {m.group().decode('utf-8','replace')}"
         for m in re.finditer(rb"[\x20-\x7e\n\t]{14,}", seg)]
open(out+"/boot_log.txt","w").write("\n".join(lines))
txt = "\n".join(lines)

checks = {
 "内核已加载":        "Linux version 4.19.157" in txt,
 "printk 已输出":     "Booting Linux on physical CPU" in txt,
 "内存管理初始化":    "On node 0 totalpages" in txt or "Memory:" in txt,
 "PSCI 探测":         "psci:" in txt,
 "Nova/KernelPatch":  "KP hook" in txt or "KernelPatch" in txt,
 "KP hook 成功":      "KP hook kernel_init rc: 0" in txt,
 "KP 符号解析":       "KP Symbol:" in txt,
 "KP syscall表":      "sys_call_table addr" in txt,
 "SUSFS 初始化":      "susfs is initialized" in txt,
 "SUSFS v2.3.0":      "v2.3.0" in txt,
}
print("\n════ 判定表 ════")
for k,v in checks.items(): print(f"  {'✓' if v else '✗'}  {k}")
ok = sum(checks.values())
print(f"\n通过 {ok}/{len(checks)}")
PY

kill -9 $QPID 2>/dev/null
echo "日志: $OUT/boot_log.txt"

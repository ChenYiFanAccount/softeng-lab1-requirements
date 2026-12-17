# S8 模糊测试（WSL + AFL++ 路线 A）

## 1. 路线与项目关系

实验四要求使用模糊测试工具（如 AFL++）寻找崩溃用例并复现。自研项目
`exp4/project` 为 Python 3.12 + Tkinter + SQLite 应用，当前 WSL 路线中的
AFL++ 使用 GCC 插件对原生 C/C++ 二进制插桩，不能直接插桩该 Python 项目。

按 D5 路线 A（WSL + AFL++ 对小型 C 目标）执行；WSL 可用性已经用一条命令验证。
本目录中的 `target/booking_parse.c` 是**独立的、刻意保留缺陷的小型 C 模糊测试目标**
（不是 `exp4/project` 的生产代码，也不是自研项目的模块），用于演示 AFL++ 的
插桩、崩溃发现和复现流程。它的输入语法 `room=...&nights=...` 模仿酒店预订查询
参数，属于从自研项目业务语义抽象出的最小解析器；本阶段**不修改** `exp4/project`
中的任何业务代码，也不把该 C 目标的缺陷计入 S10 的项目缺陷台账。

## 2. 目录内容

| 路径 | 说明 |
| --- | --- |
| `target/booking_parse.c` | 小型 C 目标源码；`room=` 值写入 `room_no[4]` 前未校验长度（CWE-120/CWE-121） |
| `target/booking_parse` | 用 AFL++ `afl-gcc-fast` + AddressSanitizer 编译的 Linux 可执行文件 |
| `seeds/room_101.txt` | 种子输入 `room=101&nights=2` |
| `seeds/room_999.txt` | 种子输入 `room=999&nights=1` |
| `crashes/crash_001.bin` | AFL++ 保存的崩溃输入 1（14 字节） |
| `crashes/crash_002.bin` | AFL++ 保存的崩溃输入 2（25 字节） |

WSL/AFL++ 安装、构建、扫描和复现的原始证据位于
`exp4/evidence/S8_fuzz/`；详细报告见 `S8_fuzz_report.md`。

## 3. 环境与版本

- WSL：Ubuntu 24.04.4 LTS（Linux 6.6.87.2-microsoft-standard-WSL2 x86_64）。
- 编译器：GCC 13.3.0（GCC 插件模式 `afl-gcc-fast`）。
- AFL++：5.03c，由源码构建于 `/root/afl-build/AFLplusplus-5.03c`。
- AddressSanitizer：`libasan8`，编译参数包含 `-fsanitize=address -g -O1`。

## 4. 构建目标

```bash
cd /root/afl-build/AFLplusplus-5.03c
export AFL_PATH=/root/afl-build/AFLplusplus-5.03c
export AFL_CC=gcc
export AFL_USE_ASAN=1
./afl-gcc-fast -O1 -g -fno-omit-frame-pointer -fstack-protector-all \
  -fsanitize=address \
  /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse.c \
  -o /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
```

构建证据：`exp4/evidence/S8_fuzz/s8_compile_raw.txt` / `s8_compile_meta.json`。

## 5. 运行模糊测试

```bash
export AFL_PATH=/root/afl-build/AFLplusplus-5.03c
export AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES=1
export AFL_SKIP_CPUFREQ=1
export AFL_NO_AFFINITY=1
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0

/root/afl-build/AFLplusplus-5.03c/afl-fuzz \
  -i /mnt/d/NJU/softengineering/exp4/test/fuzz/seeds \
  -o /root/afl-out-s8-run2 \
  -V 30 -z -m none -t 5000 -- \
  /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
```

运行 30 秒得到：`execs_done=445`、`execs_per_sec=14.71`、`corpus_count=7`、
`saved_crashes=2`、`saved_hangs=0`、`edges_found=17`、`bitmap_cvg=0.03%`。
原始统计见 `exp4/evidence/S8_fuzz/afl_run2/fuzzer_stats.txt`。

第一次使用 `-t 1000` 的 30 秒运行把 ASan 中止慢于阈值的输入记为 `hangs`
（4 个，0 个 `crashes`）；对 4 个输入单独复现都得到 AddressSanitizer
`stack-buffer-overflow` 且退出码 134。放宽为 `-t 5000` 重跑后 AFL++ 正确记录
2 个 `crashes`；两次运行的原始输出均保留。

## 6. 复现崩溃

```bash
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse \
  < /mnt/d/NJU/softengineering/exp4/test/fuzz/crashes/crash_001.bin
```

- `crash_001.bin`：`room=101hts=2\n`，ASan 报告 `stack-buffer-overflow`，
  `WRITE of size 9`，溢出位置 `booking_parse.c:33` 的 `room_no`，退出码 134。
- `crash_002.bin`：25 字节（含非 ASCII 变异字节），ASan 报告
  `stack-buffer-overflow`，`WRITE of size 13`，同样落在 `booking_parse.c:33`，
  退出码 134。

完整复现命令与输出见 `exp4/evidence/S8_fuzz/s8_reproduce_raw.txt`。

## 7. 崩溃文件哈希

| 文件 | SHA256 |
| --- | --- |
| `crashes/crash_001.bin` | `17344c1c00cc40bcbdd6f51f2a7e78ae64ebaf4db679ff96b63e31137974c220` |
| `crashes/crash_002.bin` | `c46cb756179ef79e56d4c73f92c6f779a14d60957e20e8611a0ac0b9c576593e` |
| `target/booking_parse.c` | `3305c78553d10fa5b6bfd5d1ddfa100179dbb9ebde3f669e614e91726e0756df` |
| `target/booking_parse` | `de8c2b4e7eaf898a841ee03f5cb3c260ad69fa7a6300a97a7a9d248d2832f40a` |

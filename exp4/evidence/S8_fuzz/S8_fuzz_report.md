# S8 模糊测试报告

日期：2026-12-17  
阶段：S8（第 1 轮）  
执行角色：执行者  
状态：待豆包评审（**未进入 S9**）

## 1. 目标与路线判定

按 D5/R16 的要求，S8 必须按路线 A→B→C 顺序验证：

1. **路线 A（WSL + AFL++ 对小型 C 目标）**：S8 开头先用一条命令验证 WSL 可用性并留证。
2. 路线 B（Atheris 离线安装）与路线 C（按实验说明选择其他项目）仅在路线 A 不可用时才启动。

### 1.1 WSL 可用性（S8 第一条环境命令）

执行脚本 `exp4/evidence/S8_fuzz/check_wsl.py`（基础 Python 3.12.6，仅用一条命令
`wsl.exe -l -v`）得到：

```text
  NAME            STATE           VERSION
* Ubuntu          Stopped         2
  docker-desktop  Stopped         2
```

退出码 0。证据：`wsl_check_raw.txt`、`wsl_check_stdout.bin`、
`wsl_check_stderr.bin`、`wsl_check_meta.json`。

结论：**WSL 可用，采用路线 A**；未启动路线 B/C，也没有用 Hypothesis 等属性测试
顶替模糊测试。

### 1.2 与自研项目的关系（A5）

自研项目 `exp4/project` 是 Python 3.12 + Tkinter + SQLite 应用；当前 WSL 路线中的
AFL++ 使用 GCC 插件对原生 C/C++ 程序插桩，不能直接对 Python 项目进行同样的编译期
插桩。因此路线 A 按 D5 明确规定，对一个小型 C 目标进行 AFL++ 模糊测试。

`exp4/test/fuzz/target/booking_parse.c` 是**独立的小型 C 模糊测试目标**，不是
`exp4/project` 的生产代码；其输入格式 `room=...&nights=...` 从酒店预订查询参数
（房号/入住晚数）抽象而来，用于完整演示「AFL++ 插桩 → 模糊变异 → 保存崩溃 →
AddressSanitizer 复现」流程。它不参与项目业务运行，也不计入 S10 的项目缺陷台账；
本阶段没有修改 `exp4/project` 的任何业务代码。

## 2. 环境、版本与安装证据

### 2.1 WSL 与编译工具

- 发行版：Ubuntu 24.04.4 LTS，内核 `6.6.87.2-microsoft-standard-WSL2`，`x86_64`。
- GCC：`/usr/bin/gcc` 13.3.0；`python3`：`/usr/bin/python3` 3.12.3。
- 初始状态：WSL 内没有 `afl-fuzz`，也没有 `clang`。
- 证据：`wsl_toolchain_raw.txt`、`wsl_toolchain_meta.json`。

### 2.2 权限与安装尝试

- 默认用户 `ubuntu`（uid 1000）执行 `sudo -n true` 需要密码（`sudo: a password is required`），
  因此安装与构建使用 `wsl.exe -d Ubuntu -u root` 下的 root shell。
- WSL 内 `apt-get install -y afl++` 失败：`Could not connect to archive.ubuntu.com:80`
  等连接超时错误（WSL 网络受限），证据 `apt_install_afl_raw.txt` / `_meta.json`。
- 依赖的 GCC 插件头来自 Tsinghua 镜像 deb，已下载并存于
  `exp4/evidence/S8_fuzz/debs/`：`gcc-13-plugin-dev_13.3.0-6ubuntu2%7e24.04.1_amd64.deb`、
  `libgmp-dev`、`libmpfr-dev`、`libmpc-dev`、`libgmpxx4ldbl`。
- 以 `dpkg -i` 安装（首轮缺 `libgmpxx4ldbl` 导致配置未完成，补装后
  `dpkg --configure -a` 退出码 0）；证据 `dpkg_gcc_plugin_raw.txt`、
  `dpkg_gcc_plugin_fix_raw.txt`。

### 2.3 AFL++ 源码与构建

- 源码来源：`https://codeload.github.com/AFLplusplus/AFLplusplus/tar.gz/refs/tags/v5.03c`
  （GitHub API 查询最新 tag 为 `v5.03c`；直连 github.com 超时，改走 codeload 成功）。
- 下载文件：`exp4/evidence/S8_fuzz/aflplusplus-5.03c.tar.gz`，3,461,864 字节，
  SHA256 `07f089e8591209862898c770a569d8e2b74b459fe967db323fc6a3924dcc82b5`。
- 在 WSL `/root/afl-build/AFLplusplus-5.03c` 解压构建：
  - 第一次 `make -j2 all` 退出码 2：`[-] PROGRAM ABORT : no compiler mode available`、
    `Oops, can't find gcc header files`；证据 `afl_build_raw.txt`。
  - 安装插件头后重新 `make -j2 all` 退出码 0，成功产出 `afl-fuzz`、`afl-gcc-fast`、
    `afl-gcc-pass.so`、`afl-showmap`、`afl-tmin` 等；LLVM 模式因无 clang 未构建，
    GCC 插件模式满足路线 A。证据 `afl_build2_raw.txt`、`afl_build2_meta.json`。
- 工具版本核对：`afl-fuzz -h` 首行显示 `afl-fuzz++5.03c`；`fuzzer_stats` 中
  `afl_version : ++5.03c`。

## 3. 被模糊测试目标与种子

### 3.1 目标源码

`exp4/test/fuzz/target/booking_parse.c`（SHA256
`3305c78553d10fa5b6bfd5d1ddfa100179dbb9ebde3f669e614e91726e0756df`）：

- 从标准输入读取一行（最大 127 字节）；
- 查找 `room=`，复制到中间 `char value[64]`，直到 `&`、换行或 NUL；
- **缺陷**：随后执行
  ```c
  char room_no[4];
  strcpy(room_no, value);
  ```
  未检查 `value` 长度，长度 4 及以上即造成栈缓冲区溢出（CWE-120/CWE-121）；
- 查找 `nights=`，用 `atoi` 解析并打印。

### 3.2 种子

`exp4/test/fuzz/seeds/room_101.txt`：

```text
room=101&nights=2
```

`exp4/test/fuzz/seeds/room_999.txt`：

```text
room=999&nights=1
```

两个种子对目标的正常输入均不会溢出（`value` 长度为 3 时连同 NUL 恰好 4 字节），
对应正常退出码 0。

## 4. 编译与目标冒烟

编译命令（WSL root）：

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

编译退出码 0，产物 `exp4/test/fuzz/target/booking_parse`（557152 字节，可执行），
SHA256 `de8c2b4e7eaf898a841ee03f5cb3c260ad69fa7a6300a97a7a9d248d2832f40a`。
证据：`s8_compile_raw.txt`、`s8_compile_meta.json`。

冒烟脚本 `s8_smoke.sh`（证据 `s8_target_smoke_raw.txt`）：

- `room=101&nights=2` → stdout `room=101` / `nights=2`，退出码 0；
- 手工构造 `room=12345&nights=2` → 退出码 134，ASan
  `stack-buffer-overflow`，`WRITE of size 6`，溢出变量 `room_no`（`booking_parse.c:33`）。

## 5. AFL++ 运行记录

环境变量：`AFL_PATH=/root/afl-build/AFLplusplus-5.03c`、
`AFL_I_DONT_CARE_ABOUT_MISSING_CRASHES=1`（core_pattern 提示）、
`AFL_SKIP_CPUFREQ=1`、`AFL_NO_AFFINITY=1`、
`ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0`。  
目标为 ASan 二进制，使用 `-m none` 避免内存上限误杀。

### 5.1 第一次运行（预实验，`-t 1000`）

命令：

```bash
/root/afl-build/AFLplusplus-5.03c/afl-fuzz \
  -i /mnt/d/NJU/softengineering/exp4/test/fuzz/seeds \
  -o /root/afl-out-s8 -V 30 -d -m none -t 1000 -- \
  /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
```

结果（`s8_afl_run_raw.txt`、`afl_run1/fuzzer_stats`）：

- 运行 30 秒，`execs_done=503`、`execs_per_sec=16.60`、`corpus_count=7`；
- `saved_crashes=0`、`saved_hangs=4`、`total_tmout=30`；
- 4 个 hang 输入被复制为 `afl_run1/hangs/hang_001.bin`～`hang_004.bin`。

在 shell 中单独回放这 4 个 hang 输入，均得到 AddressSanitizer
`stack-buffer-overflow`、退出码 134（`s8_inspect_hangs_raw.txt`）。说明第一次运行的
1000 ms 执行时限使 ASan 中止路径被 AFL++ 记为 hang；放宽时限后重新运行以取得
标准的 crash 记录。

### 5.2 正式运行（`-t 5000`）

命令：

```bash
/root/afl-build/AFLplusplus-5.03c/afl-fuzz \
  -i /mnt/d/NJU/softengineering/exp4/test/fuzz/seeds \
  -o /root/afl-out-s8-run2 -V 30 -z -m none -t 5000 -- \
  /mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse
```

结果（`s8_afl_run2_raw.txt`、`afl_run2/fuzzer_stats.txt`）：

| 指标 | 数值 |
| --- | --- |
| 运行时长 | 30 秒 |
| 执行次数 `execs_done` | 445 |
| 速度 `execs_per_sec` | 14.71 |
| 语料数量 `corpus_count` | 7 |
| 新发现语料 `corpus_found` | 5 |
| 崩溃 `saved_crashes` | **2** |
| 超时 `saved_hangs` | 0 |
| 边覆盖 `edges_found / total_edges` | 17 / 65536（bitmap_cvg 0.03%） |
| 稳定性 | 100% |
| 单次执行时限 `exec_timeout` | 5000 ms |

证据：`s8_afl_run2_raw.txt`、`s8_afl_run2_meta.json`、
`afl_run2/fuzzer_stats.txt`、`afl_run2/plot_data.txt`。

## 6. 崩溃输入与复现

AFL++ 正式运行保存的 2 个崩溃输入已复制到 `exp4/test/fuzz/crashes/`：

| 序号 | 文件名 | 字节数 | SHA256 | AFL 原始名称 |
| --- | --- | --- | --- | --- |
| 1 | `crash_001.bin` | 14 | `17344c1c00cc40bcbdd6f51f2a7e78ae64ebaf4db679ff96b63e31137974c220` | `id:000000,sig:06,src:000000,time:2034,execs:14,op:trim,rep:0` |
| 2 | `crash_002.bin` | 25 | `c46cb756179ef79e56d4c73f92c6f779a14d60957e20e8611a0ac0b9c576593e` | `id:000001,sig:06,src:000000,time:4154,execs:27,op:havoc,rep:5` |

复现脚本 `s8_reproduce.sh`（证据 `s8_reproduce_raw.txt`）对两个文件分别执行：

```bash
export ASAN_OPTIONS=abort_on_error=1:symbolize=0:detect_leaks=0
/mnt/d/NJU/softengineering/exp4/test/fuzz/target/booking_parse \
  < /mnt/d/NJU/softengineering/exp4/test/fuzz/crashes/crash_001.bin
```

复现结果：

- **crash_001.bin**：输入为 `room=101hts=2\n`（`room=` 后没有 `&`，解析器把
  `101hts=2` 作为 8 字符房号复制进 `room_no[4]`）。AddressSanitizer 报告
  `stack-buffer-overflow`、`WRITE of size 9`，溢出对象为 `room_no`（源码第 33 行），
  退出码 **134**。
- **crash_002.bin**：25 字节变异输入（含非 ASCII 字节；十六进制见复现 raw），
  AddressSanitizer 报告 `stack-buffer-overflow`、`WRITE of size 13`，同样落在
  `room_no`（源码第 33 行），退出码 **134**。

两条均为目标 C 程序的真实内存安全缺陷复现，不是项目业务缺陷，不纳入 S10 的
项目缺陷修复台账；S10 的修复对象仍是 S1 在 `exp4/project` 中植入的 BUG-01～BUG-06。

## 7. 边界与自检

- S8 只新增 `exp4/test/fuzz/` 与 `exp4/evidence/S8_fuzz/` 下的文件，以及
  `exp4/项目阶段指导.md` 的 S8 记录；没有修改 `exp4/project` 业务代码。
- 边界脚本：`exp4/evidence/S8_fuzz/S8_boundary_check.py`；
  输出 `S8_boundary_check_raw.txt`（含 app manifest、project 文件数、残留、git 状态）。
- app manifest 仍为 59 文件 / 7454 行 / 288422 字节，mismatch 0，`manifest_ok=True`；
  project 文件数应保持 S7 结束时的 110（S8 未向 project 添加测试文件）。
- `git status --short -- exp1 exp2 exp3` 应为空，`git diff --stat` 应为空；
  预期 git status 只有 `?? exp4/`、`?? homework/`。
- S8 证据与测试目录文件哈希清单：`exp4/evidence/S8_fuzz/S8_files_sha256.txt`。

## 8. 结论与待评审问题

- D5 路线 A 验证通过：WSL 可用，AFL++ 5.03c GCC 插件模式在 WSL 成功构建；
- 以独立小型 C 目标完成 30 秒 AFL++ 正式运行，得到 2 个可稳定复现的 ASan
  栈缓冲区溢出崩溃输入；
- 所有安装、构建、运行、崩溃复现原始输出均保存在 `exp4/evidence/S8_fuzz/`；
- 与自研 Python 项目的关系及 A5 已在第 1.2 节说明；未修改业务代码。

待豆包评审：S8 路线 A 的证据链、C 目标与自研项目关系说明、两次运行
（`-t 1000` hang 归类与 `-t 5000` 正式 crash）的处理方式；请求确认 S8 通过并授权 S9。
**S9 尚未开始。**

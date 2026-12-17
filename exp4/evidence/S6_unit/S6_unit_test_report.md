# S6 单元测试与覆盖率分析记录

- 阶段：S6（单元测试与覆盖率分析）
- 日期：2026-12-17
- 执行角色：执行者（等待豆包评审）
- 本阶段只新增测试代码；未修改 `exp4/project/app` 任何业务代码。

## 1. 选定子功能与边界

- **子功能**：`exp4/project/app/ui/format.py` 的展示格式化子功能（10 个纯函数：`money`、`permille`、`day_text`、`moment_text`、`status_text`、`event_text`、`role_text`、`audit_status_text`、`account_status_text`、`holiday_status_text`）。
- **选择理由**：该模块负责整数分/千分比展示、日期/时刻格式化和 6 类枚举码转中文；分支和边界密集，全部为纯字符串转换，无 Tkinter 事件循环、无数据库依赖，适合快速、可重复地用单元测试达到覆盖率目标。
- **覆盖前基线**：S0 覆盖率报告显示 `app/ui/format.py` 为 **55 statements / 55 missed / 0%**。
- **范围与边界**：只测试上述 10 个函数的输入/期望输出和未知码回退行为；**不测试** GUI 布局/事件循环、数据库、金额或价格业务计算（`format.py` 本身只做字符串化）。测试文件不依赖第三方库。

## 2. 环境与解释器

- 操作系统：Windows-11-10.0.26300-SP0
- 单元测试解释器（基础解释器）：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe`，Python 3.12.6
- 覆盖率解释器（按 R12 说明，coverage 在 exp3/.venv 中）：`D:\NJU\softengineering\exp3\.venv\Scripts\python.exe`，Python 3.12.6；`coverage.py 7.17.5 with C extension`
- 工作目录：`D:\NJU\softengineering\exp4\project`
- 环境变量：`PYTHONDONTWRITEBYTECODE=1`、`PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1`；coverage 数据文件通过 `COVERAGE_FILE` 直接指向 `exp4/evidence/S6_unit/.coverage`（不落在项目目录）；`TMP/TEMP/TMPDIR` 指向 `exp4/evidence/S6_unit/tmp`，运行结束后删除。
- 证据采集脚本：`exp4/evidence/S6_unit/run_s6.py`；运行元数据：`exp4/evidence/S6_unit/S6_run_meta.json`。

## 3. 命令与原始结果

1. 新增用例定向运行（基础解释器）：
   `C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest discover -s tests -t tests -p test_format_display.py -v`
   → `Ran 26 tests in 0.001s` / `OK` / exit=0（`S6_focused_unittest_raw.txt`）。
2. 全量测试（基础解释器）：
   `C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest discover -s tests -t tests -v`
   → `Ran 178 tests in 3.868s` / `OK` / exit=0（`S6_unittest_raw.txt`）。
3. 覆盖率采集（exp3/.venv 解释器）：
   `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe -m coverage run --source=app -m unittest discover -s tests -t tests`
   → `Ran 178 tests in 4.046s` / `OK` / exit=0（`S6_coverage_run_raw.txt`）。
4. 覆盖率报告：
   `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe -m coverage report -m`
   → `app\ui\format.py 55 0 100%`；全项目 `TOTAL 3090 1546 50%`（未舍入 49.9676%）（`S6_coverage_report_raw.txt`）。
5. 子功能定向覆盖率：
   `... -m coverage report -m --include=app/ui/format.py`
   → `app\ui\format.py 55 0 100%`（`S6_coverage_format_raw.txt`）。
6. 机器可读覆盖率：`... -m coverage json -o ...\S6_coverage.json` → `S6_coverage.json` 中该文件 `num_statements=55`、`covered_lines=55`、`missing_lines=[]`、`percent_covered=100.0`。

## 4. 测试结果表

测试文件：`exp4/project/tests/test_format_display.py`（26 个 test 方法，共 26 个用例编号；其中枚举码用例用 `subTest` 覆盖全部合法码）。实际输出均与预期一致，全部通过。

| 编号 | 用例 | 输入 | 预期输出 | 实际输出 | 结果 |
|---|---|---|---|---|---|
| T01 | `test_未配价返回占位符` | `money(None)` | `—` | `—` | 通过 |
| T02 | `test_零金额保留两位小数` | `money(0)` | `¥0.00` | `¥0.00` | 通过 |
| T03 | `test_整元金额补足两位小数` | `money(12300)` | `¥123.00` | `¥123.00` | 通过 |
| T04 | `test_仅角分金额补足两位小数` | `money(5)` | `¥0.05` | `¥0.05` | 通过 |
| T05 | `test_负金额符号在货币符号之前` | `money(-12345)` | `-¥123.45` | `-¥123.45` | 通过 |
| T06 | `test_整千分比显示一位小数` | `permille(1250)` | `125.0%` | `125.0%` | 通过 |
| T07 | `test_不足一个百分点` | `permille(5)` | `0.5%` | `0.5%` | 通过 |
| T08 | `test_零千分比` | `permille(0)` | `0.0%` | `0.0%` | 通过 |
| T09 | `test_负千分比` | `permille(-5)` | `-0.5%` | `-0.5%` | 通过 |
| T10 | `test_空日期返回占位符` | `day_text(None)` | `—` | `—` | 通过 |
| T11 | `test_纯日期按ISO格式显示` | `day_text(date(2026,12,17))` | `2026-12-17` | `2026-12-17` | 通过 |
| T12 | `test_日期时间只取日期部分` | `day_text(datetime(2026,12,17,23,59,59))` | `2026-12-17` | `2026-12-17` | 通过 |
| T13 | `test_空时刻返回占位符` | `moment_text(None)` | `—` | `—` | 通过 |
| T14 | `test_本地时刻显示到分钟` | `moment_text(datetime(2026,12,17,8,5,59))` | `2026-12-17 08:05` | `2026-12-17 08:05` | 通过 |
| T15 | `test_订单各状态码转中文` | PENDING/CONFIRMED/CHECKED_IN/CHECKED_OUT/CANCELLED/NO_SHOW | 待确认/已确认/已入住/已退房/已取消/未入住 | 与预期一致 | 通过 |
| T16 | `test_未知订单状态码原样返回` | `status_text("LEGACY")` | `LEGACY` | `LEGACY` | 通过 |
| T17 | `test_订单各事件码转中文` | CONFIRM/REJECT/TIMEOUT/CHECK_IN/AUTO_CHECK_IN/CANCEL/NO_SHOW/CHECK_OUT | 酒店确认/酒店拒单/超时未确认（系统）/办理入住/系统次日默认置为已入住/取消订单/标记未入住/办理退房 | 与预期一致 | 通过 |
| T18 | `test_未知订单事件码原样返回` | `event_text("CREATE")` | `CREATE` | `CREATE` | 通过 |
| T19 | `test_操作者角色转中文` | CUSTOMER/HOTEL_STAFF/PLATFORM_ADMIN/SYSTEM | 顾客/酒店工作人员/平台管理员/系统 | 与预期一致 | 通过 |
| T20 | `test_未知角色码原样返回` | `role_text("GUEST")` | `GUEST` | `GUEST` | 通过 |
| T21 | `test_酒店审核状态转中文` | PENDING/APPROVED/REJECTED | 待审核/已通过/已驳回 | 与预期一致 | 通过 |
| T22 | `test_未知酒店审核状态码原样返回` | `audit_status_text("UNKNOWN")` | `UNKNOWN` | `UNKNOWN` | 通过 |
| T23 | `test_账号状态转中文` | ACTIVE/DISABLED | 正常/停用 | 与预期一致 | 通过 |
| T24 | `test_未知账号状态码原样返回` | `account_status_text("FROZEN")` | `FROZEN` | `FROZEN` | 通过 |
| T25 | `test_节假日状态转中文` | ENABLED/DISABLED | 启用/停用 | 与预期一致 | 通过 |
| T26 | `test_未知节假日状态码原样返回` | `holiday_status_text("PAUSED")` | `PAUSED` | `PAUSED` | 通过 |

## 5. 覆盖率结论

- 被测子功能 `app/ui/format.py`：**55/55 statements，100%（missing 0）**，超过 ≥80% 目标。
- 新增测试：**26 个 test 方法（T01–T26）**，超过 ≥10 条目标；子功能与用例数**双达标**。
- 全量测试：**178 条全部通过**（原基线 152 条 + 新增 26 条），无失败、无错误。
- 全项目覆盖率：`TOTAL 3090 statements / 1546 missed / 50%`（未舍入约 49.97%）；S0 基线为 3070/1588/48%（该基线在 S1 植入前）。
- 新增测试是否捕获植入缺陷：**否**。新增用例只覆盖 `app/ui/format.py`，该模块不含 BUG-01~06 植入缺陷；26 条全部通过，未通过测试不存在。本阶段未改动任何业务代码，保留 S10 的修复素材。

## 6. 边界与证据自检

- 边界检查原始输出：`exp4/evidence/S6_unit/S6_boundary_check_raw.txt`
  - `exp4/project` 文件数：109（S5 基线 108 + 1 个新增测试文件）；
  - 新测试文件：`exp4/project/tests/test_format_display.py`，5705 字节，SHA256 `823f66690d4835c4ddd6d5346e409190bfe03ced3a5a6c8352964f2dc8510887`；
  - `project/.coverage` 不存在；`project/__pycache__` 目录数为 0；临时/DB 残留数为 0；
  - `.coverage` 位于 `exp4/evidence/S6_unit/.coverage`（69632 字节）；
  - `git status --short -- exp1 exp2 exp3` 为空；`git diff --stat` 为空；`git status --short` 显示 `?? exp4/`、`?? homework/`；
  - `exp4/project/app` 未被修改：`S3_llm/S3_manifest_verify.py` 复核 59/59 文件、7454 行、288422 字节、mismatch 0、`manifest_ok=True`（`S6_manifest_verify_raw.txt`）。
- 证据文件（`exp4/evidence/S6_unit/`）：
  `run_s6.py`、`S6_driver_console.txt`、`S6_focused_unittest_raw.txt`、`S6_unittest_raw.txt`、`S6_coverage_run_raw.txt`、`S6_coverage_report_raw.txt`、`S6_coverage_format_raw.txt`、`S6_coverage_json_raw.txt`、`S6_coverage_version_raw.txt`、`S6_coverage.json`、`.coverage`、`S6_run_meta.json`、`S6_boundary_check_raw.txt`、`S6_manifest_verify_raw.txt`、`S6_final_git_status_raw.txt`、`S6_files_sha256.txt`。
- 最终边界复查（`S6_final_git_status_raw.txt`）：`git status --short -- exp1 exp2 exp3` 为空、`git diff --stat` 为空、`exp4/project` 文件数 109；指导文件 6.1 表 S6 已置「待评审/1」。
- 交付副本（`exp4/test/unit/`）：`test_format_display.py`、`S6_unit_test_report.md`、`S6_coverage_report.txt`、`S6_coverage_format.txt`、`README.md`。

## 7. 待评审问题

1. 本次选定子功能为 `app/ui/format.py`（纯展示格式化，基线 0%），请确认该范围与边界符合 S6 要求；
2. 26 条测试 + 子功能 100% 覆盖率双达标；全量 178 条通过；
3. 本阶段未发现/捕获植入缺陷，无业务代码改动；请评审后授权 S7（集成测试），未获授权前不开始 S7。

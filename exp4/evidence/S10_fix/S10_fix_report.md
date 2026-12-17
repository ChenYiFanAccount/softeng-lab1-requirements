# S10 缺陷修复与回归报告

- 阶段：S10（缺陷修复与回归）
- 日期：2026-12-17
- 依据：豆包 R20 评审（S9 通过，授权 S10）
- 范围：从 S1 台账的 6 个植入缺陷中修复全部 6 个（≥3 个），其中包含 R20 建议优先的 BUG-03、BUG-01，以及安全类缺陷 BUG-04/05/06。
- 约束遵守：仅修改 `exp4/project` 业务代码与新增回归测试；未修改 `exp4/analyze/` 下 S5 时点的 JSON；未触碰 `exp1/exp2/exp3`。

## 1. 修复清单与逐条记录

| 编号 | 类型/CWE | 修复位置（项目相对路径:行号） | 根因 | 修复前 | 修复方案 | 修复后 | 验证方式 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BUG-01 | 资源泄漏 / CWE-772 | `app/infrastructure/report_export.py:7-11` | 文件句柄由 `open()` 创建后未关闭，且被模块级 `_OPEN_EXPORTS` 长期持有 | `handle = open(...)`；循环写完后 `_OPEN_EXPORTS.append(handle)`，无 `close()` | 删除 `_OPEN_EXPORTS`，改为 `with open(path, "w", encoding="utf-8") as handle:`，在上下文退出时自动关闭 | 函数返回前文件已关闭、内容已 flush；模块不再存在 `_OPEN_EXPORTS` | 定向回归 `Bug01ReportExportTest` 2 条；`S10_verify_fixes_raw.txt` 显示 `file_size=10`、`content=a,b\n1,2\n`、`open_exports_attribute=False` |
| BUG-02 | 重复关闭连接 / CWE-675（台账原备注 CWE-415） | `app/ui/app.py:173-176`（`run()` 的 `finally`） | 对同一 `sqlite3.Connection` 在 `own_conn` 分支连续释放两次 | `if own_conn: connection.close(); connection.close()` | 删除第二次 `connection.close()`，仅保留一次关闭 | 正常窗口退出路径只关闭一次自有连接；调用方传入 `conn` 时仍不关闭 | `Bug02DuplicateCloseTest` 用 AST 断言 `run()` 中 `connection.close()` 调用数为 1；`S10_verify_fixes_raw.txt` 输出 `run_close_call_count=1` |
| BUG-03 | None 解引用 / CWE-476 | `app/infrastructure/db/hotel_repository.py:26` | `fetchone()` 无结果时返回 `None`，仍执行 `row["audit_status"]`，违反 docstring「不存在返回 None」契约 | `return str(row["audit_status"])` | 恢复 `return None if row is None else str(row["audit_status"])` | 不存在的酒店返回 `None`；`AdminService` 据此抛出业务异常而非底层 `TypeError` | 回归 3 条：不存在 id 返回 `None`、存在 id 返回 `APPROVED`、`approve(999999, admin)` 抛 `ValidationError("酒店不存在")` 且不写审计；`S10_verify_fixes_raw.txt` 输出 `missing_hotel_exception=ValidationError`、`is_expected_validation_error=True`、`audit_rows_after_failed_approval=0` |
| BUG-04 | 硬编码凭证 / CWE-798 | `app/infrastructure/security.py`（删除原 67-72 行） | 运维应急口令以明文常量写入源码，任何可读源码者可获得 | `MAINTENANCE_PASSWORD = "HtlMaint@2025"` 与 `verify_maintenance_password()` 明文比较 | 删除硬编码常量与校验函数（全项目检索无合法调用方，不保留运维后门） | 模块无 `MAINTENANCE_PASSWORD` / `verify_maintenance_password` 属性，源码不含明文口令 | `Bug04HardcodedCredentialTest`；`S10_verify_fixes_raw.txt` 输出 `plaintext_in_source=False` |
| BUG-05 | 命令注入 / CWE-78 | `app/infrastructure/ops.py:6-25`（原 10-16 行） | 外部 `host` 直接拼入 f-string 且 `shell=True`，追加的 shell 片段会被执行 | `subprocess.run(f"ping -n 1 {host}", shell=True, ...)` | 移除 `shell=True`，改为参数列表 `["ping", "-n", "1", host]`；新增 `_HOST_PATTERN` 校验，非法主机直接 `ValueError` | `host` 不再经过 shell；非法输入在启动子进程前被拒绝；正常 IP/主机名仍返回 ping 退出码 | `Bug05PingHostTest` 4 条；`S10_verify_fixes_raw.txt` 输出 `command_args=['ping','-n','1','127.0.0.1']`、`shell_kwarg=<absent>`、注入串触发 `ValueError` |
| BUG-06 | 不安全反序列化 / CWE-502 | `app/infrastructure/security.py:8-76`（原 `import pickle` 12 行、`load_remembered_session` 75-77 行） | 对不可信字节调用 `pickle.loads`，可触发 `__reduce__` 任意可调用对象 | `return pickle.loads(payload)` | 移除 `pickle`，改用 `json.loads`，要求解码结果为 JSON 对象，解码/语法/类型错误统一抛 `ValueError` | 合法 JSON 会话可恢复；非法 JSON、非对象 JSON、pickle 载荷均抛 `ValueError`，不执行可调用对象 | `Bug06SessionDeserializationTest` 4 条；`S10_verify_fixes_raw.txt` 输出 `pickle_marker_executed=False`、`pickle_import_in_source=False`、`valid_json_result={'account_id': 1, 'role': 'CUSTOMER'}` |

## 2. 修复前后差异

- 修复前快照：`exp4/evidence/S10_fix/before/`（5 个业务文件）。
- 修复后快照：`exp4/evidence/S10_fix/after/`（5 个业务文件）。
- 统一 diff：`exp4/evidence/S10_fix/S10_fix.diff`。
- 修复涉及 5 个既有业务文件，另新增回归测试 `exp4/project/tests/test_s10_regression.py`（15 个 test 方法）。
- 业务文件清单（修复前 → 修复后）：`app/infrastructure/report_export.py`、`app/infrastructure/ops.py`、`app/infrastructure/security.py`、`app/infrastructure/db/hotel_repository.py`、`app/ui/app.py`。

## 3. 回归命令与原始结果

全部原始输出保存在 `exp4/evidence/S10_fix/`。

| 检查 | 解释器完整路径 | 工作目录 | 命令 | 结果 | 原始输出 |
| --- | --- | --- | --- | --- | --- |
| 新增回归测试 | `C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe`（Python 3.12.6） | `exp4/project` | `python -m unittest discover -s tests -t tests -p test_s10_regression.py -v` | `Ran 15 tests in 0.114s` / `OK` / exit=0 | `S10_targeted_unittest_raw.txt` |
| 全量 unittest | 同上 | 同上 | `python -m unittest discover -s tests -t tests -v` | `Ran 195 tests in 4.041s` / `OK` / exit=0（180+15） | `S10_unittest_raw.txt` |
| 全量 coverage 采集 | `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe`（Python 3.12.6，coverage.py 7.17.5） | 同上 | `coverage run --source=app -m unittest discover -s tests -t tests`（`COVERAGE_FILE=exp4/evidence/S10_fix/.coverage`、`TMP/TEMP/TMPDIR=exp4/evidence/S10_fix/tmp`，结束后清理） | `Ran 195 tests in 4.166s` / `OK` / exit=0 | `S10_coverage_run_raw.txt` |
| coverage 报告 | `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe` | 同上 | `coverage report -m` | `TOTAL 3094 1336 57%`；`app/infrastructure/db/hotel_repository.py 12/0/100%`、`app/infrastructure/ops.py 9/0/100%`、`app/infrastructure/report_export.py 6/0/100%`、`app/infrastructure/security.py 36/13/64%`、`app/ui/format.py 55/0/100%`、`app/ui/app.py 116/116/0%` | `S10_coverage_report_raw.txt` |
| Pylint 修复后 | `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe`（Pylint 4.1.4） | `exp4/project` | `python -m pylint app --rcfile=.pylintrc --output-format=text`（`PYLINTHOME=exp4/evidence/pylint_home`） | `Your code has been rated at 10.00/10` / exit=0；**不再出现 R1732** | `S10_pylint_after_raw.txt` |
| Bandit 修复后 | `D:\NJU\softengineering\exp4\.venv\Scripts\python.exe`（Bandit 1.9.4） | `exp4/project` | `python -m bandit -r app -f txt` 与 `-f json` | exit=1：共 20 条（Medium 16、Low 4、High 0）；BUG-04 的 B105、BUG-05 的 B602、BUG-06 的 B301/B403 已消失；余留 B608×16（S5 已判定为误报）+ `seed.py:23` 演示口令 B105 + `ops.py` 的 B404/B607/B603 低危提示（无 shell，仅参数列表） | `S10_bandit_after_raw.txt`、`S10_bandit_after_raw.json` |
| 修复行为验证 | `C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe` | `exp4` | `python evidence/S10_fix/S10_verify_fixes.py` | exit=0；6 个缺陷修复后行为见第 1 节 | `S10_verify_fixes_raw.txt` |

## 4. 对分析结果的影响（不修改 analyze 记录）

- `exp4/analyze/` 下 Pylint/deepseek-flash/Bandit 的 `true_positive.json`、`false_positive.json` 保持 S5 时点原样，不因 S10 修复而改写；它们记录的是分析时点的候选与 TP/FP 判定。
- 修复后重跑 Pylint：R1732 消失，说明 BUG-01 的资源泄漏告警已被修复消除。
- 修复后重跑 Bandit：`security.py` 不再出现 B105/B301/B403 中与植入缺陷相关的命中；`ops.py` 的 B602 消失；`seed.py:23` 的 B105 是基线已有演示口令，不在 S1 植入缺陷中。`app/infrastructure/ops.py` 仍有 B404（导入 subprocess）、B607（使用部分路径 ping）、B603（调用子进程）低危提示，已确认无 `shell=True` 且 host 经白名单校验；这些属于可接受残留并在 S11 报告说明。

## 5. 边界与自检

- 仅修改 `exp4/project` 的 5 个业务文件并新增 `tests/test_s10_regression.py`；未修改 `exp1/exp2/exp3`。
- 全量测试：195 条通过；新增回归 15 条。
- `exp4/project` 文件数为 111（S9 时 110 + 新增测试），无 `__pycache__`、`.coverage`、`*.db`、`tmp*`、`exp3-test-*` 残留；`.coverage` 保持在 `exp4/evidence/S10_fix/`。
- 修复后业务文件与测试已纳入 S10 证据；边界与哈希清单见 `S10_boundary_check_raw.txt`、`S10_files_sha256.txt`（提交前生成）。
- 待豆包评审：确认修复 6 个缺陷、回归全绿、Pylint 无 R1732、Bandit 残留言处理，以及 `[S10]` 推送与 CI 结果后，授权进入 S11。**S10 第 1 轮完成；未进入 S11。**

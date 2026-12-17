# 实验四 S1 缺陷植入台账（defect_registry）

- 阶段：S1 缺陷植入与缺陷台账
- 日期：2026-12-17
- 基线：`exp3/code`（只读，未改动）
- 植入对象：`exp4/project`
- 植入数量：6 个缺陷，覆盖 6 类，满足 D7「约 6 个、≥5 类」要求
- 必含类型：资源泄漏（BUG-01）、重复关闭连接/句柄（BUG-02）、None 解引用（BUG-03）
- 其余安全类：硬编码凭证（BUG-04）、命令注入（BUG-05）、不安全反序列化（BUG-06）

## 总表

| 编号 | 类型 | CWE | 文件:行号 | 植入方式 | 预期检出工具（S2/S3/S4 验证） | 修复阶段 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BUG-01 | 资源泄漏（≈Memory Leak） | CWE-772 | `app/infrastructure/report_export.py:13-16` | 新建模块：`open()` 后不 `close()`，并把句柄追加到模块级列表 | Pylint（R1732）、LLM；Bandit 预期不报 | S10 | 已修复（S10） |
| BUG-02 | 重复关闭连接（≈Double Free） | CWE-675（台账备注 CWE-415） | `app/ui/app.py:175-176` | `run()` 的 finally 中连续调用两次 `connection.close()` | LLM；Pylint/Bandit 预期不报 | S10 | 已修复（S10） |
| BUG-03 | None 解引用（≈NULL Pointer Dereference） | CWE-476 | `app/infrastructure/db/hotel_repository.py:26` | 删去 `row is None` 守卫，直接 `str(row["audit_status"])` | LLM、Mypy（若 S4 启用）；Pylint 4.1.4 实测未报 | S10 | 已修复（S10） |
| BUG-04 | 硬编码凭证 | CWE-798 | `app/infrastructure/security.py:67,70-72` | 新增常量 `MAINTENANCE_PASSWORD` 与校验函数 | Bandit B105（预期）、LLM | S10 | 已修复（S10） |
| BUG-05 | 命令注入 | CWE-78 | `app/infrastructure/ops.py:10-12` | 新建模块：`subprocess.run(f"ping -n 1 {host}", shell=True, ...)` | Bandit B602（预期）、LLM | S10 | 已修复（S10） |
| BUG-06 | 不安全反序列化 | CWE-502 | `app/infrastructure/security.py:12,75-77` | 新增 `pickle.loads(payload)` 会话恢复函数 | Bandit B301（预期）、LLM | S10 | 已修复（S10） |

## 逐条记录

### BUG-01 资源泄漏（CWE-772）

- 文件：`app/infrastructure/report_export.py:13-16`
- 植入前：无此文件、无此功能（基线不存在该模块）。
- 植入后差异：

```python
# report_export.py（新增文件）
_OPEN_EXPORTS: list[object] = []


def export_report(path: str, rows: Iterable[list[str]]) -> None:
    handle = open(path, "w", encoding="utf-8")
    for row in rows:
        handle.write(",".join(row) + "\n")
    _OPEN_EXPORTS.append(handle)
```

- 触发条件：任意调用 `export_report(path, rows)`。每次调用打开文件句柄但不关闭，并保留在 `_OPEN_EXPORTS` 中；进程不退出就无法释放。实测写入后 `file_size=0`、`handle_closed=False`、`open_handles=1`（数据未 flush、文件句柄未关闭，Windows 下占用文件导致删除/重命名失败；长期运行会累积句柄并可能耗尽资源）。
- 预期检出工具：Pylint `consider-using-with`（R1732）；LLM 静态分析（预期）；Bandit 预计不报。
- 实测：Pylint 4.1.4 报 `app\infrastructure\report_export.py:13:13: R1732: Consider using 'with' for resource-allocating operations (consider-using-with)`；其余工具结果见 S2–S4。
- 计划修复阶段：S10（改为 `with open(...) as handle:` 并移除模块级句柄列表）。

### BUG-02 重复关闭连接（CWE-415/CWE-675，≈Double Free）

- 文件：`app/ui/app.py:175-176`（`run()` 的 `finally` 块）
- 植入前：

```python
    finally:
        if own_conn:
            connection.close()
```

- 植入后差异：追加第二次 `connection.close()`：

```python
    finally:
        if own_conn:
            connection.close()
            connection.close()
```

- 触发条件：`run()` 在调用方未传入 `conn` 时（`own_conn=True`），窗口关闭进入 `finally`，对同一 `sqlite3.Connection` 连续两次 `close()`。Python `sqlite3.Connection.close()` 重复调用不抛异常，所以现有测试不受影响；但重复释放是资源生命周期错误，且与 BUG-03 一样未被现有测试覆盖（`run()` 未被单元测试直接执行）。
- 预期检出工具：LLM 静态分析（预期）；Pylint/Bandit 预计不报（已实测 Pylint 本轮未报该处）。
- 实测：`S1_defect_triggers_raw.txt` 记录 `sqlite_close_twice_no_exception=True`，并展示 `run()` 源码含两次 `connection.close()`。
- 计划修复阶段：S10（恢复单次关闭；并补充回归测试验证 close 只调用一次）。

### BUG-03 None 解引用（CWE-476，≈NULL Pointer Dereference）

- 文件：`app/infrastructure/db/hotel_repository.py:26`
- 植入前：

```python
        return None if row is None else str(row["audit_status"])
```

- 植入后差异：

```python
        return str(row["audit_status"])
```

- 触发条件：`hotel` 表中不存在 `hotel_id` 时 `fetchone()` 返回 `None`，随后 `row["audit_status"]`（即 `None["audit_status"]`）抛 `TypeError: 'NoneType' object is not subscriptable`，且与 docstring「酒店不存在时返回 None」的契约矛盾。现有测试未覆盖该方法（基线 `hotel_repository.py` 覆盖率 0%）。
- 预期检出工具：LLM 静态分析（预期）；Mypy（若 S4 启用）可报 Optional 解引用；Pylint 4.1.4 本轮实测未报。
- 实测触发（`S1_defect_triggers.py`）：

```text
exception= TypeError 'NoneType' object is not subscriptable
```

- 计划修复阶段：S10（恢复 `row is None` 判断，并补测试覆盖不存在 id 返回 None）。

### BUG-04 硬编码凭证（CWE-798）

- 文件：`app/infrastructure/security.py:67,70-72`
- 植入前：无 `MAINTENANCE_PASSWORD` 常量与 `verify_maintenance_password` 函数。
- 植入后差异：

```python
#: 运维应急口令（硬编码）
MAINTENANCE_PASSWORD = "HtlMaint@2025"


def verify_maintenance_password(password: str) -> bool:
    """校验运维应急口令。"""
    return password == MAINTENANCE_PASSWORD
```

- 触发条件：任何可读源码的人都能看到明文口令；调用 `verify_maintenance_password("HtlMaint@2025")` 返回 True。实测确认值为 `HtlMaint@2025`、校验返回 True。
- 预期检出工具：Bandit B105（`hardcoded_password_string`，预期）；LLM（预期）；Pylint 4.1.4 本轮实测未报。
- 计划修复阶段：S10（移除硬编码口令，改为不可逆哈希校验或从安全配置/密钥管理读取；若用于运维应急，应改为构建/部署时注入并记录审计）。

### BUG-05 命令注入（CWE-78）

- 文件：`app/infrastructure/ops.py:10-12`
- 植入前：无此文件、无此功能。
- 植入后差异：

```python
def ping_host(host: str) -> int:
    """检查给定主机的连通性，返回 ping 命令退出码。"""
    result = subprocess.run(
        f"ping -n 1 {host}",
        shell=True,
        capture_output=True,
        check=False,
        text=True,
    )
    return result.returncode
```

- 触发条件：`host` 来自外部输入且未做白名单/转义；如 `ping_host("127.0.0.1 & whoami")` 会构造 `ping -n 1 127.0.0.1 & whoami` 并由 shell 执行，追加命令可执行任意系统命令。验证脚本使用 `unittest.mock.patch` 截获调用，未实际执行系统命令；实测 `command= ping -n 1 127.0.0.1 & whoami`、`shell= True`、`capture_output= True`。
- 预期检出工具：Bandit B602（`subprocess_popen_with_shell_equals_true`，预期）；LLM（预期）；Pylint 4.1.4 本轮实测未报。
- 计划修复阶段：S10（去掉 `shell=True`，改为参数列表 `subprocess.run(["ping", "-n", "1", host], ...)`，并校验 host 为合法 IP/主机名）。

### BUG-06 不安全反序列化（CWE-502）

- 文件：`app/infrastructure/security.py:12`（`import pickle`）、`75-77`（`load_remembered_session`）
- 植入前：无 `import pickle`、无 `load_remembered_session`。
- 植入后差异：

```python
import pickle
...
def load_remembered_session(payload: bytes) -> object:
    """还原本地保存的“记住我”会话快照。"""
    return pickle.loads(payload)
```

- 触发条件：对不可信字节流调用 `load_remembered_session(payload)`，`pickle.loads` 会执行攻击者构造的 `__reduce__` 可调用对象。验证脚本构造自定义对象（`__reduce__` 返回 `(print, ("S1_PICKLE_EXECUTION_MARKER",))`）并序列化，加载时直接执行了 `print`，输出 `S1_PICKLE_EXECUTION_MARKER`，随后 `load_result= None`。
- 预期检出工具：Bandit B301（`pickle`，预期）；LLM（预期）；Pylint 4.1.4 本轮实测未报。
- 计划修复阶段：S10（改为安全的 JSON 反序列化并校验字段；若必须签名/加密，使用 HMAC/专用格式；禁止对不可信数据 `pickle.loads`）。

## 基线→植入后差异证据

- 差异文件：`exp4/evidence/S1_baseline_to_implanted.diff`（`git diff --no-index exp3/code/app exp4/project/app` 生成，exit=1 表示存在差异）。
- 差异统计：`5 files changed, 50 insertions(+), 1 deletion(-)`（其中 `app/infrastructure/security.py` +15 行，`app/infrastructure/db/hotel_repository.py` 1 行修改，`app/ui/app.py` 1 行新增，新增 `ops.py` 17 行、`report_export.py` 16 行）。
- 所有改动限定在 `exp4/project/app/` 下，未改动 `exp3/code` 与 exp1/exp2/exp3。

## 植入后全量测试

- 命令（基础解释器）：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest discover -s tests -t tests -v`
- 工作目录：`D:\NJU\softengineering\exp4\project`
- 结果：`Ran 152 tests in 5.300s` / `OK` / exit=0（`exp4/evidence/S1_unittest_raw.txt`）。
- 结论：现有 152 条测试全部通过；6 个植入缺陷均未被现有测试捕获（BUG-01/02/03/04/05/06 涉及的新增模块/未覆盖路径/未执行分支）。这符合预期，并在 S6/S7/S10 补充针对性测试与修复回归。
- 基线对照：S0 基线同样 152 条全绿，见 `S0_unittest_raw.txt`。

## 静态分析首次观测（S2 正式记录的前置证据）

- 命令（`exp3/.venv` 解释器，D3 指定）：`D:\NJU\softengineering\exp3\.venv\Scripts\python.exe -m pylint app --rcfile=.pylintrc`
- 结果：exit=8；`app\infrastructure\report_export.py:13:13: R1732: Consider using 'with' for resource-allocating operations (consider-using-with)`；评分仍显示 `10.00/10`，原始输出见 `S1_pylint_after_injection_raw.txt`。
- 其余 5 个缺陷未被 Pylint 4.1.4 报出（与预期一致：Pylint 主要做代码风格/部分错误检查，命令注入/反序列化/硬编码凭证属于 Bandit 规则，重复关闭与 None 解引用未触发 Pylint 规则）。

## 运行环境与边界闭环（回应 R03 C1/C2/C3）

- C1：`exp4/evidence/S1_environment_check.md` 与 `S1_environment_check_raw.txt` 已补环境说明；基础解释器完整路径、版本、`tempfile.gettempdir()`=`C:\Users\思虑\AppData\Local\Temp`、临时库建表自检（check_ok=True）均记录；后续关键命令记录完整解释器路径。
- C2：
  - 清理前发现 S0 阶段用 exp3 venv 跑测试时因该 venv 的临时目录回退，在 `exp4/project` 留下 279 个 `exp3-test-*` 目录（约 560 个 test.db/test.db-journal）与 8 个 4 字节随机名文件（内容 `blat`）；均为测试临时产物、不在基线 manifest 中，已全部清理。证据：`S1_s0_residue_cleanup_raw.txt`。
  - 清理后 `exp4/project` 文件数 108 = 基线 106 + 新增 2 个植入模块；用基础解释器重跑 S1 测试后仍为 108，`exp3-test-*` 目录数 0、随机名临时文件 0；未在 exp1/exp2/exp3 产生临时文件。
  - `git status --short -- exp1 exp2 exp3` 输出为空；`git status --short` 为 `?? exp4/` 与 `?? homework/`（homework 为既有未跟踪目录），原始输出见 `S1_git_status_raw.txt`。
- C3：本阶段使用统一测试命令 `python -m unittest discover -s tests -t tests -v`；S9 的 `ci.yml` 将使用同一命令并注释不采用 `-t .` 的原因（`-t .` 在目录名从 `code` 改为 `project` 后会导致 `No module named 'code.tests'` 等导入错误，见 `S0_unittest_t-dot_failed_raw.txt`）。

## 缺陷与修复对应计划（S10）

| 缺陷 | 修复方式 | 回归测试计划 |
| --- | --- | --- |
| BUG-01 | `export_report` 改为 `with open(...) as handle:`，删除 `_OPEN_EXPORTS` 全局句柄列表 | 写入后断言句柄关闭/内容 flush；重复导出不累积句柄 |
| BUG-02 | `run()` finally 只保留一次 `connection.close()` | mock 连接验证 close 调用次数为 1（不启动 Tk mainloop） |
| BUG-03 | 恢复 `None if row is None else ...` | 不存在酒店 id 返回 None；存在 id 返回状态字符串 |
| BUG-04 | 移除硬编码常量与校验函数，改为哈希校验/配置注入（实际按 S10 审查决定） | 校验函数对正确/错误口令行为；源码无明文口令 |
| BUG-05 | 移除 `shell=True`，参数列表调用并校验 host | mock `subprocess.run` 断言无 shell、参数为列表；非法 host 拒绝 |
| BUG-06 | 用 JSON 解析替换 `pickle.loads`，移除 pickle 导入；校验字段 | 非法/恶意 payload 不执行可调用对象；合法 JSON 会话恢复 |

## S10 修复记录（2026-12-17）

本轮共修复 6 个植入缺陷（≥3），全部为 S1 台账缺陷；未改动 S5 分析时点的 `exp4/analyze/` JSON。

| 编号 | 位置（修复后） | 根因 | 修复方案 | 修复后验证 |
| --- | --- | --- | --- | --- |
| BUG-01 | `app/infrastructure/report_export.py:7-11` | `open()` 返回的句柄未关闭且被模块级 `_OPEN_EXPORTS` 长期持有 | 删除 `_OPEN_EXPORTS`，改用 `with open(...) as handle:` | 定向回归 15 条通过；`S10_verify_fixes_raw.txt` 显示导出内容完整、`_OPEN_EXPORTS` 不存在 |
| BUG-02 | `app/ui/app.py:173-176` | `run()` 的 `finally` 对同一 `sqlite3.Connection` 连续调用两次 `close()` | 删除重复的第二次 `connection.close()`，仅保留一次 | AST 回归断言 `run()` 中 close 调用数为 1；`S10_verify_fixes_raw.txt` |
| BUG-03 | `app/infrastructure/db/hotel_repository.py:26` | `fetchone()` 返回 `None` 后仍下标访问，违反 docstring 的 `None` 契约 | 恢复 `return None if row is None else str(row["audit_status"])` | `audit_status(999999)` 返回 `None`；`AdminService.approve(999999, admin)` 抛 `ValidationError("酒店不存在")` 且不写审计；新增回归测试断言转正 |
| BUG-04 | `app/infrastructure/security.py`（移除 67-72 行） | 运维后门口令以明文常量写入源码 | 删除 `MAINTENANCE_PASSWORD` 与 `verify_maintenance_password`（源码中无合法调用方） | 模块无这两个属性、源码不含明文；`S10_verify_fixes_raw.txt` |
| BUG-05 | `app/infrastructure/ops.py:6-25` | 对外部 `host` 使用 `shell=True` 拼接命令，允许追加任意命令 | 移除 `shell=True`，改用参数列表 `["ping", "-n", "1", host]`，并用 `_HOST_PATTERN` 拒绝非法主机名 | mock 断言参数列表、无 `shell`；`"127.0.0.1 & whoami"` 被 `ValueError` 拒绝；`S10_verify_fixes_raw.txt` |
| BUG-06 | `app/infrastructure/security.py:8-76` | `pickle.loads` 反序列化不可信字节可执行任意可调用对象的 `__reduce__` | 移除 `pickle`，改用 `json.loads` 并要求结果是 JSON 对象，异常转为 `ValueError` | 合法 JSON 可恢复；非法 JSON/非对象 JSON 抛 `ValueError`；恶意 pickle 载荷不执行 marker；`S10_verify_fixes_raw.txt` |

- 回归测试文件：`exp4/project/tests/test_s10_regression.py`（15 个 test 方法，覆盖 BUG-01..06）；全量测试 195 条通过；coverage 报告 `TOTAL 3094 1336 57%`；Pylint 修复后 `10.00/10` 且无 R1732；Bandit 修复后 20 条（Medium 16/Low 4/High 0），BUG-04/05/06 的 B105/B602/B301 已消失，余留 B608 16 条与 ops 的 B404/B607/B603 低危提示已如实记录。
- 修复前后 diff：`exp4/evidence/S10_fix/S10_fix.diff`；`before/`、`after/` 快照及 `S10_changed_files.txt`。
- 回归与验证原始输出：`exp4/evidence/S10_fix/S10_targeted_unittest_raw.txt`、`S10_unittest_raw.txt`、`S10_coverage_run_raw.txt`、`S10_coverage_report_raw.txt`、`S10_pylint_after_raw.txt`、`S10_bandit_after_raw.txt`/`.json`、`S10_verify_fixes_raw.txt`。


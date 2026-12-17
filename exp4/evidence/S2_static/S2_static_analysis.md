# S2 静态分析记录（工具一：Pylint）

- 阶段：S2（静态分析工具检测）
- 日期：2026-12-17
- 执行者：DeepSeek（执行者）
- 项目：`exp4/project`（基线来自 `exp3/code`，含 S1 植入的 6 个缺陷）
- 评审依据：豆包 R05（`exp4/项目阶段指导.md` 第 6 节）

## 1. 工具与运行环境

| 项目 | 值 |
|---|---|
| Pylint | 4.1.4 |
| astroid | 4.3.4 |
| Python | 3.12.6（`D:\NJU\softengineering\exp3\.venv\Scripts\python.exe`） |
| 工作目录 | `D:\NJU\softengineering\exp4\project` |
| 配置 | `exp4/project/.pylintrc`（45 行） |
| PYLINTHOME | `D:\NJU\softengineering\exp4\evidence\pylint_home` |
| 其他环境 | `PYTHONDONTWRITEBYTECODE=1`、`PYTHONIOENCODING=utf-8` |

版本与命令均由 `exp4/evidence/S2_run_pylint.py` 的子进程环境实际执行；driver 原始输出见 `S2_run_driver_raw.txt`，每次运行的元数据（命令、cwd、耗时、exit code、输出 SHA-256）见 `pylint_run_meta.json`。

## 2. .pylintrc 配置摘要

- `[MAIN]`：`py-version=3.12`；`init-hook` 把 `<cwd>/code` 与 `<cwd>` 插入 `sys.path`。这是从 exp3 继承的历史配置，`<cwd>/code` 在 exp4 中不存在但无害；在 `exp4/project` 下扫描 `app` 时依赖 `<cwd>` 解析 `app.*` 导入，运行成功。
- `[FORMAT]`：`max-line-length=100`。
- `[BASIC]`：允许函数/方法标识符含 CJK（`function-rgx`、`method-rgx` 使用 `\u4e00-\u9fff`），类名、变量名按项目正则。
- `[MESSAGES CONTROL] disable=C0413, C2401, R0801, R0901`：
  - C0413：测试/工具脚本需先引导 `sys.path` 再导入 `app.*`；
  - C2401：中文用例名是课程要求；
  - R0801：测试夹具天然相似；
  - R0901：`ttk.Frame` 自身祖先链较深。
- `[REPORTS] score=y`。**未显式设置 `evaluation` 和 `fail-under`**，因此使用 Pylint 默认值：
  - `evaluation = "max(0, 0 if fatal else 10.0 - ((float(5 * error + warning + refactor + convention) / statement) * 10))"`
  - `score = True`
  - `fail-under = 10`

## 3. 扫描范围与排除项

- 实际扫描目标：`app` 包，Pylint 递归扫描其下全部 `.py`，报告 `59 statements` 中的模块数为 **59 modules**（S0 基线 `app/` 57 个 `.py` + S1 新增 `report_export.py`、`ops.py`）。
- 未扫描：`tests/`（22 文件）、`tools/`（12 文件）、`run.py`、`config/`、`data/`、`.pylintrc`、`requirements-dev.txt`、`README.md`。原因：S2 静态分析对象是应用代码 `app`；测试/工具/入口不在本轮扫描目标内。
- 配置层面未设置 `ignore-paths` / `ignore-patterns`，因此 `app` 内全部文件均被扫描，包括 S1 新增的 `app/infrastructure/report_export.py` 与 `app/infrastructure/ops.py`。
- 消息层面排除项即上文 disable 的 C0413、C2401、R0801、R0901。

## 4. 实际命令、耗时与原始输出

四条命令均在 `cwd=D:\NJU\softengineering\exp4\project`、固定 `PYLINTHOME` 下执行：

1. 文本格式（`pylint_text_raw.txt`）  
   `D:\NJU\softengineering\exp3\.venv\Scripts\python.exe -m pylint app --rcfile=.pylintrc --output-format=text`  
   耗时 **4.526s**，exit=**8**，stdout 331 字符、stderr 0 字符。
2. JSON 格式（`pylint_json_raw.json`）  
   同命令 + `--output-format=json`  
   耗时 **4.4271s**，exit=**8**，stdout 435 字符、stderr 0 字符。
3. 完整报表格式（`pylint_reports_raw.txt`）  
   同命令 + `--output-format=text --reports=y`  
   耗时 **4.4063s**，exit=**8**，stdout 10532 字符。
4. A1 诊断（`pylint_failunder0_raw.txt`）  
   同命令 + `--output-format=text --reports=y --fail-under=0`  
   耗时 **4.5616s**，exit=**0**，stdout 21386 字符、stderr 0 字符；仍报同一 R1732。

原始输出 SHA-256（text/json）记录在 `pylint_run_meta.json`；driver 原始输出 `S2_run_driver_raw.txt`。

## 5. 原始发现

文本与 JSON 共只有 **1 条** 消息：

```text
app\infrastructure\report_export.py:13:13: R1732: Consider using 'with' for resource-allocating operations (consider-using-with)
```

JSON 关键字段：

```json
{
  "type": "refactor",
  "module": "project.app.infrastructure.report_export",
  "obj": "export_report",
  "line": 13,
  "column": 13,
  "path": "app\\infrastructure\\report_export.py",
  "symbol": "consider-using-with",
  "message": "Consider using 'with' for resource-allocating operations",
  "message-id": "R1732"
}
```

`--reports=y` 统计：`2998 statements analysed.`；模块 59、类 93、方法 306、函数 83；分类统计仅 `refactor=1`。

## 6. A1 观察项解释：为何显示 10.00/10、为何 exit=8

### 6.1 显示 10.00/10 的原因

`.pylintrc` 未覆盖默认评分公式，Pylint 4.1.4 默认：

```text
10.0 - ((5 * error + warning + refactor + convention) / statement) * 10
```

本次 `error=0`、`warning=0`、`refactor=1`、`convention=0`、`statement=2998`，因此未舍入分数为：

```text
10.0 - ((5 * 0 + 0 + 1 + 0) / 2998) * 10
= 10.0 - (1 / 2998) * 10
= 10.0 - 0.003335557...
= 9.996664443...
```

Pylint 在 `pylint/lint/pylinter.py:1299` 用 `f"Your code has been rated at {note:.2f}/10"` 输出，保留两位小数并四舍五入为 **10.00/10**。所以：

- **10.00/10 是显示舍入结果，不是“没有消息”；**
- 真实未舍入分数是 **9.996664…**；
- 因此不能把它当作“工具未发现缺陷”或“代码满分”的证据。

### 6.2 exit=8 与 `fail-under`、消息类别位

- Pylint 默认 `fail-under=10`（`pylint/lint/base_options.py:155-161`）。
- 未舍入分数 `9.996664... < 10`，因此 `pylint/lint/run.py:266-272` 判定分数低于阈值，执行 `sys.exit(self.linter.msg_status or 1)`。
- `msg_status` 按消息类别做位或（`pylint/constants.py:70`）：
  `MSG_TYPES_STATUS = {"I": 0, "C": 16, "R": 8, "W": 4, "E": 2, "F": 1}`；`pylinter.py:1369` 对每条消息执行 `msg_status |= ...`。
- 本次唯一消息 R1732 的类别前缀为 `R`（refactor），置位 8，因此 `msg_status=8`，最终 exit=**8**。
- 验证：加 `--fail-under=0` 后，分数 `9.996664... >= 0`，程序走 `run.py:267-268` 的 `sys.exit(0)`，exit=**0**，但 R1732 仍照常输出（见 `pylint_failunder0_raw.txt`）。这证明 exit=8 来自默认 `fail-under=10` 触发的失败路径与 `R` 类别位，而不是“10.00 满分”与“R1732”存在矛盾。

**报告口径**：应写“Pylint 报告 1 条 R1732，显示评分 10.00/10（未舍入 9.996664，因默认 `fail-under=10` 返回 exit=8）”，不得简写为“Pylint 评分满分、无缺陷”。

## 7. 候选缺陷筛选

### 7.1 筛选规则（本阶段）

1. **唯一来源**：只基于 Pylint 的文本/JSON 原始输出，不把人工猜测或其它工具结果混入 Pylint 候选；
2. 同一 `path + line + symbol` 去重；
3. 最多 5 条，优先不同 `message-id`/缺陷类型；
4. 优先与真实缺陷/资源安全相关、能定位到具体代码行的候选，而非纯格式、命名类提示；
5. 本阶段只做候选筛选，**不做 TP/FP 定性**（S5 统一判定）；
6. 对每条候选记录文件路径、行号、代码片段、消息类别与“风格提示 / 真实缺陷候选”的区分。

### 7.2 筛选结果（≤5 条）

Pylint 原始报告仅 1 条消息，去重后候选 **1 条**，不存在可继续填充的多类型候选；如实记录，不虚构候选。

| 候选编号 | 消息 | 文件:行号 | 代码片段 | Pylint 类别 | 候选性质与关系 |
|---|---|---|---|---|---|
| C-PYL-01 | R1732 `consider-using-with` | `app/infrastructure/report_export.py:13:13` | `handle = open(path, "w", encoding="utf-8")` | refactor（风格/维护性提示） | **风格提示**：建议用 `with`；同时是**真实缺陷候选（资源泄漏线索）**，与 S1 台账 BUG-01（文件句柄未关闭并被 `_OPEN_EXPORTS` 持有，CWE-772）位置对应。是否 TP 待 S5 判定。 |

### 7.3 风格提示与真实缺陷候选的区分

- **风格提示**：R1732 在 Pylint 自身分类中属于 `refactor`，不是 error/warning；若仅看类别，容易当作“可读性/写法建议”。
- **真实缺陷候选**：结合 S1 植入代码与触发验证，`report_export.py:13` 打开的句柄未关闭且追加到模块级 `_OPEN_EXPORTS`，会持续占用文件句柄，符合实验 D7 要求的“资源泄漏（Memory Leak 的 Python 等价形式）”候选特征；因此该条同时保留为真实缺陷候选，交由 S5 结合代码、触发结果与工具报告做 TP/FP 判定。
- 本阶段不把“候选性质”写成最终 TP/FP 结论。

### 7.4 本轮 Pylint 未报告的 S1 植入缺陷（透明记录，非候选）

- BUG-02 重复 `connection.close()`（`app/ui/app.py:175-176`）：Pylint 当前规则未报；
- BUG-03 `None` 解引用（`app/infrastructure/db/hotel_repository.py:26`）：Pylint 未报；
- BUG-04 硬编码凭证（`app/infrastructure/security.py:67,70-72`）：不在 Pylint 当前启用规则输出中（安全类规则由 S4 的 Bandit 覆盖）；
- BUG-05 `shell=True` 命令注入（`app/infrastructure/ops.py:10-12`）：Pylint 未报（Bandit 类规则）；
- BUG-06 `pickle.loads`（`app/infrastructure/security.py:75-77`）：Pylint 未报（Bandit 类规则）。

以上仅说明“本轮 Pylint 原始输出中未出现”，不等于缺陷不存在，也不构成 TP/FP 判定；S5 将结合所有工具输出与 S1 台账形成检出矩阵。

## 8. 边界与残留自检

- `git status --short`：`?? exp4/`、`?? homework/`（`homework/` 为既有未跟踪目录，未触碰）；
- `git status --short -- exp1 exp2 exp3`：空；`git diff --stat`：空；
- `exp4/project` 文件数 108（基线 106 + S1 新增 2 个模块），无 `__pycache__`、`*.db`、`.coverage`、`tmp*`、`probe*`、`exp3-test-*`、`s0check_*` 残留；
- `exp3/.verify/tmp` 与 `exp3/.verify/zipcheck` 下存在的 `exp3-test-*` 目录为 exp3 阶段已有产物（LastWriteTime 为 2026-11-28/29，早于本次 S2），不在本次 S2 运行中创建；除 `.verify` 外 `exp1/exp2/exp3` 无临时/测试残留；
- 原始记录：`S2_boundary_check_raw.txt`。

## 9. 产物清单（`exp4/evidence/S2_static/`）

- `pylint_text_raw.txt`、`pylint_text_raw_stderr.txt`
- `pylint_json_raw.json`、`pylint_json_raw_json_stderr.txt`
- `pylint_reports_raw.txt`、`pylint_reports_raw_stderr.txt`
- `pylint_failunder0_raw.txt`、`pylint_failunder0_raw_stderr.txt`
- `pylint_run_meta.json`、`S2_run_driver_raw.txt`
- `S2_boundary_check_raw.txt`、本文件 `S2_static_analysis.md`
- 运行器：`exp4/evidence/S2_run_pylint.py`
- 目录：`exp4/analyze/Pylint/`（已创建，S5 写入 `true_positive.json`/`false_positive.json`）

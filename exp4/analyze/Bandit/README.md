# Bandit（S4 备用静态分析工具）

本目录用于存放 **Bandit 1.9.4** 的候选缺陷清单与 S5 阶段的 TP/FP 评估结果（`true_positive.json` 3 条、`false_positive.json` 1 条已生成）。

## 工具与运行

- 工具：Bandit 1.9.4（Python 安全静态分析工具）
- 解释器：`D:\NJU\softengineering\exp4\.venv\Scripts\python.exe`（Python 3.12.6）
- 扫描范围：`exp4/project/app`（59 个 `.py` 文件，`loc=6184`）
- 命令：`...\exp4\.venv\Scripts\python.exe -m bandit -r app -f txt` 与 `-f json`
- 原始输出与运行元数据：`exp4/evidence/S4_Bandit/`
- 正式记录：`exp4/evidence/S4_Bandit/S4_Bandit_analysis.md`

## 候选（4 条，4 种不同 CWE）

| 编号 | 对应 | CWE（Bandit 原文） | name | 文件:行 | Bandit 规则 |
|---|---|---|---|---|---|
| C-BAN-01 | BUG-05 | CWE-78 | OSCommandInjection | `app/infrastructure/ops.py:12`（调用 10-16 行） | B602（+B404 导入） |
| C-BAN-02 | BUG-06 | CWE-502 | UnsafeDeserialization | `app/infrastructure/security.py:77` | B301（+B403 导入） |
| C-BAN-03 | BUG-04 | CWE-259（台账 CWE-798 语义相关） | HardcodedCredential | `app/infrastructure/security.py:67` | B105 |
| C-BAN-04 | 基线 SQL 构造（代表） | CWE-89 | PossibleSQLInjection | `app/infrastructure/db/booking_repository.py:83` | B608（共 16 条） |

- 候选清单：`candidates.json`
- 说明：Bandit 扫描共 22 条原始问题（High 1 / Medium 17 / Low 4）；同规则去重后 4 种 CWE，因此候选 4 条，满足 ≤5。B404/B403 为导入配套告警，同 B602/B301 类别；`seed.py:23` 的 B105 为演示口令，同 C-BAN-03 类别，均不单独占名额。
- S5 TP/FP 结果：`true_positive.json` 3 条（C-BAN-01/02/03 全部 TP）；`false_positive.json` 1 条（C-BAN-04 为 B608 参数化查询误报）。S5 评估记录见 `exp4/evidence/S5_evaluation/S5_evaluation.md`。

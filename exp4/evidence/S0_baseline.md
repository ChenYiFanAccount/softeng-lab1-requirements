# S0 基线核对证据（M1–M5）

- 阶段：S0 基线确认与工作区初始化
- 执行时间：2026-12-17
- 执行者：执行者（agent）
- 审批依据：`exp4/项目阶段指导.md` 第 6 节 R01（豆包 S0 开始指令，M1–M5）
- 运行环境：Windows PowerShell；Python 3.12.6（`exp3/.venv/Scripts/python.exe`，只读使用，未安装任何东西）
- 运行约束：所有命令均在 `exp4/project/` 下执行，设置 `PYTHONDONTWRITEBYTECODE=1`；原始输出 UTF-8 保存于 `exp4/evidence/`

---

## M1 目录初始化

命令（在 `exp4/` 下）：

```powershell
New-Item -ItemType Directory -Path exp4\project,exp4\analyze,exp4\test,exp4\report,exp4\evidence,exp4\交付包
```

目录清单输出：

```
exp4/
├── analyze/
├── evidence/
├── project/
├── report/
├── test/
├── 交付包/
├── 实验四：软件分析、测试与修复.pdf   （原有）
└── 项目阶段指导.md                     （原有）
```

自检：6 个目录均已创建，`Get-ChildItem exp4 -Force` 已确认。

---

## M2 基线复制（exp3/code → exp4/project）

- 源：`D:\NJU\softengineering\exp3\code`
- 目标：`D:\NJU\softengineering\exp4\project`
- 复制内容：
  - 目录：`app/`、`tests/`、`tools/`、`config/`
  - 文件：`run.py`、`__init__.py`、`.pylintrc`、`requirements-dev.txt`、`README.md`
  - `data/.gitkeep`（见下方“偏差说明”）
- 排除：`.venv/`、`.wheels/`、`__pycache__/`、`.pytest_cache/`、`*.pyc`、`*.pyo`、`*.db`、`*.db-shm`、`*.db-wal`、`docs/`（exp3 旧报告素材，无代码依赖）
- 复制后核对：
  - 入口文件存在：`exp4/project/run.py`（50 行）、`exp4/project/__init__.py`（8 行）、`exp4/project/config/settings.json`（29 行）、`exp4/project/.pylintrc`（45 行）
  - 项目文件总数：106（见 `S0_project_files_raw.txt`；coverage 运行产生的 `.coverage` 已移至 `evidence/S0_coverage_data`，不计入项目基线）
  - 排除项核查：`Get-ChildItem exp4\project -Recurse -Force -Include '*.db','*.db-shm','*.db-wal','*.pyc','__pycache__'` → 无结果（NONE）
  - SHA-256 清单：`S0_manifest_sha256.txt`（106 条）

**偏差说明（需豆包知悉）**：
1. `exp3/code/README.md` 不存在；S0 步骤 3 清单中的 `README.md` 实际位于 `exp3/README.md`，已从该处复制为 `exp4/project/README.md`（60 行）。
2. `exp3/code/data/` 含 `app.db`、`scan_demo.db`、`scan_evidence.db` 与 `.gitkeep`；按“不复制运行时 *.db”约束未复制任何数据库文件，仅复制 `data/.gitkeep` 保留空 `data/` 目录——因为 `app/infrastructure/db/connection.py:65` 默认数据库路径为 `data/app.db`，且 `connection.py:78` 要求父目录必须存在。**未修改任何代码**。

---

## M3 基线核对

工作目录：`D:\NJU\softengineering\exp4\project`
解释器：`..\..\exp3\.venv\Scripts\python.exe`（只读使用）

### 3.1 Python 与工具版本

```text
Python 3.12.6
pylint 4.1.4
astroid 4.3.4
Coverage.py, version 7.17.5 with C extension
```

### 3.2 全量单元测试

```powershell
& ..\..\exp3\.venv\Scripts\python.exe -m unittest discover -s tests -t tests -v
```

结果（原始输出：`S0_unittest_raw.txt`）：

```text
Ran 152 tests in 5.113s
OK
exit=0
```

说明：`-t .` 的等价命令在本副本中会失败（15 个 import 错误，例如
`ModuleNotFoundError: No module named 'code.tests'; 'code' is not a package` 与
`ModuleNotFoundError: No module named 'support'`），原因是 exp3 中项目目录名为 `code`、测试文件按 `from code.tests import support` 导入并回退到 `import support`；复制后目录名为 `project`，需以 `-t tests` 让 `tests` 进入 sys.path。失败原始输出保留为 `S0_unittest_t-dot_failed_raw.txt`（未删证据）。**S0 及后续基线命令统一使用 `-s tests -t tests`。**

### 3.3 覆盖率（--source=app）

```powershell
& ..\..\exp3\.venv\Scripts\python.exe -m coverage run --source=app -m unittest discover -s tests -t tests
& ..\..\exp3\.venv\Scripts\python.exe -m coverage report -m
```

结果（原始输出：`S0_coverage_run_raw.txt`、`S0_coverage_report_raw.txt`）：

```text
Ran 152 tests in ... OK
TOTAL   3070   1588   48%
exit=0
```

说明：总体 48%；UI 层与部分基础设施模块覆盖率为 0%，S6 再针对选定子功能补充用例（本次 S0 不修改代码/测试）。

### 3.4 静态分析基线（Pylint + .pylintrc）

```powershell
& ..\..\exp3\.venv\Scripts\python.exe -m pylint app --rcfile=.pylintrc
```

结果（原始输出：`S0_pylint_raw.txt`）：

```text
--------------------------------------------------------------------
Your code has been rated at 10.00/10
exit=0
```

备注：首次运行出现 `Unable to create directory C:\Users\思虑\AppData\Local\pylint\pylint\Cache`（pylint 统计缓存目录不可写）；随后设置 `PYLINTHOME=exp4/evidence/pylint_home` 重跑，输出仍为 10.00/10 且无该警告。该警告为环境缓存问题，不影响分析结论。

### 3.5 代码行数（物理行，实测）

原始输出：`S0_linecount_raw.txt`

| 范围 | 文件数 | 物理行 | 其他统计 |
|---|---:|---:|---|
| `app/`（*.py） | 57 | **7405** | 空行 1181；非空非注释行 6152 |
| `tests/`（*.py） | 22 | 3546 | |
| `tools/`（*.py） | 12 | 2355 | |
| `config/settings.json` | 1 | 29 | |
| `run.py` | 1 | 50 | |
| `__init__.py` | 1 | 8 | |
| `README.md` | 1 | 60 | |
| `.pylintrc` | 1 | 45 | |
| `requirements-dev.txt` | 1 | 6 | |

交叉核对：`exp3/code/docs/loc.csv` 中 `app/` 行 physical_lines 合计同为 **7405**；`exp3/code/app` 实测亦为 57 文件 / 7405 物理行（与副本一致）。

### 3.6 与阶段指导第 2 节数字的偏差

- 第 2 节原写“约 5929 行”“147 个用例”，豆包评审称“约 6224 物理行”；
- 实测：**app 物理行 7405（57 文件，非空非注释 6152）**；**测试 152 条**（20 个 `test_*.py` + `support.py` + `__init__.py`）；
- 第 2 节表格已按实测值回填（M5）。

---

## M4 边界核对

命令（在 `D:\NJU\softengineering`）：

```powershell
git status --short
git status --short -- exp1 exp2 exp3
git diff --stat
```

原始输出（`S0_git_status_raw.txt`）：

```text
?? exp4/
?? homework/
```

- `git status --short -- exp1 exp2 exp3`：空输出（exp1/exp2/exp3 无任何改动/未跟踪变化）
- `git diff --stat`：空输出（无已跟踪文件被修改）
- 暂存区无文件（`git status --short` 无 `A/M/D/R` 首列条目）
- `homework/` 在 S0 之前即为未跟踪目录（非本次产生，未触碰）；`exp4/` 为本次工作目录（此前已存在 PDF 与阶段指导）。
- 结论：本次操作只写入 `exp4/`，未越界修改 `exp1/`、`exp2/`、`exp3/`。

---

## S0 自检结论

| 项 | 要求 | 结果 |
|---|---|---|
| M1 | 6 目录创建 | 通过（见上） |
| M2 | 过滤复制 + 入口文件 + 排除核查 | 通过；偏差：README 来源 `exp3/README.md`；`data/.gitkeep` 保留空目录（已说明） |
| M3 | unittest / coverage / pylint / 行数 / 版本 | 通过；152 tests OK；48%；10.00/10；7405 行 |
| M4 | 边界核对 | 通过；仅 `exp4/` 变化 |
| M5 | 数字实测并回填 | 通过；已回填第 2 节 |

- 未开始 S1，未修改任何项目代码（仅复制、创建目录与证据文件）。
- 待豆包：验收 S0，并决定是否放行 S1。

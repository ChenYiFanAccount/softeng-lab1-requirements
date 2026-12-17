# S9 持续集成配置报告

- 阶段：S9（持续集成配置）
- 日期：2026-12-17
- 依据：豆包 R18 授权、D6 裁决、实验四 2.2.4 节
- 仓库：`softeng-lab1-requirements`（`git@github.com:ChenYiFanAccount/softeng-lab1-requirements.git`）
- 提交：`43c11d8`，commit message：`[S9] 添加实验四持续集成工作流与交付证据`
- 分支：`main`；推送结果：`279d516..43c11d8  main -> main`

## 1. 工作流配置

配置文件：`.github/workflows/ci.yml`（根目录纯新增，未修改任何已跟踪文件）。

```yaml
name: 实验四 CI - 单元测试

# 触发条件：push 或 pull_request 到主分支 main 时自动执行全部单元测试。
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

# 仅读取仓库内容，不授予写权限。
permissions:
  contents: read

jobs:
  unit-tests:
    name: Python 3.12 单元测试
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - name: 检出代码
        uses: actions/checkout@v4

      - name: 安装 Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      # 项目运行期只使用标准库；requirements-dev.txt 声明开发期工具
      # （pylint 4.1.4、coverage 7.17.5），安装它们验证依赖声明可用。
      - name: 安装依赖
        working-directory: exp4/project
        run: |
          python -m pip install --disable-pip-version-check -r requirements-dev.txt

      # Ubuntu 运行器无需 apt 安装 python3-tk：当前 unittest 套件只导入
      # app.ui.format（纯格式化函数，不导入 tkinter/UI 窗口）；
      # WSL Ubuntu 24.04 已实测 tkinter 不可用仍可运行测试，
      # GitHub Actions ubuntu-latest/Python 3.12 结果见 exp4/evidence/S9_ci/。
      - name: 运行全部单元测试
        working-directory: exp4/project
        # 统一使用 -t tests：-t . 会把项目根当顶层包并尝试导入 code.tests，
        # 在 S0 实测产生 15 个 ModuleNotFoundError；因此顶层目录必须是 tests。
        run: python -m unittest discover -s tests -t tests -v
```

配置要点：

1. 触发条件：`push`、`pull_request` 目标为 `main`。
2. 运行环境：`ubuntu-latest`、Python 3.12。
3. 依赖安装：安装 `exp4/project/requirements-dev.txt`（pylint 4.1.4、coverage 7.17.5；项目运行期仅使用标准库）。
4. 测试命令：在 `exp4/project` 下统一执行 `python -m unittest discover -s tests -t tests -v`；`-t tests` 的原因已写入 YAML 注释。
5. 未执行 `apt install python3-tk`，理由见第 3 节实测证据。

## 2. GitHub Actions 运行结果

- 工作流：`实验四 CI - 单元测试`
- Run ID：`49985076442`
- Run number / attempt：`1` / `1`
- 触发事件：`push`
- 分支：`main`
- Head SHA：`43c11d817dea2b53797b5a170c7031d8ab3b5383`
- 状态 / 结论：`completed` / `success`
- 总耗时：16s（`2026-12-17T05:36:50Z` 至 `05:37:06Z`）
- Job：`Python 3.12 单元测试`（ID `154075101467`），`success`
- 运行页面：<https://github.com/ChenYiFanAccount/softeng-lab1-requirements/actions/runs/49985076442>

全部步骤均为绿色 `success`：

| 步骤 | 名称 | 结论 |
|---|---|---|
| 1 | Set up job | success |
| 2 | 检出代码 | success |
| 3 | 安装 Python 3.12 | success |
| 4 | 安装依赖 | success |
| 5 | 运行全部单元测试 | success |
| 9 | Post 安装 Python 3.12 | success |
| 10 | Post 检出代码 | success |
| 11 | Complete job | success |

页面截图：

- `S9_actions_run_overview.png`：显示工作流名称、`push` 触发事件、`Success` 结论、Job 绿色。
- `S9_actions_job_steps.png`：显示 Job 内全部步骤绿色对勾。

注：GitHub 页面有一条非阻断的 Annotation 警告（`actions/checkout@v4`、`actions/setup-python@v5` 使用的 Node.js 20 已被 GitHub 提示弃用），不影响本次运行与全部步骤通过。未登录状态下 GitHub 的“下载日志全文”接口返回 403；已保存 run/job JSON（含每一步状态与时间）、页面 HTML 和截图作为运行证据，页面上的 “Sign in to view logs” 也可见。

## 3. tkinter / Ubuntu 环境实测

- WSL Ubuntu 版本：Ubuntu 24.04.4 LTS，Python 3.12.3。
- `python3 -c 'import tkinter'` 实测：`tkinter_available=False`（Ubuntu 环境未安装 tkinter 运行库）。
- 测试导入范围检查：`exp4/project/tests` 仅 `test_format_display.py` 导入 `app.ui.format`；`app/ui/format.py` 只导入 `datetime` 与 `app.domain.enums`，不导入 tkinter；`app/ui/__init__.py` 只有 docstring。
- 将项目复制到 WSL 本地 `/tmp/s9-project` 后、在无 tkinter 的 Ubuntu Python 3.12.3 下执行统一命令：
  - `Ran 180 tests in 4.724s` / `OK` / `exit_code=0`；`elapsed_total_ms=3031`（test_timeout_scan 保护阈值内）。
  - 证据：`S9_ubuntu_localcopy_tests_raw.txt`。
- 补充观察：直接在 WSL `/mnt/d` 上运行的首次检查（`S9_ubuntu_tkinter_and_tests_raw.txt`）同样确认 `tkinter_available=False`，但 `test_timeout_scan.py` 的 `tearDownModule` 因 WSL 9p 文件系统较慢耗时 6108ms、超过 5000ms 断言而报 1 个 ERROR；这不是 import tkinter 失败。复制到 WSL 本地文件系统后全绿，且 GitHub Actions 的 `ubuntu-latest + Python 3.12` 运行全绿。
- 结论：本项目 unittest 套件不导入 tkinter/UI 层，Ubuntu 运行器无需 `apt install python3-tk`；GitHub Actions 未安装 python3-tk 仍全部成功，属于实测验证而非臆断。

## 4. D6 边界与提交证据

- 首次 commit 前暂存文件名：`git -c core.quotepath=false diff --cached --name-only` 共 385 项，全部为 `exp4/...` 与 `.github/workflows/ci.yml`；越界暂存文件 0 项。
- `git status --short` 显示 `exp4/` 与 `.github/` 为新增、`homework/` 为仓库既有未跟踪目录（未暂存、未提交）；`git status --short -- exp1 exp2 exp3` 输出为空；`git diff --stat` 输出为空。
- `exp4/.gitignore` 排除 `.venv/`、`__pycache__/`、`*.py[cod]`、`.coverage`、`.pytest_cache/`、`*.db*`、`*.tmp`、`*.log`；`git check-ignore` 实测 `.venv`、`.coverage`、`.db` 被排除。
- 未提交任何凭证；未修改 `exp1/exp2/exp3` 已跟踪文件；未暂存 `homework/`。
- 证据文件：`S9_precommit_git_check_raw.txt`、`S9_commit_raw.txt`、`S9_push_raw.txt`、`S9_ci/ci.yml`（与根 `.github/workflows/ci.yml` 同哈希）、`S9_actions_*` 及截图。

## 5. 交付产物

- `exp4/evidence/S9_ci/S9_ci_report.md`（本报告）
- `exp4/report/S9_ci_report.md`（报告副本）
- `exp4/report/ci.yml`、`exp4/evidence/S9_ci/ci.yml`（工作流原文副本）
- `exp4/report/ci_actions_run_overview.png`、`ci_actions_job_steps.png`、`ci_actions_run.json`、`ci_actions_jobs.json`、`ci_actions_steps_summary.txt`
- `exp4/evidence/S9_ci/S9_actions_run_overview.png`、`S9_actions_job_steps.png`、`S9_actions_run_raw.json`、`S9_actions_jobs_raw.json`、`S9_actions_steps_summary.txt`、`S9_actions_job_page.html`、`S9_actions_job_log_403_raw.txt`

## 6. 结论

S9 持续集成配置已完成：根目录 `ci.yml` 已推送，GitHub Actions 触发 `push` 并全绿（run 49985076442，16s）；tkinter 需求已通过 WSL Ubuntu 无 tkinter 测试与 GitHub Actions 运行双重实测确认；D6 暂存区边界干净。S9 第 1 轮完成，等待豆包验收；未进入 S10。

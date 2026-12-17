# S11 报告与交付包验证记录

日期：2026-12-17

## 1. 报告生成链（D9 验证）

- `pandoc`：NOT_FOUND（证据：`exp4/evidence/S11_report/S11_toolchain_check_raw.txt`）。
- 实际链路：`实验4_实验报告.md` → Python `markdown 3.11.4` → `实验4_实验报告.html` → Google Chrome headless `--print-to-pdf` → `实验4_实验报告.pdf`。
- 解释器：`D:\NJU\softengineering\exp4\.venv\Scripts\python.exe`（Python 3.12.6，markdown 3.11.4）。
- 源文件：`exp4/report/实验4_实验报告.md`（38,356 字节）。
- 输出：`exp4/report/实验4_实验报告.html`（50,605 字节）、`exp4/report/实验4_实验报告.pdf`（960,511 字节）。
- 最终 PDF 校验（`S11_pdf_check_raw.txt`）：15 页、22,470 字符、2 张图片（Actions 概览与 job 步骤截图位于第 11 页）；关键章节关键词全部存在。
- 截图裁剪：Actions 两张截图从原始 1440x2000/1440x2400 裁剪为 1440x816/1440x800，存入 `exp4/report/images/`，已人工目检第 11 页截图清晰可读（工作流名称、push 触发、Success、全部步骤绿色对勾）。

## 2. 交付包组装

- 包目录：`exp4/交付包/实验4_241220024_陈一帆/`
- zip：`exp4/实验4_241220024_陈一帆.zip`
- 组装脚本：`exp4/evidence/S11_report/assemble_package.py`
- 组装原始输出：`exp4/evidence/S11_pack/S11_assembly_raw.txt`
- 规模：zip 1,176,937 字节、134 个条目；解压后包目录 134 个文件、2,157,167 字节。
- 顶层结构：`实验报告.pdf`、`project/`、`analyze/`（`Pylint/`、`deepseek-flash/`、`Bandit/`，每目录仅 `true_positive.json` 与 `false_positive.json`）、`test/`（unit、integration、fuzz）。
- `project/` 已排除 `.venv/`、`__pycache__/`、`.pytest_cache/`、`*.pyc`/`*.pyo`、`*.db`/`-shm`/`-wal`、`.coverage`；`test/` 保留报告、脚本、种子与崩溃样本。

## 3. zip 解压验证

- 验证脚本：`exp4/evidence/S11_report/verify_package.py`
- 原始输出：`exp4/evidence/S11_pack/S11_pack_validation_raw.txt`
- 解压到 `exp4/evidence/S11_pack/unpack_verify/` 后检查：
  - 顶层目录存在，zip 无 `..`/绝对路径坏条目；
  - 必需要素缺失 0；禁用文件/目录 0（无 `.venv`、缓存、`.pyc`、`.db`、`.coverage`）；
  - 6 个 analyze JSON 全部可解析：Pylint TP 1/FP 0、deepseek-flash TP 5/FP 0、Bandit TP 3/FP 1；
  - PDF 可解析：15 页、2 张图片、全部关键章节词存在；
  - 用 `C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe` 在解压后的 `project/` 执行统一命令 `python -m unittest discover -s tests -t tests -v`：**Ran 195 tests in 4.082s / OK / exit=0**；
  - 解压目录未发现测试残留或运行时文件（residue=0）；验证后已清理解压临时目录与临时目录。

## 4. 边界

- 验证过程不修改 `exp1/exp2/exp3`；`exp4/project` 保持 S10 修复后状态，S11 只改报告、交付包、证据与指导文件。

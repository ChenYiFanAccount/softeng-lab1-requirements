# Pylint 分析结果目录

- 阶段 S2 已创建本目录（工具一：Pylint 4.1.4 + astroid 4.3.4，配置 `exp4/project/.pylintrc`）。
- S2 原始输出与正式记录位于 `exp4/evidence/S2_static/`：
  - `S2_static_analysis.md`（正式记录，含 A1 评分/exit code 口径）；
  - `pylint_text_raw.txt`、`pylint_json_raw.json`、`pylint_reports_raw.txt`、`pylint_failunder0_raw.txt`；
  - `pylint_run_meta.json`（命令、耗时、exit code、SHA-256）。
- S5 已完成 TP/FP 定性并写入：
  - `true_positive.json`：1 条（C-PYL-01 / BUG-01 / CWE-772 / `app/infrastructure/report_export.py:13`）；
  - `false_positive.json`：`{}`（0 条）。
  字段包含 `CWE`、`name`、`File`、`Line`、`At`（每工具最多检查 5 条报告）；S5 评估记录见 `exp4/evidence/S5_evaluation/S5_evaluation.md`。

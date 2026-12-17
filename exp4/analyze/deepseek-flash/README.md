# deepseek-flash（S3 大语言模型分析）

- 模型：`deepseek-flash`（provider `deepseek-account`，`reasoningEffort: high`；无独立语义化版本号）。
- 调用方式：2026-12-17 通过 DSH `subagent` 工具发起 4 个独立上下文批次，仅读取 `exp4/project/app` 下的文件并返回候选 JSON；执行者原样保存模型回复后逐条对照真实代码复核。
- 输入范围：`exp4/project/app` 整个包，59 个 `.py` 文件 / 7454 行 / 288422 字节。
- 输入清单：`exp4/evidence/S3_llm/input_manifest.json`（每文件相对路径、行数、字节数、SHA256）。
- 批次与 prompt：`exp4/evidence/S3_llm/S3_batch1_files.txt` ~ `S3_batch4_files.txt`、`S3_prompt_batch1.md` ~ `S3_prompt_batch4.md`。
- 原始回复全文：`raw/S3_model_raw_batch1.txt` ~ `raw/S3_model_raw_batch4.txt`（与 `exp4/evidence/S3_llm/` 中同名文件一致，未删改）。
- 正式记录：`exp4/evidence/S3_llm/S3_llm_analysis.md`（含 17 条候选逐条复核表、误报候选、最终 5 条候选详情）。
- 本目录候选清单：`candidates.json`（S3 最终筛选的 5 条，类型各不相同，对应 S1 植入的 BUG-02~06）。
- S5 已完成 TP/FP 定性并写入：`true_positive.json` 5 条（C-LLM-01..05 全部为 TP；C-LLM-01 CWE 按裁定采用 CWE-675）；`false_positive.json` 为 `{}`（最终 5 条无 FP；S3 筛选阶段的 2 条模型幻觉 FP-LLM-01/02 未进入最终 5 条，记录在 `S3_llm_analysis.md` 与 `exp4/report/分析评估.md`）。
- 复核要点：模型原始 17 条候选中，2 条经代码核对不成立，已列为 FP-LLM-01/02（`inventory.py:69`、`inventory_admin.py:118`）；基线缺陷（幂等键跨账号、改期重叠、审核事务等）复核成立但受 ≤5 条名额限制未列入最终候选。

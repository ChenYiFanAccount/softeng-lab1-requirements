# S5 工具能力评估记录（第1轮）

- 日期：2026-12-17
- 阶段：S5（工具能力评估与 JSON 记录）
- 授权：R10（S4 通过，授权进入 S5）
- 执行边界：只修改 `exp4/analyze/`、`exp4/report/`、`exp4/evidence/` 与 `exp4/项目阶段指导.md`；未修改 `exp4/project`。

## 1. 输入与依据

- S2 Pylint 候选：`analyze/Pylint/`、`evidence/S2_static/S2_static_analysis.md`（C-PYL-01，1 条）；
- S3 deepseek-flash 候选：`analyze/deepseek-flash/`、`evidence/S3_llm/S3_llm_analysis.md`（最终 5 条 C-LLM-01..05；原始 17 条复核记录同文件）；
- S4 Bandit 候选：`analyze/Bandit/`、`evidence/S4_Bandit/S4_Bandit_analysis.md`（4 条 C-BAN-01..04）；
- R05-A2/R08/R10 的 CWE 口径裁定：
  - C-LLM-01 的 CWE 使用 CWE-675（模型原文 CWE-404 保留在 S3 记录）；
  - BUG-04 的 Bandit 候选使用工具原文 CWE-259，报告注明与 CWE-798 的映射；
  - C-BAN-04 代表 16 条 B608，其余 15 条列入报告附录。

## 2. 运行证据（只读）

- 脚本：`evidence/S5_evaluation/S5_verify_evidence.py`
- 命令：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe evidence\S5_evaluation\S5_verify_evidence.py`
- 环境：基础 Python 3.12.6，`PYTHONDONTWRITEBYTECODE=1`，cwd=`D:\NJU\softengineering\exp4`
- 原始输出：`evidence/S5_evaluation/S5_verify_evidence_raw.txt`
- 关键结果：
  - BUG-01：`file_exists=True size=0 bytes`、`handle_closed=False tracked_handles=1`
  - BUG-02：`run_return=0 close_calls=2`
  - BUG-03：`exception=TypeError: 'NoneType' object is not subscriptable`
  - BUG-04：`MAINTENANCE_PASSWORD='HtlMaint@2025'`、校验 True
  - BUG-05：`captured_command='ping -n 1 127.0.0.1 & whoami'`、`captured_kwargs={'shell': True, 'capture_output': True, 'check': False, 'text': True}`
  - BUG-06：`pickle_payload_len=31`、`arbitrary_callable_invoked=True`
  - C-BAN-04：`_BOOKING_COLUMNS` 为常量列名；参数化查询 `rows=0`
- 另引用 S1 触发证据：`evidence/S1_defect_triggers_raw.txt`（D1–D6 输出与上述一致）。

## 3. 逐条判定结果

### 3.1 Pylint（1 条）

| 候选 | 对应 | CWE | File:Line | 判定 | 证据 |
|---|---|---|---|---|---|
| C-PYL-01 | BUG-01 | CWE-772 | `app/infrastructure/report_export.py:13` | TP | R1732；S5 运行 `handle_closed=False tracked_handles=1` |
| — | — | — | — | FP 0 条 | `false_positive.json={}` |

### 3.2 deepseek-flash（最终 5 条）

| 候选 | 对应 | CWE | File:Line | 判定 | 证据 |
|---|---|---|---|---|---|
| C-LLM-01 | BUG-02 | CWE-675 | `app/ui/app.py:174-176` | TP | S5 运行 `close_calls=2` |
| C-LLM-02 | BUG-03 | CWE-476 | `app/infrastructure/db/hotel_repository.py:26` | TP | S5 运行 `TypeError: 'NoneType' object is not subscriptable` |
| C-LLM-03 | BUG-04 | CWE-798 | `app/infrastructure/security.py:67` | TP | 明文常量存在，校验 True |
| C-LLM-04 | BUG-05 | CWE-78 | `app/infrastructure/ops.py:11` | TP | 捕获命令含 `& whoami`，`shell=True` |
| C-LLM-05 | BUG-06 | CWE-502 | `app/infrastructure/security.py:77` | TP | `pickle.loads` 触发 `os.getpid`，`arbitrary_callable_invoked=True` |
| — | — | — | — | FP 0 条（最终 5 条） | `false_positive.json={}` |

- S3 筛选阶段另有 2 条模型幻觉（FP-LLM-01 `app/domain/inventory.py:69`、FP-LLM-02 `app/ui/screens/inventory_admin.py:118`），已在 S3 复核记录中判定为不成立；它们未进入最终 5 条，不计入正式候选统计。

### 3.3 Bandit（4 条）

| 候选 | 对应 | CWE | File:Line | 判定 | 证据 |
|---|---|---|---|---|---|
| C-BAN-01 | BUG-05 | CWE-78 | `app/infrastructure/ops.py:12` | TP | B602；`shell=True`；S5 捕获命令 |
| C-BAN-02 | BUG-06 | CWE-502 | `app/infrastructure/security.py:77` | TP | B301；S5 `pickle.loads` 触发任意可调用对象 |
| C-BAN-03 | BUG-04 | CWE-259（映射 CWE-798） | `app/infrastructure/security.py:67` | TP | B105；明文常量存在 |
| C-BAN-04 | 基线 SQL 代表 | CWE-89 | `app/infrastructure/db/booking_repository.py:83` | FP | f-string 仅注入常量 `_BOOKING_COLUMNS`；`booking_no` 用 `?` 参数；S5 参数化查询 `rows=0` |

## 4. 检出矩阵（BUG-01~06 × 三工具）

| 缺陷 | Pylint | deepseek-flash（最终） | Bandit |
|---|---|---|---|
| BUG-01 | 检出 TP | 模型原始有，未入最终 5 条（与 Pylint 重复） | 未检出 |
| BUG-02 | 未检出 | 检出 TP | 未检出 |
| BUG-03 | 未检出 | 检出 TP | 未检出 |
| BUG-04 | 未检出 | 检出 TP | 检出 TP（CWE-259/CWE-798 映射） |
| BUG-05 | 未检出 | 检出 TP | 检出 TP |
| BUG-06 | 未检出 | 检出 TP | 检出 TP |

## 5. TP/FP 数量与误报率

口径：`FP 率 = FP 候选数 / 该工具纳入 S5 评估的候选总数`；`精确率 = TP/(TP+FP)`；植入缺陷检出率另按 `/6` 计算。

| 工具 | 候选数 | TP | FP | FP 率 | 精确率 | 植入缺陷检出（/6） |
|---|---:|---:|---:|---:|---:|---:|
| Pylint 4.1.4 | 1 | 1 | 0 | 0% | 100% | 1/6 |
| deepseek-flash（最终 5 条） | 5 | 5 | 0 | 0% | 100% | 5/6（原始 6/6，BUG-01 未入最终 5 条） |
| Bandit 1.9.4 | 4 | 3 | 1 | 25% | 75% | 3/6 |

- 正式候选集合计：10 条，TP=9，FP=1，候选级误报率 10%，精确率 90%。
- 未纳入正式候选的原始告警：Bandit B608 其余 15 条（附录）、B404/B403 导入告警 2 条；LLM 筛选阶段 2 条幻觉；均未计入上述正式候选统计。

## 6. JSON 文件与字段校验

- 已写入：
  - `analyze/Pylint/true_positive.json`（1 条）、`false_positive.json`（0 条）
  - `analyze/deepseek-flash/true_positive.json`（5 条）、`false_positive.json`（0 条）
  - `analyze/Bandit/true_positive.json`（3 条）、`false_positive.json`（1 条）
- 字段：每条均含 `CWE`、`name`、`File`、`Line`、`At`；`File` 为 `exp4/project` 相对路径，`Line` 为十进制字符串。
- 校验脚本：`evidence/S5_evaluation/S5_validate_json.py`；输出：`evidence/S5_evaluation/S5_validate_json_raw.txt`，结果 `ALL_OK=True`、exit=0：所有 JSON 合法 UTF-8，编号连续，File 存在，At 可在对应源码中找到。

## 7. 报告材料

- `exp4/report/分析评估.md` 已写入：逐条判定、检出矩阵、TP/FP 数量与误报率、误报原因分析、三工具能力对比、类似项目推荐工具组合、基线补充记录、Bandit B608 其余 15 条附录。
- 误报原因总结：Bandit 规则缺少数据流/上下文导致 B608 常量拼接误报；Pylint 规则域偏质量/资源、安全覆盖弱；LLM 在契约/调用路径上会过度推断（2 条幻觉）；三工具 CWE 归类差异需保留原文并注明映射。

## 8. 自检

- 三工具候选均逐条给出代码/运行证据；未凭置信度定性。
- 每工具正式检查条目 ≤5（1/5/4）。
- JSON 字段、编号、UTF-8、At 片段均校验通过（`ALL_OK=True`）。
- S5 未修改 `exp4/project`；边界/哈希与残留检查见 `evidence/S5_evaluation/S5_boundary_check_raw.txt`。
- 未进入 S6，等待豆包评审。

## 9. 待决/提交评审

- 无阻塞待决；请豆包确认 S5 候选判定、JSON 与报告材料。

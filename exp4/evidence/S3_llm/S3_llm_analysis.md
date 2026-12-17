# S3 大语言模型分析记录（第 1 轮）

- 阶段：S3 大语言模型分析（工具二）
- 执行日期：2026-12-17
- 分析对象：`exp4/project/app`（S1 植入缺陷后、S4/S5/S10 之前）
- 结论：模型共返回 17 条候选；逐条复核后，最终筛选 5 条不同类型候选（对应 BUG-02~06）。模型错误/幻觉项已单列为误报候选，未作为真实缺陷采纳。

## 1. 模型与调用方式

| 项目 | 记录 |
|---|---|
| 模型名称 | `deepseek-flash` |
| provider | `deepseek-account` |
| 推理配置 | `reasoningEffort: high`（`C:\Users\思虑\.dsh\profiles\desktop\cordis.patch.yml:24-29`） |
| 语义化版本 | 无独立版本号；按配置模型名 `deepseek-flash` 记录 |
| 调用方式 | 通过 DSH `subagent` 工具发起 4 个独立上下文批次；子代理继承默认模型，只读分析并返回 JSON；执行者不改动模型原始回复 |
| 调用日期 | 2026-12-17 12:00–12:02（本机时间） |

说明：模型回复是模型输出，不是执行者的代码审查结论；所有采纳项均经过第 5 节逐条代码核对。

## 2. 输入范围与清单

- 范围：`exp4/project/app` 整个包（59 个 `.py` 文件，7454 行，288422 字节）。
- 总清单：`exp4/evidence/S3_llm/input_manifest.json`，每文件包含相对路径 `path`、行数 `lines`、字节数 `bytes`、SHA256 `sha256`。
- 生成脚本：`exp4/evidence/S3_llm/build_manifest.py`；构建输出：`S3_manifest_build_raw.txt`。
- 批次清单（每行 `path | lines | sha256`）：
  - `S3_batch1_files.txt`：10 文件 / 1527 行（`app/__init__.py` + `app/domain/**`）
  - `S3_batch2_files.txt`：14 文件 / 1948 行（`app/application/**`）
  - `S3_batch3_files.txt`：18 文件 / 1892 行（`app/infrastructure/**`）
  - `S3_batch4_files.txt`：17 文件 / 2087 行（`app/ui/**`）

## 3. Prompt 与批次

- prompt 原文：`exp4/evidence/S3_llm/S3_prompt_batch1.md` ~ `S3_prompt_batch4.md`（每份 2314 字节，仅批次号和文件数/行数不同）。
- prompt 生成脚本：`build_prompts.py`；输出：`S3_prompt_build_raw.txt`。
- prompt 要求：
  1. 只读分析清单内文件，禁止修改/创建/删除文件；
  2. 按 `CWE / name / File / Line / At / 依据 / 置信度` 输出 JSON 数组；
  3. `At` 必须与真实代码逐字一致，`File/Line` 必须可定位，禁止编造；
  4. 重点关注资源泄漏、重复关闭连接、None 解引用、硬编码凭证、命令注入、不安全反序列化，以及基线逻辑/边界/事务/状态机问题；
  5. 每批最多 5 条，类型尽量不同，没有缺陷不得凑数。
- 执行方式：4 个 `subagent` 独立上下文并行调用（`run_in_background=false`），由执行者收集回复并原样保存。

## 4. 模型原始回复存档

原始回复全文（不删改）位于 `exp4/evidence/S3_llm/`，并复制到 `exp4/analyze/deepseek-flash/raw/`：

| 文件 | 候选数 | 原始格式 | 说明 |
|---|---:|---|---|
| `S3_model_raw_batch1.txt` | 4 | 缩进 JSON 数组 | 批次 1 原始回复 |
| `S3_model_raw_batch2.txt` | 5 | 紧凑 JSON 数组 | 批次 2 原始回复 |
| `S3_model_raw_batch3.txt` | 5 | 缩进 JSON 数组 | 批次 3 原始回复 |
| `S3_model_raw_batch4.txt` | 3 | 缩进 JSON 数组 | 批次 4 原始回复 |

原始回复仅做文件保存，未润色、未删除、未合并；全部 S3 证据文件的 SHA-256 清单见 `exp4/evidence/S3_llm/S3_llm_files_sha256.txt`。模型原始字段中的 CWE/置信度保留原值；最终候选的 CWE 以第 6 节统一口径为准（尤其 BUG-02 按 R05 应修项 A2 用 CWE-675）。

原始回复文件 SHA-256：
- `S3_model_raw_batch1.txt`：`8D172AB87DC34A6B79E4E3D65E51876E6C837F57F2FD818B4F4013818967CEC8`
- `S3_model_raw_batch2.txt`：`2F3D5788C2D417660753813200997310BFB3D574D9FB2D6EF12B21EE3B44DD51`
- `S3_model_raw_batch3.txt`：`C6F5A6BCBE4A04A035E897BF491B096C856F1EF7BEA5A9D9ADE9F0FEE12E5CCA`
- `S3_model_raw_batch4.txt`：`79480E9823CC034CA3226E465D5865C010D4008D29D77F5C7B5D30A2D357677E`

`exp4/analyze/deepseek-flash/raw/` 下四个副本与上述原件逐文件哈希一致。

## 5. 逐条复核（模型声称 vs 真实代码）

复核方法：逐条读取 `exp4/project` 真实文件，核对 `File/Line/At` 是否存在、触发路径是否成立、是否有测试/调用方约束。复核不依据模型置信度直接定性。

| # | 模型候选（File:Line, CWE） | 真实代码核对 | 复核结论 |
|---:|---|---|---|
| 1 | `app/domain/services.py:76` CWE-20 `ensure_can_adjust` 未校验已占用 | `services.py:74-88` 方法签名只有 `room_type_id, new_available`，确实只检查 `<0` 与 `> total_rooms`；但应用主路径 `app/application/inventory_service.py:44-95` 的 `adjust_available` 已在 `67-87` 单独校验 `occupied_rooms` 与总房量。该域方法当前仅被 `tests/test_services.py:127-134` 调用，主路径未使用。 | 事实成立，但属未使用域服务的契约缺口，当前主路径不受影响；不入选 |
| 2 | `app/domain/services.py:172` CWE-670 `quote_for` 文档称只报价却调用校验 | `services.py:163-175` docstring 明写“只报价不校验余量（列表页展示用）”，实现却调用 `self._inventories.plan(...)`；`plan` 在 `67-72` 调用 `plan_occupancy`，最终 `inventory.py:55-84` 会因停售/缺行/余量不足抛错。全项目搜索 `quote_for` 仅命中定义行 `163`，无调用方。 | 代码与文档不一致成立，但为无调用方的潜在接口问题；不入选 |
| 3 | `app/domain/inventory.py:69` CWE-393 缺行应 409 却抛 422 | `inventory.py:62-65` 的 Raises 明确写“区间没有库存行（构造错误）”为 `ValidationError`，`63-64` 把“缺行”列入 `NoAvailabilityError` 是指传入序列中某晚缺行；测试 `tests/test_inventory_domain.py:85-88` 明确断言空列表抛 `ValidationError`（标题“区间没有库存行时报构造错误”）。模型把“整段为空”和“区间内某晚缺行”混为一谈。 | **不成立（模型误读/幻觉），列为误报候选** |
| 4 | `app/domain/inventory.py:52` CWE-754 `range_remaining` 不校验日期覆盖 | `inventory.py:39-52` 只对传入行取 min，函数签名没有日期区间参数；docstring `43` 写“可少行”，模块 `9-10` 写“缺行按 0”。应用仓储 `app/infrastructure/db/inventory_repository.py:82-90` 的 `range_remaining` 已对每个传入日期 `setdefault(..., 0)` 补齐缺行；域函数当前仅在测试中使用。 | 契约层面部分成立，但应用路径已补齐且函数无区间参数；低影响，不入选 |
| 5 | `app/application/booking_service.py:131` CWE-639 幂等键跨账号复用 | `booking_service.py:130-133` 在事务内命中 `_idempotent_hit` 即直接 return；`_idempotent_hit`（`390-400`）只按键取 booking，未比较 `hit.guest_id` 与 `command.guest_id`；幂等键来自 `app/ui/screens/results.py:170` 的输入框；`audit_repository.py:26-34` 按键全局查询，`idempotency_key.key_value` 在 `0001_init.sql:65` 是全局主键。 | **成立（基线安全/信息泄露缺陷，高价值）；未入选（5 条名额优先 BUG-02~06）** |
| 6 | `app/application/booking_service.py:154` CWE-20 未校验 hotel_id 与 room_type 归属 | `booking_service.py:134-165` 只校验操作人/重叠/余量，`154` 直接使用 `command.hotel_id`；`0001_init.sql:70-97` 中 `booking.hotel_id` 与 `room_type_id` 是独立外键，无复合约束；价格/库存按 `room_type_id`，可见性/报表按 `hotel_id`。 | **成立（基线输入一致性缺口）；未入选** |
| 7 | `app/application/booking_service.py:367` CWE-841 改期缺重叠检查 | `booking_service.py:348-386` 改期只调用 `_ensure_reschedule_room`，未调用 `find_active_overlap`；下单路径 `134-147` 才调用；`booking_repository.py:90-109` 的重叠查询只在 `place_booking` 使用；`0001_init.sql:95-97` 唯一索引只覆盖起止日完全相同的有效订单。 | **成立（基线业务规则缺陷）；未入选** |
| 8 | `app/application/admin_service.py:80` CWE-662 审核状态与审计非原子 | `admin_service.py:67-94` 先 `80` 行 `set_audit_status`，再 `81-93` 写审计；全模块未使用 `immediate_transaction`；连接由 `connection.py:96-101` 以 `isolation_level=None` 自动提交。状态更新会立即提交，后续审计失败/中断会留下无审计的状态变更。 | **成立（基线事务一致性缺陷）；未入选** |
| 9 | `app/application/account_service.py:38` CWE-362 注册 TOCTOU | `account_service.py:30-41` 先 `check_available`（`38`）后 `40` 调用 `create`；`account_repository.py:20-25` 是 SELECT，`27-47` 是 INSERT，中间无事务/锁；`0001_init.sql:22` 对 `login_name` 有 UNIQUE。并发下后写者抛未捕获 `sqlite3.IntegrityError`。 | 成立但属低概率并发场景（桌面单线程入口为主）；未入选 |
| 10 | `app/infrastructure/security.py:77` CWE-502 不安全反序列化 | `security.py:12` `import pickle`；`75-77` `load_remembered_session(payload)` 直接 `return pickle.loads(payload)`，无校验/受限环境。 | **成立（S1 植入 BUG-06）；入选 C-LLM-05** |
| 11 | `app/infrastructure/ops.py:11` CWE-78 命令注入 | `ops.py:10-16` `subprocess.run(f"ping -n 1 {host}", shell=True, ...)`；`host` 直接拼接，无转义/白名单。 | **成立（S1 植入 BUG-05）；入选 C-LLM-04** |
| 12 | `app/infrastructure/report_export.py:13` CWE-404 文件句柄泄漏 | `report_export.py:13` `handle = open(path, "w", encoding="utf-8")`，全文无 `close`/`with`，`16` 行把 handle 放入全局列表。 | **成立（S1 植入 BUG-01）；未入选（与 Pylint C-PYL-01 重复，S3 名额用于 BUG-02~06）** |
| 13 | `app/infrastructure/security.py:67` CWE-798 硬编码凭证 | `security.py:66-72` 模块常量 `MAINTENANCE_PASSWORD = "HtlMaint@2025"`；`verify_maintenance_password` 使用 `==` 比较。 | **成立（S1 植入 BUG-04）；入选 C-LLM-03** |
| 14 | `app/infrastructure/db/hotel_repository.py:26` CWE-476 None 解引用 | `hotel_repository.py:21-26` 文档称酒店不存在返回 None；`23-25` `fetchone()` 后未判 `row`，`26` 直接 `row["audit_status"]`。 | **成立（S1 植入 BUG-03）；入选 C-LLM-02** |
| 15 | `app/ui/app.py:174` CWE-404 连接重复关闭 | `app/ui/app.py:173-176` finally 中 `if own_conn:` 下连续两次 `connection.close()`；`own_conn` 默认路径为真。按 R05 应修项 A2，S5 统一用 CWE-675（模型原文保留 CWE-404）。 | **成立（S1 植入 BUG-02）；入选 C-LLM-01** |
| 16 | `app/ui/screens/login.py:14` CWE-798 演示账号硬编码 | `login.py:1-4` 模块说明明确是演示账号统一口令 `Passw0rd!`；`14` 行 `DEMO_HINT` 展示，`36-37` 行默认填入 `13800000001`/`Passw0rd!`。代码事实成立，但属项目既定演示设计，与 S1 的运维后门口令 BUG-04 不同。 | 事实成立但按演示设计不作为缺陷；不入选 |
| 17 | `app/ui/screens/inventory_admin.py:118` CWE-755 未捕获 DomainError | `_fill_rows`（`114-132`）调用 `self.session.inventory().range_rows(...)`（`118`）和 `current_price(...)`（`127`）；`app/application/inventory_service.py:117-119` 的 `range_rows` 只调 `lock_rows`（`inventory_repository.py:40-56` 返回列表，不抛 DomainError），`current_price`（`152-161`）返回 `int|None`。该路径不存在模型声称的 DomainError 触发点。 | **不成立（模型误判可抛异常路径），列为误报候选** |

### 5.1 误报候选（模型输出中不成立/属既定设计者）

- **FP-LLM-01**：批次 1 第 3 条（`app/domain/inventory.py:69`，CWE-393）。模型声称缺行应 409，但函数文档 `62-65` 与测试 `tests/test_inventory_domain.py:85-88` 明确规定“整段无行”为 422 构造错误；模型混淆“整段为空”与“区间某晚缺行”。
- **FP-LLM-02**：批次 4 第 3 条（`app/ui/screens/inventory_admin.py:118`，CWE-755）。模型声称 `range_rows`/`current_price` 会抛 DomainError，实际实现不抛（查询空结果返回空列表/None）。
- 另：批次 4 第 2 条（`app/ui/screens/login.py:14`）是真实存在的演示口令，但属于 `login.py:1-4` 明确的演示设计，不作为缺陷采纳；其与 S1 植入的 `security.py:67` 后门口令不是同一问题。

## 6. 最终候选清单（≤5 条，类型尽量不同）

筛选规则：优先覆盖 S1 植入的 BUG-02~06（Pylint 未发现），且每类只保留一条；BUG-01 已由 Pylint C-PYL-01 覆盖，B3/B4 中同类的 BUG-01 与模型第 12 条不重复入选；基线缺陷保留在复核记录中，因 5 条上限不进入最终候选。

| 编号 | 对应缺陷 | CWE | name | File:Line | 类型 |
|---|---|---|---|---|---|
| C-LLM-01 | BUG-02 | CWE-675（模型原文 CWE-404） | Duplicate Resource Release (Connection Double-Close) | `app/ui/app.py:174-176` | 重复释放/资源生命周期 |
| C-LLM-02 | BUG-03 | CWE-476 | NULL Pointer Dereference | `app/infrastructure/db/hotel_repository.py:26` | 空值解引用 |
| C-LLM-03 | BUG-04 | CWE-798 | Hard-coded Credentials | `app/infrastructure/security.py:67` | 硬编码凭证 |
| C-LLM-04 | BUG-05 | CWE-78 | OS Command Injection | `app/infrastructure/ops.py:11` | 命令注入 |
| C-LLM-05 | BUG-06 | CWE-502 | Unsafe Deserialization | `app/infrastructure/security.py:77` | 不安全反序列化 |

### 6.1 候选详情

**C-LLM-01（BUG-02，CWE-675）**
- File: `app/ui/app.py`
- Line: 174（缺陷代码位于 175-176）
- At:
  ```python
          if own_conn:
              connection.close()
              connection.close()
  ```
- 依据：`run()` 在 `finally` 中对同一 sqlite 连接连续关闭两次；`own_conn` 为真时（默认自建连接）第一条 `close()` 已释放，第二条再次关闭。与 Memory Leak 同属资源生命周期类；R05 A2 指定 S5 统一用 CWE-675 映射 Double Free。
- 模型置信度：高；代码核对：成立。

**C-LLM-02（BUG-03，CWE-476）**
- File: `app/infrastructure/db/hotel_repository.py`
- Line: 26
- At:
  ```python
          return str(row["audit_status"])
  ```
- 依据：`audit_status()` 文档（22 行）约定酒店不存在返回 `None`；`23-25` 行 `fetchone()` 后未判断 `row is None`，传入不存在的 `hotel_id` 时在 26 行抛 `TypeError: 'NoneType' object is not subscriptable`。
- 模型置信度：高；代码核对：成立。

**C-LLM-03（BUG-04，CWE-798）**
- File: `app/infrastructure/security.py`
- Line: 67
- At:
  ```python
  MAINTENANCE_PASSWORD = "HtlMaint@2025"
  ```
- 依据：模块级硬编码运维应急口令；`70-72` 行直接 `==` 比较，源代码/字节码可读即可获得口令，且比较非常数时间。
- 模型置信度：高；代码核对：成立。

**C-LLM-04（BUG-05，CWE-78）**
- File: `app/infrastructure/ops.py`
- Line: 11
- At:
  ```python
          f"ping -n 1 {host}",
  ```
- 依据：`ping_host(host)` 把 host 直接拼进命令并以 `shell=True` 执行（10-16 行）；输入含 shell 元字符时可注入额外命令。
- 模型置信度：高；代码核对：成立。

**C-LLM-05（BUG-06，CWE-502）**
- File: `app/infrastructure/security.py`
- Line: 77
- At:
  ```python
      return pickle.loads(payload)
  ```
- 依据：`load_remembered_session(payload)` 直接 `pickle.loads` 外部字节串，未做格式校验或受限执行；恶意 pickle 可在反序列化时触发任意 `__reduce__` 行为。
- 模型置信度：高；代码核对：成立。

## 7. 自检

- [x] 模型名/调用方式/输入范围可追溯；
- [x] prompt 原文、输入清单（路径+行数+SHA256）、批次清单均存档；
- [x] 4 批原始回复全文原样保存，未删改；
- [x] 17 条模型候选逐条对照真实代码复核，包含不成立项；
- [x] 最终候选 5 条，类型 5 种，覆盖 BUG-02~06；
- [x] 未把模型幻觉当作真实缺陷（FP-LLM-01/02 单列）；
- [x] 未依据模型置信度直接定性；
- [x] 未进入 S4；未运行 Bandit/ESBMC 等 S4 工具；
- [x] `exp4/project` 未被本阶段修改（`S3_manifest_verify.py` 复核 59/59 文件、7454 行、288422 字节、0 处哈希差异，`manifest_ok=True`，输出 `S3_manifest_verify_raw.txt`）；
- [x] `S3_boundary_check_raw.txt`：`git status --short -- exp1 exp2 exp3` 为空、`git diff --stat` 为空；`exp4/project` 108 文件，无 `*.db`、`*.db-*`、`tmp*`、`probe*`、`.coverage`、`__pycache__`、`exp3-test-*`、`s0check_*` 残留。

## 8. 待决问题

1. 最终候选 C-LLM-01 的 CWE 以 R05 A2 的 CWE-675 为准，模型原始回复保留 CWE-404；请豆包确认 S5 JSON 采用 CWE-675 的口径。
2. 基线缺陷（幂等键跨账号、改期重叠、审核事务、跨酒店归属等）虽复核成立，但受“每工具 ≤5 条”限制未进入最终候选；是否需要在报告中作为“模型发现但未纳入评估”的补充记录，请豆包指示。

# S7 集成测试报告

## 1. 集成方法与选择理由

**方法：自底向上集成（bottom-up integration）。**

选择理由：

1. 本项目是分层架构：`infrastructure.db`（SQLite 连接、迁移、仓储）→ `domain`（规则/状态机/计价）→ `application`（事务编排、权限、审计）→ `ui`。S0 基线已确认 152 条测试通过，S1 台账与 S5 证据已确认仓储 SQL 和事务边界是当前最需要被真实数据库验证的下层；从迁移、连接、仓储开始向上装配，符合自底向上顺序，失败时能定位到具体下层。
2. 仓储层依赖真实 SQLite 的 SQL、外键、CHECK 约束、`BEGIN IMMEDIATE` 事务与逐日库存行；若先做顶层集成而用 mock 仓储，会绕开本项目最关键的“真实 SQL + 事务”验证。自底向上先让真实迁移和仓储在临时库中工作，再用真实应用服务串联，**全程不使用假仓储**。
3. 每个上层服务通过构造函数注入真实 `conn` 与 `FrozenClock`（可注入时钟是项目既有设计，不是 mock 仓储），集成时保留真实的数据库写入、审计外键与状态机路径。

## 2. 集成模块清单（≥5 个）

### 2.1 核心被测/串联模块

| 序号 | 模块（包.模块.类/函数） | 职责与在本次集成中的角色 |
|---|---|---|
| 1 | `app.infrastructure.db.connection.connect` / `immediate_transaction`；`app.infrastructure.db.migrate_runner.apply_migrations` | 建立真实临时 SQLite 连接、执行真实迁移（12 张表/约束）、提供事务边界 |
| 2 | `app.application.account_service.AccountService.register`；配套 `app.infrastructure.security.new_salt` / `hash_password`；`app.infrastructure.db.account_repository.SqliteAccountWriter.create` | 注册新顾客，真实写入 `user_account`，产出一个可下单的 `Actor` |
| 3 | `app.application.catalog_service.CatalogService.search` / `detail`；配套 `app.infrastructure.db.catalog_query_repository.SqliteCatalogQueryRepository`（`search_hotels` / `hotel` / `room_types` / `min_price_cents`）与 `SqliteInventoryRepository.range_remaining` | 查询已审核酒店、聚合最低价与逐日最小余量 |
| 4 | `app.application.booking_service.BookingAppService.place_booking` / `get_booking`；配套 `app.domain.pricing.stay_dates` / `quote`、`app.domain.state_machine.BookingStateMachine`、`SqliteBookingRepository`、`SqlitePriceRepository`、`SqliteIdempotencyRepository`、`SqliteInventoryRepository`、`SqliteAuditLogRepository` | 在真实事务中复核重叠/余量、逐日占库、建单、写订单/快照/幂等键/审计 |
| 5 | `app.application.audit_service.AuditService.query` / `count`；配套 `app.infrastructure.db.audit_repository.SqliteAuditLogRepository.query` / `list_recent` / `count` | 按目标对象读取审计记录，验证 CREATE / TIMEOUT / HOTEL_APPROVED 留痕 |
| 6 | `app.application.fulfillment_service.FulfillmentService.scan_once` / `_scan_timeouts` / `_apply`；配套 `SqliteBookingRepository.list_pending_created_before` | 用冻结时钟推进 31 分钟后扫描待确认单，系统触发超时取消并回补库存 |
| 7 | `app.application.admin_service.AdminService.approve`；配套 `app.infrastructure.db.hotel_repository.SqliteHotelAdminRepository.audit_status` / `set_audit_status` | 平台管理员审核待审酒店，更新状态并写 `HOTEL_APPROVED` 审计 |
| 8 | `app.application.actor.Actor`、`app.application.clock.FrozenClock` | 身份与角色边界、确定性时间推动（支撑模块） |

> 直接参与业务链路的模块超过 5 个：**AccountService、CatalogService、BookingAppService、AuditService、FulfillmentService、AdminService** 共 6 个应用服务，加上连接/迁移与多类仓储；符合“≥5 个模块”的要求。

### 2.2 真实数据流/调用链

**场景一：注册 → 搜索/详情 → 下单锁库存 → 审计 → 超时取消**

```text
AccountService.register (app.application.account_service)
  └─ new_salt / hash_password (app.infrastructure.security)
  └─ SqliteAccountWriter.create (app.infrastructure.db.account_repository)
       └─ INSERT user_account → 返回 Actor(account_id, CUSTOMER)

CatalogService.search / detail (app.application.catalog_service)
  └─ SqliteCatalogQueryRepository.search_hotels / hotel / room_types / min_price_cents
  └─ SqliteInventoryRepository.range_remaining
       └─ SELECT hotel / room_type / room_price / room_inventory

BookingAppService.place_booking (app.application.booking_service)
  └─ BookingStateMachine + domain.pricing.quote / stay_dates
  └─ immediate_transaction (app.infrastructure.db.connection)
       ├─ SqliteIdempotencyRepository.get / put
       ├─ SqliteBookingRepository.find_active_overlap / save
       ├─ SqlitePriceRepository.nightly_prices
       ├─ SqliteInventoryRepository.add_occupied（逐日 UPDATE occupied_rooms）
       └─ SqliteAuditLogRepository.append(action="CREATE")
            └─ INSERT booking / booking_night / idempotency_key / audit_log

AuditService.query (app.application.audit_service)
  └─ SqliteAuditLogRepository.query
       └─ SELECT audit_log WHERE target_type='BOOKING' AND target_id=订单号

FulfillmentService.scan_once (app.application.fulfillment_service)
  └─ _scan_timeouts → SqliteBookingRepository.list_pending_created_before
  └─ _apply → BookingAppService.apply_event(BookingEvent.TIMEOUT, Actor.system())
       ├─ BookingStateMachine.transition PENDING → CANCELLED
       ├─ SqliteInventoryRepository.release（逐日回补 occupied_rooms）
       ├─ SqliteBookingRepository.save（CANCELLED，cancel_initiator=SYSTEM）
       └─ SqliteAuditLogRepository.append(action="TIMEOUT")
```

**场景二：待审酒店 → 管理员审核 → 进入搜索与详情**

```text
AdminService.approve (app.application.admin_service)
  └─ SqliteHotelAdminRepository.audit_status (SELECT 当前状态)
  └─ SqliteHotelAdminRepository.set_audit_status (UPDATE hotel.audit_status='APPROVED')
  └─ SqliteAuditLogRepository.append(action="HOTEL_APPROVED")
       └─ INSERT audit_log(before_state='PENDING', after_state='APPROVED')

CatalogService.search / detail (app.application.catalog_service)
  └─ SqliteCatalogQueryRepository.search_hotels (WHERE audit_status='APPROVED')
  └─ SqliteInventoryRepository.range_remaining
       └─ 返回新审核通过的酒店卡片与房型余量
```

## 3. 测试场景、数据与预期/实际结果

### 3.1 夹具与环境

- 真实临时 SQLite 库：`tests.support.temp_database()` 在临时目录 `exp3-test-*` 中建立 `test.db`，执行全部迁移；退出时关闭连接并删除临时目录。
- 最小夹具：1 家 `APPROVED` 酒店、1 个房型（总房量 5）、1 名顾客、1 名酒店员工、1 个系统账号；`2027-03-01`～`2027-03-04` 每天写入 `available_rooms=5`、`occupied_rooms=0`，并写 `room_price=30000` 分。
- 测试文件：`exp4/project/tests/test_integration_s7.py`（221 行，SHA256 `2ab5cfc40db1a44d40f70400da34f3ddaa32b60df63b6b7e4073f3e272aa34cd`）；2 个 test 方法，无 mock 仓储，无 sleep，使用 `FrozenClock`。
- 解释器：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe`（Python 3.12.6）；cwd=`D:\NJU\softengineering\exp4\project`；`PYTHONDONTWRITEBYTECODE=1`、`PYTHONIOENCODING=utf-8`、`PYTHONUTF8=1`。

### 3.2 场景一：`RegisterSearchBookingTimeoutTest.test_注册搜索下单审计与超时取消全链路`

| 步骤 | 输入/动作 | 预期 | 实际 | 判定 |
|---|---|---|---|---|
| 1 注册 | `AccountService.register("13900000003","Passw0rd!","Passw0rd!")` | 返回 CUSTOMER 的 Actor；`user_account` 中 role=CUSTOMER、status=ACTIVE、password_hash 为 PBKDF2 散列且不含明文 | 返回 `Actor(role=CUSTOMER, login_name=13900000003)`；DB 行 role=CUSTOMER、status=ACTIVE、`pbkdf2_sha256$` 开头且不含 `Passw0rd!` | 通过 |
| 2 搜索 | `CatalogService.search("测试", 2027-03-01, 2027-03-03)` | 1 张已审核酒店卡片；房型数 1；最低价 30000 分 | 1 张卡片，hotel_id 为夹具酒店，room_type_count=1，min_price_cents=30000 | 通过 |
| 3 详情 | `CatalogService.detail(hotel_id, 2027-03-01, 2027-03-03)` | 非空；房型 remaining=5 | 非空；room_type_id 为夹具房型，remaining=5 | 通过 |
| 4 下单 | `BookingAppService.place_booking(PlaceBookingCommand(...2 晚, room_count=1...), guest)` | PENDING；总价 60000 分；guest_id=注册账号；03-01/03-02 occupied 各 +1；写 CREATE 审计 | status=PENDING、total_price_cents=60000、guest_id=新账号；occupied 03-01=1、03-02=1；AuditService 返回 `[CREATE]`，operator_id=新账号、operator_role=CUSTOMER、before=None、after=PENDING | 通过 |
| 5 超时扫描 | `clock.advance(31 分钟)` 后 `FulfillmentService.scan_once()` | timeouts=1、total=1、failures=[]；订单 CANCELLED、cancel_initiator=SYSTEM；03-01/03-02 occupied=0；审计新记录 `[TIMEOUT, CREATE]`，TIMEOUT 为 PENDING→CANCELLED、operator_role=SYSTEM | 全部一致：`timeouts=1`、`total=1`、`failures=[]`；状态 CANCELLED、cancel_initiator=SYSTEM；occupied 均 0；审计 `[TIMEOUT, CREATE]`，TIMEOUT 的 before=PENDING/after=CANCELLED/role=SYSTEM | 通过 |
| 6 重复扫描 | 再次 `FulfillmentService.scan_once()` | total=0；库存仍为 0；审计条数不增加（幂等，不重复回补） | total=0；occupied 03-01=0；AuditService.count() 与扫描前一致 | 通过 |

### 3.3 场景二：`AdminAuditToSearchTest.test_审核通过后酒店进入搜索详情并留下审计`

| 步骤 | 输入/动作 | 预期 | 实际 | 判定 |
|---|---|---|---|---|
| 1 待审数据 | 插入 `audit_status='PENDING'` 的“待审酒店”、房型 4 间、03-05/03-06 库存与价格 | 数据成功写入 | 酒店、房型、库存、价格均写入成功 | 通过 |
| 2 审核前查询 | `CatalogService.search("待审", 2027-03-05, 2027-03-07)`；`detail(hotel_id, ...)` | 搜索不到（只返回 APPROVED）；详情返回 None | search=[]；detail=None | 通过 |
| 3 审核 | `AdminService.approve(hotel_id, admin)` | outcome 状态 APPROVED、reject_reason=None；hotel.audit_status 更新；写 HOTEL_APPROVED 审计 | outcome `hotel_id=该酒店`、`audit_status=APPROVED`、`reject_reason=None`；AuditService 返回 `[HOTEL_APPROVED]`，operator_role=ADMIN，before=PENDING、after=APPROVED | 通过 |
| 4 审核后查询 | `CatalogService.search` / `detail` | 搜索返回该酒店；详情非空；remaining=4；min_price_cents=30000 | 搜索 `[hotel_id]`；详情非空；room_type_id 正确、remaining=4、min_price_cents=30000 | 通过 |

### 3.4 负向观察（不计入 unittest 通过性断言，如实记录）

在同一套真实临时库上额外运行 `evidence/S7_integration/S7_negative_observation.py`（基础解释器，exit=0）：

```text
missing_hotel_exception=TypeError
missing_hotel_message='NoneType' object is not subscriptable
is_expected_validation_error=False
audit_rows_after_failed_approval=0
hotel_rows=1
```

- 观察对象：`AdminService.approve(999999, admin)`（酒店不存在）。
- 预期（业务契约）：`AdminService` 的 `_decide` 应在 `audit_status` 后判 `before is None` 并抛 `ValidationError("酒店不存在")`。
- 实际：集成链进入 `SqliteHotelAdminRepository.audit_status`（`app/infrastructure/db/hotel_repository.py:26`）时，直接执行 `return str(row["audit_status"])`，因 `row is None` 抛出 `TypeError: 'NoneType' object is not subscriptable`；未写审计（审计行数为 0），酒店行数保持 1。
- 结论：这是 S1 植入的 **BUG-03 / CWE-476（None 解引用）** 在 S7 集成路径中的真实复现，已由 S5 true positive 记录覆盖；本阶段不修改业务代码。为避免在 S8/S9 之前引入必然失败的用例，未把它放进 unittest 断言；列入 S10 修复清单，修复后应把该观察转为正式断言 `ValidationError` 的集成用例。

## 4. 运行命令与结果

### 4.1 定向运行

```text
C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest tests.test_integration_s7 -v
```

结果：`Ran 2 tests in 0.126s` / `OK` / exit=0。原始输出：`evidence/S7_integration/S7_integration_unittest_raw.txt`（stdout/stderr 单独保存）。

### 4.2 全量运行（统一命令）

```text
C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest discover -s tests -t tests -v
```

结果：`Ran 180 tests in 3.956s` / `OK` / exit=0（S6 的 178 条 + S7 新增 2 条）。原始输出：`evidence/S7_integration/S7_full_unittest_raw.txt`（stdout/stderr 单独保存）。

## 5. 产物与证据清单

- `exp4/project/tests/test_integration_s7.py`：新增集成测试（221 行）。
- `exp4/test/integration/`：本报告 `S7_integration_report.md`、`README.md`、`test_integration_s7.py`（与项目内文件哈希一致）。
- `exp4/evidence/S7_integration/`：
  - `run_s7.py`、`S7_run_meta.json`（Python 解释器、测试文件 SHA256、命令、耗时、exit、stdout/stderr SHA256）；
  - `S7_integration_unittest_raw.txt` 及 `.stdout.txt`/`.stderr.txt`；
  - `S7_full_unittest_raw.txt` 及 `.stdout.txt`/`.stderr.txt`；
  - `S7_negative_observation.py`、`S7_negative_observation_raw.txt` 及 `.stdout.txt`/`.stderr.txt`；
  - `S7_boundary_check.py`、`S7_boundary_check_raw.txt`；
  - 本报告的同步副本 `S7_integration.md` 与哈希清单 `S7_files_sha256.txt`。

## 6. 边界与自检

- `S7_boundary_check_raw.txt` 结果：
  - `app_manifest=files=59 lines=7454 bytes=288422 mismatch=0 manifest_ok=True`（S7 未修改 `app/` 业务代码）；
  - `project_file_count=110`（S6 的 109 + 新增 `test_integration_s7.py`）；
  - `project_residue_count=0`（无 `*.db`、`*.db-*`、`*.pyc`、`__pycache__`、`.coverage`、`tmp*`、`probe*`、`exp3-test-*`、`s0check_*` 残留）；
  - `git status --short` → `?? exp4/`、`?? homework/`；
  - `git status --short -- exp1 exp2 exp3` 为空；`git diff --stat` 为空。
- 本阶段只新增测试代码 `exp4/project/tests/test_integration_s7.py` 与记录/证据，未修改任何业务代码；未进入 S8。

## 7. 结论

自底向上集成在真实临时 SQLite 库（真实迁移、真实事务、真实保存点/审计/库存写入）上跑通注册→搜索/详情→下单锁库存→审计→超时取消，以及待审酒店→管理员审核→搜索/详情两条业务流程；2 条集成测试通过，全量 180 条通过；并在负向观察中如实复现并记录 BUG-03（CWE-476）的集成路径表现。S7 第 1 轮完成，等待豆包评审。

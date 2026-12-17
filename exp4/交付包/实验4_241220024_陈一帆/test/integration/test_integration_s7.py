"""S7 集成测试：真实 SQLite 上的注册、搜索、下单、审计、超时取消与酒店审核链路。

采用自底向上集成：先让迁移/连接/仓储在真实临时库上可用，再逐层装配应用服务，
最后用真实业务流程串联 AccountService、CatalogService、BookingAppService、
AuditService、FulfillmentService 与 AdminService。全程不使用假仓储、不修改业务代码。
"""

from __future__ import annotations

import sys
import unittest
from contextlib import ExitStack
from datetime import date, datetime, timedelta
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

try:  # `python -m unittest tests.test_integration_s7`
    from tests import support
except ImportError:  # `python -m unittest discover -s tests -t tests`
    import support  # type: ignore[no-redef]

from app.application.account_service import AccountService
from app.application.actor import Actor
from app.application.admin_service import AdminService
from app.application.audit_service import AuditService
from app.application.booking_service import BookingAppService
from app.application.catalog_service import CatalogService
from app.application.clock import FrozenClock
from app.application.commands import PlaceBookingCommand
from app.application.fulfillment_service import FulfillmentService
from app.domain.enums import ActorRole, BookingStatus

#: 主流程的入住区间（夹具里逐日放了 5 间库存）
CHECK_IN = date(2027, 3, 1)
CHECK_OUT = date(2027, 3, 3)

#: 建单时刻：入住日前，且远离 no-show 的当地 23:59 截点
CREATED_AT = datetime(2027, 2, 28, 10, 0, 0)

#: 夹具覆盖的日期
STAY_DATES = ("2027-03-01", "2027-03-02", "2027-03-03", "2027-03-04")


class IntegrationTestBase(unittest.TestCase):
    """公共装配：真实临时库 + 迁移 + 最小夹具 + 冻结时钟。"""

    def setUp(self) -> None:
        self._stack = ExitStack()
        self.conn, self.path = self._stack.enter_context(support.temp_database())
        self.fix = support.insert_fixture(self.conn)
        for day in STAY_DATES:
            support.insert_inventory(self.conn, self.fix["room_type_id"], day, 5)
        self.clock = FrozenClock(CREATED_AT)

    def tearDown(self) -> None:
        self._stack.close()

    def occupied(self, day: str) -> int:
        """直接查库读取某日占用量，不以应用层返回值代替数据库事实。"""
        row = self.conn.execute(
            "SELECT occupied_rooms FROM room_inventory WHERE room_type_id = ? AND stay_date = ?",
            (self.fix["room_type_id"], day),
        ).fetchone()
        return int(row["occupied_rooms"])

    def audit_actions(self, target_type: str, target_id: str) -> list[str]:
        """经 AuditService 取某对象的审计动作（新记录在前）。"""
        audits = AuditService(self.conn).query(target_type, target_id)
        return [log.action for log in audits]


class RegisterSearchBookingTimeoutTest(IntegrationTestBase):
    """场景一：注册新顾客 → 搜索/详情 → 下单锁库存 → 审计 → 超时扫描取消并回补库存。"""

    def test_注册搜索下单审计与超时取消全链路(self) -> None:
        # 1. 账号模块：真实 PBKDF2 散列写入 user_account，返回可下单的 Actor
        accounts = AccountService(self.conn)
        guest = accounts.register("13900000003", "Passw0rd!", confirm="Passw0rd!")
        self.assertEqual(guest.role, ActorRole.CUSTOMER)
        self.assertEqual(guest.login_name, "13900000003")
        row = self.conn.execute(
            "SELECT login_name, password_hash, role, status FROM user_account WHERE id = ?",
            (guest.account_id,),
        ).fetchone()
        self.assertEqual(row["login_name"], "13900000003")
        self.assertEqual(row["role"], "CUSTOMER")
        self.assertEqual(row["status"], "ACTIVE")
        self.assertTrue(row["password_hash"].startswith("pbkdf2_sha256$"))
        self.assertNotIn("Passw0rd!", row["password_hash"])

        # 2. 查询模块：只返回已审核酒店，详情余量来自真实 room_inventory
        catalog = CatalogService(self.conn)
        cards = catalog.search("测试", CHECK_IN, CHECK_OUT)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0].hotel_id, self.fix["hotel_id"])
        self.assertEqual(cards[0].room_type_count, 1)
        self.assertEqual(cards[0].min_price_cents, 30000)
        detail = catalog.detail(self.fix["hotel_id"], CHECK_IN, CHECK_OUT)
        self.assertIsNotNone(detail)
        self.assertEqual(detail.room_types[0].room_type_id, self.fix["room_type_id"])
        self.assertEqual(detail.room_types[0].remaining, 5)

        # 3. 订单模块：真实事务内复核余量、逐日占库、建单、写审计
        bookings = BookingAppService(self.conn, clock=self.clock)
        booking = bookings.place_booking(
            PlaceBookingCommand(
                guest_id=guest.account_id,
                hotel_id=self.fix["hotel_id"],
                room_type_id=self.fix["room_type_id"],
                check_in_date=CHECK_IN,
                check_out_date=CHECK_OUT,
                room_count=1,
                idempotency_key="s7-integration-key",
            ),
            guest,
        )
        self.assertEqual(booking.status, BookingStatus.PENDING)
        self.assertEqual(booking.total_price_cents, 60000)
        self.assertEqual(booking.guest_id, guest.account_id)
        self.assertEqual(self.occupied("2027-03-01"), 1)
        self.assertEqual(self.occupied("2027-03-02"), 1)

        # 4. 审计模块：CREATE 记录由新注册顾客发起
        audits = AuditService(self.conn).query("BOOKING", booking.booking_no)
        self.assertEqual([log.action for log in audits], ["CREATE"])
        self.assertEqual(audits[0].operator_id, guest.account_id)
        self.assertEqual(audits[0].operator_role, "CUSTOMER")
        self.assertEqual(audits[0].before_state, None)
        self.assertEqual(audits[0].after_state, "PENDING")

        # 5. 履约模块：时钟推进 31 分钟后扫描，PENDING 超时取消并释放占用
        self.clock.advance(timedelta(minutes=31))
        fulfillment = FulfillmentService(self.conn, clock=self.clock, booking_service=bookings)
        report = fulfillment.scan_once()
        self.assertEqual(report.timeouts, 1)
        self.assertEqual(report.total, 1)
        self.assertEqual(report.failures, [])
        reloaded = bookings.get_booking(booking.booking_no, guest)
        self.assertEqual(reloaded.status, BookingStatus.CANCELLED)
        self.assertEqual(reloaded.cancel_initiator, "SYSTEM")
        self.assertEqual(self.occupied("2027-03-01"), 0)
        self.assertEqual(self.occupied("2027-03-02"), 0)
        self.assertEqual(
            self.audit_actions("BOOKING", booking.booking_no),
            ["TIMEOUT", "CREATE"],
        )
        timeout_log = AuditService(self.conn).query("BOOKING", booking.booking_no)[0]
        self.assertEqual(timeout_log.before_state, "PENDING")
        self.assertEqual(timeout_log.after_state, "CANCELLED")
        self.assertEqual(timeout_log.operator_role, "SYSTEM")

        # 6. 幂等扫描：再次扫描不重复回补库存、不新增审计
        counts_before = AuditService(self.conn).count()
        second = fulfillment.scan_once()
        self.assertEqual(second.total, 0)
        self.assertEqual(self.occupied("2027-03-01"), 0)
        self.assertEqual(AuditService(self.conn).count(), counts_before)


class AdminAuditToSearchTest(IntegrationTestBase):
    """场景二：待审核酒店 → 平台管理员审核通过 → 酒店进入搜索与详情。"""

    def _insert_pending_hotel(self) -> tuple[int, int]:
        stamp = "2026-11-25 00:00:00"
        hotel_id = int(
            self.conn.execute(
                "INSERT INTO hotel (name, address, phone, description, audit_status, created_at)"
                " VALUES (?, ?, ?, ?, 'PENDING', ?)",
                ("待审酒店", "待审路 1 号", "010-11111111", "S7 集成测试", stamp),
            ).lastrowid
        )
        room_type_id = int(
            self.conn.execute(
                "INSERT INTO room_type (hotel_id, name, bed_type, area_sqm, capacity, total_rooms)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (hotel_id, "待审大床房", "大床 1.8m", 30, 2, 4),
            ).lastrowid
        )
        support.insert_inventory(self.conn, room_type_id, "2027-03-05", 4)
        support.insert_inventory(self.conn, room_type_id, "2027-03-06", 4)
        return hotel_id, room_type_id

    def test_审核通过后酒店进入搜索详情并留下审计(self) -> None:
        hotel_id, room_type_id = self._insert_pending_hotel()
        catalog = CatalogService(self.conn)
        date_in = date(2027, 3, 5)
        date_out = date(2027, 3, 7)

        # 未审核：搜索与详情都不可见
        self.assertEqual(catalog.search("待审", date_in, date_out), [])
        self.assertIsNone(catalog.detail(hotel_id, date_in, date_out))

        # 审核模块：真实 UPDATE hotel + 追加 audit_log
        admin = Actor(0, ActorRole.PLATFORM_ADMIN, login_name="admin")
        outcome = AdminService(self.conn, clock=self.clock).approve(hotel_id, admin)
        self.assertEqual(outcome.hotel_id, hotel_id)
        self.assertEqual(outcome.audit_status, "APPROVED")
        self.assertIsNone(outcome.reject_reason)

        # 审计模块：审核动作与前后状态可查询
        audits = AuditService(self.conn).query("HOTEL", str(hotel_id))
        self.assertEqual([log.action for log in audits], ["HOTEL_APPROVED"])
        self.assertEqual(audits[0].operator_role, "ADMIN")
        self.assertEqual(audits[0].before_state, "PENDING")
        self.assertEqual(audits[0].after_state, "APPROVED")

        # 查询模块：审核通过后酒店可见，详情返回真实余量与最低价
        cards = catalog.search("待审", date_in, date_out)
        self.assertEqual([card.hotel_id for card in cards], [hotel_id])
        detail = catalog.detail(hotel_id, date_in, date_out)
        self.assertIsNotNone(detail)
        self.assertEqual(detail.room_types[0].room_type_id, room_type_id)
        self.assertEqual(detail.room_types[0].remaining, 4)
        self.assertEqual(detail.room_types[0].min_price_cents, 30000)


if __name__ == "__main__":
    unittest.main()

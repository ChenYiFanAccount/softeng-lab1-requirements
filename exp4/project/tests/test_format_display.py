"""展示格式化子功能单元测试（S6）。

被测对象：``app/ui/format.py`` 的 10 个纯展示格式化函数。
边界：只验证整数分/千分比到展示字符串的转换、日期/时刻格式与枚举码到中文标签；
不涉及 Tkinter 窗口、事件循环、数据库或金额/价格业务计算。
"""

from __future__ import annotations

import sys
import unittest
from datetime import date, datetime
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from app.ui.format import (  # noqa: E402
    account_status_text,
    audit_status_text,
    day_text,
    event_text,
    holiday_status_text,
    moment_text,
    money,
    permille,
    role_text,
    status_text,
)


class MoneyDisplayTest(unittest.TestCase):
    """整数分转人民币展示字符串。"""

    def test_未配价返回占位符(self) -> None:
        self.assertEqual(money(None), "—")

    def test_零金额保留两位小数(self) -> None:
        self.assertEqual(money(0), "¥0.00")

    def test_整元金额补足两位小数(self) -> None:
        self.assertEqual(money(12300), "¥123.00")

    def test_仅角分金额补足两位小数(self) -> None:
        self.assertEqual(money(5), "¥0.05")

    def test_负金额符号在货币符号之前(self) -> None:
        self.assertEqual(money(-12345), "-¥123.45")


class PermilleDisplayTest(unittest.TestCase):
    """千分比整数转一位小数百分比。"""

    def test_整千分比显示一位小数(self) -> None:
        self.assertEqual(permille(1250), "125.0%")

    def test_不足一个百分点(self) -> None:
        self.assertEqual(permille(5), "0.5%")

    def test_零千分比(self) -> None:
        self.assertEqual(permille(0), "0.0%")

    def test_负千分比(self) -> None:
        self.assertEqual(permille(-5), "-0.5%")


class DateAndMomentDisplayTest(unittest.TestCase):
    """日期与本地时刻展示。"""

    def test_空日期返回占位符(self) -> None:
        self.assertEqual(day_text(None), "—")

    def test_纯日期按ISO格式显示(self) -> None:
        self.assertEqual(day_text(date(2026, 12, 17)), "2026-12-17")

    def test_日期时间只取日期部分(self) -> None:
        self.assertEqual(
            day_text(datetime(2026, 12, 17, 23, 59, 59)),
            "2026-12-17",
        )

    def test_空时刻返回占位符(self) -> None:
        self.assertEqual(moment_text(None), "—")

    def test_本地时刻显示到分钟(self) -> None:
        self.assertEqual(
            moment_text(datetime(2026, 12, 17, 8, 5, 59)),
            "2026-12-17 08:05",
        )


class StatusDisplayTest(unittest.TestCase):
    """枚举码转中文，未知码原样返回。"""

    def test_订单各状态码转中文(self) -> None:
        expected = {
            "PENDING": "待确认",
            "CONFIRMED": "已确认",
            "CHECKED_IN": "已入住",
            "CHECKED_OUT": "已退房",
            "CANCELLED": "已取消",
            "NO_SHOW": "未入住",
        }
        for code, label in expected.items():
            with self.subTest(code=code):
                self.assertEqual(status_text(code), label)

    def test_未知订单状态码原样返回(self) -> None:
        self.assertEqual(status_text("LEGACY"), "LEGACY")

    def test_订单各事件码转中文(self) -> None:
        expected = {
            "CONFIRM": "酒店确认",
            "REJECT": "酒店拒单",
            "TIMEOUT": "超时未确认（系统）",
            "CHECK_IN": "办理入住",
            "AUTO_CHECK_IN": "系统次日默认置为已入住",
            "CANCEL": "取消订单",
            "NO_SHOW": "标记未入住",
            "CHECK_OUT": "办理退房",
        }
        for code, label in expected.items():
            with self.subTest(code=code):
                self.assertEqual(event_text(code), label)

    def test_未知订单事件码原样返回(self) -> None:
        self.assertEqual(event_text("CREATE"), "CREATE")

    def test_操作者角色转中文(self) -> None:
        expected = {
            "CUSTOMER": "顾客",
            "HOTEL_STAFF": "酒店工作人员",
            "PLATFORM_ADMIN": "平台管理员",
            "SYSTEM": "系统",
        }
        for code, label in expected.items():
            with self.subTest(code=code):
                self.assertEqual(role_text(code), label)

    def test_未知角色码原样返回(self) -> None:
        self.assertEqual(role_text("GUEST"), "GUEST")

    def test_酒店审核状态转中文(self) -> None:
        self.assertEqual(audit_status_text("PENDING"), "待审核")
        self.assertEqual(audit_status_text("APPROVED"), "已通过")
        self.assertEqual(audit_status_text("REJECTED"), "已驳回")

    def test_未知酒店审核状态码原样返回(self) -> None:
        self.assertEqual(audit_status_text("UNKNOWN"), "UNKNOWN")

    def test_账号状态转中文(self) -> None:
        self.assertEqual(account_status_text("ACTIVE"), "正常")
        self.assertEqual(account_status_text("DISABLED"), "停用")

    def test_未知账号状态码原样返回(self) -> None:
        self.assertEqual(account_status_text("FROZEN"), "FROZEN")

    def test_节假日状态转中文(self) -> None:
        self.assertEqual(holiday_status_text("ENABLED"), "启用")
        self.assertEqual(holiday_status_text("DISABLED"), "停用")

    def test_未知节假日状态码原样返回(self) -> None:
        self.assertEqual(holiday_status_text("PAUSED"), "PAUSED")


if __name__ == "__main__":
    unittest.main()

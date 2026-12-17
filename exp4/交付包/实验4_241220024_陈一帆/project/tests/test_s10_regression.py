"""S10 缺陷修复回归测试：覆盖 S1 台账中已修复的 BUG-01 至 BUG-06。

本文件只新增回归测试，不修改业务代码；各用例验证的是修复后的安全行为：
资源释放、重复关闭、None 解引用、硬编码凭证、命令注入与不安全反序列化。
"""

from __future__ import annotations

import ast
import pickle
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

try:  # `python -m unittest tests.test_s10_regression`
    from tests import support
except ImportError:  # `python -m unittest discover -s tests -t tests`
    import support  # type: ignore[no-redef]

from app.application.actor import Actor
from app.application.admin_service import AdminService
from app.domain.enums import ActorRole
from app.domain.errors import ValidationError
from app.infrastructure import ops, report_export, security
from app.infrastructure.db.hotel_repository import SqliteHotelAdminRepository


class Bug01ReportExportTest(unittest.TestCase):
    """BUG-01 资源泄漏：with 语句必须关闭文件句柄并写出完整内容。"""

    def test_导出内容写入文件(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.csv"
            report_export.export_report(str(path), [["a", "b"], ["1", "2"]])
            self.assertEqual(path.read_text(encoding="utf-8"), "a,b\n1,2\n")
        self.assertFalse(hasattr(report_export, "_OPEN_EXPORTS"))

    def test_导出结束后关闭文件句柄(self) -> None:
        class _FakeHandle:
            def __init__(self) -> None:
                self.entered = False
                self.closed = False
                self.written: list[str] = []

            def __enter__(self) -> "_FakeHandle":
                self.entered = True
                return self

            def __exit__(self, exc_type: object, exc: object, tb: object) -> bool:
                self.closed = True
                return False

            def write(self, text: str) -> None:
                self.written.append(text)

        fake = _FakeHandle()
        with mock.patch("builtins.open", return_value=fake):
            report_export.export_report("unused.csv", [["a", "b"]])
        self.assertTrue(fake.entered)
        self.assertTrue(fake.closed)
        self.assertEqual(fake.written, ["a,b\n"])


class Bug02DuplicateCloseTest(unittest.TestCase):
    """BUG-02 重复关闭连接：run() 的 finally 中只能保留一次 close 调用。"""

    def test_run_finally_只关闭连接一次(self) -> None:
        source = (_PROJECT_ROOT / "app" / "ui" / "app.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        run_node = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == "run"
        )
        close_calls = [
            node
            for node in ast.walk(run_node)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "close"
        ]
        self.assertEqual(len(close_calls), 1)


class Bug03HotelAuditStatusTest(unittest.TestCase):
    """BUG-03 None 解引用：不存在酒店时返回 None，审核时给出 ValidationError。"""

    def setUp(self) -> None:
        self._stack = ExitStack()
        self.conn, self.path = self._stack.enter_context(support.temp_database())
        self.fix = support.insert_fixture(self.conn)
        self.admin = Actor(0, ActorRole.PLATFORM_ADMIN, login_name="admin")

    def tearDown(self) -> None:
        self._stack.close()

    def test_酒店不存在时返回None(self) -> None:
        repo = SqliteHotelAdminRepository(self.conn)
        self.assertIsNone(repo.audit_status(999999))

    def test_酒店存在时返回审核状态(self) -> None:
        repo = SqliteHotelAdminRepository(self.conn)
        self.assertEqual(repo.audit_status(self.fix["hotel_id"]), "APPROVED")

    def test_审核不存在酒店抛ValidationError且不写审计(self) -> None:
        with self.assertRaises(ValidationError) as context:
            AdminService(self.conn).approve(999999, self.admin)
        self.assertIn("酒店不存在", str(context.exception))
        count = self.conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        self.assertEqual(count, 0)
        hotel_count = self.conn.execute("SELECT COUNT(*) FROM hotel").fetchone()[0]
        self.assertEqual(hotel_count, 1)


class Bug04HardcodedCredentialTest(unittest.TestCase):
    """BUG-04 硬编码凭证：源码与模块中不得残留运维明文口令。"""

    def test_移除硬编码运维口令(self) -> None:
        self.assertFalse(hasattr(security, "MAINTENANCE_PASSWORD"))
        self.assertFalse(hasattr(security, "verify_maintenance_password"))
        source = (_PROJECT_ROOT / "app" / "infrastructure" / "security.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("HtlMaint@2025", source)
        self.assertNotIn("MAINTENANCE_PASSWORD", source)


class Bug05PingHostTest(unittest.TestCase):
    """BUG-05 命令注入：ping_host 使用参数列表、不经过 shell，并拒绝非法 host。"""

    def test_使用参数列表且不使用shell(self) -> None:
        with mock.patch.object(ops.subprocess, "run") as run_mock:
            run_mock.return_value = mock.Mock(returncode=0)
            self.assertEqual(ops.ping_host("127.0.0.1"), 0)
            args, kwargs = run_mock.call_args
            self.assertEqual(args[0], ["ping", "-n", "1", "127.0.0.1"])
            self.assertIs(kwargs.get("shell", False), False)

    def test_拒绝命令注入字符(self) -> None:
        with mock.patch.object(ops.subprocess, "run") as run_mock:
            with self.assertRaises(ValueError):
                ops.ping_host("127.0.0.1 & whoami")
            run_mock.assert_not_called()

    def test_拒绝以连字符开头的主机名(self) -> None:
        with self.assertRaises(ValueError):
            ops.ping_host("-c 1 evil")

    def test_返回ping退出码(self) -> None:
        with mock.patch.object(
            ops.subprocess, "run", return_value=mock.Mock(returncode=7)
        ):
            self.assertEqual(ops.ping_host("localhost"), 7)


class Bug06SessionDeserializationTest(unittest.TestCase):
    """BUG-06 不安全反序列化：只接受 JSON 对象，不允许执行 pickle 载荷。"""

    def test_合法JSON会话可恢复(self) -> None:
        payload = b'{"account_id": 1, "role": "CUSTOMER"}'
        self.assertEqual(
            security.load_remembered_session(payload),
            {"account_id": 1, "role": "CUSTOMER"},
        )

    def test_非法JSON抛ValueError(self) -> None:
        with self.assertRaises(ValueError):
            security.load_remembered_session(b"{not-json")

    def test_非对象JSON抛ValueError(self) -> None:
        with self.assertRaises(ValueError):
            security.load_remembered_session(b"[1, 2]")

    def test_pickle载荷不执行可调用对象(self) -> None:
        class _Evil:
            def __reduce__(self):
                return (print, ("S10_PICKLE_EXECUTION_MARKER",))

        payload = pickle.dumps(_Evil())
        with mock.patch("builtins.print") as print_mock:
            with self.assertRaises(ValueError):
                security.load_remembered_session(payload)
        print_mock.assert_not_called()
        source = (_PROJECT_ROOT / "app" / "infrastructure" / "security.py").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("import pickle", source)


if __name__ == "__main__":
    unittest.main()

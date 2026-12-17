"""S10 修复后行为验证：只读项目代码并运行最小触发，记录 BUG-01..06 的修复结果。"""

from __future__ import annotations

import ast
import contextlib
import io
import pickle
import sys
import tempfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
for entry in (str(PROJECT), str(PROJECT / "tests")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import support  # noqa: E402
from app.application.actor import Actor  # noqa: E402
from app.application.admin_service import AdminService  # noqa: E402
from app.domain.enums import ActorRole  # noqa: E402
from app.domain.errors import ValidationError  # noqa: E402
from app.infrastructure import ops, report_export, security  # noqa: E402
from app.infrastructure.db.hotel_repository import SqliteHotelAdminRepository  # noqa: E402


def check_bug01() -> None:
    print("== BUG-01 resource leak ==")
    with tempfile.TemporaryDirectory(prefix="s10_d1_") as tmp:
        path = Path(tmp) / "report.csv"
        report_export.export_report(str(path), [["a", "b"], ["1", "2"]])
        print("file_written=", path.exists())
        print("file_size=", path.stat().st_size)
        print("content=", path.read_text(encoding="utf-8").replace("\n", "\\n"))
    print("open_exports_attribute=", hasattr(report_export, "_OPEN_EXPORTS"))


def check_bug02() -> None:
    print("== BUG-02 duplicate close ==")
    source = (PROJECT / "app" / "ui" / "app.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    run_node = next(
        node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == "run"
    )
    close_calls = [
        node
        for node in ast.walk(run_node)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "close"
    ]
    print("run_close_call_count=", len(close_calls))


def check_bug03() -> None:
    print("== BUG-03 None deref ==")
    with support.temp_database() as (conn, _path):
        support.insert_fixture(conn)
        repo = SqliteHotelAdminRepository(conn)
        print("missing_status=", repo.audit_status(999999))
        try:
            AdminService(conn).approve(
                999999, Actor(0, ActorRole.PLATFORM_ADMIN, login_name="admin")
            )
        except Exception as error:  # noqa: BLE001 - 记录修复后的实际异常
            print("missing_hotel_exception=", type(error).__name__)
            print("missing_hotel_message=", str(error))
            print("is_expected_validation_error=", isinstance(error, ValidationError))
        else:
            print("missing_hotel_exception=<none>")
            print("is_expected_validation_error=False")
        print(
            "audit_rows_after_failed_approval=",
            conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0],
        )


def check_bug04() -> None:
    print("== BUG-04 hardcoded credential ==")
    print("maintenance_password_attr=", hasattr(security, "MAINTENANCE_PASSWORD"))
    print("verify_function_attr=", hasattr(security, "verify_maintenance_password"))
    source = (PROJECT / "app" / "infrastructure" / "security.py").read_text(encoding="utf-8")
    print("plaintext_in_source=", "HtlMaint@2025" in source)


def check_bug05() -> None:
    print("== BUG-05 command injection ==")
    with mock.patch.object(ops.subprocess, "run") as run_mock:
        run_mock.return_value = mock.Mock(returncode=0)
        ops.ping_host("127.0.0.1")
        args, kwargs = run_mock.call_args
        print("command_args=", args[0])
        print("shell_kwarg=", kwargs.get("shell", "<absent>"))
    try:
        ops.ping_host("127.0.0.1 & whoami")
    except Exception as error:  # noqa: BLE001 - 记录修复后的实际异常
        print("injection_exception=", type(error).__name__)
        print("injection_message=", str(error))


def check_bug06() -> None:
    print("== BUG-06 unsafe deserialization ==")

    class _Evil:
        def __reduce__(self):
            return (print, ("S10_PICKLE_EXECUTION_MARKER",))

    payload = pickle.dumps(_Evil())
    captured = io.StringIO()
    with contextlib.redirect_stdout(captured):
        try:
            security.load_remembered_session(payload)
        except Exception as error:  # noqa: BLE001 - 记录修复后的实际异常
            print("pickle_payload_exception=", type(error).__name__)
            print("is_expected_value_error=", isinstance(error, ValueError))
    print("pickle_marker_executed=", "S10_PICKLE_EXECUTION_MARKER" in captured.getvalue())
    print(
        "valid_json_result=",
        security.load_remembered_session(b'{"account_id": 1, "role": "CUSTOMER"}'),
    )
    source = (PROJECT / "app" / "infrastructure" / "security.py").read_text(encoding="utf-8")
    print("pickle_import_in_source=", "import pickle" in source)


def main() -> int:
    check_bug01()
    check_bug02()
    check_bug03()
    check_bug04()
    check_bug05()
    check_bug06()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

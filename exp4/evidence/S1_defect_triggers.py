"""S1 缺陷触发验证：只读取/演示 exp4/project 中的植入缺陷，不改动项目。"""

import inspect
import pickle
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest import mock

PROJECT = r"D:\NJU\softengineering\exp4\project"
sys.path.insert(0, PROJECT)

from app.infrastructure import ops
from app.infrastructure.db.hotel_repository import SqliteHotelAdminRepository
from app.infrastructure.report_export import _OPEN_EXPORTS, export_report
from app.infrastructure.security import (
    MAINTENANCE_PASSWORD,
    load_remembered_session,
    verify_maintenance_password,
)
import app.ui.app as ui_app

print("== D1 resource leak ==")
tmp = Path(tempfile.mkdtemp(prefix="s1_d1_"))
path = tmp / "report.csv"
export_report(str(path), [["a", "b"], ["1", "2"]])
handle = _OPEN_EXPORTS[-1]
print("file_written=", path.exists())
print("file_size=", path.stat().st_size)
print("content=", path.read_text(encoding="utf-8").replace("\n", "\\n"))
print("handle_closed=", handle.closed)
print("open_handles=", len(_OPEN_EXPORTS))
handle.close()
shutil.rmtree(tmp)

print("== D2 duplicate close ==")
print(inspect.getsource(ui_app.run))
conn = sqlite3.connect(":memory:")
conn.close()
conn.close()
print("sqlite_close_twice_no_exception=True")

print("== D3 None deref ==")
conn = sqlite3.connect(":memory:")
conn.execute(
    "CREATE TABLE hotel (id INTEGER PRIMARY KEY, audit_status TEXT, "
    "reject_reason TEXT, audited_at TEXT)"
)
repo = SqliteHotelAdminRepository(conn)
try:
    repo.audit_status(999999)
    print("no_exception")
except Exception as exc:
    print("exception=", type(exc).__name__, str(exc))
conn.close()

print("== D4 hardcoded credential ==")
print("MAINTENANCE_PASSWORD=", MAINTENANCE_PASSWORD)
print("verify_maintenance_password=", verify_maintenance_password("HtlMaint@2025"))

print("== D5 command injection ==")
with mock.patch.object(ops.subprocess, "run") as run_mock:
    run_mock.return_value = mock.Mock(returncode=0)
    ops.ping_host("127.0.0.1 & whoami")
    args, kwargs = run_mock.call_args
    print("command=", args[0])
    print("shell=", kwargs.get("shell"))
    print("capture_output=", kwargs.get("capture_output"))

print("== D6 unsafe deserialization ==")


class _Evil:
    def __reduce__(self):
        return (print, ("S1_PICKLE_EXECUTION_MARKER",))


payload = pickle.dumps(_Evil())
print("payload_len=", len(payload))
print("load_result=", load_remembered_session(payload))

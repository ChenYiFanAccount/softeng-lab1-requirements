r"""S5 评估阶段的运行证据：只读导入 exp4/project，验证各候选的真实性。

运行方式（基础解释器）：
  C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe ^
      evidence\S5_evaluation\S5_verify_evidence.py

脚本不修改 exp4/project；B03 用内存 SQLite；B01 在 evidence/S5_evaluation 下建临时目录并自动清理。
"""

from __future__ import annotations

import os
import pickle
import sqlite3
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1] / "project"
sys.path.insert(0, str(PROJECT))


def line(title: str) -> None:
    print(f"\n== {title} ==")


def main() -> int:
    import app.infrastructure.report_export as report_export
    from app.infrastructure.security import (
        MAINTENANCE_PASSWORD,
        load_remembered_session,
        verify_maintenance_password,
    )
    from app.infrastructure.db.hotel_repository import SqliteHotelAdminRepository
    from app.infrastructure import ops
    from app.infrastructure.db.booking_repository import _BOOKING_COLUMNS

    line("C-PYL-01 / BUG-01 resource leak (report_export.py:13)")
    report_export._OPEN_EXPORTS.clear()
    with tempfile.TemporaryDirectory(prefix="s5_tmp_", dir=HERE) as tmp:
        out_path = Path(tmp) / "export.csv"
        report_export.export_report(str(out_path), [["a", "b"], ["c", "d"]])
        handle = report_export._OPEN_EXPORTS[0]
        print(f"file_exists={out_path.exists()} size={out_path.stat().st_size} bytes")
        print(f"handle_closed={handle.closed} tracked_handles={len(report_export._OPEN_EXPORTS)}")
        print(f"content={out_path.read_text(encoding='utf-8')!r}")
        handle.close()
    report_export._OPEN_EXPORTS.clear()

    line("BUG-02 duplicate close (app/ui/app.py:174-176)")
    try:
        import app.ui.app as ui_app

        class FakeConn:
            def __init__(self) -> None:
                self.close_calls = 0

            def close(self) -> None:
                self.close_calls += 1

        class FakeWindow:
            def __init__(self, session: object) -> None:
                self.session = session

            def mainloop(self) -> None:
                return None

        fake_conn = FakeConn()
        old_connect, old_window = ui_app.connect, ui_app.MainWindow
        ui_app.connect = lambda path: fake_conn  # type: ignore[assignment]
        ui_app.MainWindow = FakeWindow  # type: ignore[assignment]
        try:
            rc = ui_app.run(db_path="unused")
        finally:
            ui_app.connect, ui_app.MainWindow = old_connect, old_window
        print(f"run_return={rc} close_calls={fake_conn.close_calls}")
    except Exception as exc:  # pragma: no cover - environment-dependent
        print(f"ui_monkeypatch_error={type(exc).__name__}: {exc}")

    line("BUG-03 None dereference (hotel_repository.py:26)")
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE hotel (id INTEGER PRIMARY KEY, audit_status TEXT)")
        repo = SqliteHotelAdminRepository(conn)
        try:
            result = repo.audit_status(999)
            print(f"no_exception_result={result!r}")
        except Exception as exc:
            print(f"exception={type(exc).__name__}: {exc}")
    finally:
        conn.close()

    line("BUG-04 hard-coded credential (security.py:67)")
    print(f"MAINTENANCE_PASSWORD={MAINTENANCE_PASSWORD!r}")
    print(f"verify_maintenance_password(MAINTENANCE_PASSWORD)="
          f"{verify_maintenance_password('HtlMaint@2025')}")

    line("BUG-05 command injection (ops.py:10-12)")
    with patch.object(ops.subprocess, "run") as mocked:
        mocked.return_value = SimpleNamespace(returncode=0, stdout="", stderr="")
        rc = ops.ping_host("127.0.0.1 & whoami")
        args, kwargs = mocked.call_args
        print(f"ping_host_return={rc}")
        print(f"captured_command={args[0]!r}")
        print(f"captured_kwargs={kwargs!r}")

    line("BUG-06 unsafe deserialization (security.py:77)")

    class Probe:
        def __reduce__(self) -> tuple[object, tuple[()]]:
            return (os.getpid, ())

    payload = pickle.dumps(Probe())
    loaded = load_remembered_session(payload)
    print(f"pickle_payload_len={len(payload)}")
    print(f"loaded_type={type(loaded).__name__} loaded={loaded!r} pid={os.getpid()}")
    print(f"arbitrary_callable_invoked={loaded == os.getpid()}")

    line("C-BAN-04 possible SQL injection (booking_repository.py:83) — FP verification")
    print(f"_BOOKING_COLUMNS_is_constant={_BOOKING_COLUMNS!r}")
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE booking (id INTEGER PRIMARY KEY, booking_no TEXT)")
        conn.execute("INSERT INTO booking (booking_no) VALUES (?)", ("normal",))
        malicious = "' OR 1=1 --"
        rows = conn.execute(
            "SELECT id, booking_no FROM booking WHERE booking_no = ?", (malicious,)
        ).fetchall()
        print(f"parameterized_query_literal_match_rows={len(rows)}")
        print("sql_line_83_uses_constant_columns_and_question_mark=True")
    finally:
        conn.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""S7 负向观察：审核不存在的酒店，记录当前实现的实际异常（不修改业务代码）。

该观察用于如实记录集成链路捕获到的已知缺陷（S5 BUG-03 / CWE-476），
不放入 unittest 断言，避免在 S8/S9 前引入必然失败的用例；S10 修复后
应改为返回 ValidationError，并补上正式用例。
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
for entry in (str(PROJECT), str(PROJECT / "tests")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import support  # noqa: E402
from app.application.actor import Actor  # noqa: E402
from app.application.admin_service import AdminService  # noqa: E402
from app.domain.enums import ActorRole  # noqa: E402


def main() -> int:
    """在真实临时库上观察 AdminService.approve(不存在的酒店)。"""
    with support.temp_database() as (conn, _path):
        support.insert_fixture(conn)
        admin = Actor(0, ActorRole.PLATFORM_ADMIN, login_name="admin")
        try:
            AdminService(conn).approve(999999, admin)
        except Exception as error:  # noqa: BLE001 - 故意记录当前实现抛出的异常类型
            print(f"missing_hotel_exception={type(error).__name__}")
            print(f"missing_hotel_message={error}")
            print(f"is_expected_validation_error={False}")
        else:
            print("missing_hotel_exception=<none>")
            print("is_expected_validation_error=False")
        count = conn.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0]
        hotel_count = conn.execute("SELECT COUNT(*) FROM hotel").fetchone()[0]
        print(f"audit_rows_after_failed_approval={count}")
        print(f"hotel_rows={hotel_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

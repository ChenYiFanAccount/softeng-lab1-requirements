"""S9 实测（Ubuntu 本地副本）：验证 tkinter 不可用时全部 unittest 是否通过。"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAME = "S9_ubuntu_localcopy_tests"


def main() -> int:
    """复制项目到 WSL /tmp 后运行全部 unittest，并保存原始输出。"""
    bash_cmd = """set -e
rm -rf /tmp/s9-project
cp -r /mnt/d/NJU/softengineering/exp4/project /tmp/s9-project
cd /tmp/s9-project
python3 --version
python3 -c 'import tkinter; print("tkinter_available=True")' || echo tkinter_available=False
PYTHONDONTWRITEBYTECODE=1 PYTHONUTF8=1 python3 -m unittest discover -s tests -t tests -v
"""
    cmd = ["wsl.exe", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc", bash_cmd]
    started = datetime.now(timezone.utc).isoformat()
    proc = subprocess.run(cmd, capture_output=True, timeout=300)
    code, out, err = proc.returncode, proc.stdout, proc.stderr
    (HERE / f"{NAME}_stdout.bin").write_bytes(out)
    (HERE / f"{NAME}_stderr.bin").write_bytes(err)
    out_text = out.decode("utf-8", errors="replace")
    err_text = err.decode("utf-8", errors="replace")
    record = (
        f"command: {sys.executable} {Path(__file__).name}\n"
        f"wsl_command: wsl.exe -d Ubuntu -u root -- bash -lc <script>\n"
        f"exit_code: {code}\n"
        f"started_utc: {started}\n"
        f"windows_python: {sys.executable} ({sys.version.split()[0]})\n"
        f"--- bash script ---\n{bash_cmd}\n"
        f"--- stdout ---\n{out_text}\n"
        f"--- stderr ---\n{err_text}\n"
    )
    (HERE / f"{NAME}_raw.txt").write_text(record, encoding="utf-8")
    (HERE / f"{NAME}_meta.json").write_text(
        json.dumps(
            {
                "command": cmd,
                "exit_code": code,
                "started_utc": started,
                "windows_python": sys.executable,
                "stdout_bytes": len(out),
                "stderr_bytes": len(err),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    # 清理 WSL /tmp 副本；不计入项目目录。
    cleanup = subprocess.run(
        ["wsl.exe", "-d", "Ubuntu", "-u", "root", "--", "bash", "-lc", "rm -rf /tmp/s9-project"],
        capture_output=True,
        timeout=60,
    )
    (HERE / f"{NAME}_cleanup.txt").write_text(
        f"cleanup_exit={cleanup.returncode}\n"
        f"stdout={cleanup.stdout.decode('utf-8', errors='replace')}\n"
        f"stderr={cleanup.stderr.decode('utf-8', errors='replace')}\n",
        encoding="utf-8",
    )
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(record)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

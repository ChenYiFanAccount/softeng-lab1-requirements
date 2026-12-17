"""S8 route-A gate: check whether WSL has a usable Linux distribution.

The script runs exactly one WSL probe command (`wsl.exe -l -v`), keeps the
original stdout/stderr bytes, and writes a UTF-8 evidence record.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = ["wsl.exe", "-l", "-v"]


def decode(raw: bytes) -> str:
    if not raw:
        return ""
    for enc in ("utf-16-le", "utf-8", "gbk"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def main() -> int:
    started = datetime.now(timezone.utc).isoformat()
    try:
        proc = subprocess.run(CMD, capture_output=True, timeout=30)
        exit_code = proc.returncode
        out_raw, err_raw = proc.stdout, proc.stderr
        error = ""
    except Exception as exc:  # noqa: BLE001
        exit_code = None
        out_raw = err_raw = b""
        error = f"{type(exc).__name__}: {exc}"
    (HERE / "wsl_check_stdout.bin").write_bytes(out_raw)
    (HERE / "wsl_check_stderr.bin").write_bytes(err_raw)
    out_text = decode(out_raw)
    err_text = decode(err_raw)
    record = (
        f"command: {' '.join(CMD)}\n"
        f"exit_code: {exit_code}\n"
        f"started_utc: {started}\n"
        f"python: {sys.executable} ({sys.version.split()[0]})\n"
        f"--- stdout (decoded) ---\n{out_text}\n"
        f"--- stderr (decoded) ---\n{err_text}\n"
        f"--- execution error ---\n{error}\n"
    )
    (HERE / "wsl_check_raw.txt").write_text(record, encoding="utf-8")
    (HERE / "wsl_check_meta.json").write_text(
        json.dumps(
            {
                "command": CMD,
                "exit_code": exit_code,
                "started_utc": started,
                "python": sys.executable,
                "stdout_bytes": len(out_raw),
                "stderr_bytes": len(err_raw),
                "execution_error": error,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(record)
    return 0 if exit_code == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

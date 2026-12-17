"""Inspect the Ubuntu WSL toolchain for the AFL++ route."""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CMD = [
    "wsl.exe", "-d", "Ubuntu", "--", "bash", "-lc",
    "uname -a; cat /etc/os-release | head -n 3; "
    "echo '--- afl ---'; command -v afl-fuzz || true; "
    "echo '--- gcc ---'; command -v gcc || true; "
    "echo '--- clang ---'; command -v clang || true; "
    "echo '--- python ---'; command -v python3 || true; "
    "echo '--- afl version ---'; afl-fuzz -V 2>&1 | head -n 2 || true; "
    "echo '--- gcc version ---'; gcc --version 2>&1 | head -n 1 || true",
]


def main() -> int:
    started = datetime.now(timezone.utc).isoformat()
    try:
        proc = subprocess.run(CMD, capture_output=True, timeout=120)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
        error = ""
    except Exception as exc:  # noqa: BLE001
        code, out, err, error = None, b"", b"", f"{type(exc).__name__}: {exc}"
    (HERE / "wsl_toolchain_stdout.bin").write_bytes(out)
    (HERE / "wsl_toolchain_stderr.bin").write_bytes(err)
    out_text = out.decode("utf-8", errors="replace")
    err_text = err.decode("utf-8", errors="replace")
    record = (
        f"command: {' '.join(CMD)}\n"
        f"exit_code: {code}\n"
        f"started_utc: {started}\n"
        f"python: {sys.executable} ({sys.version.split()[0]})\n"
        f"--- stdout ---\n{out_text}\n"
        f"--- stderr ---\n{err_text}\n"
        f"--- execution error ---\n{error}\n"
    )
    (HERE / "wsl_toolchain_raw.txt").write_text(record, encoding="utf-8")
    (HERE / "wsl_toolchain_meta.json").write_text(
        json.dumps(
            {
                "command": CMD,
                "exit_code": code,
                "started_utc": started,
                "python": sys.executable,
                "stdout_bytes": len(out),
                "stderr_bytes": len(err),
                "execution_error": error,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(record)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Run a bash command inside the Ubuntu WSL distro and save raw evidence.

Usage: python wsl_exec.py <name> "<bash command>"
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent

# WSL/AFL++ output contains non-GBK characters; keep console output lossless.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: wsl_exec.py <name> <bash command>", file=sys.stderr)
        return 2
    name = sys.argv[1]
    bash_cmd = sys.argv[2]
    wsl_user = os.environ.get("WSL_FUZZ_USER", "ubuntu")
    cmd = ["wsl.exe", "-d", "Ubuntu", "-u", wsl_user, "--", "bash", "-lc", bash_cmd]
    started = datetime.now(timezone.utc).isoformat()
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=900)
        code, out, err = proc.returncode, proc.stdout, proc.stderr
        error = ""
    except Exception as exc:  # noqa: BLE001
        code, out, err, error = None, b"", b"", f"{type(exc).__name__}: {exc}"
    (HERE / f"{name}_stdout.bin").write_bytes(out)
    (HERE / f"{name}_stderr.bin").write_bytes(err)
    out_text = out.decode("utf-8", errors="replace")
    err_text = err.decode("utf-8", errors="replace")
    record = (
        f"command: {' '.join(cmd[:-4])} -- bash -lc {bash_cmd}\n"
        f"exit_code: {code}\n"
        f"started_utc: {started}\n"
        f"python: {sys.executable} ({sys.version.split()[0]})\n"
        f"--- stdout ---\n{out_text}\n"
        f"--- stderr ---\n{err_text}\n"
        f"--- execution error ---\n{error}\n"
    )
    (HERE / f"{name}_raw.txt").write_text(record, encoding="utf-8")
    (HERE / f"{name}_meta.json").write_text(
        json.dumps(
            {
                "command": cmd,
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

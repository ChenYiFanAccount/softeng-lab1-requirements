"""S6 单元测试与覆盖率证据采集脚本（只读项目、只写 exp4/evidence/S6_unit）。"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

BASE_PY = Path(r"C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe")
VENV_PY = Path(r"D:\NJU\softengineering\exp3\.venv\Scripts\python.exe")
EXP4 = Path(__file__).resolve().parents[2]
PROJECT = EXP4 / "project"
OUT = Path(__file__).resolve().parent
TMP = OUT / "tmp"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_case(
    label: str,
    cmd: list[str],
    env_extra: dict[str, str],
    out_file: Path,
) -> dict[str, object]:
    env = os.environ.copy()
    env.update(env_extra)
    env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env.setdefault("PYTHONUTF8", "1")
    start = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(PROJECT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - start
    body = (
        f"# {label}\n"
        f"# Interpreter: {cmd[0]}\n"
        f"# CWD: {PROJECT}\n"
        f"# Command: {' '.join(cmd)}\n"
        f"# ExitCode: {proc.returncode}\n"
        f"# ElapsedSeconds: {elapsed:.4f}\n"
        f"===== STDOUT =====\n{proc.stdout}\n"
        f"===== STDERR =====\n{proc.stderr}\n"
    )
    out_file.write_text(body, encoding="utf-8", newline="\n")
    return {
        "label": label,
        "cmd": cmd,
        "interpreter": str(cmd[0]),
        "cwd": str(PROJECT),
        "exit_code": proc.returncode,
        "elapsed_seconds": round(elapsed, 4),
        "stdout_chars": len(proc.stdout),
        "stderr_chars": len(proc.stderr),
        "raw_file": out_file.name,
        "raw_sha256": sha256(out_file),
    }


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    common_env = {
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
        "TMP": str(TMP),
        "TEMP": str(TMP),
        "TMPDIR": str(TMP),
    }
    results: list[dict[str, object]] = []

    results.append(
        run_case(
            "focused-new-tests-base-python",
            [
                str(BASE_PY),
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                "tests",
                "-p",
                "test_format_display.py",
                "-v",
            ],
            common_env,
            OUT / "S6_focused_unittest_raw.txt",
        )
    )
    results.append(
        run_case(
            "full-unittest-base-python",
            [
                str(BASE_PY),
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                "tests",
                "-v",
            ],
            common_env,
            OUT / "S6_unittest_raw.txt",
        )
    )
    coverage_env = dict(common_env)
    coverage_env["COVERAGE_FILE"] = str(OUT / ".coverage")
    results.append(
        run_case(
            "coverage-run-exp3-venv",
            [
                str(VENV_PY),
                "-m",
                "coverage",
                "run",
                "--source=app",
                "-m",
                "unittest",
                "discover",
                "-s",
                "tests",
                "-t",
                "tests",
            ],
            coverage_env,
            OUT / "S6_coverage_run_raw.txt",
        )
    )
    results.append(
        run_case(
            "coverage-report-full",
            [str(VENV_PY), "-m", "coverage", "report", "-m"],
            coverage_env,
            OUT / "S6_coverage_report_raw.txt",
        )
    )
    results.append(
        run_case(
            "coverage-report-format-only",
            [
                str(VENV_PY),
                "-m",
                "coverage",
                "report",
                "-m",
                "--include=app/ui/format.py",
            ],
            coverage_env,
            OUT / "S6_coverage_format_raw.txt",
        )
    )
    results.append(
        run_case(
            "coverage-json",
            [
                str(VENV_PY),
                "-m",
                "coverage",
                "json",
                "-o",
                str(OUT / "S6_coverage.json"),
            ],
            coverage_env,
            OUT / "S6_coverage_json_raw.txt",
        )
    )
    results.append(
        run_case(
            "coverage-version",
            [str(VENV_PY), "-m", "coverage", "--version"],
            common_env,
            OUT / "S6_coverage_version_raw.txt",
        )
    )

    meta = {
        "stage": "S6",
        "platform": platform.platform(),
        "python_in_driver": sys.version,
        "base_python": str(BASE_PY),
        "coverage_python": str(VENV_PY),
        "project": str(PROJECT),
        "new_test_file": str(PROJECT / "tests" / "test_format_display.py"),
        "new_test_sha256": sha256(PROJECT / "tests" / "test_format_display.py"),
        "coverage_data_file": str(OUT / ".coverage"),
        "runs": results,
    }
    (OUT / "S6_run_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    if TMP.exists():
        shutil.rmtree(TMP, ignore_errors=True)
    print(json.dumps(meta, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

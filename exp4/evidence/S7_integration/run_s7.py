"""S7 集成测试运行器：保存定向/全量 unittest 原始输出、环境与文件元数据。"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
EVIDENCE = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    """计算文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(command: list[str], name: str, cwd: Path) -> dict[str, object]:
    """运行命令并把 stdout/stderr 原样保存到证据目录。"""
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed = time.perf_counter() - started
    stdout_path = EVIDENCE / f"{name}.stdout.txt"
    stderr_path = EVIDENCE / f"{name}.stderr.txt"
    stdout_path.write_text(completed.stdout, encoding="utf-8")
    stderr_path.write_text(completed.stderr, encoding="utf-8")
    combined = (
        f"$ {' '.join(command)}\n"
        f"cwd={cwd}\n"
        f"exit_code={completed.returncode}\n"
        f"elapsed_seconds={elapsed:.4f}\n"
        f"--- stdout ---\n{completed.stdout}"
        f"--- stderr ---\n{completed.stderr}"
    )
    (EVIDENCE / f"{name}_raw.txt").write_text(combined, encoding="utf-8")
    return {
        "command": command,
        "cwd": str(cwd),
        "exit_code": completed.returncode,
        "elapsed_seconds": round(elapsed, 4),
        "stdout_chars": len(completed.stdout),
        "stderr_chars": len(completed.stderr),
        "stdout_sha256": sha256(stdout_path),
        "stderr_sha256": sha256(stderr_path),
    }


def main() -> int:
    """执行定向与全量测试，并生成元数据。"""
    test_file = PROJECT / "tests" / "test_integration_s7.py"
    metadata = {
        "python": sys.executable,
        "python_version": sys.version,
        "test_file": str(test_file),
        "test_file_lines": len(test_file.read_text(encoding="utf-8").splitlines()),
        "test_file_sha256": sha256(test_file),
        "commands": {},
    }
    metadata["commands"]["targeted"] = run(
        [sys.executable, "-m", "unittest", "tests.test_integration_s7", "-v"],
        "S7_integration_unittest",
        PROJECT,
    )
    metadata["commands"]["full"] = run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests", "-v"],
        "S7_full_unittest",
        PROJECT,
    )
    metadata["commands"]["negative_observation"] = run(
        [sys.executable, str(EVIDENCE / "S7_negative_observation.py")],
        "S7_negative_observation",
        PROJECT,
    )
    (EVIDENCE / "S7_run_meta.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(metadata["commands"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

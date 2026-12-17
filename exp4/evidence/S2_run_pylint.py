"""S2 静态分析运行器：用 exp3 虚拟环境的 pylint 扫描 exp4/project/app。

所有输出写入 exp4/evidence/S2_static/；不修改项目源码。
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(r"D:\NJU\softengineering")
PROJECT = ROOT / "exp4" / "project"
STATIC = ROOT / "exp4" / "evidence" / "S2_static"
PYLINT_PY = ROOT / "exp3" / ".venv" / "Scripts" / "python.exe"
PYLINTHOME = ROOT / "exp4" / "evidence" / "pylint_home"

BASE_CMD = [
    str(PYLINT_PY),
    "-m",
    "pylint",
    "app",
    "--rcfile=.pylintrc",
]
ENV = os.environ.copy()
ENV["PYLINTHOME"] = str(PYLINTHOME)
ENV["PYTHONDONTWRITEBYTECODE"] = "1"
ENV["PYTHONIOENCODING"] = "utf-8"


def run(label: str, extra: list[str], out_name: str) -> dict[str, object]:
    """Run one Pylint invocation and store stdout/stderr/exit/timing."""
    cmd = BASE_CMD + extra
    start = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(PROJECT),
        env=ENV,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    elapsed = time.perf_counter() - start
    out_path = STATIC / out_name
    err_path = STATIC / (out_name.replace(".txt", "_stderr.txt").replace(".json", "_json_stderr.txt"))
    out_path.write_text(proc.stdout, encoding="utf-8")
    err_path.write_text(proc.stderr, encoding="utf-8")
    meta = {
        "label": label,
        "command": cmd,
        "cwd": str(PROJECT),
        "pylint_python": str(PYLINT_PY),
        "pylinthome": str(PYLINTHOME),
        "elapsed_seconds": round(elapsed, 4),
        "exit_code": proc.returncode,
        "stdout_path": str(out_path),
        "stderr_path": str(err_path),
        "stdout_chars": len(proc.stdout),
        "stderr_chars": len(proc.stderr),
        "stdout_sha256": hashlib.sha256(proc.stdout.encode("utf-8")).hexdigest(),
    }
    print(json.dumps(meta, ensure_ascii=False))
    return meta


if __name__ == "__main__":
    STATIC.mkdir(parents=True, exist_ok=True)
    runs = []
    runs.append(run("text", ["--output-format=text"], "pylint_text_raw.txt"))
    runs.append(run("json", ["--output-format=json"], "pylint_json_raw.json"))
    runs.append(run("reports", ["--output-format=text", "--reports=y"], "pylint_reports_raw.txt"))
    (STATIC / "pylint_run_meta.json").write_text(
        json.dumps(runs, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    json_path = STATIC / "pylint_json_raw.json"
    data = json.loads(json_path.read_text(encoding="utf-8"))
    print(f"JSON messages={len(data)}")
    by_type: dict[str, int] = {}
    for item in data:
        by_type[item["type"]] = by_type.get(item["type"], 0) + 1
    print("types=" + json.dumps(by_type, ensure_ascii=False, sort_keys=True))

"""S4 Bandit 扫描运行器（只读运行，输出全部保存到 evidence/S4_Bandit）。"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time
from datetime import datetime

ROOT = pathlib.Path(r"D:\NJU\softengineering\exp4")
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"
PROJECT = ROOT / "project"
OUT = ROOT / "evidence" / "S4_Bandit"
OUT.mkdir(parents=True, exist_ok=True)

base_env = os.environ.copy()
base_env["PYTHONDONTWRITEBYTECODE"] = "1"
base_env["BANDIT_SKIP"] = ""


def run(fmt, filename):
    cmd = [str(VENV_PY), "-m", "bandit", "-r", "app", "-f", fmt]
    started = datetime.now().isoformat()
    t0 = time.perf_counter()
    proc = subprocess.run(
        cmd,
        cwd=str(PROJECT),
        env=base_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - t0
    (OUT / filename).write_text(proc.stdout, encoding="utf-8", newline="\n")
    (OUT / (filename + ".stderr.txt")).write_text(proc.stderr, encoding="utf-8", newline="\n")
    return {
        "command": cmd,
        "cwd": str(PROJECT),
        "interpreter": str(VENV_PY),
        "format": fmt,
        "started": started,
        "elapsed_seconds": round(elapsed, 4),
        "exit_code": proc.returncode,
        "stdout_chars": len(proc.stdout),
        "stderr_chars": len(proc.stderr),
        "stdout_sha256": hashlib.sha256(proc.stdout.encode("utf-8")).hexdigest(),
        "stderr_sha256": hashlib.sha256(proc.stderr.encode("utf-8")).hexdigest(),
        "stdout_file": filename,
        "stderr_file": filename + ".stderr.txt",
    }


def version_info():
    proc = subprocess.run(
        [str(VENV_PY), "-m", "bandit", "--version"],
        cwd=str(PROJECT),
        env=base_env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )
    (OUT / "bandit_version_raw.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8", newline="\n")
    return {
        "command": [str(VENV_PY), "-m", "bandit", "--version"],
        "exit_code": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


rv = version_info()
records = [run("txt", "bandit_text_raw.txt"), run("json", "bandit_json_raw.json")]
(OUT / "bandit_run_meta.json").write_text(
    json.dumps({"python_executable": sys.executable, "version": rv, "runs": records}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
    newline="\n",
)
print(json.dumps({"version": rv, "runs": records}, ensure_ascii=False, indent=2))

"""S7 边界自检：项目清单、app manifest、残留与 git 越界检查。"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parent
PROJECT = ROOT / "project"
EVIDENCE = Path(__file__).resolve().parent
OUT = EVIDENCE / "S7_boundary_check_raw.txt"


def sha256(path: Path) -> str:
    """计算文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    """执行边界检查并写入原始输出。"""
    lines: list[str] = []
    lines.append(f"python={sys.executable}")
    lines.append(f"python_version={sys.version}")
    manifest_path = ROOT / "evidence" / "S3_llm" / "input_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest["files"] if isinstance(manifest, dict) else manifest
    mismatches: list[str] = []
    total_lines = 0
    total_bytes = 0
    for entry in entries:
        path = PROJECT / entry["path"]
        total_lines += int(entry["lines"])
        total_bytes += int(entry["bytes"])
        if not path.exists():
            mismatches.append(f"missing:{entry['path']}")
            continue
        if sha256(path) != entry["sha256"]:
            mismatches.append(f"sha256:{entry['path']}")
        if len(path.read_text(encoding="utf-8").splitlines()) != int(entry["lines"]):
            mismatches.append(f"lines:{entry['path']}")
    lines.append(
        "app_manifest="
        f"files={len(entries)} lines={total_lines} bytes={total_bytes} "
        f"mismatch={len(mismatches)} manifest_ok={not mismatches}"
    )
    if mismatches:
        lines.extend(f"manifest_mismatch={item}" for item in mismatches)
    files = [p for p in PROJECT.rglob("*") if p.is_file()]
    lines.append(f"project_file_count={len(files)}")
    residue_patterns = (
        "*.db", "*.db-*", "*.pyc", ".coverage", "exp3-test-*", "s0check_*",
        "tmp*", "probe*",
    )
    residue: list[str] = []
    for pattern in residue_patterns:
        for path in PROJECT.rglob(pattern):
            residue.append(str(path.relative_to(PROJECT)))
    residue.extend(
        str(path.relative_to(PROJECT))
        for path in PROJECT.rglob("__pycache__")
    )
    lines.append(f"project_residue_count={len(residue)}")
    lines.extend(f"project_residue={item}" for item in residue)
    for label, args in (
        ("git_status_short", ["git", "-C", str(REPO), "status", "--short"]),
        ("git_status_scope", ["git", "-C", str(REPO), "status", "--short", "--", "exp1", "exp2", "exp3"]),
        ("git_diff_stat", ["git", "-C", str(REPO), "diff", "--stat"]),
    ):
        completed = subprocess.run(
            args, capture_output=True, text=True, encoding="utf-8", errors="replace",
            check=False,
        )
        lines.append(f"{label}_exit={completed.returncode}")
        lines.append(f"{label}_stdout={completed.stdout.strip()}")
    test_file = PROJECT / "tests" / "test_integration_s7.py"
    lines.append(f"test_file_lines={len(test_file.read_text(encoding='utf-8').splitlines())}")
    lines.append(f"test_file_sha256={sha256(test_file)}")
    text = "\n".join(lines) + "\n"
    OUT.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

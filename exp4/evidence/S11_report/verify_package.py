from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import zipfile

from pypdf import PdfReader

ROOT = Path(r"D:\NJU\softengineering\exp4")
PKG_NAME = "实验4_241220024_陈一帆"
ZIP_PATH = ROOT / f"{PKG_NAME}.zip"
WORK = ROOT / "evidence" / "S11_pack" / "unpack_verify"
TMP = ROOT / "evidence" / "S11_pack" / "tmp"
PY = Path(r"C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe")

if WORK.exists():
    shutil.rmtree(WORK)
if TMP.exists():
    shutil.rmtree(TMP)
WORK.mkdir(parents=True)
TMP.mkdir(parents=True)

print(f"python={sys.executable} version={sys.version.split()[0]}")
print(f"zip={ZIP_PATH} bytes={ZIP_PATH.stat().st_size}")
with zipfile.ZipFile(ZIP_PATH) as zf:
    bad_members = [n for n in zf.namelist() if n.startswith("/") or ".." in Path(n).parts]
    print(f"zip_bad_members={bad_members}")
    print(f"zip_entries={len(zf.namelist())}")
    zf.extractall(WORK)

top = WORK / PKG_NAME
print(f"top_dir_exists={top.is_dir()}")
required = [
    top / "实验报告.pdf",
    top / "project" / "run.py",
    top / "project" / "app",
    top / "project" / "tests",
    top / "analyze" / "Pylint" / "true_positive.json",
    top / "analyze" / "Pylint" / "false_positive.json",
    top / "analyze" / "deepseek-flash" / "true_positive.json",
    top / "analyze" / "deepseek-flash" / "false_positive.json",
    top / "analyze" / "Bandit" / "true_positive.json",
    top / "analyze" / "Bandit" / "false_positive.json",
    top / "test" / "unit",
    top / "test" / "integration",
    top / "test" / "fuzz",
]
missing = [str(p.relative_to(WORK)) for p in required if not p.exists()]
print(f"missing_required={missing}")

forbidden_dirs = {".venv", "__pycache__", ".pytest_cache", ".git"}
forbidden_suffix = {".pyc", ".pyo", ".db", ".db-shm", ".db-wal", ".coverage"}
bad = []
for p in top.rglob("*"):
    rel = str(p.relative_to(top)).replace("\\", "/")
    if p.is_dir() and p.name in forbidden_dirs:
        bad.append(f"DIR:{rel}")
    elif p.is_file() and (p.suffix.lower() in forbidden_suffix or p.name in {".coverage", ".DS_Store"}):
        bad.append(f"FILE:{rel}")
print(f"forbidden_files={bad[:50]} count={len(bad)}")

for tool in ("Pylint", "deepseek-flash", "Bandit"):
    d = top / "analyze" / tool
    names = sorted(p.name for p in d.iterdir() if p.is_file())
    for name in ("true_positive.json", "false_positive.json"):
        data = json.loads((d / name).read_text(encoding="utf-8"))
        print(f"json {tool}/{name} type={type(data).__name__} entries={len(data)}")
    print(f"analyze_{tool}_files={names}")

pdf = top / "实验报告.pdf"
reader = PdfReader(str(pdf))
text = "".join((pg.extract_text() or "") for pg in reader.pages)
keys = ["软件分析", "Pylint", "deepseek-flash", "Bandit", "单元测试", "集成测试", "模糊测试", "持续集成", "软件修复报告", "大模型使用过程"]
print(f"pdf_bytes={pdf.stat().st_size} pages={len(reader.pages)} chars={len(text)} images={sum(len(pg.images) for pg in reader.pages)}")
print(f"pdf_keys={ {k: (k in text) for k in keys} }")

env = os.environ.copy()
env.update({
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONUTF8": "1",
    "TMP": str(TMP),
    "TEMP": str(TMP),
    "TMPDIR": str(TMP),
})
cmd = [str(PY), "-m", "unittest", "discover", "-s", "tests", "-t", "tests", "-v"]
print("unittest_cmd=" + " ".join(cmd))
print(f"unittest_cwd={top / 'project'}")
proc = subprocess.run(cmd, cwd=top / "project", env=env, text=True, encoding="utf-8", errors="replace", capture_output=True)
print(f"unittest_exit={proc.returncode}")
out_lines = (proc.stdout or "").splitlines()
print("unittest_tail=" + "\n".join(out_lines[-12:]))
if proc.stderr:
    print("unittest_stderr=" + proc.stderr[-1000:])
print(f"unittest_temp_residue={[p.name for p in TMP.glob('*')][:20]}")
residue = []
for p in top.rglob("*"):
    if p.name.startswith("exp3-test-") or p.name.startswith("tmp") or p.name.startswith("probe"):
        residue.append(str(p.relative_to(top)))
print(f"unpacked_residue_count={len(residue)} sample={residue[:10]}")
print(f"unpacked_files={sum(1 for p in top.rglob('*') if p.is_file())}")

shutil.rmtree(WORK)
shutil.rmtree(TMP)
print("cleanup_extracted=True")

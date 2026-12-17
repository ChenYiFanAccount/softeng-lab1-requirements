from pathlib import Path
import shutil
import zipfile

ROOT = Path(r"D:\NJU\softengineering\exp4")
PKG_NAME = "实验4_241220024_陈一帆"
OUT_BASE = ROOT / "交付包"
PKG = OUT_BASE / PKG_NAME
ZIP_PATH = ROOT / f"{PKG_NAME}.zip"

EXCLUDE_DIRS = {
    ".venv", "__pycache__", ".pytest_cache", ".git", ".idea", ".vscode",
    "tmp", "build", "dist",
}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".db", ".db-shm", ".db-wal", ".coverage", ".tmp", ".log"}
EXCLUDE_NAMES = {".coverage", ".DS_Store", "Thumbs.db"}


def ignore_for_project(directory, names):
    ignored = []
    for name in names:
        p = Path(directory) / name
        if name in EXCLUDE_DIRS or name in EXCLUDE_NAMES:
            ignored.append(name)
        elif p.is_file() and p.suffix.lower() in EXCLUDE_SUFFIXES:
            ignored.append(name)
    return ignored


def ignore_generic(directory, names):
    ignored = []
    for name in names:
        p = Path(directory) / name
        if name in EXCLUDE_DIRS or name in EXCLUDE_NAMES:
            ignored.append(name)
        elif p.is_file() and p.suffix.lower() in {".pyc", ".pyo", ".coverage", ".tmp", ".log"}:
            ignored.append(name)
    return ignored


if PKG.exists():
    shutil.rmtree(PKG)
PKG.mkdir(parents=True, exist_ok=True)

report_src = ROOT / "report" / "实验4_实验报告.pdf"
if not report_src.is_file():
    raise SystemExit(f"missing report PDF: {report_src}")
shutil.copy2(report_src, PKG / "实验报告.pdf")

shutil.copytree(ROOT / "project", PKG / "project", ignore=ignore_for_project)

tool_names = {"Pylint": "Pylint", "deepseek-flash": "deepseek-flash", "Bandit": "Bandit"}
(ROOT / "analyze").mkdir(exist_ok=True)
for tool in tool_names:
    src_dir = ROOT / "analyze" / tool
    dst_dir = PKG / "analyze" / tool
    dst_dir.mkdir(parents=True, exist_ok=True)
    for name in ("true_positive.json", "false_positive.json"):
        src = src_dir / name
        if not src.is_file():
            raise SystemExit(f"missing analyze file: {src}")
        shutil.copy2(src, dst_dir / name)

shutil.copytree(ROOT / "test", PKG / "test", ignore=ignore_generic)

if ZIP_PATH.exists():
    ZIP_PATH.unlink()
with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for path in sorted(PKG.rglob("*")):
        if path.is_file():
            arc = str(Path(PKG_NAME) / path.relative_to(PKG)).replace("\\", "/")
            zf.write(path, arc)

files = [p for p in PKG.rglob("*") if p.is_file()]
print(f"package_dir={PKG}")
print(f"package_files={len(files)}")
print(f"package_bytes={sum(p.stat().st_size for p in files)}")
print(f"report_bytes={(PKG / '实验报告.pdf').stat().st_size}")
print(f"zip={ZIP_PATH}")
print(f"zip_bytes={ZIP_PATH.stat().st_size}")
with zipfile.ZipFile(ZIP_PATH) as zf:
    names = zf.namelist()
    print(f"zip_entries={len(names)}")
    print(f"zip_top_dirs={sorted({n.split('/')[0] for n in names})}")

from pathlib import Path
import hashlib

ROOT = Path(r"D:\NJU\softengineering\exp4")
OUT = ROOT / "evidence" / "S11_pack" / "S11_files_sha256.txt"

paths = (
    sorted(p for p in (ROOT / "report").rglob("*") if p.is_file())
    + sorted(p for p in (ROOT / "交付包" / "实验4_241220024_陈一帆").rglob("*") if p.is_file())
    + [ROOT / "实验4_241220024_陈一帆.zip"]
    + sorted(p for p in (ROOT / "evidence" / "S11_report").rglob("*") if p.is_file())
    + sorted(p for p in (ROOT / "evidence" / "S11_pack").rglob("*") if p.is_file() and p != OUT)
)

lines = []
seen = set()
for p in paths:
    if not p.is_file():
        continue
    rel = p.relative_to(ROOT).as_posix()
    if rel in seen:
        continue
    seen.add(rel)
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    lines.append(f"{h}  {rel}")
OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"manifest_entries={len(lines)} path={OUT}")

app_dir = ROOT / "project" / "app"
app_files = sorted(app_dir.rglob("*.py"))
app_text = "".join(p.read_text(encoding="utf-8") for p in app_files)
print(f"app_py_files={len(app_files)}")
print(f"app_total_lines={len(app_text.splitlines())}")
print(f"app_total_bytes={sum(p.stat().st_size for p in app_files)}")
project_files = [p for p in (ROOT / "project").rglob("*") if p.is_file()]
print(f"project_files={len(project_files)}")
residue = []
for p in (ROOT / "project").rglob("*"):
    rel = p.relative_to(ROOT / "project").as_posix()
    if p.name in {"__pycache__", ".pytest_cache", ".coverage"} or p.suffix.lower() in {".pyc", ".pyo", ".db", ".db-shm", ".db-wal", ".log"} or p.name.startswith(("exp3-test-", "tmp", "probe")):
        residue.append(rel)
print(f"project_residue_count={len(residue)} sample={residue[:10]}")
print(f"report_pdf_bytes={(ROOT / 'report' / '实验4_实验报告.pdf').stat().st_size}")
print(f"package_files={sum(1 for p in (ROOT / '交付包' / '实验4_241220024_陈一帆').rglob('*') if p.is_file())}")
print(f"package_bytes={sum(p.stat().st_size for p in (ROOT / '交付包' / '实验4_241220024_陈一帆').rglob('*') if p.is_file())}")
print(f"zip_bytes={(ROOT / '实验4_241220024_陈一帆.zip').stat().st_size}")

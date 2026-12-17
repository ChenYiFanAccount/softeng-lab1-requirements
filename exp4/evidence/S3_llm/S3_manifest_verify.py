import hashlib, json, pathlib
root = pathlib.Path(r"D:\NJU\softengineering\exp4")
m = json.loads((root / "evidence" / "S3_llm" / "input_manifest.json").read_text(encoding="utf-8"))
actual = sorted(p for p in (root / "project" / "app").rglob("*.py") if "__pycache__" not in p.parts)
print("manifest_file_count=", m["file_count"], "actual_file_count=", len(actual))
print("manifest_total_lines=", m["total_lines"], "manifest_total_bytes=", m["total_bytes"])
mismatch = []
for e in m["files"]:
    p = root / "project" / e["path"]
    data = p.read_bytes()
    h = hashlib.sha256(data).hexdigest()
    lines = len(data.decode("utf-8").splitlines())
    if h != e["sha256"] or lines != e["lines"] or len(data) != e["bytes"]:
        mismatch.append((e["path"], h == e["sha256"], lines, e["lines"], len(data), e["bytes"]))
print("mismatch_count=", len(mismatch))
for x in mismatch:
    print("MISMATCH", x)
print("manifest_ok=", len(mismatch) == 0 and m["file_count"] == len(actual))

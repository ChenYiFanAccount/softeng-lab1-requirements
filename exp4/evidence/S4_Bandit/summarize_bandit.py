import json
from collections import Counter
from pathlib import Path

p = Path(r"D:\NJU\softengineering\exp4\evidence\S4_Bandit\bandit_json_raw.json")
raw = p.read_text(encoding="utf-8")
idx = raw.find("{")
data = json.loads(raw[idx:])
clean = p.with_name("bandit_json_clean.json")
clean.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("top keys:", list(data))
print("generated_at:", data.get("generated_at"))
print("errors:", json.dumps(data.get("errors", []), ensure_ascii=False))
print("metrics totals:", json.dumps(data.get("metrics", {}).get("_totals", {}), ensure_ascii=False, indent=2))
rows = data.get("results", [])
print("results:", len(rows))
c = Counter((r.get("test_id"), r.get("test_name"), r.get("issue_severity"), r.get("issue_confidence"), r.get("issue_cwe", {}).get("id"), r.get("issue_cwe", {}).get("link")) for r in rows)
for k, v in sorted(c.items(), key=lambda x: (-x[1], str(x[0]))):
    print(v, k)
print("--- details ---")
for i, r in enumerate(rows, 1):
    print(f"{i:02d} {r.get('test_id')} {r.get('test_name')} sev={r.get('issue_severity')} conf={r.get('issue_confidence')} cwe={r.get('issue_cwe')} file={r.get('filename')} line={r.get('line_number')} col={r.get('col_offset')} end={r.get('line_range')} code={r.get('code')!r}")

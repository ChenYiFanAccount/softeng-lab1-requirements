import json
from pathlib import Path
m=json.loads(Path(r"D:\NJU\softengineering\exp4\evidence\S3_llm\input_manifest.json").read_text(encoding="utf-8"))
groups={"b1":[],"b2":[],"b3":[],"b4":[]}
for f in m["files"]:
    p=f["path"]
    if p=="app/__init__.py" or p.startswith("app/domain/"): groups["b1"].append(f)
    elif p.startswith("app/application/"): groups["b2"].append(f)
    elif p.startswith("app/infrastructure/"): groups["b3"].append(f)
    elif p.startswith("app/ui/"): groups["b4"].append(f)
for k,v in groups.items():
    print(f"=== {k}: files={len(v)} lines={sum(x['lines'] for x in v)} ===")
    for f in v: print(f"{f['path']} | {f['lines']}")

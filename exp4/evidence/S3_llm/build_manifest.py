"""生成 S3 大模型分析的输入文件清单（路径 + 行数 + SHA256）。"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"D:\NJU\softengineering\exp4")
APP = ROOT / "project" / "app"
OUT = ROOT / "evidence" / "S3_llm"


def entry(path: Path) -> dict[str, object]:
    data = path.read_bytes()
    return {
        "path": path.relative_to(ROOT / "project").as_posix(),
        "lines": len(data.decode("utf-8").splitlines()),
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
    }


files = sorted(APP.rglob("*.py"))
items = [entry(p) for p in files]
manifest = {
    "scope": "exp4/project/app (S1 implanted state, before any S4/S5/S10 changes)",
    "file_count": len(items),
    "total_lines": sum(int(i["lines"]) for i in items),
    "total_bytes": sum(int(i["bytes"]) for i in items),
    "files": items,
}
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "input_manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)
print(f"files={manifest['file_count']} lines={manifest['total_lines']} bytes={manifest['total_bytes']}")

# Group by second-level directory for batch planning.
groups: dict[str, list[dict[str, object]]] = {}
for item in items:
    parts = str(item["path"]).split("/")
    key = "/".join(parts[:2]) if len(parts) > 2 else "app"
    groups.setdefault(key, []).append(item)
for key in sorted(groups):
    g = groups[key]
    print(f"{key}: files={len(g)} lines={sum(int(x['lines']) for x in g)}")

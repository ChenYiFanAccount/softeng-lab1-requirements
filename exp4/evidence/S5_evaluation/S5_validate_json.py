"""Validate S5 true_positive.json / false_positive.json files and At snippets."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT / "project"
TOOLS = ("Pylint", "deepseek-flash", "Bandit")
REQUIRED = ("CWE", "name", "File", "Line", "At")


def main() -> int:
    all_ok = True
    for tool in TOOLS:
        for kind in ("true_positive", "false_positive"):
            path = ROOT / "analyze" / tool / f"{kind}.json"
            raw = path.read_bytes()
            data = json.loads(raw.decode("utf-8"))
            numbers = sorted(int(k) for k in data)
            expected = list(range(1, len(data) + 1))
            ok = numbers == expected
            print(f"{path.relative_to(ROOT)}: items={len(data)} numbering={numbers} ok={ok}")
            all_ok &= ok
            for key, item in data.items():
                missing = [field for field in REQUIRED if field not in item]
                if missing:
                    print(f"  item {key}: MISSING {missing}")
                    all_ok = False
                    continue
                source = PROJECT / Path(str(item["File"]))
                exists = source.exists()
                text = source.read_text(encoding="utf-8") if exists else ""
                at_ok = str(item["At"]) in text
                print(
                    f"  item {key}: CWE={item['CWE']} FileExists={exists} "
                    f"Line={item['Line']} AtFoundInFile={at_ok}"
                )
                all_ok &= exists and at_ok
    print(f"ALL_OK={all_ok}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

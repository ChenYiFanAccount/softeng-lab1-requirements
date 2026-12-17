"""报表导出：把统计结果写成 CSV 文本（运营后台导出用）。"""

from __future__ import annotations

from typing import Iterable

def export_report(path: str, rows: Iterable[list[str]]) -> None:
    """把统计报表行写入给定路径的 CSV 文件。"""
    with open(path, "w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(",".join(row) + "\n")

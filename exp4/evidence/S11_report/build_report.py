from pathlib import Path
import sys

import markdown

ROOT = Path(r"D:\NJU\softengineering\exp4")
md_path = ROOT / "report" / "实验4_实验报告.md"
html_path = ROOT / "report" / "实验4_实验报告.html"
pdf_path = ROOT / "report" / "实验4_实验报告.pdf"

md_text = md_path.read_text(encoding="utf-8")
body = markdown.markdown(
    md_text,
    extensions=["tables", "fenced_code", "sane_lists", "attr_list"],
    output_format="html5",
)

css = """
@page { size: A4; margin: 16mm 14mm 16mm 14mm; }
* { box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "SimSun", "Noto Sans CJK SC", sans-serif; font-size: 10.5pt; line-height: 1.65; color: #111; max-width: 960px; margin: 0 auto; }
h1 { font-size: 22pt; text-align: center; margin: 0 0 8px 0; color: #163a5f; }
h2 { font-size: 16pt; color: #163a5f; border-bottom: 2px solid #163a5f; padding-bottom: 3px; margin-top: 22px; page-break-after: avoid; }
h3 { font-size: 13pt; color: #1f4e79; margin-top: 16px; page-break-after: avoid; }
h4 { font-size: 11.5pt; color: #222; page-break-after: avoid; }
p { margin: 6px 0; text-align: justify; }
ul, ol { margin: 4px 0 8px 0; padding-left: 22px; }
li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px 0; font-size: 8.8pt; page-break-inside: auto; }
th, td { border: 1px solid #9aa7b4; padding: 4px 5px; vertical-align: top; word-break: break-word; }
th { background: #eaf0f6; font-weight: 600; }
tr { page-break-inside: avoid; }
img { max-width: 100%; height: auto; border: 1px solid #c8d0d8; display: block; margin: 8px auto; page-break-inside: avoid; }
pre { background: #f6f8fa; border: 1px solid #d0d7de; padding: 8px 10px; white-space: pre-wrap; word-break: break-word; font-size: 8.2pt; line-height: 1.45; page-break-inside: avoid; }
code { font-family: Consolas, "Courier New", monospace; font-size: 9pt; }
blockquote { border-left: 4px solid #9aa7b4; margin: 8px 0; padding: 4px 10px; background: #f7f9fb; color: #333; }
strong { color: #0f2f4f; }
hr { border: none; border-top: 1px solid #c8d0d8; margin: 16px 0; }
@media print {
  body { max-width: none; }
  a { color: #111; text-decoration: none; }
  h1, h2, h3, h4 { break-after: avoid; }
  table, figure { break-inside: auto; }
  tr, img, pre { break-inside: avoid; }
}
""".strip()

html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>实验四：软件分析、测试与修复实验报告 - 241220024 陈一帆</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""
html_path.write_text(html, encoding="utf-8")
print(f"markdown={md_path} bytes={md_path.stat().st_size}")
print(f"html={html_path} bytes={html_path.stat().st_size}")
print(f"pdf_target={pdf_path}")
print(f"markdown_module_version={markdown.__version__}")
print(f"python={sys.version.split()[0]}")

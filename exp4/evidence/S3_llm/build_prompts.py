"""生成 S3 的批次文件清单与 prompt 原文。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(r"D:\NJU\softengineering\exp4")
OUT = ROOT / "evidence" / "S3_llm"
manifest = json.loads((OUT / "input_manifest.json").read_text(encoding="utf-8"))

groups: dict[str, list[dict[str, object]]] = {"1": [], "2": [], "3": [], "4": []}
for item in manifest["files"]:
    p = str(item["path"])
    if p == "app/__init__.py" or p.startswith("app/domain/"):
        groups["1"].append(item)
    elif p.startswith("app/application/"):
        groups["2"].append(item)
    elif p.startswith("app/infrastructure/"):
        groups["3"].append(item)
    elif p.startswith("app/ui/"):
        groups["4"].append(item)

assert sum(len(v) for v in groups.values()) == manifest["file_count"]

TEMPLATE = """# S3 大语言模型分析任务（批次 {n}/4）

你是实验四 S3 阶段的代码缺陷分析模型。请对给定的 Python 项目批次做只读代码审查，找出真实、可定位、可复核的缺陷候选；禁止编造，禁止凭想象添加不存在的文件、函数或行号。

## 你的身份与边界
- 你是被调用的 LLM 分析器，只返回分析结果；不要修改、创建或删除任何文件，不要运行会写文件的命令。
- 只分析下列清单中的文件；不要分析清单外代码。本批次只覆盖整个 app 包的一部分。
- 允许通过工具读取清单内文件（绝对路径前缀 `D:\\NJU\\softengineering\\exp4\\project\\`）；核对行号时必须读取真实文件。

## 输入文件清单
- 本批次文件清单：`D:\\NJU\\softengineering\\exp4\\evidence\\S3_llm\\S3_batch{n}_files.txt`（路径 | 行数 | SHA256）
- 整体输入清单：`D:\\NJU\\softengineering\\exp4\\evidence\\S3_llm\\input_manifest.json`
- 本批次文件数：{count}；总行数：{lines}。
- 必须逐一读取本批次清单内文件。

## 分析目标
- 重点寻找 S1 植入缺陷（资源泄漏、重复关闭连接、None 解引用、硬编码凭证、命令注入、不安全反序列化）与基线中已有的真实缺陷（逻辑错误、边界条件、状态机、数据一致性、异常处理、路径/权限/资源管理问题）。
- 最多返回 5 条候选，类型尽量不同；按严重性/可验证性排序；纯格式/命名风格不作为缺陷候选。
- 本批次可能没有缺陷；没有就返回空数组，不要为凑数编造。

## 输出格式（严格）
返回且仅返回一个 JSON 数组，不要使用 Markdown 代码围栏，不要附加解释文字。每个元素字段：
{{
  "CWE": "CWE-xxx",
  "name": "缺陷类型英文名",
  "File": "app/...py（相对 exp4/project 的路径）",
  "Line": 123,
  "At": "与文件该行（或连续多行）逐字一致的代码片段",
  "依据": "说明触发路径、缺陷机理、可复现条件；引用具体函数名/行号",
  "置信度": "高/中/低"
}}
- File 必须可定位；Line 必须是整数行号；At 必须真实存在于该行/附近，禁止改写代码。
- 若为候选但不确定，置信度标低；不得因置信度高而跳过代码核对。
"""

for n, items in groups.items():
    lines = [
        f"{item['path']} | {item['lines']} | {item['sha256']}"
        for item in items
    ]
    (OUT / f"S3_batch{n}_files.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    prompt = TEMPLATE.format(
        n=n,
        count=len(items),
        lines=sum(int(x["lines"]) for x in items),
    )
    (OUT / f"S3_prompt_batch{n}.md").write_text(prompt, encoding="utf-8")
    print(f"batch{n}: files={len(items)} lines={sum(int(x['lines']) for x in items)} prompt_chars={len(prompt)}")

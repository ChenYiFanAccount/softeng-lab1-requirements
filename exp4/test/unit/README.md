# S6 单元测试交付说明

- 被测子功能：`project/app/ui/format.py`（10 个纯展示格式化函数，55 statements）。
- 新增测试：`project/tests/test_format_display.py`（26 个 test 方法，T01–T26）；本目录保存同名交付副本。
- 测试命令（基础解释器）：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe -m unittest discover -s tests -t tests -v`。
- 全量结果：`Ran 178 tests in 3.868s` / `OK`。
- 覆盖率命令（exp3/.venv）：`D:\NJU\softengineering\exp3\.venv\Scripts\python.exe -m coverage run --source=app -m unittest discover -s tests -t tests`，随后 `coverage report -m`。
- 子功能覆盖率：`app/ui/format.py 55 0 100%`；全项目 `TOTAL 3090 1546 50%`。
- 详细测试结果表：见 `S6_unit_test_report.md`；原始证据：`../../evidence/S6_unit/`。


# S7 集成测试交付目录

- `S7_integration_report.md`：自底向上集成测试报告（方法、≥5 模块清单、调用链/数据流、2 组真实业务流程、预期/实际结果、负向观察 BUG-03）。
- `test_integration_s7.py`：集成测试脚本副本，与 `project/tests/test_integration_s7.py` 内容一致（SHA256 以 `evidence/S7_integration/S7_files_sha256.txt` 为准）。
- 原始运行输出、负向观察、边界检查与运行元数据见 `evidence/S7_integration/`。
- 测试环境：基础 Python 3.12.6；临时 SQLite 库 + 真实迁移 + 真实仓储，无 mock 仓储；`--` 全量统一命令 `python -m unittest discover -s tests -t tests`。

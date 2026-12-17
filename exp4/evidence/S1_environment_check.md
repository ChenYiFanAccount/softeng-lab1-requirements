# 运行环境自检（S1 阶段补证，回应 R03-C1）

## 结论

关键命令与后续阶段统一使用基础解释器：

- 解释器完整路径：`C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe`
- 版本：`3.12.6 (tags/v3.12.6:a4a2d2b, Sep  6 2024, 20:11:23) [MSC v.1940 64 bit (AMD64)]`
- `tempfile.gettempdir()` 输出：`C:\Users\思虑\AppData\Local\Temp`（目录存在且可写）
- 临时库建表自检：通过（`check_ok= True`）
- 该上下文未出现临时目录回退到当前工作目录的情况；`exp4/evidence` 检查后无 `s0check_*/tmp*/probe*` 残留，`exp3/code` 无临时残留。

## 对照：exp3 虚拟环境解释器

- 路径：`D:\NJU\softengineering\exp3\.venv\Scripts\python.exe`
- 版本：`3.12.6 (tags/v3.12.6:a4a2d2b, Sep  6 2024, 20:11:23) [MSC v.1940 64 bit (AMD64)]`
- 在 cwd=`D:\NJU\softengineering\exp4\evidence` 下，`tempfile.gettempdir()` 返回 `D:\NJU\softengineering\exp4\evidence`（未使用系统临时目录，表现为被安全软件写拦截后的回退签名）。
- 同一临时库自检在该回退目录中仍通过（db_size=8192、tables=[('t',)]、user_version=42、check_ok=True、exit=0）。
- 为避免运行上下文争议，S1 起关键命令改用基础解释器；exp3 venv 只读用于包/版本核对。

## 原始输出（完整内容见 `S1_environment_check_raw.txt`）

```
=== exp3 venv interpreter ===
executable= D:\NJU\softengineering\exp3\.venv\Scripts\python.exe
version= 3.12.6 (tags/v3.12.6:a4a2d2b, Sep  6 2024, 20:11:23) [MSC v.1940 64 bit (AMD64)]
cwd= D:\NJU\softengineering\exp4\evidence
tempdir= D:\NJU\softengineering\exp4\evidence
tempdir_exists= True writable= True
db_path= D:\NJU\softengineering\exp4\evidence\s0check_c1i0pcpf\check.db
db_size= 8192
tables= [('t',)]
user_version= 42
check_ok= True
exit=0
=== base interpreter ===
executable= C:\Users\思虑\AppData\Local\Programs\Python\Python312\python.exe
version= 3.12.6 (tags/v3.12.6:a4a2d2b, Sep  6 2024, 20:11:23) [MSC v.1940 64 bit (AMD64)]
cwd= D:\NJU\softengineering\exp4\evidence
tempdir= C:\Users\思虑\AppData\Local\Temp
tempdir_exists= True writable= True
db_path= C:\Users\思虑\AppData\Local\Temp\s0check_hlgcsfi1\check.db
db_size= 8192
tables= [('t',)]
user_version= 42
check_ok= True
exit=0
=== cwd residue (tmp*/probe*) ===
NONE
```

## 自检方法

临时脚本 `_tmp_envcheck.py` 打印 `sys.executable`、`sys.version`、`os.getcwd()`、`tempfile.gettempdir()`，在 `tempfile.mkdtemp(prefix="s0check_")` 下创建 SQLite 数据库（`PRAGMA user_version=42`、`CREATE TABLE t (id INTEGER PRIMARY KEY, v TEXT)`、`INSERT`、提交、关闭），再读取 `sqlite_master` 表名与 `PRAGMA user_version` 校验，最后删除临时目录。自检脚本随后删除，临时目录清理完毕。

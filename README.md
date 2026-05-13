# pyExcel

> 当前版本：0.1.0

一个基于 **Python + PySide2** 的 Excel / CSV 表格处理工具。应用启动时会先创建一个临时 SQLite 数据库，导入文件后按文件或工作表生成数据表，并在界面中以 Tab 展示表结构，支持表达式查询结果预览与导出。

## 功能特性

- 支持导入 **`.xlsx`** 和 **`.csv`** 文件
- 启动时自动创建临时 **SQLite** 数据库
- 支持一次导入多个文件
- Excel 按 **Sheet** 生成数据表，CSV 按文件名生成数据表
- 每个数据表在界面中以 **Tab** 展示字段信息
- 支持单表表达式字段：
  - 四则运算表达式
  - SQLite 函数表达式
  - 中文符号自动转英文符号
- 支持 SQL 预览
- 支持将查询结果导出为 **xlsx** 文件
- 支持清空当前数据库
- 支持关闭单个表 Tab，并同步删除数据库中的对应表

## 项目结构

```text
pyExcel/
├── main.py                # 程序入口与主窗口逻辑
├── mainWin.py             # 主界面 UI 定义
├── file_service.py        # 文件导入与 SQLite 临时库转换
├── query_service.py       # SQL 执行与结果导出
├── sql_builder.py         # 表达式规范化
├── style_helper.py        # 按钮样式
├── table_ui_helper.py     # 表格控件创建辅助
├── LICENSE
└── README.md
```

## 运行环境

- Python 3.11
- macOS / Windows / Linux
- 依赖库：
  - PySide2
  - pandas
  - sqlalchemy
  - openpyxl

> 程序启动时依赖 `sqlite3`。如果当前 Python 环境缺少 sqlite3 模块，程序会直接提示无法启动。

## 安装依赖

建议先创建虚拟环境，再安装依赖：

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

如果你希望按项目包方式安装，也可以直接执行：

```bash
pip install .
```

安装开发依赖可执行：

```bash
pip install -e ".[dev]"
```

如果需要读取 CSV，`pandas` 已可直接支持；如果需要导出 xlsx，则需要 `openpyxl`。

## 启动方式

在项目根目录执行：

```bash
python main.py
```

如果已经通过 `pip install .` 安装，也可以直接使用命令行入口：

```bash
pyexcel_gui
```

## 开发说明

### 安装开发依赖

```bash
pip install -e ".[dev]"
```

### 运行测试

```bash
pytest -q
```

或使用 Makefile：

```bash
make test
```

### 代码格式化

```bash
black .
```

或使用 Makefile：

```bash
make format
```

### 常用 Makefile 命令

```bash
make install      # 安装正式依赖
make install-dev  # 安装开发依赖
make test         # 运行测试
make format       # 格式化代码
make run          # 启动程序
```

## 使用说明

### 1. 打开工具

程序启动后会立即创建一个空的临时 SQLite 数据库。

### 2. 选择文件

点击 **“选择文件”**，可导入一个或多个文件：

- Excel：`.xlsx`
- CSV：`.csv`

导入后程序会：

1. 将文件写入当前临时 SQLite 数据库
2. Excel 按工作表生成数据表，CSV 按文件名生成数据表
3. 在界面中按表生成 Tab
4. 在 Tab 中展示字段信息

### 3. 表结构展示

主界面中，每个数据表对应一个 Tab。

Tab 中仅展示当前表的字段名，便于查看导入结果和表结构。

### 4. 表达式字段

主界面支持点击 **“新增表达式”** 添加自定义表达式列。

可填写：

- **表达式**：例如 `金额＋税额`
- **别名**：例如 `总金额`

程序会自动将中文符号规范化，例如：

- `，` -> `,`
- `（` -> `(`
- `）` -> `)`
- `＋` -> `+`
- `－` -> `-`
- `＊` -> `*`
- `／` -> `/`
- `％` -> `%`

示例：

```sql
ROUND（金额＊数量，2）
```

会被转换为可执行 SQL 表达式。

### 5. SQL 预览与生成

界面右侧会显示当前表对应的 SQL：

- 默认：`SELECT * FROM "表名"`
- 如果配置了表达式：`SELECT 表达式... FROM "表名"`

点击 **“生成”** 后，会执行当前 SQL 并在下方展示结果。

### 6. 保存结果

点击 **“保存”** 可将当前结果导出为 `.xlsx` 文件。

### 7. 清空数据库

点击 **“清空数据库”** 可删除当前数据库中的所有表。

### 8. 删除单个数据表

点击 Tab 上的关闭按钮，可删除当前数据表。删除后会同时：

- 从页面移除该表
- 从数据库中删除该表

## 测试

当前项目已包含基础自动化测试，执行：

```bash
pytest -q
```

## License

MIT

用于勾选查询结果需要展示的原始字段，并支持：

- 分组
- 排序

默认会勾选主表字段。

#### 4.4 计算字段

支持新增以下类型的计算字段：

- **四则运算**：如 `订单.金额 + 订单.税额`
- **字符串拼接**：如 `客户.姓 || 客户.名`
- **表达式**：如 `amount＋tax－discount`
- **自定义函数**：如 `ROUND(amount＊qty，2)`

每个计算字段还支持：

- 设置别名
- 勾选为查询条件
- 配置条件连接符
- 配置条件符与条件值
- 分组
- 排序

#### 4.5 歧义字段校验

如果多个表中存在同名字段，而你在表达式里直接写字段名，程序会提示歧义，要求使用：

```text
表名.字段名
```

例如：

```text
orders.amount
```

#### 4.6 SQL 预览与应用

点击 **“生成 SQL”** 可以预览 SQL。

点击 **“应用并查询”** 后：

1. 将生成的 SQL 返回主窗口
2. 执行查询
3. 在结果表中展示数据

## 结果导出

查询成功后，点击 **“保存”** 可将当前结果导出为 Excel 文件。

默认保存文件名为：

```text
query_result.xlsx
```

如果用户未输入 `.xlsx` 后缀，程序会自动补齐。

## 实现原理

### 文档

- 代码审查报告：`docs/code_review_report_2026-05-13.md`
- 版本历史：`docs/CHANGELOG.md`

### 文件导入

`file_service.py` 会将源文件转换为 SQLite 数据库：

- `.xlsx`：每个 Sheet 写入一张表
- `.csv`：文件内容写入一张表

临时数据库路径基于：

- 源文件绝对路径
- 文件名
- 路径 MD5 摘要

这样可以避免不同文件间的临时库冲突。

### 查询执行

`query_service.py` 负责：

- 通过 SQLAlchemy 连接 SQLite
- 使用 pandas 执行 SQL
- 返回 `DataFrame`
- 导出结果到 Excel

### SQL 生成

- `sql_builder.py` 负责主界面的单表 SQL 拼装
- `join_query_dialog.py` 负责多表联合查询 SQL 拼装

## 注意事项

- 当前 Excel 导入仅支持 `.xlsx`
- CSV 读取使用 `pandas.read_csv()` 默认行为，特殊分隔符或编码文件可能需要自行调整代码
- 查询值当前统一按字符串方式拼接到 SQL 中
- 临时数据库会在：
  - 重新选择文件时删除
  - 程序关闭时删除

## 打包

仓库中包含：

- `Excel处理小工具.spec`

可用于 PyInstaller 打包桌面应用。示例：

```bash
pyinstaller "Excel处理小工具.spec"
```

## 版本历史 / Changelog

详细版本记录见：`docs/CHANGELOG.md`

### 0.1.0

- 初始版本
- 支持导入 `.xlsx` 和 `.csv`
- 支持单表可视化查询与 SQL 预览
- 支持表达式字段
- 支持多 Sheet 联合查询
- 支持将查询结果导出为 `.xlsx`
- 新增量产级代码审查报告：`docs/code_review_report_2026-05-13.md`

## License

[MIT](LICENSE)

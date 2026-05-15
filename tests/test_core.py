import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from file_service import (build_temp_db_path, build_table_display_name,
                          clear_database_tables, create_empty_database,
                          import_file_to_database, normalize_table_name,
                          remove_table_from_database)
from sql_builder import build_table_sql, normalize_expression_symbols


def test_normalize_table_name_removes_invalid_chars():
    assert normalize_table_name("销售 明细-2026") == "销售_明细_2026"


def test_build_temp_db_path_returns_unique_paths_for_same_file():
    file_path = "/tmp/demo.xlsx"
    path1 = build_temp_db_path(file_path)
    path2 = build_temp_db_path(file_path)
    assert path1 != path2


def test_build_temp_db_path_without_file_returns_db_path():
    path = build_temp_db_path()
    assert path.endswith(".db")
    assert os.path.basename(path).startswith("pyexcel_session_")


def test_create_empty_database_creates_file(tmp_path):
    db_path = tmp_path / "demo.db"

    created_path = create_empty_database(str(db_path))

    assert created_path == str(db_path)
    assert os.path.exists(created_path)


def test_build_table_display_name_uses_file_and_sheet_name():
    assert build_table_display_name("/tmp/销售.xlsx", "明细") == "销售 / 明细"
    assert build_table_display_name("/tmp/orders.csv") == "orders"


def test_clear_database_tables_removes_all_user_tables(tmp_path):
    from query_service import execute_sql
    import pandas as pd

    csv_path = tmp_path / "orders.csv"
    pd.DataFrame([{"金额": 100, "税额": 13}]).to_csv(csv_path, index=False)
    db_path = create_empty_database(str(tmp_path / "demo.db"))
    import_file_to_database(str(csv_path), db_path)

    clear_database_tables(db_path)

    try:
        execute_sql(db_path, 'SELECT * FROM "orders"')
        assert False, "orders table should have been removed"
    except Exception:
        assert True


def test_remove_table_from_database_removes_target_table_only(tmp_path):
    from query_service import execute_sql
    import pandas as pd

    csv_path_1 = tmp_path / "orders.csv"
    csv_path_2 = tmp_path / "customers.csv"
    pd.DataFrame([{"金额": 100, "税额": 13}]).to_csv(csv_path_1, index=False)
    pd.DataFrame([{"姓名": "张三", "等级": "A"}]).to_csv(csv_path_2, index=False)
    db_path = create_empty_database(str(tmp_path / "demo.db"))
    import_file_to_database(str(csv_path_1), db_path)
    import_file_to_database(str(csv_path_2), db_path)

    remove_table_from_database(db_path, "orders")
    customers = execute_sql(db_path, 'SELECT * FROM "customers"')

    assert list(customers.columns) == ["姓名", "等级"]
    try:
        execute_sql(db_path, 'SELECT * FROM "orders"')
        assert False, "orders table should have been removed"
    except Exception:
        assert True


def test_import_file_to_database_returns_headers_and_writes_table(tmp_path):
    from query_service import execute_sql
    import pandas as pd

    csv_path = tmp_path / "orders.csv"
    pd.DataFrame([{"金额": 100, "税额": 13}]).to_csv(csv_path, index=False)
    db_path = create_empty_database(str(tmp_path / "demo.db"))

    table_headers = import_file_to_database(str(csv_path), db_path)["table_headers"]
    result = execute_sql(db_path, 'SELECT * FROM "orders"')

    assert table_headers == {"orders": {"headers": ["金额", "税额"], "display_name": "orders"}}
    assert len(result) == 1
    assert list(result.columns) == ["金额", "税额"]


def test_import_gbk_csv_file_to_database(tmp_path):
    from query_service import execute_sql
    import pandas as pd

    csv_path = tmp_path / "gbk_orders.csv"
    pd.DataFrame([{"金额": 100, "税额": 13}]).to_csv(csv_path, index=False, encoding="gbk")
    db_path = create_empty_database(str(tmp_path / "demo.db"))

    table_headers = import_file_to_database(str(csv_path), db_path)["table_headers"]
    result = execute_sql(db_path, 'SELECT * FROM "gbk_orders"')

    assert table_headers == {"gbk_orders": {"headers": ["金额", "税额"], "display_name": "gbk_orders"}}
    assert len(result) == 1
    assert list(result.columns) == ["金额", "税额"]


def test_import_multiple_files_to_database_accumulates_tables(tmp_path):
    from query_service import execute_sql
    import pandas as pd

    csv_path_1 = tmp_path / "orders.csv"
    csv_path_2 = tmp_path / "customers.csv"
    pd.DataFrame([{"金额": 100, "税额": 13}]).to_csv(csv_path_1, index=False)
    pd.DataFrame([{"姓名": "张三", "等级": "A"}]).to_csv(csv_path_2, index=False)
    db_path = create_empty_database(str(tmp_path / "demo.db"))

    headers_1 = import_file_to_database(str(csv_path_1), db_path)["table_headers"]
    headers_2 = import_file_to_database(str(csv_path_2), db_path)["table_headers"]
    orders = execute_sql(db_path, 'SELECT * FROM "orders"')
    customers = execute_sql(db_path, 'SELECT * FROM "customers"')

    assert headers_1 == {"orders": {"headers": ["金额", "税额"], "display_name": "orders"}}
    assert headers_2 == {"customers": {"headers": ["姓名", "等级"], "display_name": "customers"}}
    assert list(orders.columns) == ["金额", "税额"]
    assert list(customers.columns) == ["姓名", "等级"]


def test_build_temp_db_path_uses_db_suffix():
    path = build_temp_db_path("/tmp/report.csv")
    assert path.endswith(".db")
    assert os.path.basename(path).startswith("pyexcel_")


def test_normalize_expression_symbols_converts_full_width_symbols():
    assert normalize_expression_symbols("ROUND（金额＊数量，2）") == "ROUND(金额*数量,2)"


def test_build_table_sql_generates_where_group_and_order():
    rows_state = [
        {
            "row_index": 0,
            "field_name": "姓名",
            "display": True,
            "condition": True,
            "left_parenthesis": "",
            "connector": "AND",
            "operator": "=",
            "input_value": "张三",
            "right_parenthesis": "",
            "group": False,
            "sort": "",
        },
        {
            "row_index": 1,
            "field_name": "部门",
            "display": True,
            "condition": False,
            "left_parenthesis": "",
            "connector": "AND",
            "operator": "=",
            "input_value": "",
            "right_parenthesis": "",
            "group": True,
            "sort": "升序",
        },
    ]

    result = build_table_sql("staff", rows_state)

    assert result["error"] == ""
    assert 'FROM "staff"' in result["sql"]
    assert '"姓名" = \'张三\'' in result["sql"]
    assert 'GROUP BY' in result["sql"]
    assert 'ORDER BY' in result["sql"]


def test_build_table_sql_returns_error_on_unbalanced_parentheses():
    rows_state = [{
        "row_index": 0,
        "field_name": "姓名",
        "display": True,
        "condition": True,
        "left_parenthesis": "((",
        "connector": "AND",
        "operator": "=",
        "input_value": "张三",
        "right_parenthesis": ")",
        "group": False,
        "sort": "",
    }]

    result = build_table_sql("staff", rows_state)

    assert result["sql"] == ""
    assert result["error"] == "SQL 条件括号不匹配，请检查高亮行的左括号和右括号数量。"
    assert result["error_rows"] == [0]

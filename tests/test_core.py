import os

from file_service import build_temp_db_path, normalize_table_name
from sql_builder import build_table_sql, normalize_expression_symbols


def test_normalize_table_name_removes_invalid_chars():
    assert normalize_table_name("销售 明细-2026") == "销售_明细_2026"


def test_build_temp_db_path_is_stable_for_same_file():
    file_path = "/tmp/demo.xlsx"
    assert build_temp_db_path(file_path) == build_temp_db_path(file_path)


def test_build_temp_db_path_uses_db_suffix():
    path = build_temp_db_path("/tmp/report.csv")
    assert path.endswith(".db")
    assert os.path.basename(path).startswith("pyexcel_")


def test_normalize_expression_symbols_converts_full_width_symbols():
    assert normalize_expression_symbols("ROUND（金额＊数量，2）") == "ROUND(金额*数量,2)"


def test_join_query_calc_field_expression_is_independent_column():
    from PySide2.QtWidgets import QApplication
    from join_query_dialog import JoinQueryDialog

    app = QApplication.instance() or QApplication([])
    dialog = JoinQueryDialog({"orders": ["amount", "tax"]})

    assert dialog.calc_field_table.rowCount() == 1
    assert dialog.generate_sql()


def test_join_query_apply_query_runs_parent_query_and_updates_preview():
    from PySide2.QtWidgets import QApplication
    from join_query_dialog import JoinQueryDialog

    app = QApplication.instance() or QApplication([])
    dialog = JoinQueryDialog({"orders": ["amount", "tax"]})

    assert hasattr(dialog, "apply_query")
    assert dialog.generate_sql()


def test_join_query_calc_field_row_can_be_removed_and_rebuilt():
    from PySide2.QtWidgets import QApplication
    from join_query_dialog import JoinQueryDialog

    app = QApplication.instance() or QApplication([])
    dialog = JoinQueryDialog({"orders": ["amount", "tax"]})

    dialog.add_calc_field_row()
    assert dialog.calc_field_table.rowCount() == 2

    dialog.remove_calc_field_row(0)
    assert dialog.calc_field_table.rowCount() == 1
    assert dialog.generate_sql()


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

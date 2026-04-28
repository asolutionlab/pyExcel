from PySide2.QtCore import Qt
from PySide2.QtWidgets import QCheckBox, QComboBox, QHBoxLayout, QLineEdit, QWidget


CALC_FIELD_TYPES = ["四则运算", "字符串拼接", "自定义表达式"]
SQL_OPERATORS = [
    "=", "!=", ">", ">=", "<", "<=", "LIKE", "IN", "NOT IN", "IS NULL",
    "IS NOT NULL"
]


def create_checkbox_widget(on_change, checked):
    widget = QWidget()
    layout = QHBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setAlignment(Qt.AlignCenter)
    checkbox = QCheckBox(widget)
    checkbox.setChecked(checked)
    checkbox.stateChanged.connect(on_change)
    layout.addWidget(checkbox)
    return widget


def create_combo_widget(on_change, items, enabled=True):
    combo_box = QComboBox()
    combo_box.addItems(items)
    combo_box.setEnabled(enabled)
    combo_box.currentTextChanged.connect(on_change)
    return combo_box


def create_operator_widget(on_change, on_operator_changed, table_widget,
                           row_index):
    combo_box = QComboBox()
    combo_box.addItems(SQL_OPERATORS)
    combo_box.currentTextChanged.connect(
        lambda _text, tw=table_widget, row=row_index: on_operator_changed(tw, row))
    combo_box.currentTextChanged.connect(on_change)
    return combo_box


def create_calc_type_widget(on_change, on_type_changed, table_widget, row_index):
    combo_box = QComboBox()
    combo_box.addItems(CALC_FIELD_TYPES)
    combo_box.currentTextChanged.connect(
        lambda _text, tw=table_widget, row=row_index: on_type_changed(tw, row))
    combo_box.currentTextChanged.connect(on_change)
    return combo_box


def create_sql_operator_widget(on_change):
    combo_box = QComboBox()
    combo_box.addItems(SQL_OPERATORS)
    combo_box.currentTextChanged.connect(on_change)
    return combo_box


def create_parenthesis_widget(on_change, items):
    return create_combo_widget(on_change, items)


def create_value_widget(on_change):
    line_edit = QLineEdit()
    line_edit.textChanged.connect(on_change)
    return line_edit

import re

from PySide2.QtCore import Qt
from PySide2.QtGui import QColor, QFont
from PySide2.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from style_helper import apply_button_style, set_button_role
from sql_builder import normalize_expression, normalize_expression_symbols


class JoinQueryDialog(QDialog):

    def set_ui_fonts(self):
        base_font = QFont()
        base_font.setPointSize(12)
        self.setFont(base_font)

        group_title_font = QFont(base_font)
        group_title_font.setPointSize(13)
        group_title_font.setBold(True)
        for group_box in self.findChildren(QGroupBox):
            group_box.setFont(group_title_font)

        label_font = QFont(base_font)
        label_font.setPointSize(12)
        for label in self.findChildren(QLabel):
            label.setFont(label_font)

    def __init__(self, table_headers, parent=None, apply_callback=None,
                 preview_callback=None):
        super().__init__(parent)
        self._initializing = True
        self.table_headers = table_headers
        self.generated_sql = ""
        self.apply_callback = apply_callback
        self.preview_callback = preview_callback
        self.setWindowTitle("联合查询")
        self.showMaximized()
        apply_button_style(self)

        self.main_layout = QVBoxLayout(self)
        self.set_ui_fonts()
        self.main_layout.setContentsMargins(12, 12, 12, 12)
        self.main_layout.setSpacing(10)
        self.set_label_alignment(self)

        self.base_group = QGroupBox()
        self.base_layout = QHBoxLayout(self.base_group)
        self.base_layout.setContentsMargins(12, 10, 12, 10)
        self.base_layout.setSpacing(10)
        self.base_table_label = QLabel("主表：")
        self.base_layout.addWidget(self.base_table_label)
        self.base_table_combo = QComboBox()
        self.base_table_combo.addItems(list(self.table_headers.keys()))
        self.base_table_combo.currentTextChanged.connect(
            self.on_base_table_changed)
        self.base_table_combo.setMinimumWidth(240)
        self.base_table_combo.setMinimumHeight(34)
        self.base_table_combo.setSizePolicy(QSizePolicy.Fixed,
                                            QSizePolicy.Fixed)
        self.base_layout.addWidget(self.base_table_combo,
                                   alignment=Qt.AlignVCenter)
        self.base_layout.addStretch()

        self.base_button_layout = QHBoxLayout()
        self.base_button_layout.setContentsMargins(0, 0, 0, 0)
        self.base_button_layout.setSpacing(8)
        self.apply_button = QPushButton("查询")
        self.apply_button.setMinimumHeight(34)
        self.apply_button.clicked.connect(self.apply_query)
        self.base_button_layout.addWidget(self.apply_button)
        self.close_button = QPushButton("关闭")
        self.close_button.setMinimumHeight(34)
        self.close_button.clicked.connect(self.reject)
        self.base_button_layout.addWidget(self.close_button)
        self.base_layout.addLayout(self.base_button_layout)
        self.main_layout.addWidget(self.base_group)

        self.top_splitter = QSplitter(Qt.Horizontal)

        self.join_group = QGroupBox()
        self.join_layout = QVBoxLayout(self.join_group)
        self.join_layout.setContentsMargins(12, 10, 12, 12)
        self.join_layout.setSpacing(8)
        self.join_header_layout = QHBoxLayout()
        self.join_header_layout.setContentsMargins(0, 0, 0, 0)
        self.join_label = QLabel("关联关系")
        self.join_header_layout.addWidget(self.join_label)
        self.join_header_layout.addStretch()
        self.add_join_button = QPushButton("新增关联")
        self.join_header_layout.addWidget(self.add_join_button)
        self.join_layout.addLayout(self.join_header_layout)

        self.join_table = QTableWidget(self)
        self.join_table.setColumnCount(5)
        self.join_table.setHorizontalHeaderLabels(
            ["左表", "左字段", "关联类型", "右表", "右字段"])
        self.join_table.setRowCount(1)
        self.join_table.setMinimumHeight(180)
        self.join_layout.addWidget(self.join_table)
        self.populate_join_row(0)

        self.condition_group = QGroupBox()
        self.condition_layout = QVBoxLayout(self.condition_group)
        self.condition_layout.setContentsMargins(12, 10, 12, 12)
        self.condition_layout.setSpacing(8)
        self.condition_header_layout = QHBoxLayout()
        self.condition_header_layout.setContentsMargins(0, 0, 0, 0)
        self.condition_label = QLabel("查询条件")
        self.condition_header_layout.addWidget(self.condition_label)
        self.condition_header_layout.addStretch()
        self.add_condition_button = QPushButton("新增条件")
        self.condition_header_layout.addWidget(self.add_condition_button)
        self.condition_layout.addLayout(self.condition_header_layout)

        self.condition_table = QTableWidget(self)
        self.condition_table.setColumnCount(5)
        self.condition_table.setHorizontalHeaderLabels(
            ["连接符", "表名", "字段名", "条件符", "条件值"])
        self.condition_table.setRowCount(1)
        self.condition_table.setMinimumHeight(180)
        self.condition_layout.addWidget(self.condition_table)
        self.populate_condition_row(0)

        self.top_splitter.addWidget(self.join_group)
        self.top_splitter.addWidget(self.condition_group)
        self.top_splitter.setSizes([520, 520])
        self.main_layout.addWidget(self.top_splitter, 2)

        self.bottom_splitter = QSplitter(Qt.Horizontal)

        self.config_splitter = QSplitter(Qt.Vertical)

        self.config_group = QGroupBox()
        self.field_layout = QVBoxLayout(self.config_group)
        self.field_layout.setContentsMargins(12, 10, 12, 12)
        self.field_layout.setSpacing(8)
        self.field_header_layout = QHBoxLayout()
        self.field_header_layout.setContentsMargins(0, 0, 0, 0)
        self.field_label = QLabel("显示字段")
        self.field_header_layout.addWidget(self.field_label)
        self.field_header_layout.addStretch()
        self.field_layout.addLayout(self.field_header_layout)

        self.field_table = QTableWidget(self)
        self.field_table.setColumnCount(5)
        self.field_table.setHorizontalHeaderLabels(
            ["显示", "表名", "字段名", "分组", "排序"])
        self.field_table.setRowCount(0)
        self.field_table.setMinimumHeight(180)
        self.field_layout.addWidget(self.field_table)
        self.populate_field_rows()

        self.calc_field_group = QGroupBox()
        self.calc_field_layout = QVBoxLayout(self.calc_field_group)
        self.calc_field_layout.setContentsMargins(12, 10, 12, 12)
        self.calc_field_layout.setSpacing(8)
        self.calc_field_header_layout = QHBoxLayout()
        self.calc_field_header_layout.setContentsMargins(0, 0, 0, 0)
        self.calc_field_label = QLabel("计算字段")
        self.calc_field_header_layout.addWidget(self.calc_field_label)
        self.calc_field_header_layout.addStretch()
        self.add_calc_field_button = QPushButton("新增计算字段")
        self.calc_field_header_layout.addWidget(self.add_calc_field_button)
        self.calc_field_layout.addLayout(self.calc_field_header_layout)

        self.calc_field_table = QTableWidget(self)
        self.calc_field_table.setColumnCount(9)
        self.calc_field_table.setHorizontalHeaderLabels(
            ["显示", "别名", "表达式", "条件", "条件符", "条件值", "分组", "排序", "操作"])
        self.calc_field_table.setRowCount(0)
        self.calc_field_table.setMinimumHeight(180)
        self.calc_field_layout.addWidget(self.calc_field_table)
        self.add_calc_field_row()

        self.config_splitter.addWidget(self.config_group)
        self.config_splitter.addWidget(self.calc_field_group)
        self.config_splitter.setSizes([320, 220])

        self.sql_group = QGroupBox()
        self.sql_layout = QVBoxLayout(self.sql_group)
        self.sql_layout.setContentsMargins(12, 10, 12, 12)
        self.sql_layout.setSpacing(8)
        self.sql_header_layout = QHBoxLayout()
        self.sql_header_layout.setContentsMargins(0, 0, 0, 0)
        self.sql_preview_label = QLabel("SQL 预览")
        self.sql_header_layout.addWidget(self.sql_preview_label)
        self.sql_header_layout.addStretch()
        self.sql_layout.addLayout(self.sql_header_layout)

        self.sql_preview = QTextEdit()
        self.sql_preview.setReadOnly(True)
        self.sql_preview.setPlaceholderText("这里会实时显示联合查询语句")
        self.sql_layout.addWidget(self.sql_preview)

        self.bottom_splitter.addWidget(self.config_splitter)
        self.bottom_splitter.addWidget(self.sql_group)
        self.bottom_splitter.setSizes([760, 360])
        self.main_layout.addWidget(self.bottom_splitter, 4)

        set_button_role(self.apply_button, "save")
        set_button_role(self.close_button, "danger")
        self.add_join_button.clicked.connect(self.add_join_row)
        self.add_condition_button.clicked.connect(self.add_condition_row)
        self.add_calc_field_button.clicked.connect(self.add_calc_field_row)
        self.configure_tables()
        self.configure_visuals()
        self._initializing = False
        self.generate_sql()

    def set_label_alignment(self, parent_widget):
        for label in parent_widget.findChildren(QLabel):
            label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            label.setMinimumHeight(24)

    def configure_tables(self):
        self.field_table.verticalHeader().setVisible(False)
        self.calc_field_table.verticalHeader().setVisible(False)
        self.join_table.verticalHeader().setVisible(False)
        self.condition_table.verticalHeader().setVisible(False)
        self.field_table.verticalHeader().setVisible(False)

        self.join_table.horizontalHeader().setStretchLastSection(False)
        self.join_table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.join_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.join_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch)
        self.join_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeToContents)
        self.join_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeToContents)
        self.join_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.Stretch)

        self.condition_table.horizontalHeader().setStretchLastSection(True)
        self.condition_table.horizontalHeader().setDefaultAlignment(
            Qt.AlignCenter)
        self.condition_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.condition_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeToContents)
        self.condition_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.Stretch)
        self.condition_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeToContents)
        self.condition_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.Stretch)

        self.field_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.field_table.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.field_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeToContents)
        self.field_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.Stretch)
        self.field_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeToContents)
        self.field_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeToContents)

        self.calc_field_table.horizontalHeader().setDefaultAlignment(
            Qt.AlignCenter)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.Stretch)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            5, QHeaderView.Stretch)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            7, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            8, QHeaderView.ResizeToContents)

    def configure_visuals(self):
        fixed_row_height = 34
        action_button_width = 116
        action_button_height = 36
        standard_input_height = 34
        self.base_table_label.setMinimumHeight(24)
        self.base_table_combo.setMinimumHeight(standard_input_height)
        self.apply_button.setMinimumSize(action_button_width,
                                         action_button_height)
        self.close_button.setMinimumSize(action_button_width,
                                         action_button_height)
        self.add_join_button.setMinimumSize(action_button_width,
                                            action_button_height)
        self.add_condition_button.setMinimumSize(action_button_width,
                                                 action_button_height)
        self.join_table.verticalHeader().setDefaultSectionSize(
            fixed_row_height)
        self.condition_table.verticalHeader().setDefaultSectionSize(
            fixed_row_height)
        self.field_table.verticalHeader().setDefaultSectionSize(
            fixed_row_height)
        self.calc_field_table.verticalHeader().setDefaultSectionSize(
            fixed_row_height)

        self.join_table.setAlternatingRowColors(True)
        self.condition_table.setAlternatingRowColors(True)
        self.field_table.setAlternatingRowColors(True)
        self.calc_field_table.setAlternatingRowColors(True)
        for combo_box in self.findChildren(QComboBox):
            combo_box.setMinimumHeight(standard_input_height)
        for line_edit in self.findChildren(QLineEdit):
            line_edit.setMinimumHeight(standard_input_height)

        self.sql_preview.setFont(QFont("Menlo", 12))
        self.sql_preview.setLineWrapMode(QTextEdit.NoWrap)
        self.sql_preview.setStyleSheet("QTextEdit { padding: 8px; }")

        self.join_table.setToolTip("配置表与表之间的关联关系")
        self.condition_table.setToolTip("配置联合查询的普通筛选条件")
        self.field_table.setToolTip("选择结果中需要显示、分组和排序的字段")
        self.calc_field_table.setToolTip("配置联合查询中的计算字段及其筛选条件")

    def create_centered_checkbox_widget(self, checked=False):
        widget = QWidget()
        checkbox = QCheckBox(widget)
        checkbox.setChecked(checked)
        checkbox.stateChanged.connect(lambda _state: self.generate_sql())
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignCenter)
        layout.addWidget(checkbox)
        return widget

    def create_delete_button(self, on_click):
        button = QPushButton("删除")
        button.setMinimumHeight(28)
        button.clicked.connect(on_click)
        return button

    def remove_calc_field_row(self, row_index):
        self.calc_field_table.removeRow(row_index)
        if self.calc_field_table.rowCount() == 0:
            self.add_calc_field_row()
            return
        self.rebuild_calc_field_rows()
        self.generate_sql()

    def rebuild_calc_field_rows(self):
        row_values = []
        for row in self.calc_field_rows():
            row_values.append(row)
        self.calc_field_table.setRowCount(0)
        for row_index, row in enumerate(row_values):
            self.calc_field_table.insertRow(row_index)
            self.populate_calc_field_row(row_index)
            self.calc_field_table.cellWidget(row_index, 0).layout().itemAt(0).widget().setChecked(row["display"])
            self.calc_field_table.cellWidget(row_index, 1).setText(row["alias"])
            self.calc_field_table.cellWidget(row_index, 2).setText(row["expression"])
            self.calc_field_table.cellWidget(row_index, 3).layout().itemAt(0).widget().setChecked(row["condition"])
            self.calc_field_table.cellWidget(row_index, 4).setCurrentText(row["operator"])
            self.calc_field_table.cellWidget(row_index, 5).setText(row["value"])
            self.calc_field_table.cellWidget(row_index, 6).layout().itemAt(0).widget().setChecked(row["group"])
            self.calc_field_table.cellWidget(row_index, 7).setCurrentText(row["sort"])

    def update_calc_field_value_enabled(self, row_index):
        operator_combo = self.calc_field_table.cellWidget(row_index, 4)
        value_edit = self.calc_field_table.cellWidget(row_index, 5)
        if operator_combo is None or value_edit is None:
            return
        value_edit.setEnabled(operator_combo.currentText() not in ["IS NULL", "IS NOT NULL"])

    def populate_calc_field_row(self, row_index):
        self.calc_field_table.setCellWidget(
            row_index, 0, self.create_centered_checkbox_widget())

        alias_edit = QLineEdit()
        alias_edit.setPlaceholderText("例如：总金额")
        alias_edit.textChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 1, alias_edit)

        expression_edit = QLineEdit()
        expression_edit.setPlaceholderText("例如：orders.amount＋orders.tax")
        expression_edit.textChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 2, expression_edit)

        self.calc_field_table.setCellWidget(
            row_index, 3, self.create_centered_checkbox_widget())

        operator_combo = QComboBox()
        operator_combo.addItems([
            "=", "!=", ">", ">=", "<", "<=", "LIKE", "IN", "NOT IN", "IS NULL",
            "IS NOT NULL"
        ])
        operator_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_calc_field_value_enabled(row))
        operator_combo.currentTextChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 4, operator_combo)

        value_edit = QLineEdit()
        value_edit.textChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 5, value_edit)

        self.calc_field_table.setCellWidget(
            row_index, 6, self.create_centered_checkbox_widget())

        sort_combo = QComboBox()
        sort_combo.addItems(["", "升序", "降序"])
        sort_combo.currentTextChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 7, sort_combo)

        delete_button = self.create_delete_button(
            lambda _checked=False, row=row_index: self.remove_calc_field_row(row))
        self.calc_field_table.setCellWidget(row_index, 8, delete_button)

        self.update_calc_field_value_enabled(row_index)

    def add_calc_field_row(self):
        row_index = self.calc_field_table.rowCount()
        self.calc_field_table.insertRow(row_index)
        self.populate_calc_field_row(row_index)
        if not getattr(self, "_initializing", False):
            self.generate_sql()

    def calc_field_rows(self):
        rows = []
        for row_index in range(self.calc_field_table.rowCount()):
            alias_edit = self.calc_field_table.cellWidget(row_index, 1)
            expression_edit = self.calc_field_table.cellWidget(row_index, 2)
            operator_combo = self.calc_field_table.cellWidget(row_index, 4)
            value_edit = self.calc_field_table.cellWidget(row_index, 5)
            rows.append({
                "row_index": row_index,
                "display": self.get_checkbox_value(self.calc_field_table, row_index, 0),
                "alias": alias_edit.text().strip(),
                "expression": expression_edit.text().strip(),
                "condition": self.get_checkbox_value(self.calc_field_table, row_index, 3),
                "operator": operator_combo.currentText(),
                "value": value_edit.text().strip(),
                "group": self.get_checkbox_value(self.calc_field_table, row_index, 6),
                "sort": self.calc_field_table.cellWidget(row_index, 7).currentText(),
            })
        return rows

    def build_calc_condition(self, expression_sql, operator, raw_value):
        if operator in ["IS NULL", "IS NOT NULL"]:
            return f"{expression_sql} {operator}", True
        if operator in ["IN", "NOT IN"]:
            normalized_value = raw_value.replace("，", ",")
            values = [item.strip() for item in normalized_value.split(",") if item.strip()]
            if not values:
                return "", False
            escaped_values = ["'" + item.replace("'", "''") + "'" for item in values]
            return f"{expression_sql} {operator} ({', '.join(escaped_values)})", True
        if not raw_value:
            return "", False
        return f"{expression_sql} {operator} {self.quote_value(operator, raw_value)}", True

    def populate_join_row(self, row_index):
        left_table_combo = QComboBox()
        left_table_combo.addItems(list(self.table_headers.keys()))
        left_table_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_join_fields(row))
        left_table_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.join_table.setCellWidget(row_index, 0, left_table_combo)

        left_field_combo = QComboBox()
        left_field_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.join_table.setCellWidget(row_index, 1, left_field_combo)

        join_type_combo = QComboBox()
        join_type_combo.addItems(["INNER JOIN", "LEFT JOIN"])
        join_type_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.join_table.setCellWidget(row_index, 2, join_type_combo)

        right_table_combo = QComboBox()
        right_table_combo.addItems(list(self.table_headers.keys()))
        right_table_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_join_fields(row))
        right_table_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.join_table.setCellWidget(row_index, 3, right_table_combo)

        right_field_combo = QComboBox()
        right_field_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.join_table.setCellWidget(row_index, 4, right_field_combo)

        self.update_join_fields(row_index)

    def update_join_fields(self, row_index):
        left_table = self.join_table.cellWidget(row_index, 0).currentText()
        right_table = self.join_table.cellWidget(row_index, 3).currentText()
        left_field_combo = self.join_table.cellWidget(row_index, 1)
        right_field_combo = self.join_table.cellWidget(row_index, 4)
        left_field_combo.clear()
        right_field_combo.clear()
        left_field_combo.addItems(self.table_headers.get(left_table, []))
        right_field_combo.addItems(self.table_headers.get(right_table, []))

    def add_join_row(self):
        row_index = self.join_table.rowCount()
        self.join_table.insertRow(row_index)
        self.populate_join_row(row_index)
        self.generate_sql()

    def populate_condition_row(self, row_index):
        connector_combo = QComboBox()
        connector_combo.addItems(["AND", "OR"])
        connector_combo.setEnabled(row_index != 0)
        connector_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.condition_table.setCellWidget(row_index, 0, connector_combo)

        table_combo = QComboBox()
        table_combo.addItems(list(self.table_headers.keys()))
        table_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_condition_fields(row))
        table_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.condition_table.setCellWidget(row_index, 1, table_combo)

        field_combo = QComboBox()
        field_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.condition_table.setCellWidget(row_index, 2, field_combo)

        operator_combo = QComboBox()
        operator_combo.addItems([
            "=", "!=", ">", ">=", "<", "<=", "LIKE", "IN", "NOT IN", "IS NULL",
            "IS NOT NULL"
        ])
        operator_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.condition_table.setCellWidget(row_index, 3, operator_combo)

        value_edit = QLineEdit()
        value_edit.textChanged.connect(lambda _text: self.generate_sql())
        self.condition_table.setCellWidget(row_index, 4, value_edit)

        self.update_condition_fields(row_index)

    def update_condition_fields(self, row_index):
        table_name = self.condition_table.cellWidget(row_index,
                                                     1).currentText()
        field_combo = self.condition_table.cellWidget(row_index, 2)
        field_combo.clear()
        field_combo.addItems(self.table_headers.get(table_name, []))

    def add_condition_row(self):
        row_index = self.condition_table.rowCount()
        self.condition_table.insertRow(row_index)
        self.populate_condition_row(row_index)
        self.generate_sql()

    def on_base_table_changed(self, _table_name):
        for row_index in range(self.field_table.rowCount()):
            table_name = self.field_table.item(row_index, 1).text()
            display_widget = self.field_table.cellWidget(row_index, 0)
            display_check = display_widget.findChild(QCheckBox)
            if display_check is not None:
                display_check.setChecked(
                    table_name == self.base_table_combo.currentText())
        self.generate_sql()

    def populate_field_rows(self):
        row_index = 0
        base_table = self.base_table_combo.currentText()
        for table_name, headers in self.table_headers.items():
            for field_name in headers:
                self.field_table.insertRow(row_index)
                display_check = QCheckBox()
                display_check.setChecked(table_name == base_table)
                display_check.stateChanged.connect(
                    lambda _state: self.generate_sql())
                display_widget = QWidget()
                display_layout = QHBoxLayout(display_widget)
                display_layout.setContentsMargins(0, 0, 0, 0)
                display_layout.setAlignment(Qt.AlignCenter)
                display_layout.addWidget(display_check)
                self.field_table.setCellWidget(row_index, 0, display_widget)
                self.field_table.setItem(row_index, 1,
                                         QTableWidgetItem(table_name))
                self.field_table.setItem(row_index, 2,
                                         QTableWidgetItem(field_name))
                group_check = QCheckBox()
                group_check.stateChanged.connect(
                    lambda _state: self.generate_sql())
                group_widget = QWidget()
                group_layout = QHBoxLayout(group_widget)
                group_layout.setContentsMargins(0, 0, 0, 0)
                group_layout.setAlignment(Qt.AlignCenter)
                group_layout.addWidget(group_check)
                self.field_table.setCellWidget(row_index, 3, group_widget)
                sort_combo = QComboBox()
                sort_combo.addItems(["", "升序", "降序"])
                sort_combo.currentTextChanged.connect(
                    lambda _text: self.generate_sql())
                self.field_table.setCellWidget(row_index, 4, sort_combo)
                row_index += 1

    def table_field_options(self):
        options = []
        for table_name, headers in self.table_headers.items():
            for field_name in headers:
                options.append(f"{table_name}.{field_name}")
        return options

    def expression_field_options(self):
        options = []
        for table_name, headers in self.table_headers.items():
            for field_name in headers:
                options.append(field_name)
                options.append(f"{table_name}.{field_name}")
        return list(dict.fromkeys(options))

    def duplicate_field_names(self):
        field_counts = {}
        for headers in self.table_headers.values():
            for field_name in headers:
                field_counts[field_name] = field_counts.get(field_name, 0) + 1
        return {
            field_name
            for field_name, count in field_counts.items() if count > 1
        }

    def get_checkbox_value(self, table_widget, row_index, column_index):
        cell_widget = table_widget.cellWidget(row_index, column_index)
        checkbox = cell_widget.findChild(QCheckBox)
        return checkbox.isChecked()

    def quote_value(self, operator, value):
        normalized_value = value.replace("，", ",")
        if operator in ["IS NULL", "IS NOT NULL"]:
            return ""
        if operator in ["IN", "NOT IN"]:
            values = [
                item.strip() for item in normalized_value.split(",")
                if item.strip()
            ]
            escaped_values = [
                "'" + item.replace("'", "''") + "'" for item in values
            ]
            return "(" + ", ".join(escaped_values) + ")"
        return "'" + normalized_value.replace("'", "''") + "'"

    def format_join_sql(self, select_fields, from_clause, join_lines,
                        where_parts, group_fields, order_fields):
        sql_lines = [
            "SELECT",
            "    " + ",\n    ".join(select_fields if select_fields else ["*"]),
            f"FROM {from_clause}"
        ]
        sql_lines.extend(join_lines)
        if where_parts:
            sql_lines.append("WHERE")
            sql_lines.append("    " + "\n    ".join(where_parts))
        if group_fields:
            sql_lines.append("GROUP BY")
            sql_lines.append("    " + ",\n    ".join(group_fields))
        if order_fields:
            sql_lines.append("ORDER BY")
            sql_lines.append("    " + ",\n    ".join(order_fields))
        sql_lines[-1] = sql_lines[-1] + ";"
        return "\n".join(sql_lines)

    def build_in_condition(self, table_name, field_name, operator, raw_value):
        normalized_value = raw_value.replace("，", ",")
        values = [
            item.strip() for item in normalized_value.split(",")
            if item.strip()
        ]
        if not values:
            return "", False
        escaped_values = [
            "'" + item.replace("'", "''") + "'" for item in values
        ]
        return f'"{table_name}"."{field_name}" {operator} ({", ".join(escaped_values)})', True

    def normalize_calc_expression(self, expression):
        normalized_expression = normalize_expression_symbols(expression)
        duplicate_fields = self.duplicate_field_names()
        for field_name in duplicate_fields:
            pattern = rf'(?<!["\w.]){re.escape(field_name)}(?!["\w])'
            if re.search(pattern, normalized_expression):
                return "", f"表达式中字段“{field_name}”存在歧义，请使用 表名.字段名 的写法。"
        return normalize_expression(normalized_expression,
                                    self.expression_field_options()), ""

    def generate_sql(self):
        if getattr(self, "_initializing", False):
            return ""
        base_table = self.base_table_combo.currentText()
        select_fields = []
        group_fields = []
        order_fields = []
        where_parts = []

        join_pairs = []
        for row_index in range(self.join_table.rowCount()):
            left_table = self.join_table.cellWidget(row_index, 0).currentText()
            left_field = self.join_table.cellWidget(row_index, 1).currentText()
            join_type = self.join_table.cellWidget(row_index, 2).currentText()
            right_table = self.join_table.cellWidget(row_index, 3).currentText()
            right_field = self.join_table.cellWidget(row_index, 4).currentText()
            if left_table and left_field and right_table and right_field:
                join_pairs.append({
                    "left_table": left_table,
                    "left_field": left_field,
                    "join_type": join_type,
                    "right_table": right_table,
                    "right_field": right_field,
                })

        table_aliases = {base_table: "t1"}
        alias_counter = 2
        for join_pair in join_pairs:
            left_table = join_pair["left_table"]
            right_table = join_pair["right_table"]
            if left_table not in table_aliases:
                table_aliases[left_table] = f"t{alias_counter}"
                alias_counter += 1
            if right_table == left_table:
                join_pair["right_alias"] = f"t{alias_counter}"
                alias_counter += 1
            else:
                if right_table not in table_aliases:
                    table_aliases[right_table] = f"t{alias_counter}"
                    alias_counter += 1
                join_pair["right_alias"] = table_aliases[right_table]
            join_pair["left_alias"] = table_aliases[left_table]

        for row_index in range(self.field_table.rowCount()):
            table_name = self.field_table.item(row_index, 1).text()
            field_name = self.field_table.item(row_index, 2).text()
            table_alias = table_aliases.get(table_name, "t1")
            if self.get_checkbox_value(self.field_table, row_index, 0):
                select_fields.append(f'"{table_alias}"."{field_name}"')
            if self.get_checkbox_value(self.field_table, row_index, 3):
                group_fields.append(f'"{table_alias}"."{field_name}"')
            sort_value = self.field_table.cellWidget(row_index, 4).currentText()
            if sort_value == "升序":
                order_fields.append(f'"{table_alias}"."{field_name}" ASC')
            elif sort_value == "降序":
                order_fields.append(f'"{table_alias}"."{field_name}" DESC')

        calc_error = ""
        for calc_row in self.calc_field_rows():
            expression = calc_row["expression"]
            alias = calc_row["alias"]
            if not expression:
                continue
            normalized_expression, error = self.normalize_calc_expression(expression)
            if error:
                calc_error = error
                break
            expression_sql = normalized_expression
            for table_name, table_alias in sorted(table_aliases.items(), key=lambda item: len(item[0]), reverse=True):
                expression_sql = expression_sql.replace(f'"{table_name}".', f'"{table_alias}".')
            select_sql = expression_sql
            if alias:
                select_sql += f' AS "{alias}"'
            if calc_row["display"]:
                select_fields.append(select_sql)
            if calc_row["group"]:
                group_fields.append(expression_sql)
            sort_value = calc_row["sort"]
            if sort_value == "升序":
                order_fields.append(f"{expression_sql} ASC")
            elif sort_value == "降序":
                order_fields.append(f"{expression_sql} DESC")
            if calc_row["condition"]:
                condition_sql, has_value = self.build_calc_condition(
                    expression_sql, calc_row["operator"], calc_row["value"])
                if has_value:
                    where_parts.append(condition_sql if not where_parts else f"AND {condition_sql}")

        if calc_error:
            self.generated_sql = ""
            self.sql_preview.setPlainText(calc_error)
            return ""

        join_lines = []
        used_self_join_tables = set()
        for join_pair in join_pairs:
            left_table = join_pair["left_table"]
            left_field = join_pair["left_field"]
            join_type = join_pair["join_type"]
            right_table = join_pair["right_table"]
            right_field = join_pair["right_field"]
            left_alias = join_pair["left_alias"]
            right_alias = join_pair["right_alias"]
            if right_table == left_table:
                used_self_join_tables.add(right_table)
            join_lines.append(
                f'{join_type} "{right_table}" AS "{right_alias}" ON "{left_alias}"."{left_field}" = "{right_alias}"."{right_field}"'
            )

        for row_index in range(self.condition_table.rowCount()):
            connector = self.condition_table.cellWidget(row_index,
                                                        0).currentText()
            table_name = self.condition_table.cellWidget(row_index,
                                                         1).currentText()
            field_name = self.condition_table.cellWidget(row_index,
                                                         2).currentText()
            operator = self.condition_table.cellWidget(row_index,
                                                       3).currentText()
            value = self.condition_table.cellWidget(row_index,
                                                    4).text().strip()
            table_alias = table_aliases.get(table_name, "t1")
            if operator in ["IS NULL", "IS NOT NULL"]:
                condition_sql = f'"{table_alias}"."{field_name}" {operator}'
            elif operator in ["IN", "NOT IN"]:
                condition_sql, has_value = self.build_in_condition(
                    table_alias, field_name, operator, value)
                if not has_value:
                    continue
            elif value:
                condition_sql = f'"{table_alias}"."{field_name}" {operator} {self.quote_value(operator, value)}'
            else:
                continue
            if where_parts:
                where_parts.append(f"{connector} {condition_sql}")
            else:
                where_parts.append(condition_sql)

        from_clause = f'"{base_table}"'
        if base_table in used_self_join_tables or table_aliases.get(base_table) != base_table:
            from_clause += f' AS "{table_aliases.get(base_table, "t1")}"'

        self.generated_sql = self.format_join_sql(select_fields, from_clause,
                                                  join_lines, where_parts,
                                                  group_fields, order_fields)
        self.sql_preview.setPlainText(self.generated_sql)
        return self.generated_sql

    def apply_query(self):
        sql_text = self.generate_sql()
        if not sql_text:
            return
        if self.preview_callback is not None:
            self.preview_callback(sql_text)
        self.generated_sql = sql_text
        self.accept()

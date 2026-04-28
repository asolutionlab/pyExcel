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

    def __init__(self, table_headers, parent=None):
        super().__init__(parent)
        self._initializing = True
        self.table_headers = table_headers
        self.generated_sql = ""
        self.setWindowTitle("联合查询条件")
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
        self.generate_button = QPushButton("生成 SQL")
        self.generate_button.setMinimumHeight(34)
        self.generate_button.clicked.connect(self.generate_sql)
        self.base_button_layout.addWidget(self.generate_button)
        self.apply_button = QPushButton("应用并查询")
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
        self.field_table.setMinimumHeight(240)
        self.field_layout.addWidget(self.field_table)
        self.populate_field_rows()

        self.calc_field_separator = QFrame()
        self.calc_field_separator.setFrameShape(QFrame.HLine)
        self.calc_field_separator.setFrameShadow(QFrame.Sunken)
        self.field_layout.addWidget(self.calc_field_separator)

        self.calc_field_header_layout = QHBoxLayout()
        self.calc_field_header_layout.setContentsMargins(0, 0, 0, 0)
        self.calc_field_label = QLabel("计算字段")
        self.calc_field_header_layout.addWidget(self.calc_field_label)
        self.calc_field_header_layout.addStretch()
        self.add_calc_field_button = QPushButton("新增计算字段")
        self.calc_field_header_layout.addWidget(self.add_calc_field_button)
        self.field_layout.addLayout(self.calc_field_header_layout)

        self.calc_field_table = QTableWidget(self)
        self.calc_field_table.setColumnCount(12)
        self.calc_field_table.setHorizontalHeaderLabels([
            "类型", "左表.字段 / 表达式", "运算符", "右表.字段", "别名", "条件", "连接符", "条件符",
            "条件值", "分组", "排序", ""
        ])
        self.calc_field_table.setRowCount(1)
        self.calc_field_table.setMinimumHeight(220)
        self.field_layout.addWidget(self.calc_field_table)
        self.populate_calc_field_row(0)

        self.sql_group = QGroupBox()
        self.sql_layout = QVBoxLayout(self.sql_group)
        self.sql_layout.setContentsMargins(12, 10, 12, 12)
        self.sql_layout.setSpacing(8)
        self.sql_header_layout = QHBoxLayout()
        self.sql_header_layout.setContentsMargins(0, 0, 0, 0)
        self.sql_preview_label = QLabel("联合查询 SQL")
        self.sql_header_layout.addWidget(self.sql_preview_label)
        self.sql_header_layout.addStretch()
        self.sql_layout.addLayout(self.sql_header_layout)

        self.sql_preview = QTextEdit()
        self.sql_preview.setReadOnly(True)
        self.sql_preview.setPlaceholderText("点击“生成 SQL”后，这里会显示联合查询语句")
        self.sql_layout.addWidget(self.sql_preview)

        self.bottom_splitter.addWidget(self.config_group)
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
        self.join_table.verticalHeader().setVisible(False)
        self.condition_table.verticalHeader().setVisible(False)
        self.field_table.verticalHeader().setVisible(False)
        self.calc_field_table.verticalHeader().setVisible(False)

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

        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setDefaultAlignment(
            Qt.AlignCenter)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.Stretch)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            4, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            5, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            6, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            7, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            8, QHeaderView.Stretch)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            9, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            10, QHeaderView.ResizeToContents)
        self.calc_field_table.horizontalHeader().setSectionResizeMode(
            11, QHeaderView.ResizeToContents)

    def configure_visuals(self):
        fixed_row_height = 34
        action_button_width = 116
        action_button_height = 36
        standard_input_height = 34
        self.base_table_label.setMinimumHeight(24)
        self.base_table_combo.setMinimumHeight(standard_input_height)
        self.generate_button.setMinimumSize(action_button_width,
                                            action_button_height)
        self.apply_button.setMinimumSize(action_button_width,
                                         action_button_height)
        self.close_button.setMinimumSize(action_button_width,
                                         action_button_height)
        self.add_join_button.setMinimumSize(action_button_width,
                                            action_button_height)
        self.add_condition_button.setMinimumSize(action_button_width,
                                                 action_button_height)
        self.add_calc_field_button.setMinimumSize(action_button_width,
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
        self.calc_field_table.setToolTip("配置四则运算、字符串拼接或自定义函数字段")

        self.join_table.setColumnWidth(0, 150)
        self.join_table.setColumnWidth(1, 160)
        self.join_table.setColumnWidth(2, 120)
        self.join_table.setColumnWidth(3, 150)
        self.join_table.setColumnWidth(4, 160)

        self.condition_table.setColumnWidth(0, 90)
        self.condition_table.setColumnWidth(1, 150)
        self.condition_table.setColumnWidth(2, 170)
        self.condition_table.setColumnWidth(3, 120)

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

    def populate_calc_field_row(self, row_index):
        calc_type_combo = QComboBox()
        calc_type_combo.addItems(["四则运算", "字符串拼接", "表达式", "自定义函数"])
        calc_type_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_calc_field_row(row))
        calc_type_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 0, calc_type_combo)

        left_combo = QComboBox()
        left_combo.setEditable(False)
        left_combo.addItems(self.table_field_options())
        left_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 1, left_combo)

        operator_combo = QComboBox()
        operator_combo.addItems(["+", "-", "*", "/", "||"])
        operator_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 2, operator_combo)

        right_combo = QComboBox()
        right_combo.addItems(self.table_field_options())
        right_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 3, right_combo)

        alias_edit = QLineEdit()
        alias_edit.textChanged.connect(lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 4, alias_edit)

        condition_check = QCheckBox()
        condition_widget = QWidget()
        condition_layout = QHBoxLayout(condition_widget)
        condition_layout.setContentsMargins(0, 0, 0, 0)
        condition_layout.setAlignment(Qt.AlignCenter)
        condition_layout.addWidget(condition_check)
        condition_check.stateChanged.connect(
            lambda _state: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 5, condition_widget)

        connector_combo = QComboBox()
        connector_combo.addItems(["AND", "OR"])
        connector_combo.setEnabled(row_index != 0)
        connector_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 6, connector_combo)

        condition_operator_combo = QComboBox()
        condition_operator_combo.addItems([
            "=", "!=", ">", ">=", "<", "<=", "LIKE", "IN", "NOT IN", "IS NULL",
            "IS NOT NULL"
        ])
        condition_operator_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.
            update_calc_condition_input_state(row))
        condition_operator_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 7,
                                            condition_operator_combo)

        condition_value_edit = QLineEdit()
        condition_value_edit.setPlaceholderText("请输入条件值")
        condition_value_edit.textChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 8, condition_value_edit)

        group_check = QCheckBox()
        group_widget = QWidget()
        group_layout = QHBoxLayout(group_widget)
        group_layout.setContentsMargins(0, 0, 0, 0)
        group_layout.setAlignment(Qt.AlignCenter)
        group_layout.addWidget(group_check)
        group_check.stateChanged.connect(lambda _state: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 9, group_widget)

        sort_combo = QComboBox()
        sort_combo.addItems(["", "升序", "降序"])
        sort_combo.currentTextChanged.connect(
            lambda _text: self.generate_sql())
        self.calc_field_table.setCellWidget(row_index, 10, sort_combo)

        delete_button = QPushButton("删除")
        delete_button.setToolTip("删除当前计算字段")
        delete_button.setFixedSize(28, 24)
        delete_button.setCursor(Qt.PointingHandCursor)
        delete_button.setStyleSheet("QPushButton {"
                                    "background-color: transparent;"
                                    "color: #ed4014;"
                                    "border: none;"
                                    "font-size: 12px;"
                                    "padding: 0;"
                                    "}"
                                    "QPushButton:hover {"
                                    "color: #f16643;"
                                    "text-decoration: underline;"
                                    "}"
                                    "QPushButton:pressed {"
                                    "color: #b72f0d;"
                                    "}")
        delete_button.clicked.connect(lambda _checked=False, row=row_index:
                                      self.remove_calc_field_row(row))
        delete_widget = QWidget()
        delete_layout = QHBoxLayout(delete_widget)
        delete_layout.setContentsMargins(0, 0, 0, 0)
        delete_layout.setSpacing(0)
        delete_layout.setAlignment(Qt.AlignCenter)
        delete_layout.addWidget(delete_button)
        self.calc_field_table.setCellWidget(row_index, 11, delete_widget)
        self.update_calc_condition_input_state(row_index)
        self.update_calc_field_row(row_index)

    def update_calc_field_row(self, row_index):
        calc_type = self.calc_field_table.cellWidget(row_index,
                                                     0).currentText()
        left_widget = self.calc_field_table.cellWidget(row_index, 1)
        operator_widget = self.calc_field_table.cellWidget(row_index, 2)
        right_widget = self.calc_field_table.cellWidget(row_index, 3)
        current_left_text = left_widget.currentText()
        current_right_text = right_widget.currentText()

        if calc_type == "四则运算":
            left_widget.setEditable(False)
            left_widget.clear()
            left_widget.addItems(self.table_field_options())
            if current_left_text in self.table_field_options():
                left_widget.setCurrentText(current_left_text)
            left_widget.setToolTip("请选择参与四则运算的左侧字段")
            operator_widget.clear()
            operator_widget.addItems(["+", "-", "*", "/"])
            right_widget.setEnabled(True)
            right_widget.clear()
            right_widget.addItems(self.table_field_options())
            if current_right_text in self.table_field_options():
                right_widget.setCurrentText(current_right_text)
            right_widget.setToolTip("请选择参与四则运算的右侧字段")
        elif calc_type == "字符串拼接":
            left_widget.setEditable(False)
            left_widget.clear()
            left_widget.addItems(self.table_field_options())
            if current_left_text in self.table_field_options():
                left_widget.setCurrentText(current_left_text)
            left_widget.setToolTip("请选择参与拼接的左侧字段")
            operator_widget.clear()
            operator_widget.addItems(["||"])
            right_widget.setEnabled(True)
            right_widget.clear()
            right_widget.addItems(self.table_field_options())
            if current_right_text in self.table_field_options():
                right_widget.setCurrentText(current_right_text)
            right_widget.setToolTip("请选择参与拼接的右侧字段")
        elif calc_type == "表达式":
            left_widget.setEditable(True)
            left_widget.clear()
            left_widget.addItem("")
            left_widget.setToolTip(
                "示例: amount＋tax－discount 或 orders.amount＋orders.tax")
            left_widget.setCurrentText(current_left_text)
            operator_widget.clear()
            operator_widget.addItem("表达式")
            right_widget.clear()
            right_widget.addItem("")
            right_widget.setCurrentText("")
            right_widget.setToolTip("表达式模式下无需选择右侧字段")
            right_widget.setEnabled(False)
        else:
            left_widget.setEditable(True)
            left_widget.clear()
            left_widget.addItem("")
            left_widget.setToolTip(
                '示例: ROUND(amount＊qty，2) 或 ROUND("orders"."amount", 2)')
            left_widget.setCurrentText(current_left_text)
            operator_widget.clear()
            operator_widget.addItem("函数")
            right_widget.clear()
            right_widget.addItem("")
            right_widget.setCurrentText("")
            right_widget.setToolTip("自定义函数模式下无需选择右侧字段")
            right_widget.setEnabled(False)

    def update_calc_condition_input_state(self, row_index):
        operator_widget = self.calc_field_table.cellWidget(row_index, 7)
        value_widget = self.calc_field_table.cellWidget(row_index, 8)
        if operator_widget is None or value_widget is None:
            return
        operator = operator_widget.currentText()
        if operator in ["IS NULL", "IS NOT NULL"]:
            value_widget.clear()
            value_widget.setEnabled(False)
            value_widget.setPlaceholderText("当前条件不需要输入值")
        elif operator in ["IN", "NOT IN"]:
            value_widget.setEnabled(True)
            value_widget.setPlaceholderText("多个值请用英文逗号分隔")
        elif operator == "LIKE":
            value_widget.setEnabled(True)
            value_widget.setPlaceholderText("例如：%关键词%")
        else:
            value_widget.setEnabled(True)
            value_widget.setPlaceholderText("请输入条件值")

    def remove_calc_field_row(self, row_index):
        if row_index < 0 or row_index >= self.calc_field_table.rowCount():
            return
        if self.calc_field_table.rowCount() == 1:
            self.calc_field_table.cellWidget(row_index, 4).clear()
            self.calc_field_table.cellWidget(row_index, 8).clear()
            self.calc_field_table.cellWidget(
                row_index, 5).findChild(QCheckBox).setChecked(False)
            self.calc_field_table.cellWidget(
                row_index, 9).findChild(QCheckBox).setChecked(False)
            self.calc_field_table.cellWidget(row_index, 0).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 1).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 2).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 3).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 6).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 7).setCurrentIndex(0)
            self.calc_field_table.cellWidget(row_index, 10).setCurrentIndex(0)
            self.update_calc_condition_input_state(row_index)
            self.update_calc_field_row(row_index)
            self.generate_sql()
            return
        self.calc_field_table.removeRow(row_index)
        self.rebuild_calc_field_delete_buttons()
        self.generate_sql()

    def rebuild_calc_field_delete_buttons(self):
        for row_index in range(self.calc_field_table.rowCount()):
            delete_widget = self.calc_field_table.cellWidget(row_index, 11)
            if delete_widget is None:
                continue
            delete_button = delete_widget.findChild(QPushButton)
            if delete_button is None:
                continue
            try:
                delete_button.clicked.disconnect()
            except TypeError:
                pass
            delete_button.clicked.connect(lambda _checked=False, row=row_index:
                                          self.remove_calc_field_row(row))

    def add_calc_field_row(self):
        row_index = self.calc_field_table.rowCount()
        self.calc_field_table.insertRow(row_index)
        self.populate_calc_field_row(row_index)
        self.generate_sql()

    def get_checkbox_value(self, table_widget, row_index, column_index):
        cell_widget = table_widget.cellWidget(row_index, column_index)
        checkbox = cell_widget.findChild(QCheckBox)
        return checkbox.isChecked()

    def clear_calc_field_highlight(self, row_index):
        for column_index in range(self.calc_field_table.columnCount()):
            item = self.calc_field_table.item(row_index, column_index)
            if item is not None:
                item.setBackground(QColor("white"))
            cell_widget = self.calc_field_table.cellWidget(
                row_index, column_index)
            if cell_widget is not None:
                cell_widget.setStyleSheet("")

    def highlight_calc_field_row(self, row_index):
        for column_index in range(self.calc_field_table.columnCount()):
            item = self.calc_field_table.item(row_index, column_index)
            if item is not None:
                item.setBackground(QColor("#ffd6d6"))
            cell_widget = self.calc_field_table.cellWidget(
                row_index, column_index)
            if cell_widget is not None:
                cell_widget.setStyleSheet("background-color: #ffd6d6;")

    def clear_calc_field_highlights(self):
        for row_index in range(self.calc_field_table.rowCount()):
            self.clear_calc_field_highlight(row_index)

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

    def format_join_sql(self, select_fields, base_table, join_lines,
                        where_parts, group_fields, order_fields):
        sql_lines = [
            "SELECT",
            "    " + ",\n    ".join(select_fields if select_fields else ["*"]),
            f'FROM "{base_table}"'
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
        if not hasattr(self, "sql_preview") or not hasattr(
                self, "calc_field_table"):
            return ""
        self.clear_calc_field_highlights()
        base_table = self.base_table_combo.currentText()
        select_fields = []
        group_fields = []
        order_fields = []
        where_parts = []

        for row_index in range(self.field_table.rowCount()):
            table_name = self.field_table.item(row_index, 1).text()
            field_name = self.field_table.item(row_index, 2).text()
            if self.get_checkbox_value(self.field_table, row_index, 0):
                select_fields.append(f'"{table_name}"."{field_name}"')
            if self.get_checkbox_value(self.field_table, row_index, 3):
                group_fields.append(f'"{table_name}"."{field_name}"')
            sort_value = self.field_table.cellWidget(row_index,
                                                     4).currentText()
            if sort_value == "升序":
                order_fields.append(f'"{table_name}"."{field_name}" ASC')
            elif sort_value == "降序":
                order_fields.append(f'"{table_name}"."{field_name}" DESC')

        for row_index in range(self.calc_field_table.rowCount()):
            calc_type = self.calc_field_table.cellWidget(row_index,
                                                         0).currentText()
            left_value = self.calc_field_table.cellWidget(
                row_index, 1).currentText().strip()
            operator_value = self.calc_field_table.cellWidget(
                row_index, 2).currentText().strip()
            right_value = self.calc_field_table.cellWidget(
                row_index, 3).currentText().strip()
            alias_value = self.calc_field_table.cellWidget(row_index,
                                                           4).text().strip()
            use_condition = self.get_checkbox_value(self.calc_field_table,
                                                    row_index, 5)
            connector_value = self.calc_field_table.cellWidget(
                row_index, 6).currentText()
            condition_operator = self.calc_field_table.cellWidget(
                row_index, 7).currentText()
            condition_value = self.calc_field_table.cellWidget(
                row_index, 8).text().strip()
            group_value = self.get_checkbox_value(self.calc_field_table,
                                                  row_index, 9)
            sort_value = self.calc_field_table.cellWidget(row_index,
                                                          10).currentText()

            if calc_type in ["表达式", "自定义函数"] and not left_value:
                continue
            if calc_type in ["四则运算", "字符串拼接"] and (not left_value
                                                   or not right_value):
                continue

            if calc_type in ["自定义函数", "表达式"]:
                expression_sql, expression_error = self.normalize_calc_expression(
                    left_value)
                if expression_error:
                    self.highlight_calc_field_row(row_index)
                    self.sql_preview.setPlainText(f"计算字段错误：{expression_error}")
                    self.generated_sql = ""
                    return self.generated_sql
                if not expression_sql:
                    self.highlight_calc_field_row(row_index)
                    self.sql_preview.setPlainText("计算字段错误：自定义函数/表达式内容不能为空。")
                    self.generated_sql = ""
                    return self.generated_sql
            else:
                if not left_value or not right_value:
                    self.highlight_calc_field_row(row_index)
                    self.sql_preview.setPlainText("计算字段错误：左右字段不能为空。")
                    self.generated_sql = ""
                    return self.generated_sql
                left_table, left_field = left_value.split(".", 1)
                right_table, right_field = right_value.split(".", 1)
                expression_sql = f'"{left_table}"."{left_field}" {operator_value} "{right_table}"."{right_field}"'

            select_expression = expression_sql
            order_expression = expression_sql
            group_expression = expression_sql
            filter_expression = expression_sql
            if alias_value:
                select_expression = f'{expression_sql} AS "{alias_value}"'
                order_expression = f'"{alias_value}"'
                group_expression = f'"{alias_value}"'
            select_fields.append(select_expression)
            if group_value:
                group_fields.append(group_expression)
            if sort_value == "升序":
                order_fields.append(f"{order_expression} ASC")
            elif sort_value == "降序":
                order_fields.append(f"{order_expression} DESC")
            if use_condition:
                if condition_operator in ["IS NULL", "IS NOT NULL"]:
                    condition_sql = f"{filter_expression} {condition_operator}"
                elif condition_operator in ["IN", "NOT IN"]:
                    normalized_condition_value = condition_value.replace(
                        "，", ",")
                    in_values = [
                        item.strip()
                        for item in normalized_condition_value.split(",")
                        if item.strip()
                    ]
                    if not in_values:
                        self.highlight_calc_field_row(row_index)
                        self.sql_preview.setPlainText(
                            "计算字段错误：IN/NOT IN 条件值不能为空。")
                        self.generated_sql = ""
                        return self.generated_sql
                    escaped_values = [
                        "'" + item.replace("'", "''") + "'"
                        for item in in_values
                    ]
                    condition_sql = f"{filter_expression} {condition_operator} ({', '.join(escaped_values)})"
                elif condition_value:
                    condition_sql = f"{filter_expression} {condition_operator} {self.quote_value(condition_operator, condition_value)}"
                else:
                    self.highlight_calc_field_row(row_index)
                    self.sql_preview.setPlainText("计算字段错误：已勾选条件时，条件值不能为空。")
                    self.generated_sql = ""
                    return self.generated_sql
                if where_parts:
                    where_parts.append(f"{connector_value} {condition_sql}")
                else:
                    where_parts.append(condition_sql)

        join_lines = []
        for row_index in range(self.join_table.rowCount()):
            left_table = self.join_table.cellWidget(row_index, 0).currentText()
            left_field = self.join_table.cellWidget(row_index, 1).currentText()
            join_type = self.join_table.cellWidget(row_index, 2).currentText()
            right_table = self.join_table.cellWidget(row_index,
                                                     3).currentText()
            right_field = self.join_table.cellWidget(row_index,
                                                     4).currentText()
            if left_table and left_field and right_table and right_field:
                join_lines.append(
                    f'{join_type} "{right_table}" ON "{left_table}"."{left_field}" = "{right_table}"."{right_field}"'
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
            if operator in ["IS NULL", "IS NOT NULL"]:
                condition_sql = f'"{table_name}"."{field_name}" {operator}'
            elif operator in ["IN", "NOT IN"]:
                condition_sql, has_value = self.build_in_condition(
                    table_name, field_name, operator, value)
                if not has_value:
                    continue
            elif value:
                condition_sql = f'"{table_name}"."{field_name}" {operator} {self.quote_value(operator, value)}'
            else:
                continue
            if where_parts:
                where_parts.append(f"{connector} {condition_sql}")
            else:
                where_parts.append(condition_sql)

        self.generated_sql = self.format_join_sql(select_fields, base_table,
                                                  join_lines, where_parts,
                                                  group_fields, order_fields)
        self.sql_preview.setPlainText(self.generated_sql)
        return self.generated_sql

    def apply_query(self):
        sql_text = self.generate_sql()
        if sql_text:
            self.accept()

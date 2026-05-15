from PySide2.QtCore import Qt
from PySide2.QtGui import QFont, QFontDatabase
from PySide2.QtWidgets import (
    QApplication,
    QCheckBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

import logging
from logging.handlers import TimedRotatingFileHandler
import os
import sys
import time
import pandas as pd

from file_service import (clear_database_tables, create_empty_database,
                          import_file_to_database, remove_table_from_database)
from query_service import execute_sql, save_dataframe_to_excel
from sql_builder import build_table_sql, normalize_expression
from style_helper import apply_button_style, set_button_role
from table_ui_helper import (create_checkbox_widget, create_combo_widget,
                             create_operator_widget, create_parenthesis_widget,
                             create_value_widget)
from mainWin import Ui_MainWindow


def build_sqlite_help_message():
    if sys.platform == "darwin":
        return (
            "当前 Python 环境缺少 sqlite3 支持，程序无法启动。\n\n"
            "macOS 建议：\n"
            "1. 安装或重装 Python 官方发行版；\n"
            "2. 或使用带 sqlite3 的 Python 环境重新运行本程序。"
        )
    if sys.platform.startswith("win"):
        return (
            "当前 Python 环境缺少 sqlite3 支持，程序无法启动。\n\n"
            "Windows 建议：\n"
            "1. 安装或重装 Python 官方发行版；\n"
            "2. 确认当前环境可正常 import sqlite3 后再运行本程序。"
        )
    return (
        "当前 Python 环境缺少 sqlite3 支持，程序无法启动。\n\n"
        "Linux 建议：\n"
        "1. 先安装系统 sqlite 开发库；\n"
        "2. 再安装或重装带 sqlite3 模块的 Python；\n"
        "3. 确认当前环境可正常 import sqlite3 后再运行本程序。"
    )


def check_runtime_dependencies():
    try:
        import sqlite3  # noqa: F401
    except ImportError:
        QMessageBox.critical(None, "环境检查失败", build_sqlite_help_message())
        return False
    return True


def configure_sql_logger():
    logger = logging.getLogger("pyexcel.sql")
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    log_path = os.path.join(os.getcwd(), "sql.log")
    file_handler = TimedRotatingFileHandler(log_path,
                                            when="midnight",
                                            interval=1,
                                            backupCount=7,
                                            encoding="utf-8")
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(file_handler)
    logger.propagate = False
    logger.info("程序启动 | cwd=%s | log_path=%s", os.getcwd(), log_path)
    return logger


class mainWindow(QMainWindow, Ui_MainWindow):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.set_ui_fonts()
        apply_button_style(self)
        set_button_role(self.saveButton, "save")
        set_button_role(self.clearDatabaseButton, "danger")
        set_button_role(self.buttonBox.button(self.buttonBox.Ok), "danger")
        self.selected_file = ""
        self.db_path = create_empty_database()
        self.sql_logger = configure_sql_logger()
        self.current_result = pd.DataFrame()
        self.table_headers = {}
        self.expressionGroupBox.setVisible(True)
        self.statusbar.showMessage(f"数据库已创建: {self.db_path} | 请选择 .xlsx 或 .csv 文件")
        self.selectFileButton.clicked.connect(self.select_file)
        self.generateButton.clicked.connect(self.generate_result)
        self.saveButton.clicked.connect(self.save_result)
        self.clearDatabaseButton.clicked.connect(self.clear_database)
        self.selectAllDisplayButton.clicked.connect(self.select_all_display_fields)
        self.clearDisplayButton.clicked.connect(self.clear_display_fields)
        self.selectAllFilterButton.clicked.connect(self.select_all_filters)
        self.addFilterRowButton.clicked.connect(self.add_filter_row)
        self.clearFilterButton.clicked.connect(self.clear_filters)
        self.clearSortButton.clicked.connect(self.clear_sorts)
        self.queryModeComboBox.currentTextChanged.connect(self.on_query_mode_changed)
        self.baseTableComboBox.currentTextChanged.connect(self.on_base_table_changed)
        self.enableJoinCheckBox.stateChanged.connect(self.update_query_mode_ui)
        self.enableJoinCheckBox.stateChanged.connect(self.populate_join_table)
        self.addJoinRowButton.clicked.connect(self.add_join_row)
        self.removeJoinRowButton.clicked.connect(self.remove_join_row)
        self.buttonBox.accepted.connect(self.close_tool)
        self.headerTabWidget.setTabPosition(self.headerTabWidget.North)
        self.headerTabWidget.setTabsClosable(True)
        self.headerTabWidget.tabCloseRequested.connect(self.remove_table_tab)
        self.headerTabWidget.currentChanged.connect(self.on_tab_changed)
        self.addExpressionButton.clicked.connect(self.add_expression_row)
        self.moreActionsMenu = QMenu(self)
        self.moreActionsMenu.addAction("全选显示", self.select_all_display_fields)
        self.moreActionsMenu.addAction("清空显示", self.clear_display_fields)
        self.moreActionsMenu.addAction("全选筛选", self.select_all_filters)
        self.moreActionsMenu.addAction("清空筛选", self.clear_filters)
        self.moreActionsMenu.addAction("清空排序", self.clear_sorts)
        self.moreActionsButton.setMenu(self.moreActionsMenu)
        self.moreActionsButton.setPopupMode(QToolButton.InstantPopup)
        self.initialize_expression_table()
        self.configure_toolbar()
        self.configure_main_window_layout()
        self.update_data_loaded_ui()
        self.showMaximized()

    def get_platform_font_family(self):
        preferred_families = []
        if sys.platform.startswith("win"):
            preferred_families = ["Microsoft YaHei UI", "Microsoft YaHei"]
        elif sys.platform == "darwin":
            preferred_families = ["PingFang SC", "Helvetica Neue", ".AppleSystemUIFont"]
        else:
            preferred_families = ["Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans"]

        available_families = set(QFontDatabase().families())
        for family in preferred_families:
            if family in available_families:
                return family
        return ""

    def set_ui_fonts(self):
        base_font = QFont()
        font_family = self.get_platform_font_family()
        if font_family:
            base_font.setFamily(font_family)
        base_font.setPointSize(12)
        self.setFont(base_font)

        group_title_font = QFont(base_font)
        group_title_font.setPointSize(13)
        group_title_font.setBold(True)
        for group_box in self.findChildren(QWidget):
            if group_box.__class__.__name__ == "QGroupBox":
                group_box.setFont(group_title_font)

        label_font = QFont(base_font)
        label_font.setPointSize(12)
        for label in self.findChildren(QWidget):
            if label.__class__.__name__ == "QLabel":
                label.setFont(label_font)

    def configure_toolbar(self):
        button_width = 116
        button_height = 36
        close_button_width = 132
        self.selectFileButton.setMinimumWidth(button_width)
        self.generateButton.setMinimumWidth(button_width)
        self.saveButton.setMinimumWidth(button_width)
        self.clearDatabaseButton.setMinimumWidth(button_width)
        self.selectAllDisplayButton.setMinimumWidth(button_width)
        self.clearDisplayButton.setMinimumWidth(button_width)
        self.selectAllFilterButton.setMinimumWidth(button_width)
        self.clearFilterButton.setMinimumWidth(button_width)
        self.clearSortButton.setMinimumWidth(button_width)
        self.moreActionsButton.setMinimumWidth(88)
        self.buttonBox.button(self.buttonBox.Ok).setMinimumWidth(close_button_width)

        self.selectFileButton.setMinimumHeight(button_height)
        self.generateButton.setMinimumHeight(button_height)
        self.saveButton.setMinimumHeight(button_height)
        self.clearDatabaseButton.setMinimumHeight(button_height)
        self.selectAllDisplayButton.setMinimumHeight(button_height)
        self.clearDisplayButton.setMinimumHeight(button_height)
        self.selectAllFilterButton.setMinimumHeight(button_height)
        self.clearFilterButton.setMinimumHeight(button_height)
        self.clearSortButton.setMinimumHeight(button_height)
        self.moreActionsButton.setMinimumHeight(button_height)
        self.buttonBox.button(
            self.buttonBox.Ok).setMinimumHeight(button_height)
        self.addExpressionButton.setMinimumHeight(button_height)
        self.addExpressionButton.setMinimumWidth(button_width)

    def configure_main_window_layout(self):
        self.topHorizontalSplitter.setSizes([0, 1400])
        self.mainVerticalSplitter.setSizes([520, 320])
        standard_input_height = 34
        self.sqlPreviewTextEdit.setFont(QFont(self.font().family(), 12))
        self.sqlPreviewTextEdit.setLineWrapMode(self.sqlPreviewTextEdit.WidgetWidth)
        self.sqlPreviewTextEdit.setStyleSheet("QTextEdit { padding: 8px; }")
        self.filterTableWidget.verticalHeader().setVisible(False)
        self.filterTableWidget.verticalHeader().setDefaultSectionSize(34)
        self.filterTableWidget.setAlternatingRowColors(True)
        self.filterTableWidget.horizontalHeader().setDefaultAlignment(
            Qt.AlignCenter)
        self.filterTableWidget.horizontalHeader().setStretchLastSection(False)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            0, self.filterTableWidget.horizontalHeader().Stretch)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            1, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            2, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            3, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            4, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            5, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            6, self.filterTableWidget.horizontalHeader().Stretch)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            7, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            8, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.filterTableWidget.horizontalHeader().setSectionResizeMode(
            9, self.filterTableWidget.horizontalHeader().ResizeToContents)
        self.joinTableWidget.verticalHeader().setVisible(False)
        self.joinTableWidget.verticalHeader().setDefaultSectionSize(34)
        self.joinTableWidget.setAlternatingRowColors(True)
        self.joinTableWidget.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
        self.joinTableWidget.horizontalHeader().setSectionResizeMode(
            0, self.joinTableWidget.horizontalHeader().Stretch)
        self.joinTableWidget.horizontalHeader().setSectionResizeMode(
            1, self.joinTableWidget.horizontalHeader().Stretch)
        self.joinTableWidget.horizontalHeader().setSectionResizeMode(
            2, self.joinTableWidget.horizontalHeader().ResizeToContents)
        self.joinTableWidget.horizontalHeader().setSectionResizeMode(
            3, self.joinTableWidget.horizontalHeader().Stretch)
        self.joinTableWidget.horizontalHeader().setSectionResizeMode(
            4, self.joinTableWidget.horizontalHeader().Stretch)
        self.resultTableWidget.setAlternatingRowColors(True)
        self.resultTableWidget.horizontalHeader().setDefaultAlignment(
            Qt.AlignCenter)
        self.resultTableWidget.verticalHeader().setDefaultSectionSize(34)
        self.toolbarLayout.setSpacing(10)
        self.expressionTableWidget.verticalHeader().setVisible(False)
        self.expressionTableWidget.verticalHeader().setDefaultSectionSize(34)
        self.expressionTableWidget.setStyleSheet(
            "QTableWidget::item { padding: 0; }"
            "QHeaderView::section { padding: 4px 6px; }")
        self.expressionTableWidget.setShowGrid(False)
        self.expressionTableWidget.horizontalHeader().setStretchLastSection(
            False)
        self.expressionTableWidget.horizontalHeader().setSectionResizeMode(
            0,
            self.expressionTableWidget.horizontalHeader().Stretch)
        self.expressionTableWidget.horizontalHeader().setSectionResizeMode(
            1,
            self.expressionTableWidget.horizontalHeader().ResizeToContents)
        self.expressionTableWidget.horizontalHeader().setSectionResizeMode(
            2,
            self.expressionTableWidget.horizontalHeader().ResizeToContents)
        self.expressionTableWidget.setColumnWidth(2, 40)
        self.expressionTableWidget.setMaximumHeight(220)
        self.expressionEmptyLabel.setStyleSheet(
            "color: #808695; padding: 6px 2px; font-size: 12px;")
        self.update_expression_panel_state()
        self.update_query_mode_ui()

    def initialize_expression_table(self):
        self.expressionTableWidget.setRowCount(0)
        self.expressionTableWidget.hide()
        self.expressionEmptyLabel.show()

    def clear_expression_table(self):
        self.expressionTableWidget.clearContents()
        self.expressionTableWidget.setRowCount(0)
        self.expressionTableWidget.clearSelection()
        self.update_expression_panel_state()

    def update_data_loaded_ui(self):
        has_tables = bool(self.table_headers)
        self.generateButton.setVisible(has_tables)
        self.saveButton.setVisible(has_tables)
        self.clearDatabaseButton.setVisible(has_tables)
        self.emptyStateLabel.setVisible(not has_tables)
        self.mainVerticalSplitter.setVisible(has_tables)

    def on_tab_changed(self, _index):
        self.clear_expression_table()
        self.refresh_base_table_options()
        self.populate_filter_table()

    def on_query_mode_changed(self, _text):
        self.update_query_mode_ui()
        self.refresh_base_table_options()
        self.populate_filter_table()

    def on_base_table_changed(self, _table_name):
        if self.queryModeComboBox.currentText() == "多表查询":
            self.populate_filter_table()
            self.populate_join_table()

    def update_query_mode_ui(self):
        is_multi_table_mode = self.queryModeComboBox.currentText() == "多表查询"
        self.baseTableLabel.setVisible(is_multi_table_mode)
        self.baseTableComboBox.setVisible(is_multi_table_mode)
        self.enableJoinCheckBox.setVisible(is_multi_table_mode)
        self.joinTableWidget.setVisible(is_multi_table_mode and self.enableJoinCheckBox.isChecked())
        self.filterTableWidget.setColumnHidden(9, not is_multi_table_mode)
        self.selectAllDisplayButton.setVisible(not is_multi_table_mode)
        self.clearDisplayButton.setVisible(not is_multi_table_mode)
        self.selectAllFilterButton.setVisible(not is_multi_table_mode)
        self.clearFilterButton.setVisible(not is_multi_table_mode)
        self.clearSortButton.setVisible(not is_multi_table_mode)
        self.moreActionsButton.setVisible(is_multi_table_mode)
        self.headerTabWidget.setVisible(False)

    def refresh_base_table_options(self):
        current_table_widget = self.get_current_table_widget()
        current_table_name = ""
        if current_table_widget is not None:
            current_table_name = current_table_widget.property("table_name")
        self.baseTableComboBox.blockSignals(True)
        self.baseTableComboBox.clear()
        self.baseTableComboBox.addItems(list(self.table_headers.keys()))
        if current_table_name:
            index = self.baseTableComboBox.findText(current_table_name)
            if index >= 0:
                self.baseTableComboBox.setCurrentIndex(index)
        self.baseTableComboBox.blockSignals(False)
        self.populate_join_table()

    def populate_join_table(self):
        self.joinTableWidget.setRowCount(0)
        if self.queryModeComboBox.currentText() != "多表查询":
            return
        if not self.enableJoinCheckBox.isChecked():
            return
        if self.baseTableComboBox.count() <= 1:
            return
        self.add_join_row()

    def add_join_row(self):
        if self.queryModeComboBox.currentText() != "多表查询":
            return
        if not self.enableJoinCheckBox.isChecked():
            return
        row_index = self.joinTableWidget.rowCount()
        self.joinTableWidget.insertRow(row_index)
        self.populate_join_row(row_index)

    def remove_join_row(self):
        row_index = self.joinTableWidget.currentRow()
        if row_index < 0:
            row_index = self.joinTableWidget.rowCount() - 1
        if row_index < 0:
            return
        self.joinTableWidget.removeRow(row_index)

    def populate_join_row(self, row_index):
        table_names = list(self.table_headers.keys())
        left_table_combo = create_combo_widget(self.refresh_sql_examples, table_names)
        right_table_combo = create_combo_widget(self.refresh_sql_examples, table_names)
        join_type_combo = create_combo_widget(self.refresh_sql_examples,
                                              ["INNER JOIN", "LEFT JOIN"])
        left_field_combo = create_combo_widget(self.refresh_sql_examples, [])
        right_field_combo = create_combo_widget(self.refresh_sql_examples, [])
        left_table_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_join_fields(row))
        right_table_combo.currentTextChanged.connect(
            lambda _text, row=row_index: self.update_join_fields(row))
        self.joinTableWidget.setCellWidget(row_index, 0, left_table_combo)
        self.joinTableWidget.setCellWidget(row_index, 1, left_field_combo)
        self.joinTableWidget.setCellWidget(row_index, 2, join_type_combo)
        self.joinTableWidget.setCellWidget(row_index, 3, right_table_combo)
        self.joinTableWidget.setCellWidget(row_index, 4, right_field_combo)
        if self.baseTableComboBox.currentText():
            left_table_combo.setCurrentText(self.baseTableComboBox.currentText())
        self.update_join_fields(row_index)

    def update_join_fields(self, row_index):
        left_table_combo = self.joinTableWidget.cellWidget(row_index, 0)
        right_table_combo = self.joinTableWidget.cellWidget(row_index, 3)
        if left_table_combo is None or right_table_combo is None:
            return
        left_table = left_table_combo.currentText()
        right_table = right_table_combo.currentText()
        left_field_combo = self.joinTableWidget.cellWidget(row_index, 1)
        right_field_combo = self.joinTableWidget.cellWidget(row_index, 4)
        available_right_tables = [
            table_name for table_name in self.table_headers.keys()
            if table_name != left_table
        ]
        current_right_table = right_table
        right_table_combo.blockSignals(True)
        right_table_combo.clear()
        right_table_combo.addItems(available_right_tables)
        if current_right_table in available_right_tables:
            right_table_combo.setCurrentText(current_right_table)
        elif available_right_tables:
            right_table_combo.setCurrentIndex(0)
        right_table_combo.blockSignals(False)
        right_table = right_table_combo.currentText()
        left_field_combo.clear()
        right_field_combo.clear()
        left_field_combo.addItems(self.table_headers.get(left_table, {}).get("headers", []))
        right_field_combo.addItems(self.table_headers.get(right_table, {}).get("headers", []))

    def update_expression_panel_state(self):
        has_rows = self.expressionTableWidget.rowCount() > 0
        self.expressionEmptyLabel.setVisible(not has_rows)
        self.expressionTableWidget.setVisible(has_rows)

    def populate_expression_row(self, row_index):
        expression_edit = QLineEdit()
        expression_edit.setMinimumHeight(34)
        expression_edit.setPlaceholderText("例如：金额＋税额 或 ROUND（金额＊数量，2）")
        expression_edit.textChanged.connect(self.refresh_sql_examples)
        self.expressionTableWidget.setCellWidget(row_index, 0, expression_edit)

        alias_edit = QLineEdit()
        alias_edit.setMinimumHeight(34)
        alias_edit.setPlaceholderText("例如：总金额")
        alias_edit.textChanged.connect(self.refresh_sql_examples)
        self.expressionTableWidget.setCellWidget(row_index, 1, alias_edit)

        delete_button = QPushButton("删除")
        delete_button.setToolTip("删除当前表达式")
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
                                      self.remove_expression_row(row))
        delete_widget = QWidget()
        delete_layout = QHBoxLayout(delete_widget)
        delete_layout.setContentsMargins(0, 0, 0, 0)
        delete_layout.setSpacing(0)
        delete_layout.setAlignment(Qt.AlignCenter)
        delete_layout.addWidget(delete_button)
        self.expressionTableWidget.setCellWidget(row_index, 2, delete_widget)

    def rebuild_expression_delete_buttons(self):
        for row_index in range(self.expressionTableWidget.rowCount()):
            delete_widget = self.expressionTableWidget.cellWidget(row_index, 2)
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
                                          self.remove_expression_row(row))

    def remove_expression_row(self, row_index):
        if row_index < 0 or row_index >= self.expressionTableWidget.rowCount():
            return
        self.expressionTableWidget.removeRow(row_index)
        self.rebuild_expression_delete_buttons()
        self.update_expression_panel_state()
        self.refresh_sql_examples()

    def add_expression_row(self):
        row_index = self.expressionTableWidget.rowCount()
        self.expressionTableWidget.insertRow(row_index)
        self.populate_expression_row(row_index)
        self.update_expression_panel_state()
        expression_edit = self.expressionTableWidget.cellWidget(row_index, 0)
        if expression_edit is not None:
            expression_edit.setFocus()
        self.refresh_sql_examples()

    def select_file(self):
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择文件", "", "Excel Files (*.xlsx);;CSV Files (*.csv)")
        if not file_paths:
            return

        old_selected_file = self.selected_file
        old_table_headers = dict(self.table_headers)
        imported_table_headers = {}
        imported_files = []
        try:
            for file_path in file_paths:
                import_result = import_file_to_database(file_path, self.db_path)
                new_table_headers = import_result["table_headers"]
                imported_encoding = import_result["encoding"]
                imported_table_headers.update(new_table_headers)
                imported_files.append(file_path)
                imported_table_names = ", ".join(new_table_headers.keys())
                if imported_encoding:
                    self.sql_logger.info(
                        "文件导入成功 | file=%s | encoding=%s | tables=%s | db=%s",
                        file_path, imported_encoding, imported_table_names, self.db_path)
                else:
                    self.sql_logger.info(
                        "文件导入成功 | file=%s | tables=%s | db=%s",
                        file_path, imported_table_names, self.db_path)
        except Exception as error:
            self.sql_logger.exception("文件导入失败 | files=%s | db=%s", ", ".join(file_paths),
                                      self.db_path)
            self.statusbar.showMessage(f"文件导入失败: {error}")
            QMessageBox.critical(self, "文件导入失败",
                                 f"无法导入文件：\n{error}")
            self.selected_file = old_selected_file
            self.table_headers = old_table_headers
            return

        self.selected_file = imported_files[-1]
        self.table_headers.update(imported_table_headers)
        self.expressionGroupBox.setVisible(True)
        self.clear_expression_table()
        self.show_headers(self.table_headers)
        if imported_table_headers:
            latest_table_name = next(reversed(imported_table_headers))
            self.baseTableComboBox.setCurrentText(latest_table_name)
        self.populate_filter_table()
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
        self.statusbar.showMessage(
            f"已导入 {len(imported_files)} 个文件 | 数据库文件: {self.db_path} | 当前表数量: {len(self.table_headers)}")
        self.update_data_loaded_ui()

    def run_sql_text(self, sql_text):
        started_at = time.perf_counter()
        self.sql_logger.info("开始执行SQL | db=%s | sql=%s", self.db_path, sql_text.replace("\n", " "))
        try:
            self.current_result = execute_sql(self.db_path, sql_text)
        except Exception as error:
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
            self.sql_logger.exception("SQL执行失败 | db=%s | elapsed_ms=%s | sql=%s",
                                      self.db_path, elapsed_ms,
                                      sql_text.replace("\n", " "))
            error_message = f"SQL 执行失败:\n{error}\n\nSQL:\n{sql_text}"
            self.statusbar.showMessage(f"SQL 执行失败: {error}")
            QMessageBox.critical(self, "SQL 执行失败", error_message)
            return
        elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)
        self.sql_logger.info("SQL执行成功 | result_count=%s | elapsed_ms=%s",
                             len(self.current_result), elapsed_ms)
        self.show_result_table(self.current_result)
        self.statusbar.showMessage(f"已查询到 {len(self.current_result)} 条结果")

    def show_headers(self, table_headers):
        pass

    def get_current_table_widget(self):
        current_table_name = self.baseTableComboBox.currentText().strip()
        if not current_table_name and self.table_headers:
            current_table_name = next(iter(self.table_headers.keys()))
        if not current_table_name:
            return None
        table_widget = QTableWidget()
        table_widget.setColumnCount(1)
        table_widget.setProperty("table_name", current_table_name)
        headers = self.table_headers.get(current_table_name, {}).get("headers", [])
        table_widget.setRowCount(len(headers))
        for row_index, header in enumerate(headers):
            table_widget.setItem(row_index, 0, QTableWidgetItem(str(header)))
        return table_widget

    def populate_filter_table(self):
        self.filterTableWidget.setRowCount(0)
        self.add_filter_row()

    def add_filter_row(self):
        table_widget = self.get_current_table_widget()
        if self.queryModeComboBox.currentText() == "多表查询":
            if not self.table_headers:
                return
            row_index = self.filterTableWidget.rowCount()
            self.filterTableWidget.insertRow(row_index)
            table_names = list(self.table_headers.keys())
            default_table_name = self.baseTableComboBox.currentText() or table_names[0]
            field_combo = create_combo_widget(self.refresh_sql_examples,
                                              self.table_headers.get(default_table_name, {}).get("headers", []))
            self.filterTableWidget.setCellWidget(row_index, 0, field_combo)
            self.filterTableWidget.setCellWidget(
                row_index, 1,
                create_checkbox_widget(self.refresh_sql_examples, False))
            self.filterTableWidget.setCellWidget(
                row_index, 2,
                create_checkbox_widget(self.refresh_sql_examples, False))
            self.filterTableWidget.setCellWidget(
                row_index, 3,
                create_parenthesis_widget(self.refresh_sql_examples,
                                          ["", "(", "((", "((("]))
            self.filterTableWidget.setCellWidget(
                row_index, 4,
                create_combo_widget(self.refresh_sql_examples,
                                    ["AND", "OR"],
                                    enabled=row_index != 0))
            operator_widget = create_operator_widget(
                self.refresh_sql_examples, self.on_operator_changed,
                self.filterTableWidget, row_index)
            self.filterTableWidget.setCellWidget(row_index, 5, operator_widget)
            value_widget = create_value_widget(self.refresh_sql_examples)
            self.filterTableWidget.setCellWidget(row_index, 6, value_widget)
            self.filterTableWidget.setCellWidget(
                row_index, 7,
                create_parenthesis_widget(self.refresh_sql_examples,
                                          ["", ")", "))", ")))"]))
            self.filterTableWidget.setCellWidget(
                row_index, 8,
                create_combo_widget(self.refresh_sql_examples,
                                    ["", "升序", "降序"]))
            table_name_combo = create_combo_widget(self.refresh_sql_examples, table_names)
            table_name_combo.setCurrentText(default_table_name)
            table_name_combo.currentTextChanged.connect(
                lambda _text, row=row_index: self.update_filter_row_fields(row))
            self.filterTableWidget.setCellWidget(row_index, 9, table_name_combo)
            self.update_filter_row_fields(row_index)
            self.update_value_widget_state(self.filterTableWidget, row_index)
            return

        if table_widget is None:
            return
        table_name = table_widget.property("table_name")
        headers = self.table_headers.get(table_name, {}).get("headers", [])
        if not headers:
            return
        row_index = self.filterTableWidget.rowCount()
        self.filterTableWidget.insertRow(row_index)
        field_combo = create_combo_widget(self.refresh_sql_examples, headers)
        self.filterTableWidget.setCellWidget(row_index, 0, field_combo)
        self.filterTableWidget.setCellWidget(
            row_index, 1,
            create_checkbox_widget(self.refresh_sql_examples, False))
        self.filterTableWidget.setCellWidget(
            row_index, 2,
            create_checkbox_widget(self.refresh_sql_examples, False))
        self.filterTableWidget.setCellWidget(
            row_index, 3,
            create_parenthesis_widget(self.refresh_sql_examples,
                                      ["", "(", "((", "((("]))
        self.filterTableWidget.setCellWidget(
            row_index, 4,
            create_combo_widget(self.refresh_sql_examples,
                                ["AND", "OR"],
                                enabled=row_index != 0))
        operator_widget = create_operator_widget(
            self.refresh_sql_examples, self.on_operator_changed,
            self.filterTableWidget, row_index)
        self.filterTableWidget.setCellWidget(row_index, 5, operator_widget)
        value_widget = create_value_widget(self.refresh_sql_examples)
        self.filterTableWidget.setCellWidget(row_index, 6, value_widget)
        self.filterTableWidget.setCellWidget(
            row_index, 7,
            create_parenthesis_widget(self.refresh_sql_examples,
                                      ["", ")", "))", ")))"]))
        self.filterTableWidget.setCellWidget(
            row_index, 8,
            create_combo_widget(self.refresh_sql_examples,
                                ["", "升序", "降序"]))
        table_name_combo = create_combo_widget(self.refresh_sql_examples,
                                               [table_name])
        self.filterTableWidget.setCellWidget(row_index, 9, table_name_combo)
        self.update_value_widget_state(self.filterTableWidget, row_index)

    def update_filter_row_fields(self, row_index):
        table_name_combo = self.filterTableWidget.cellWidget(row_index, 9)
        field_combo = self.filterTableWidget.cellWidget(row_index, 0)
        if table_name_combo is None or field_combo is None:
            return
        table_name = table_name_combo.currentText()
        current_field = field_combo.currentText()
        headers = self.table_headers.get(table_name, {}).get("headers", [])
        field_combo.blockSignals(True)
        field_combo.clear()
        field_combo.addItems(headers)
        if current_field in headers:
            field_combo.setCurrentText(current_field)
        field_combo.blockSignals(False)

    def on_operator_changed(self, table_widget, row_index):
        self.update_value_widget_state(table_widget, row_index)

    def update_value_widget_state(self, table_widget, row_index):
        operator = self.get_combo_value(table_widget, row_index, 5)
        line_edit = table_widget.cellWidget(row_index, 6)
        if operator in ["IS NULL", "IS NOT NULL"]:
            line_edit.clear()
            line_edit.setEnabled(False)
            line_edit.setPlaceholderText("")
        elif operator in ["IN", "NOT IN"]:
            line_edit.setEnabled(True)
            line_edit.setPlaceholderText("多个值请用逗号分隔")
        else:
            line_edit.setEnabled(True)
            line_edit.setPlaceholderText("")

    def get_checkbox_value(self, table_widget, row_index, column_index):
        cell_widget = table_widget.cellWidget(row_index, column_index)
        checkbox = cell_widget.findChild(QCheckBox)
        return checkbox.isChecked()

    def set_checkbox_value(self, table_widget, row_index, column_index, checked):
        cell_widget = table_widget.cellWidget(row_index, column_index)
        checkbox = cell_widget.findChild(QCheckBox)
        checkbox.setChecked(checked)

    def get_combo_value(self, table_widget, row_index, column_index):
        combo_box = table_widget.cellWidget(row_index, column_index)
        return combo_box.currentText()

    def get_input_value(self, table_widget, row_index, column_index):
        line_edit = table_widget.cellWidget(row_index, column_index)
        return line_edit.text().strip()

    def build_expression_selects(self, table_widget):
        available_fields = [
            table_widget.item(row_index, 0).text()
            for row_index in range(table_widget.rowCount())
        ]
        expression_selects = []
        for row_index in range(self.expressionTableWidget.rowCount()):
            expression_edit = self.expressionTableWidget.cellWidget(
                row_index, 0)
            alias_edit = self.expressionTableWidget.cellWidget(row_index, 1)
            expression = expression_edit.text().strip()
            if not expression:
                continue
            normalized_expression = normalize_expression(
                expression, available_fields)
            alias = alias_edit.text().strip()
            if alias:
                expression_selects.append(
                    f'{normalized_expression} AS "{alias}"')
            else:
                expression_selects.append(normalized_expression)
        return expression_selects

    def build_current_sql(self):
        table_widget = self.get_current_table_widget()
        if table_widget is None and self.queryModeComboBox.currentText() != "多表查询":
            return {"table_name": "", "sql": "", "error": "", "error_rows": []}

        if self.queryModeComboBox.currentText() == "多表查询":
            return self.build_multi_table_sql()

        table_name = table_widget.property("table_name")
        rows_state = []
        for row_index in range(self.filterTableWidget.rowCount()):
            rows_state.append({
                "row_index": row_index,
                "field_name": self.filterTableWidget.cellWidget(row_index, 0).currentText(),
                "display": self.get_checkbox_value(self.filterTableWidget, row_index, 1),
                "condition": self.get_checkbox_value(self.filterTableWidget, row_index, 2),
                "left_parenthesis": self.get_combo_value(self.filterTableWidget, row_index, 3),
                "connector": self.get_combo_value(self.filterTableWidget, row_index, 4),
                "operator": self.get_combo_value(self.filterTableWidget, row_index, 5),
                "input_value": self.get_input_value(self.filterTableWidget, row_index, 6),
                "right_parenthesis": self.get_combo_value(self.filterTableWidget, row_index, 7),
                "group": False,
                "sort": self.get_combo_value(self.filterTableWidget, row_index, 8),
            })

        sql_result = build_table_sql(table_name, rows_state)
        if not any(row_state["display"] for row_state in rows_state):
            return {"table_name": table_name, "sql": "", "error": "请至少勾选一个显示字段", "error_rows": []}
        expression_selects = self.build_expression_selects(table_widget)
        if expression_selects and sql_result["sql"]:
            sql_result["sql"] = sql_result["sql"].replace(
                "SELECT *", f"SELECT {', '.join(expression_selects)}", 1)
        return sql_result

    def build_multi_table_sql(self):
        base_table = self.baseTableComboBox.currentText().strip()
        if not base_table:
            return {"table_name": "", "sql": "", "error": "请选择主表", "error_rows": []}

        referenced_tables = set()
        where_clauses = []
        order_clauses = []
        left_parenthesis_count = 0
        right_parenthesis_count = 0
        table_widget = self.get_current_table_widget()

        for row_index in range(self.filterTableWidget.rowCount()):
            if not self.get_checkbox_value(self.filterTableWidget, row_index, 2):
                sort_value = self.get_combo_value(self.filterTableWidget, row_index, 8)
                if sort_value:
                    table_name = self.get_combo_value(self.filterTableWidget, row_index, 9)
                    field_name = self.filterTableWidget.cellWidget(row_index, 0).currentText()
                    direction = "ASC" if sort_value == "升序" else "DESC"
                    order_clauses.append(f'"{table_name}"."{field_name}" {direction}')
                continue

            table_name = self.get_combo_value(self.filterTableWidget, row_index, 9)
            field_name = self.filterTableWidget.cellWidget(row_index, 0).currentText()
            operator = self.get_combo_value(self.filterTableWidget, row_index, 5)
            input_value = self.get_input_value(self.filterTableWidget, row_index, 6)
            connector = self.get_combo_value(self.filterTableWidget, row_index, 4)
            left_parenthesis = self.get_combo_value(self.filterTableWidget, row_index, 3)
            right_parenthesis = self.get_combo_value(self.filterTableWidget, row_index, 7)
            referenced_tables.add(table_name)
            left_parenthesis_count += left_parenthesis.count("(")
            right_parenthesis_count += right_parenthesis.count(")")

            condition_sql = self.build_qualified_condition_sql(table_name, field_name,
                                                               operator, input_value)
            if not condition_sql:
                return {"table_name": base_table, "sql": "", "error": f"字段 {field_name} 的筛选条件不完整", "error_rows": [row_index]}

            clause_parts = []
            if where_clauses:
                clause_parts.append(connector or "AND")
            if left_parenthesis:
                clause_parts.append(left_parenthesis)
            clause_parts.append(condition_sql)
            if right_parenthesis:
                clause_parts.append(right_parenthesis)
            where_clauses.append(" ".join(clause_parts))

        if left_parenthesis_count != right_parenthesis_count:
            return {"table_name": base_table, "sql": "", "error": "筛选条件括号数量不匹配", "error_rows": []}

        join_lines = []
        joined_tables = {base_table}
        if self.enableJoinCheckBox.isChecked():
            for row_index in range(self.joinTableWidget.rowCount()):
                left_table = self.joinTableWidget.cellWidget(row_index, 0).currentText().strip()
                left_field = self.joinTableWidget.cellWidget(row_index, 1).currentText().strip()
                join_type = self.joinTableWidget.cellWidget(row_index, 2).currentText().strip()
                right_table = self.joinTableWidget.cellWidget(row_index, 3).currentText().strip()
                right_field = self.joinTableWidget.cellWidget(row_index, 4).currentText().strip()
                if not all([left_table, left_field, join_type, right_table, right_field]):
                    return {"table_name": base_table, "sql": "", "error": "关联关系未配置完整，请检查关联设置", "error_rows": []}
                join_lines.append(
                    f'{join_type} "{right_table}" ON "{left_table}"."{left_field}" = "{right_table}"."{right_field}"')
                joined_tables.add(left_table)
                joined_tables.add(right_table)

        if any(table_name != base_table for table_name in referenced_tables) and not self.enableJoinCheckBox.isChecked():
            return {"table_name": base_table, "sql": "", "error": "当前查询使用了其他表字段，请先配置表关联关系", "error_rows": []}

        if any(table_name not in joined_tables for table_name in referenced_tables):
            return {"table_name": base_table, "sql": "", "error": "存在未参与关联的筛选表，请检查关联设置", "error_rows": []}

        select_clause = "*"
        selected_fields = []
        for row_index in range(self.filterTableWidget.rowCount()):
            if not self.get_checkbox_value(self.filterTableWidget, row_index, 1):
                continue
            table_name = self.get_combo_value(self.filterTableWidget, row_index, 9)
            field_name = self.filterTableWidget.cellWidget(row_index, 0).currentText()
            selected_fields.append(f'"{table_name}"."{field_name}"')
        if not selected_fields:
            return {"table_name": base_table, "sql": "", "error": "请至少勾选一个显示字段", "error_rows": []}
        select_clause = ", ".join(selected_fields)
        expression_selects = []
        if table_widget is not None:
            expression_selects = self.build_expression_selects(table_widget)
        if expression_selects:
            select_clause = ", ".join(expression_selects)

        sql_lines = [f"SELECT {select_clause}", f'FROM "{base_table}"']
        sql_lines.extend(join_lines)
        if where_clauses:
            sql_lines.append("WHERE")
            sql_lines.append("    " + "\n    ".join(where_clauses))
        if order_clauses:
            sql_lines.append("ORDER BY")
            sql_lines.append("    " + ", ".join(order_clauses))
        sql_lines[-1] = sql_lines[-1] + ";"
        return {"table_name": base_table, "sql": "\n".join(sql_lines), "error": "", "error_rows": []}

    def build_qualified_condition_sql(self, table_name, field_name, operator, input_value):
        qualified_field = f'"{table_name}"."{field_name}"'
        if operator in ["IS NULL", "IS NOT NULL"]:
            return f"{qualified_field} {operator}"
        if not operator:
            return ""
        if operator in ["IN", "NOT IN"]:
            values = [value.strip() for value in input_value.split(",") if value.strip()]
            if not values:
                return ""
            escaped_values = [value.replace("'", "''") for value in values]
            quoted_values = ", ".join([f"'{value}'" for value in escaped_values])
            return f"{qualified_field} {operator} ({quoted_values})"
        if input_value == "":
            return ""
        escaped_value = input_value.replace("'", "''")
        return f"{qualified_field} {operator} '{escaped_value}'"

    def refresh_sql_examples(self):
        pass

    def select_all_display_fields(self):
        for row_index in range(self.filterTableWidget.rowCount()):
            self.set_checkbox_value(self.filterTableWidget, row_index, 1, True)

    def clear_display_fields(self):
        for row_index in range(self.filterTableWidget.rowCount()):
            self.set_checkbox_value(self.filterTableWidget, row_index, 1, False)

    def select_all_filters(self):
        for row_index in range(self.filterTableWidget.rowCount()):
            self.set_checkbox_value(self.filterTableWidget, row_index, 2, True)

    def clear_filters(self):
        for row_index in range(self.filterTableWidget.rowCount()):
            self.set_checkbox_value(self.filterTableWidget, row_index, 2, False)
            self.filterTableWidget.cellWidget(row_index, 3).setCurrentText("")
            self.filterTableWidget.cellWidget(row_index, 4).setCurrentText("AND")
            self.filterTableWidget.cellWidget(row_index, 5).setCurrentText("=")
            self.filterTableWidget.cellWidget(row_index, 6).clear()
            self.filterTableWidget.cellWidget(row_index, 7).setCurrentText("")
            self.update_value_widget_state(self.filterTableWidget, row_index)

    def clear_sorts(self):
        for row_index in range(self.filterTableWidget.rowCount()):
            self.filterTableWidget.cellWidget(row_index, 8).setCurrentText("")

    def generate_result(self):
        if not self.db_path:
            self.statusbar.showMessage("请先选择文件")
            return

        sql_result = self.build_current_sql()
        if sql_result["error"]:
            self.statusbar.showMessage(sql_result["error"])
            QMessageBox.warning(self, "筛选条件有误", sql_result["error"])
            return

        self.run_sql_text(sql_result["sql"])

    def show_result_table(self, dataframe):
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(len(dataframe.index))
        self.resultTableWidget.setColumnCount(len(dataframe.columns))
        self.resultTableWidget.setHorizontalHeaderLabels(
            [str(column) for column in dataframe.columns])
        for row_index in range(len(dataframe.index)):
            for column_index, column_name in enumerate(dataframe.columns):
                value = dataframe.iloc[row_index, column_index]
                text_value = "" if pd.isna(value) else str(value)
                self.resultTableWidget.setItem(row_index, column_index,
                                               QTableWidgetItem(text_value))
        self.resultTableWidget.horizontalHeader().setStretchLastSection(True)
        self.resultTableWidget.verticalHeader().setVisible(False)

    def save_result(self):
        if self.current_result.empty:
            self.statusbar.showMessage("没有可保存的检索结果")
            return

        default_path = os.path.join(os.path.dirname(self.selected_file),
                                    "query_result.xlsx")
        save_path, _ = QFileDialog.getSaveFileName(self, "保存检索结果",
                                                   default_path,
                                                   "Excel Files (*.xlsx)")
        if not save_path:
            return
        if not save_path.lower().endswith(".xlsx"):
            save_path += ".xlsx"

        try:
            save_dataframe_to_excel(self.current_result, save_path)
        except Exception as error:
            self.sql_logger.exception("结果保存失败 | path=%s", save_path)
            self.statusbar.showMessage(f"保存失败: {error}")
            QMessageBox.critical(self, "保存失败",
                                 f"无法保存 Excel 文件：\n{error}")
            return
        self.sql_logger.info("结果保存成功 | path=%s | result_count=%s", save_path,
                             len(self.current_result))
        self.statusbar.showMessage(f"已保存为 xlsx: {save_path}")

    def remove_temp_db(self):
        if self.db_path and os.path.exists(self.db_path):
            try:
                os.remove(self.db_path)
            except OSError as error:
                self.statusbar.showMessage(f"删除数据库文件失败: {error}")
        self.db_path = ""

    def ask_confirm(self, title, message):
        dialog = QMessageBox(self)
        dialog.setIcon(QMessageBox.Question)
        dialog.setWindowTitle(title)
        dialog.setText(message)
        yes_button = dialog.addButton("是", QMessageBox.YesRole)
        no_button = dialog.addButton("否", QMessageBox.NoRole)
        dialog.setDefaultButton(no_button)
        dialog.exec_()
        return dialog.clickedButton() == yes_button

    def clear_database(self):
        if not self.ask_confirm(
                "确认清空数据库",
                "确定要清空当前数据库中的所有表吗？该操作会移除所有已导入的表结构和查询结果。"):
            return
        clear_database_tables(self.db_path)
        self.sql_logger.info("数据库已清空 | db=%s", self.db_path)
        self.selected_file = ""
        self.table_headers = {}
        self.expressionGroupBox.setVisible(True)
        self.headerTabWidget.clear()
        self.filterTableWidget.setRowCount(0)
        self.clear_expression_table()
        self.sqlPreviewTextEdit.clear()
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
        self.update_data_loaded_ui()
        self.statusbar.showMessage(f"数据库已清空: {self.db_path}")

    def remove_table_tab(self, index):
        if index < 0 or index >= len(self.table_headers):
            return
        table_name = list(self.table_headers.keys())[index]
        display_name = self.table_headers[table_name]["display_name"]
        if not self.ask_confirm(
                "确认删除数据表",
                f"确定要删除表“{display_name}”吗？该操作会同时从数据库和页面中移除该表。"):
            return
        remove_table_from_database(self.db_path, table_name)
        self.sql_logger.info("数据表已删除 | table=%s | display_name=%s | db=%s", table_name,
                             display_name, self.db_path)
        self.table_headers.pop(table_name, None)
        self.expressionGroupBox.setVisible(True)
        self.clear_expression_table()
        self.show_headers(self.table_headers)
        self.filterTableWidget.setRowCount(0)
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
        self.update_data_loaded_ui()
        if self.table_headers:
            next_table_name = list(self.table_headers.keys())[min(index, len(self.table_headers) - 1)]
            self.baseTableComboBox.setCurrentText(next_table_name)
            self.refresh_sql_examples()
        self.statusbar.showMessage(
            f"已删除表: {display_name} | 当前表数量: {len(self.table_headers)}")

    def close_tool(self):
        self.close()

    def closeEvent(self, event):
        self.remove_temp_db()
        super().closeEvent(event)


def main():
    app = QApplication(sys.argv)
    if not check_runtime_dependencies():
        return 1
    w = mainWindow()
    w.show()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())

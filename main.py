from PySide2.QtCore import Qt
from PySide2.QtGui import QFont
from PySide2.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import os
import sys
import pandas as pd

from file_service import (clear_database_tables, create_empty_database,
                          import_file_to_database, remove_table_from_database)
from query_service import execute_sql, save_dataframe_to_excel
from sql_builder import normalize_expression
from style_helper import apply_button_style, set_button_role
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


class mainWindow(QMainWindow, Ui_MainWindow):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.set_ui_fonts()
        apply_button_style(self)
        set_button_role(self.saveButton, "save")
        set_button_role(self.buttonBox.button(self.buttonBox.Ok), "danger")
        self.selected_file = ""
        self.db_path = create_empty_database()
        self.current_result = pd.DataFrame()
        self.table_headers = {}
        self.expressionGroupBox.hide()
        self.statusbar.showMessage(f"数据库已创建: {self.db_path} | 请选择 .xlsx 或 .csv 文件")
        self.selectFileButton.clicked.connect(self.select_file)
        self.generateButton.clicked.connect(self.generate_result)
        self.saveButton.clicked.connect(self.save_result)
        self.clearDatabaseButton.clicked.connect(self.clear_database)
        self.buttonBox.accepted.connect(self.close_tool)
        self.headerTabWidget.setTabPosition(self.headerTabWidget.North)
        self.headerTabWidget.setTabsClosable(True)
        self.headerTabWidget.tabCloseRequested.connect(self.remove_table_tab)
        self.headerTabWidget.currentChanged.connect(self.on_tab_changed)
        self.addExpressionButton.clicked.connect(self.add_expression_row)
        self.initialize_expression_table()
        self.configure_toolbar()
        self.configure_main_window_layout()
        self.showMaximized()

    def set_ui_fonts(self):
        base_font = QFont()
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
        self.selectFileButton.setMinimumWidth(button_width)
        self.generateButton.setMinimumWidth(button_width)
        self.saveButton.setMinimumWidth(button_width)
        self.clearDatabaseButton.setMinimumWidth(button_width)
        self.buttonBox.button(self.buttonBox.Ok).setMinimumWidth(button_width)

        self.selectFileButton.setMinimumHeight(button_height)
        self.generateButton.setMinimumHeight(button_height)
        self.saveButton.setMinimumHeight(button_height)
        self.clearDatabaseButton.setMinimumHeight(button_height)
        self.buttonBox.button(
            self.buttonBox.Ok).setMinimumHeight(button_height)
        self.addExpressionButton.setMinimumHeight(button_height)
        self.addExpressionButton.setMinimumWidth(button_width)

    def configure_main_window_layout(self):
        self.topHorizontalSplitter.setSizes([860, 420])
        self.mainVerticalSplitter.setSizes([520, 320])
        standard_input_height = 34
        self.sqlPreviewTextEdit.setFont(QFont("Menlo", 12))
        self.sqlPreviewTextEdit.setLineWrapMode(self.sqlPreviewTextEdit.NoWrap)
        self.sqlPreviewTextEdit.setStyleSheet("QTextEdit { padding: 8px; }")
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
        self.expressionTableWidget.setMaximumHeight(180)
        self.expressionEmptyLabel.setStyleSheet(
            "color: #808695; padding: 6px 2px; font-size: 12px;")
        self.update_expression_panel_state()

    def initialize_expression_table(self):
        self.expressionTableWidget.setRowCount(0)
        self.expressionTableWidget.hide()
        self.expressionEmptyLabel.show()

    def clear_expression_table(self):
        self.expressionTableWidget.clearContents()
        self.expressionTableWidget.setRowCount(0)
        self.expressionTableWidget.clearSelection()
        self.update_expression_panel_state()

    def on_tab_changed(self, _index):
        self.clear_expression_table()
        self.refresh_sql_examples()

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
                new_table_headers = import_file_to_database(file_path, self.db_path)
                imported_table_headers.update(new_table_headers)
                imported_files.append(file_path)
        except Exception as error:
            self.statusbar.showMessage(f"文件导入失败: {error}")
            QMessageBox.critical(self, "文件导入失败",
                                 f"无法导入文件：\n{error}")
            self.selected_file = old_selected_file
            self.table_headers = old_table_headers
            return

        self.selected_file = imported_files[-1]
        self.table_headers.update(imported_table_headers)
        self.expressionGroupBox.setVisible(bool(self.table_headers))
        self.clear_expression_table()
        self.show_headers(self.table_headers)
        if imported_table_headers:
            latest_table_name = next(reversed(imported_table_headers))
            self.headerTabWidget.setCurrentIndex(
                list(self.table_headers.keys()).index(latest_table_name))
        self.refresh_sql_examples()
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
        self.statusbar.showMessage(
            f"已导入 {len(imported_files)} 个文件 | 数据库文件: {self.db_path} | 当前表数量: {len(self.table_headers)}")

    def run_sql_text(self, sql_text):
        try:
            self.current_result = execute_sql(self.db_path, sql_text)
        except Exception as error:
            error_message = f"SQL 执行失败:\n{error}\n\nSQL:\n{sql_text}"
            self.statusbar.showMessage(f"SQL 执行失败: {error}")
            QMessageBox.critical(self, "SQL 执行失败", error_message)
            return
        self.show_result_table(self.current_result)
        self.statusbar.showMessage(f"已生成 {len(self.current_result)} 条结果")

    def show_headers(self, table_headers):
        self.headerTabWidget.clear()
        for table_name, table_meta in table_headers.items():
            headers = table_meta["headers"]
            display_name = table_meta["display_name"]
            tab = QWidget()
            layout = QVBoxLayout(tab)
            table_widget = QTableWidget(tab)
            table_widget.setColumnCount(1)
            table_widget.setHorizontalHeaderLabels(["字段名"])
            table_widget.setRowCount(len(headers))
            table_widget.verticalHeader().setVisible(False)
            table_widget.setEditTriggers(QTableWidget.NoEditTriggers)
            table_widget.setProperty("table_name", table_name)
            for row_index, header in enumerate(headers):
                table_widget.setItem(row_index, 0,
                                     QTableWidgetItem(str(header)))
            table_widget.horizontalHeader().setStretchLastSection(True)
            table_widget.horizontalHeader().setDefaultAlignment(Qt.AlignCenter)
            table_widget.verticalHeader().setDefaultSectionSize(34)
            table_widget.setAlternatingRowColors(True)
            layout.addWidget(table_widget)
            self.headerTabWidget.addTab(tab, display_name)

    def get_current_table_widget(self):
        current_widget = self.headerTabWidget.currentWidget()
        if current_widget is None:
            return None
        return current_widget.findChild(QTableWidget)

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
        if table_widget is None:
            return {"table_name": "", "sql": "", "error": "", "error_rows": []}

        table_name = table_widget.property("table_name")
        sql_result = {
            "table_name": table_name,
            "sql": f'SELECT * FROM "{table_name}"',
            "error": "",
            "error_rows": [],
        }
        expression_selects = self.build_expression_selects(table_widget)
        if expression_selects:
            sql_result["sql"] = (
                f'SELECT {", ".join(expression_selects)} FROM "{table_name}"')
        return sql_result

    def refresh_sql_examples(self):
        sql_result = self.build_current_sql()
        if not sql_result["table_name"]:
            self.sqlPreviewTextEdit.clear()
            return
        if sql_result["error"]:
            self.sqlPreviewTextEdit.setPlainText(sql_result["error"])
            return
        self.sqlPreviewTextEdit.setPlainText(sql_result["sql"])

    def generate_result(self):
        if not self.db_path:
            self.statusbar.showMessage("请先选择文件")
            return

        sql_result = self.build_current_sql()
        if sql_result["error"]:
            self.statusbar.showMessage(sql_result["error"])
            self.sqlPreviewTextEdit.setPlainText(sql_result["error"])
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
            self.statusbar.showMessage(f"保存失败: {error}")
            QMessageBox.critical(self, "保存失败",
                                 f"无法保存 Excel 文件：\n{error}")
            return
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
        self.selected_file = ""
        self.table_headers = {}
        self.expressionGroupBox.hide()
        self.headerTabWidget.clear()
        self.clear_expression_table()
        self.sqlPreviewTextEdit.clear()
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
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
        self.table_headers.pop(table_name, None)
        self.expressionGroupBox.setVisible(bool(self.table_headers))
        self.clear_expression_table()
        self.show_headers(self.table_headers)
        self.sqlPreviewTextEdit.clear()
        self.resultTableWidget.clear()
        self.resultTableWidget.setRowCount(0)
        self.resultTableWidget.setColumnCount(0)
        self.current_result = pd.DataFrame()
        if self.table_headers:
            next_index = min(index, len(self.table_headers) - 1)
            self.headerTabWidget.setCurrentIndex(next_index)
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

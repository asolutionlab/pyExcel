# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'mainWin.ui'
##
## Created by: Qt User Interface Compiler version 5.15.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide2.QtCore import *
from PySide2.QtGui import *
from PySide2.QtWidgets import *


class Ui_MainWindow(object):

    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1400, 900)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.verticalLayout = QVBoxLayout(self.centralwidget)
        self.verticalLayout.setObjectName(u"verticalLayout")
        self.verticalLayout.setContentsMargins(12, 12, 12, 12)
        self.verticalLayout.setSpacing(10)
        self.set_label_alignment(self.centralwidget)

        self.toolbarGroupBox = QGroupBox(self.centralwidget)
        self.toolbarGroupBox.setObjectName(u"toolbarGroupBox")
        self.toolbarGroupBox.setSizePolicy(QSizePolicy.Preferred,
                                            QSizePolicy.Fixed)
        self.toolbarLayout = QHBoxLayout(self.toolbarGroupBox)
        self.toolbarLayout.setObjectName(u"toolbarLayout")
        self.toolbarLayout.setContentsMargins(12, 10, 12, 10)
        self.toolbarLayout.setSpacing(8)
        self.selectFileButton = QPushButton(self.toolbarGroupBox)
        self.selectFileButton.setObjectName(u"selectFileButton")
        self.toolbarLayout.addWidget(self.selectFileButton)
        self.generateButton = QPushButton(self.toolbarGroupBox)
        self.generateButton.setObjectName(u"generateButton")
        self.toolbarLayout.addWidget(self.generateButton)
        self.clearDatabaseButton = QPushButton(self.toolbarGroupBox)
        self.clearDatabaseButton.setObjectName(u"clearDatabaseButton")
        self.toolbarLayout.addWidget(self.clearDatabaseButton)
        self.saveButton = QPushButton(self.toolbarGroupBox)
        self.saveButton.setObjectName(u"saveButton")
        self.toolbarLayout.addWidget(self.saveButton)
        self.toolbarLayout.addStretch()
        self.closeButtonContainer = QWidget(self.toolbarGroupBox)
        self.closeButtonContainer.setObjectName(u"closeButtonContainer")
        self.closeButtonLayout = QHBoxLayout(self.closeButtonContainer)
        self.closeButtonLayout.setObjectName(u"closeButtonLayout")
        self.closeButtonLayout.setContentsMargins(20, 0, 8, 0)
        self.closeButtonLayout.setSpacing(0)
        self.closeButtonDivider = QFrame(self.closeButtonContainer)
        self.closeButtonDivider.setObjectName(u"closeButtonDivider")
        self.closeButtonDivider.setFrameShape(QFrame.VLine)
        self.closeButtonDivider.setFrameShadow(QFrame.Sunken)
        self.closeButtonLayout.addWidget(self.closeButtonDivider)
        self.closeButtonLayout.addSpacing(12)
        self.buttonBox = QDialogButtonBox(self.closeButtonContainer)
        self.buttonBox.setObjectName(u"buttonBox")
        self.buttonBox.setStandardButtons(QDialogButtonBox.Ok)
        self.closeButtonLayout.addWidget(self.buttonBox)
        self.toolbarLayout.addWidget(self.closeButtonContainer)
        self.verticalLayout.addWidget(self.toolbarGroupBox)
        self.verticalLayout.setStretch(0, 0)
        self.emptyStateLabel = QLabel(self.centralwidget)
        self.emptyStateLabel.setObjectName(u"emptyStateLabel")
        self.emptyStateLabel.setAlignment(Qt.AlignCenter)
        self.emptyStateLabel.setStyleSheet(
            "color: #808695; font-size: 18px; padding: 24px;")
        self.emptyStateLabel.setSizePolicy(QSizePolicy.Preferred,
                                           QSizePolicy.Expanding)
        self.verticalLayout.addWidget(self.emptyStateLabel)
        self.verticalLayout.setStretch(1, 1)

        self.mainVerticalSplitter = QSplitter(self.centralwidget)
        self.mainVerticalSplitter.setObjectName(u"mainVerticalSplitter")
        self.mainVerticalSplitter.setOrientation(Qt.Vertical)

        self.topHorizontalSplitter = QSplitter(self.mainVerticalSplitter)
        self.topHorizontalSplitter.setObjectName(u"topHorizontalSplitter")
        self.topHorizontalSplitter.setOrientation(Qt.Horizontal)

        self.fieldConfigGroupBox = QGroupBox(self.topHorizontalSplitter)
        self.fieldConfigGroupBox.setObjectName(u"fieldConfigGroupBox")
        self.fieldConfigGroupBox.hide()
        self.fieldConfigLayout = QVBoxLayout(self.fieldConfigGroupBox)
        self.fieldConfigLayout.setObjectName(u"fieldConfigLayout")
        self.fieldConfigLayout.setContentsMargins(12, 10, 12, 12)
        self.fieldConfigLayout.setSpacing(8)
        self.headerTabWidget = QTabWidget(self.fieldConfigGroupBox)
        self.headerTabWidget.setObjectName(u"headerTabWidget")
        self.headerTabWidget.hide()
        self.tableSelectorComboBox = QComboBox(self.fieldConfigGroupBox)
        self.tableSelectorComboBox.setObjectName(u"tableSelectorComboBox")
        self.tableSelectorComboBox.hide()

        self.sqlPreviewGroupBox = QGroupBox(self.topHorizontalSplitter)
        self.sqlPreviewGroupBox.setObjectName(u"sqlPreviewGroupBox")
        self.sqlPreviewLayout = QVBoxLayout(self.sqlPreviewGroupBox)
        self.sqlPreviewLayout.setObjectName(u"sqlPreviewLayout")
        self.sqlPreviewLayout.setContentsMargins(12, 10, 12, 12)
        self.sqlPreviewLayout.setSpacing(8)
        self.filterToolbarLayout = QHBoxLayout()
        self.filterToolbarLayout.setObjectName(u"filterToolbarLayout")
        self.queryModeLabel = QLabel(self.sqlPreviewGroupBox)
        self.queryModeLabel.setObjectName(u"queryModeLabel")
        self.filterToolbarLayout.addWidget(self.queryModeLabel)
        self.queryModeComboBox = QComboBox(self.sqlPreviewGroupBox)
        self.queryModeComboBox.setObjectName(u"queryModeComboBox")
        self.queryModeComboBox.addItems([u"单表查询", u"多表查询"])
        self.filterToolbarLayout.addWidget(self.queryModeComboBox)
        self.baseTableLabel = QLabel(self.sqlPreviewGroupBox)
        self.baseTableLabel.setObjectName(u"baseTableLabel")
        self.filterToolbarLayout.addWidget(self.baseTableLabel)
        self.baseTableComboBox = QComboBox(self.sqlPreviewGroupBox)
        self.baseTableComboBox.setObjectName(u"baseTableComboBox")
        self.filterToolbarLayout.addWidget(self.baseTableComboBox)
        self.enableJoinCheckBox = QCheckBox(self.sqlPreviewGroupBox)
        self.enableJoinCheckBox.setObjectName(u"enableJoinCheckBox")
        self.filterToolbarLayout.addWidget(self.enableJoinCheckBox)
        self.addJoinRowButton = QPushButton(self.sqlPreviewGroupBox)
        self.addJoinRowButton.setObjectName(u"addJoinRowButton")
        self.filterToolbarLayout.addWidget(self.addJoinRowButton)
        self.removeJoinRowButton = QPushButton(self.sqlPreviewGroupBox)
        self.removeJoinRowButton.setObjectName(u"removeJoinRowButton")
        self.filterToolbarLayout.addWidget(self.removeJoinRowButton)
        self.selectAllDisplayButton = QPushButton(self.sqlPreviewGroupBox)
        self.selectAllDisplayButton.setObjectName(u"selectAllDisplayButton")
        self.filterToolbarLayout.addWidget(self.selectAllDisplayButton)
        self.clearDisplayButton = QPushButton(self.sqlPreviewGroupBox)
        self.clearDisplayButton.setObjectName(u"clearDisplayButton")
        self.filterToolbarLayout.addWidget(self.clearDisplayButton)
        self.selectAllFilterButton = QPushButton(self.sqlPreviewGroupBox)
        self.selectAllFilterButton.setObjectName(u"selectAllFilterButton")
        self.filterToolbarLayout.addWidget(self.selectAllFilterButton)
        self.addFilterRowButton = QPushButton(self.sqlPreviewGroupBox)
        self.addFilterRowButton.setObjectName(u"addFilterRowButton")
        self.filterToolbarLayout.addWidget(self.addFilterRowButton)
        self.clearFilterButton = QPushButton(self.sqlPreviewGroupBox)
        self.clearFilterButton.setObjectName(u"clearFilterButton")
        self.filterToolbarLayout.addWidget(self.clearFilterButton)
        self.clearSortButton = QPushButton(self.sqlPreviewGroupBox)
        self.clearSortButton.setObjectName(u"clearSortButton")
        self.filterToolbarLayout.addWidget(self.clearSortButton)
        self.moreActionsButton = QToolButton(self.sqlPreviewGroupBox)
        self.moreActionsButton.setObjectName(u"moreActionsButton")
        self.filterToolbarLayout.addWidget(self.moreActionsButton)
        self.filterToolbarLayout.addStretch()
        self.sqlPreviewLayout.addLayout(self.filterToolbarLayout)
        self.sqlPreviewTextEdit = QTextEdit(self.sqlPreviewGroupBox)
        self.sqlPreviewTextEdit.setObjectName(u"sqlPreviewTextEdit")
        self.sqlPreviewTextEdit.hide()
        self.sqlPreviewLayout.addWidget(self.sqlPreviewTextEdit)
        self.joinTableWidget = QTableWidget(self.sqlPreviewGroupBox)
        self.joinTableWidget.setObjectName(u"joinTableWidget")
        self.joinTableWidget.setColumnCount(5)
        self.joinTableWidget.setRowCount(0)
        self.joinTableWidget.setHorizontalHeaderLabels(
            [u"左表", u"左字段", u"关联类型", u"右表", u"右字段"])
        self.sqlPreviewLayout.addWidget(self.joinTableWidget)
        self.filterTableWidget = QTableWidget(self.sqlPreviewGroupBox)
        self.filterTableWidget.setObjectName(u"filterTableWidget")
        self.filterTableWidget.setColumnCount(10)
        self.filterTableWidget.setRowCount(0)
        self.filterTableWidget.setHorizontalHeaderLabels(
            [u"字段名", u"显示", u"筛选", u"左括号", u"连接符", u"条件符", u"条件值", u"右括号", u"排序", u"表名"])
        self.sqlPreviewLayout.addWidget(self.filterTableWidget)
        self.expressionGroupBox = QGroupBox(self.sqlPreviewGroupBox)
        self.expressionGroupBox.setObjectName(u"expressionGroupBox")
        self.expressionGroupLayout = QVBoxLayout(self.expressionGroupBox)
        self.expressionGroupLayout.setObjectName(u"expressionGroupLayout")
        self.expressionGroupLayout.setContentsMargins(10, 8, 10, 8)
        self.expressionGroupLayout.setSpacing(8)
        self.expressionHeaderLayout = QHBoxLayout()
        self.expressionHeaderLayout.setObjectName(u"expressionHeaderLayout")
        self.expressionLabel = QLabel(self.expressionGroupBox)
        self.expressionLabel.setObjectName(u"expressionLabel")
        self.expressionHeaderLayout.addWidget(self.expressionLabel)
        self.expressionHeaderLayout.addStretch()
        self.addExpressionButton = QPushButton(self.expressionGroupBox)
        self.addExpressionButton.setObjectName(u"addExpressionButton")
        self.expressionHeaderLayout.addWidget(self.addExpressionButton)
        self.expressionGroupLayout.addLayout(self.expressionHeaderLayout)
        self.expressionEmptyLabel = QLabel(self.expressionGroupBox)
        self.expressionEmptyLabel.setObjectName(u"expressionEmptyLabel")
        self.expressionGroupLayout.addWidget(self.expressionEmptyLabel)
        self.expressionTableWidget = QTableWidget(self.expressionGroupBox)
        self.expressionTableWidget.setObjectName(u"expressionTableWidget")
        self.expressionTableWidget.setColumnCount(3)
        self.expressionTableWidget.setRowCount(0)
        self.expressionTableWidget.setHorizontalHeaderLabels(
            [u"表达式", u"别名", u""])
        self.expressionGroupLayout.addWidget(self.expressionTableWidget)
        self.sqlPreviewLayout.addWidget(self.expressionGroupBox)

        self.resultGroupBox = QGroupBox(self.mainVerticalSplitter)
        self.resultGroupBox.setObjectName(u"resultGroupBox")
        self.resultLayout = QVBoxLayout(self.resultGroupBox)
        self.resultLayout.setObjectName(u"resultLayout")
        self.resultLayout.setContentsMargins(12, 10, 12, 12)
        self.resultLayout.setSpacing(8)
        self.resultTableWidget = QTableWidget(self.resultGroupBox)
        self.resultTableWidget.setObjectName(u"resultTableWidget")
        self.resultTableWidget.setEditTriggers(
            QAbstractItemView.NoEditTriggers)
        self.resultLayout.addWidget(self.resultTableWidget)

        self.verticalLayout.addWidget(self.mainVerticalSplitter)
        self.verticalLayout.setStretch(2, 1)
        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1400, 22))
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)

    def set_label_alignment(self, parent_widget):
        for label in parent_widget.findChildren(QLabel):
            label.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
            label.setMinimumHeight(24)

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(
            QCoreApplication.translate("MainWindow", u"表格文件处理工具", None))
        self.fieldConfigGroupBox.setTitle(
            QCoreApplication.translate("MainWindow", u"表达式", None))
        self.tableSelectorComboBox.setToolTip("")
        self.expressionLabel.setText(
            QCoreApplication.translate("MainWindow", u"表达式列表", None))
        self.expressionEmptyLabel.setText(
            QCoreApplication.translate("MainWindow", u"暂无表达式，点击右侧“新增表达式”开始添加。",
                                       None))
        self.addExpressionButton.setText(
            QCoreApplication.translate("MainWindow", u"新增表达式", None))
        self.sqlPreviewGroupBox.setTitle(
            QCoreApplication.translate("MainWindow", u"筛选条件", None))
        self.resultGroupBox.setTitle(
            QCoreApplication.translate("MainWindow", u"查询结果", None))
        self.emptyStateLabel.setText(
            QCoreApplication.translate("MainWindow", u"请先导入数据表格", None))
        self.selectFileButton.setText(
            QCoreApplication.translate("MainWindow", u"导入数据表格", None))
        self.queryModeLabel.setText(
            QCoreApplication.translate("MainWindow", u"查询模式", None))
        self.baseTableLabel.setText(
            QCoreApplication.translate("MainWindow", u"主表", None))
        self.enableJoinCheckBox.setText(
            QCoreApplication.translate("MainWindow", u"启用表关联", None))
        self.addJoinRowButton.setText(
            QCoreApplication.translate("MainWindow", u"新增关联", None))
        self.removeJoinRowButton.setText(
            QCoreApplication.translate("MainWindow", u"删除关联", None))
        self.selectAllDisplayButton.setText(
            QCoreApplication.translate("MainWindow", u"全选显示", None))
        self.clearDisplayButton.setText(
            QCoreApplication.translate("MainWindow", u"清空显示", None))
        self.selectAllFilterButton.setText(
            QCoreApplication.translate("MainWindow", u"全选筛选", None))
        self.addFilterRowButton.setText(
            QCoreApplication.translate("MainWindow", u"新增条件", None))
        self.clearFilterButton.setText(
            QCoreApplication.translate("MainWindow", u"清空筛选", None))
        self.clearSortButton.setText(
            QCoreApplication.translate("MainWindow", u"清空排序", None))
        self.moreActionsButton.setText(
            QCoreApplication.translate("MainWindow", u"更多", None))
        self.sqlPreviewTextEdit.setPlaceholderText(
            QCoreApplication.translate("MainWindow", u"请输入筛选条件，例如：\n\"姓名\" = '张三' AND \"部门\" = '销售部'",
                                       None))
        self.generateButton.setText(
            QCoreApplication.translate("MainWindow", u"查询", None))
        self.clearDatabaseButton.setText(
            QCoreApplication.translate("MainWindow", u"清空数据库", None))
        self.saveButton.setText(
            QCoreApplication.translate("MainWindow", u"导出", None))
        self.buttonBox.button(QDialogButtonBox.Ok).setText(
            QCoreApplication.translate("MainWindow", u"关闭", None))

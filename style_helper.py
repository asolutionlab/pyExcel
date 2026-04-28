def apply_button_style(widget):
    widget.setStyleSheet("QPushButton {"
                         "background-color: #2d8cf0;"
                         "color: white;"
                         "border: none;"
                         "border-radius: 4px;"
                         "padding: 6px 14px;"
                         "min-width: 88px;"
                         "font-size: 13px;"
                         "font-weight: 500;"
                         "}"
                         "QPushButton:hover {"
                         "background-color: #57a3f3;"
                         "}"
                         "QPushButton:pressed {"
                         "background-color: #1f6fb2;"
                         "}"
                         "QPushButton[role='save'] {"
                         "background-color: #19be6b;"
                         "}"
                         "QPushButton[role='save']:hover {"
                         "background-color: #47cb89;"
                         "}"
                         "QPushButton[role='save']:pressed {"
                         "background-color: #138d50;"
                         "}"
                         "QPushButton[role='danger'] {"
                         "background-color: #ed4014;"
                         "}"
                         "QPushButton[role='danger']:hover {"
                         "background-color: #f16643;"
                         "}"
                         "QPushButton[role='danger']:pressed {"
                         "background-color: #b72f0d;"
                         "}")


def set_button_role(button, role):
    button.setProperty("role", role)
    button.style().unpolish(button)
    button.style().polish(button)

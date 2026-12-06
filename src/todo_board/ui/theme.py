from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


_LIGHT_STYLESHEET = """
QMainWindow, QDialog, QWidget {
    color: #202b3c;
}
QMainWindow, QDialog {
    background-color: #f4f6fa;
}
QLabel {
    color: #202b3c;
    background-color: transparent;
}
QToolBar {
    color: #202b3c;
    background-color: #ffffff;
    border: 0;
    border-bottom: 1px solid #dce2eb;
    spacing: 6px;
    padding: 4px;
}
QToolButton {
    color: #202b3c;
    background-color: transparent;
    border: 0;
    border-radius: 5px;
    padding: 6px 8px;
}
QToolButton:hover {
    background-color: #edf2f8;
}
QListWidget, QTreeWidget, QPlainTextEdit, QLineEdit, QComboBox {
    color: #202b3c;
    background-color: #ffffff;
    selection-color: #ffffff;
    selection-background-color: #2563eb;
    border: 1px solid #dce2eb;
    border-radius: 6px;
}
QListWidget, QTreeWidget {
    padding: 5px;
}
QTreeWidget::item {
    padding: 4px;
}
QHeaderView::section {
    color: #344256;
    background-color: #edf1f6;
    border: 0;
    border-right: 1px solid #dce2eb;
    padding: 6px;
}
QComboBox {
    padding: 5px 8px;
}
QComboBox QAbstractItemView {
    color: #202b3c;
    background-color: #ffffff;
    selection-color: #ffffff;
    selection-background-color: #2563eb;
}
QPushButton {
    color: #202b3c;
    background-color: #ffffff;
    border: 1px solid #cbd4e1;
    border-radius: 6px;
    padding: 7px 12px;
}
QPushButton:hover {
    background-color: #edf2f8;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
QPushButton:disabled {
    color: #7a8798;
    background-color: #eef1f5;
    border-color: #dce2eb;
}
QScrollArea {
    background-color: #f4f6fa;
    border: 0;
}
QStatusBar {
    color: #344256;
    background-color: #f4f6fa;
}
QMenu {
    color: #202b3c;
    background-color: #ffffff;
    border: 1px solid #dce2eb;
}
QMenu::item:selected {
    color: #ffffff;
    background-color: #2563eb;
}
QToolTip {
    color: #202b3c;
    background-color: #fffbe6;
    border: 1px solid #d6c98a;
}
"""


def apply_light_theme(application: QApplication) -> None:
    application.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f4f6fa"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#202b3c"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f1f4f8"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#202b3c"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#202b3c"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#2563eb"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor("#718096"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#fffbe6"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#202b3c"))
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.Text,
        QColor("#7a8798"),
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.ButtonText,
        QColor("#7a8798"),
    )
    application.setPalette(palette)
    application.setStyleSheet(_LIGHT_STYLESHEET)

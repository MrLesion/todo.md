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
QListWidget, QTreeWidget, QPlainTextEdit, QTextBrowser, QLineEdit, QComboBox {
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
    color: #526174;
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

_DARK_STYLESHEET = """
QMainWindow, QDialog, QWidget {
    color: #f1f5f9;
}
QMainWindow, QDialog {
    background-color: #151a23;
}
QLabel {
    color: #f1f5f9;
    background-color: transparent;
}
QToolBar {
    color: #f1f5f9;
    background-color: #202938;
    border: 0;
    border-bottom: 1px solid #3b4658;
    spacing: 6px;
    padding: 4px;
}
QToolButton {
    color: #f1f5f9;
    background-color: transparent;
    border: 0;
    border-radius: 5px;
    padding: 6px 8px;
}
QToolButton:hover {
    background-color: #344156;
}
QListWidget, QTreeWidget, QPlainTextEdit, QTextBrowser, QLineEdit, QComboBox {
    color: #f1f5f9;
    background-color: #202938;
    selection-color: #ffffff;
    selection-background-color: #2563eb;
    border: 1px solid #3b4658;
    border-radius: 6px;
}
QListWidget, QTreeWidget {
    padding: 5px;
}
QTreeWidget::item {
    padding: 4px;
}
QHeaderView::section {
    color: #e2e8f0;
    background-color: #293548;
    border: 0;
    border-right: 1px solid #3b4658;
    padding: 6px;
}
QComboBox {
    padding: 5px 8px;
}
QComboBox QAbstractItemView {
    color: #f1f5f9;
    background-color: #202938;
    selection-color: #ffffff;
    selection-background-color: #2563eb;
}
QPushButton {
    color: #f1f5f9;
    background-color: #202938;
    border: 1px solid #526075;
    border-radius: 6px;
    padding: 7px 12px;
}
QPushButton:hover {
    background-color: #344156;
}
QPushButton:pressed {
    background-color: #3b4960;
}
QPushButton:disabled {
    color: #aab4c2;
    background-color: #293344;
    border-color: #3b4658;
}
QScrollArea {
    background-color: #151a23;
    border: 0;
}
QStatusBar {
    color: #cbd5e1;
    background-color: #151a23;
}
QMenu {
    color: #f1f5f9;
    background-color: #202938;
    border: 1px solid #3b4658;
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


def apply_theme(application: QApplication, dark_mode: bool = False) -> None:
    application.setStyle("Fusion")
    palette = QPalette()
    colors = {
        "window": "#151a23" if dark_mode else "#f4f6fa",
        "window_text": "#f1f5f9" if dark_mode else "#202b3c",
        "base": "#202938" if dark_mode else "#ffffff",
        "alternate": "#293548" if dark_mode else "#f1f4f8",
        "button": "#202938" if dark_mode else "#ffffff",
        "highlight": "#2563eb",
        "tooltip_base": "#fffbe6",
        "tooltip_text": "#202b3c",
        "placeholder": "#aab4c2" if dark_mode else "#667085",
        "disabled": "#aab4c2" if dark_mode else "#526174",
        "mid": "#64748b" if dark_mode else "#cbd4e1",
    }
    for role, color in (
        (QPalette.ColorRole.Window, colors["window"]),
        (QPalette.ColorRole.WindowText, colors["window_text"]),
        (QPalette.ColorRole.Base, colors["base"]),
        (QPalette.ColorRole.AlternateBase, colors["alternate"]),
        (QPalette.ColorRole.Text, colors["window_text"]),
        (QPalette.ColorRole.Button, colors["button"]),
        (QPalette.ColorRole.ButtonText, colors["window_text"]),
        (QPalette.ColorRole.Highlight, colors["highlight"]),
        (QPalette.ColorRole.HighlightedText, "#ffffff"),
        (QPalette.ColorRole.PlaceholderText, colors["placeholder"]),
        (QPalette.ColorRole.ToolTipBase, colors["tooltip_base"]),
        (QPalette.ColorRole.ToolTipText, colors["tooltip_text"]),
        (QPalette.ColorRole.Mid, colors["mid"]),
    ):
        palette.setColor(role, QColor(color))
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.Text,
        QColor(colors["disabled"]),
    )
    palette.setColor(
        QPalette.ColorGroup.Disabled,
        QPalette.ColorRole.ButtonText,
        QColor(colors["disabled"]),
    )
    application.setPalette(palette)
    application.setStyleSheet(_DARK_STYLESHEET if dark_mode else _LIGHT_STYLESHEET)


def apply_light_theme(application: QApplication) -> None:
    apply_theme(application)

import sys

from PySide6.QtWidgets import QApplication

from .ui.main_window import MainWindow
from .ui.theme import apply_light_theme


def main() -> int:
    app = QApplication(sys.argv)
    apply_light_theme(app)
    window = MainWindow()
    window.show()
    return app.exec()

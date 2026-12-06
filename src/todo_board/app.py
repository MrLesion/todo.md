import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    application_root = Path(
        getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])
    )
    app.setWindowIcon(QIcon(str(application_root / "assets" / "icon.ico")))
    window = MainWindow()
    window.show()
    return app.exec()

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from todo_board.window import MainWindow
from PySide6.QtWidgets import QApplication, QLabel


def test_main_window_has_initial_workspace_prompt() -> None:
    app = QApplication.instance() or QApplication([])
    window = MainWindow()

    assert window.windowTitle() == "Markdown Task Board"
    prompt = window.findChild(QLabel)
    assert prompt is not None
    assert "workspace" in prompt.text().lower()

    window.close()
    app.quit()

from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QSettings

from todo_board.preferences import Preferences


def test_dark_mode_preference_persists_between_instances(monkeypatch) -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        settings_path = Path(directory) / "preferences.ini"
        monkeypatch.setattr(
            "todo_board.preferences.QSettings",
            lambda *_args: QSettings(str(settings_path), QSettings.Format.IniFormat),
        )

        Preferences().set_dark_mode(True)

        assert Preferences().dark_mode()

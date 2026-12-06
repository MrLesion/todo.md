from PySide6.QtCore import QSettings


class Preferences:
    def __init__(self) -> None:
        self._settings = QSettings("MarkdownTaskWorkspace", "MarkdownTaskBoard")

    def last_workspace(self) -> str:
        return str(self._settings.value("last_workspace", ""))

    def set_last_workspace(self, path: str) -> None:
        self._settings.setValue("last_workspace", path)

    def dark_mode(self) -> bool:
        return self._settings.value("dark_mode", False, type=bool)

    def set_dark_mode(self, enabled: bool) -> None:
        self._settings.setValue("dark_mode", enabled)

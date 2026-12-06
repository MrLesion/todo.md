import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import quote

from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QPalette, QTextDocument
from PySide6.QtWidgets import QApplication, QDialog, QPushButton

from todo_board.markdown_io import new_id
from todo_board.models import (
    CategoryType,
    IdeaItem,
    Priority,
    WorkflowItem,
    WorkflowStatus,
)
from todo_board.ui.dialogs import ItemDialog, TrashDialog
from todo_board.ui.item_preview import ItemPreviewDialog
from todo_board.ui.main_window import MainWindow
from todo_board.workspace import Workspace


class _DropPosition:
    def __init__(self, point: QPoint) -> None:
        self._point = point

    def toPoint(self) -> QPoint:
        return self._point


class _DropEvent:
    def __init__(self, source, point: QPoint = QPoint()) -> None:
        self._source = source
        self._point = point
        self.accepted = False

    def source(self):
        return self._source

    def position(self) -> _DropPosition:
        return _DropPosition(self._point)

    def acceptProposedAction(self) -> None:
        self.accepted = True

    def ignore(self) -> None:
        self.accepted = False


class MemoryPreferences:
    def __init__(self) -> None:
        self.path = ""
        self.is_dark_mode = False

    def last_workspace(self) -> str:
        return self.path

    def set_last_workspace(self, path: str) -> None:
        self.path = path

    def dark_mode(self) -> bool:
        return self.is_dark_mode

    def set_dark_mode(self, enabled: bool) -> None:
        self.is_dark_mode = enabled


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def test_application_uses_readable_light_palette_for_native_widgets() -> None:
    app = _app()
    window = MainWindow(preferences=MemoryPreferences())

    assert app.palette().color(QPalette.ColorRole.WindowText).name() == "#202b3c"
    assert app.palette().color(QPalette.ColorRole.Base).name() == "#ffffff"
    assert window.category_list.palette().color(QPalette.ColorRole.Text).name() == "#202b3c"
    assert window.workflow_board.list_view.palette().color(
        QPalette.ColorRole.Base
    ).name() == "#ffffff"
    assert "QHeaderView::section" in app.styleSheet()
    window.close()


def _contrast_ratio(foreground: str, background: str) -> float:
    def luminance(color: str) -> float:
        channels = [int(color[index:index + 2], 16) / 255 for index in (1, 3, 5)]
        linear = [
            channel / 12.92
            if channel <= 0.04045
            else ((channel + 0.055) / 1.055) ** 2.4
            for channel in channels
        ]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    lighter, darker = sorted(
        (luminance(foreground), luminance(background)),
        reverse=True,
    )
    return (lighter + 0.05) / (darker + 0.05)


def test_dark_mode_toggle_updates_palette_and_preferences_with_accessible_contrast() -> None:
    app = _app()
    preferences = MemoryPreferences()
    window = MainWindow(preferences=preferences)

    for enabled, window_color, base_color, text_color in (
        (True, "#151a23", "#202938", "#f1f5f9"),
        (False, "#f4f6fa", "#ffffff", "#202b3c"),
    ):
        window.dark_mode_action.setChecked(enabled)
        assert preferences.dark_mode() is enabled
        palette = app.palette()
        assert palette.color(QPalette.ColorRole.Window).name() == window_color
        assert palette.color(QPalette.ColorRole.Base).name() == base_color
        assert palette.color(QPalette.ColorRole.Text).name() == text_color
        assert _contrast_ratio(text_color, base_color) >= 4.5
        assert _contrast_ratio(text_color, window_color) >= 4.5

    assert _contrast_ratio("#667085", "#ffffff") >= 4.5
    assert _contrast_ratio("#526174", "#eef1f5") >= 4.5
    assert _contrast_ratio("#aab4c2", "#202938") >= 4.5
    assert _contrast_ratio("#93c5fd", "#202938") >= 4.5
    assert _contrast_ratio("#1d4ed8", "#ffffff") >= 4.5
    window.close()


def test_item_preview_colors_follow_the_active_theme() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        item = WorkflowItem(
            new_id(),
            "Theme preview",
            "Preview body text",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        window = MainWindow(workspace, MemoryPreferences())
        window.dark_mode_action.setChecked(True)
        preview = ItemPreviewDialog(workspace, category.id, item)
        dark_html = preview.markdown_view.toHtml()
        assert "#f1f5f9" in dark_html
        assert "#202938" in dark_html

        window.dark_mode_action.setChecked(False)
        light_html = preview.markdown_view.toHtml()
        assert "#202b3c" in light_html
        assert "#ffffff" in light_html
        preview.close()
        window.close()
    app.processEvents()


def test_category_selection_and_workflow_item_edit() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        item = WorkflowItem(
            new_id(),
            "Search page",
            "Build search",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        workspace.create_item(category.id, item)
        window = MainWindow(workspace, MemoryPreferences())

        window.select_category(category.id)
        assert window.current_category.category.id == category.id
        assert window.workflow_board.item_ids("list") == {item.id}

        dialog = ItemDialog(CategoryType.WORKFLOW, item, window)
        dialog.title_edit.setText("Search page polish")
        dialog.people_edit.setPlainText("Ada\nLin")
        dialog.notes_edit.setPlainText("Check keyboard access")
        dialog.devops_edit.setText("DEV-104")
        assert window.save_item(dialog.build_item())

        reopened_workspace = Workspace.open(root)
        saved = next(
            saved_item
            for entry in reopened_workspace.refresh().categories
            if entry.category.id == category.id
            for saved_item in entry.items
        )
        assert isinstance(saved, WorkflowItem)
        assert saved.title == "Search page polish"
        assert saved.people == ("Ada", "Lin")
        assert saved.notes == "Check keyboard access"
        assert saved.devops_task_id == "DEV-104"
        window.close()
    app.processEvents()


def test_workflow_list_and_kanban_share_items_and_support_priority_grouping() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        items = (
            WorkflowItem(
                new_id(),
                "Search",
                "Build search",
                WorkflowStatus.IN_PROGRESS,
                Priority.HIGH,
            ),
            WorkflowItem(
                new_id(),
                "Filters",
                "Add filters",
                WorkflowStatus.NOT_STARTED,
                Priority.LOW,
            ),
        )
        for item in items:
            workspace.create_item(category.id, item)
        window = MainWindow(workspace, MemoryPreferences())
        window.select_category(category.id)
        board = window.workflow_board

        assert board.item_ids("list") == {item.id for item in items}
        assert set(board.column_lists) == {status.value for status in WorkflowStatus}
        window.view_mode_combo.setCurrentIndex(1)
        assert board.item_ids("kanban") == {item.id for item in items}
        assert board.column_lists[WorkflowStatus.IN_PROGRESS.value].count() == 1

        window.group_by_combo.setCurrentIndex(1)
        assert set(board.column_lists) == {priority.value for priority in Priority}
        assert board.column_lists[Priority.HIGH.value].count() == 1
        assert board.item_ids("list") == {item.id for item in items}
        window.close()
    app.processEvents()


def test_dragging_in_list_and_kanban_persists_status_and_priority() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        item = WorkflowItem(
            new_id(),
            "Search",
            "Build search",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        workspace.create_item(category.id, item)
        window = MainWindow(workspace, MemoryPreferences())
        window.select_category(category.id)
        window.show()
        app.processEvents()
        board = window.workflow_board

        source_row = board.list_view.topLevelItem(0).child(0)
        target_group = next(
            board.list_view.topLevelItem(index)
            for index in range(board.list_view.topLevelItemCount())
            if board.list_view.topLevelItem(index).data(
                0, Qt.ItemDataRole.UserRole
            ) == WorkflowStatus.IN_PROGRESS.value
        )
        board.list_view.setCurrentItem(source_row)
        list_drop = _DropEvent(
            board.list_view,
            board.list_view.visualItemRect(target_group).center(),
        )
        board.list_view.dropEvent(list_drop)
        assert list_drop.accepted

        window.group_by_combo.setCurrentIndex(1)
        source_row = next(
            board.list_view.topLevelItem(index).child(0)
            for index in range(board.list_view.topLevelItemCount())
            if board.list_view.topLevelItem(index).childCount()
        )
        target_group = next(
            board.list_view.topLevelItem(index)
            for index in range(board.list_view.topLevelItemCount())
            if board.list_view.topLevelItem(index).data(
                0, Qt.ItemDataRole.UserRole
            ) == Priority.HIGH.value
        )
        board.list_view.setCurrentItem(source_row)
        priority_drop = _DropEvent(
            board.list_view,
            board.list_view.visualItemRect(target_group).center(),
        )
        board.list_view.dropEvent(priority_drop)
        assert priority_drop.accepted

        window.group_by_combo.setCurrentIndex(0)
        window.view_mode_combo.setCurrentIndex(1)
        app.processEvents()
        source_cards = board.column_lists[WorkflowStatus.IN_PROGRESS.value]
        source_cards.setCurrentRow(0)
        status_cards = board.column_lists[WorkflowStatus.IN_TEST.value]
        kanban_status_drop = _DropEvent(source_cards)
        status_cards.dropEvent(kanban_status_drop)
        assert kanban_status_drop.accepted

        window.group_by_combo.setCurrentIndex(1)
        app.processEvents()
        source_cards = board.column_lists[Priority.HIGH.value]
        source_cards.setCurrentRow(0)
        priority_cards = board.column_lists[Priority.LOW.value]
        kanban_priority_drop = _DropEvent(source_cards)
        priority_cards.dropEvent(kanban_priority_drop)
        assert kanban_priority_drop.accepted

        persisted = next(
            saved
            for contents in workspace.refresh().categories
            if contents.category.id == category.id
            for saved in contents.items
        )
        assert isinstance(persisted, WorkflowItem)
        assert persisted.status is WorkflowStatus.IN_TEST
        assert persisted.priority is Priority.LOW
        window.close()
    app.processEvents()


def test_usage_guide_uses_the_visible_workflow_controls() -> None:
    app = _app()
    window = MainWindow(preferences=MemoryPreferences())
    guide = (
        Path(__file__).parents[1] / "docs" / "using-task-board.md"
    ).read_text(encoding="utf-8")

    assert [window.view_mode_combo.itemText(i) for i in range(
        window.view_mode_combo.count()
    )] == ["List", "Kanban"]
    assert [window.group_by_combo.itemText(i) for i in range(
        window.group_by_combo.count()
    )] == ["Group by status", "Group by priority"]
    assert "drag an item row" in guide
    assert "drag its card" in guide
    window.close()
    app.processEvents()


def test_idea_item_editor_persists_content_and_links() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.IDEAS
        )
        item = IdeaItem(new_id(), "Onboarding", "A guided first run")
        workspace.create_item(category.id, item)
        window = MainWindow(workspace, MemoryPreferences())
        window.select_category(category.id)

        dialog = ItemDialog(CategoryType.IDEAS, item, window)
        dialog.title_edit.setText("Guided onboarding")
        dialog.links_edit.setPlainText("https://example.invalid/flow")
        dialog.content_edit.setPlainText("Start with a short checklist.")
        assert window.save_item(dialog.build_item())

        loaded = next(
            entry
            for contents in workspace.refresh().categories
            if contents.category.id == category.id
            for entry in contents.items
        )
        assert isinstance(loaded, IdeaItem)
        assert loaded.title == "Guided onboarding"
        assert loaded.links == ("https://example.invalid/flow",)
        assert loaded.content == "Start with a short checklist."
        window.close()
    app.processEvents()


def test_item_preview_shows_markdown_metadata_and_edit_mode() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        item = WorkflowItem(
            new_id(),
            "Search improvements",
            "**Ship** the new search.",
            WorkflowStatus.IN_PROGRESS,
            Priority.HIGH,
            links=("https://example.invalid/search",),
            people=("Ada", "Lin"),
            notes="Check keyboard navigation.",
        )
        workspace.create_item(category.id, item)
        preview = ItemPreviewDialog(workspace, category.id, item)

        rendered = preview.markdown_view.toHtml()
        assert preview.windowTitle() == "Search improvements"
        assert "In progress" in rendered
        assert "High priority" in rendered
        assert "Ada" in rendered and "Lin" in rendered
        assert "https://example.invalid/search" in rendered
        assert "Ship" in rendered
        assert "**Ship**" not in preview.markdown_view.toPlainText()
        assert "Check keyboard navigation." in rendered

        preview.edit_button.click()
        assert preview.result() == QDialog.DialogCode.Accepted
        preview.close()
    app.processEvents()


def test_idea_preview_renders_markdown_images_and_opens_preview_action() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        base = Path(directory)
        root = base / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.IDEAS
        )
        item = IdeaItem(new_id(), "Onboarding concept", "A walkthrough.")
        workspace.create_item(category.id, item)
        image = base / "screen.png"
        image.write_bytes(
            bytes.fromhex(
                "89504e470d0a1a0a0000000d494844520000000100000001"
                "08060000001f15c4890000000b49444154789c636000020000"
                "050001a5f645400000000049454e44ae426082"
            )
        )
        html_file = base / "prototype.html"
        html_file.write_text("<h1>Prototype</h1>", encoding="utf-8")
        item = workspace.add_idea_asset(category.id, item.id, image)
        item = workspace.add_idea_asset(category.id, item.id, html_file)
        item = IdeaItem(
            item.id,
            item.title,
            item.description,
            links=("https://example.invalid/flow",),
            assets=item.assets,
            content="## First step\n\nShow a simple checklist.",
        )
        workspace.update_item(category.id, item)
        preview = ItemPreviewDialog(workspace, category.id, item)
        requested: list[str] = []
        preview.preview_requested.connect(requested.append)

        rendered = preview.markdown_view.toHtml()
        assert "https://example.invalid/flow" in rendered
        assert "Show a simple checklist." in rendered
        assert "screen.png" in rendered
        image_reference = QUrl(
            f"workspace-asset://{item.id}/{quote(item.assets[0], safe='/')}"
        )
        assert bytes(
            preview.markdown_view.loadResource(
                QTextDocument.ResourceType.ImageResource,
                image_reference,
            )
        ) == image.read_bytes()
        assert not preview.asset_actions.isHidden()
        html_button = preview.asset_actions_layout.itemAt(1).widget()
        assert isinstance(html_button, QPushButton)
        html_button.click()

        assert requested == [item.assets[1]]
        preview.close()
    app.processEvents()


def test_trash_dialog_restores_selected_workspace_item() -> None:
    app = _app()
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        item = WorkflowItem(
            new_id(),
            "Restore me",
            "",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        workspace.create_item(category.id, item)
        workspace.delete_item(category.id, item.id)
        dialog = TrashDialog(workspace)
        dialog.entry_list.setCurrentRow(0)

        dialog.restore_button.click()

        assert dialog.entry_list.count() == 0
        assert any(
            candidate.id == item.id
            for contents in workspace.refresh().categories
            for candidate in contents.items
        )
        assert workspace.list_trash() == ()
        dialog.close()
    app.processEvents()

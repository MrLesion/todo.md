from pathlib import Path
from dataclasses import replace

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QStackedWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ..markdown_io import WorkspaceFormatError
from ..models import (
    CategoryType,
    IdeaItem,
    Priority,
    WorkflowItem,
    WorkflowStatus,
)
from ..preferences import Preferences
from ..workspace import CategoryContents, Workspace, WorkspaceError, WorkspaceItem
from .dialogs import CategoryDialog, ItemDialog, TrashDialog
from .item_preview import ItemPreviewDialog
from .preview import HtmlPreviewDialog
from .theme import apply_theme
from .workflow_board import WorkflowBoardWidget


class MainWindow(QMainWindow):
    def __init__(
        self,
        workspace: Workspace | None = None,
        preferences: Preferences | None = None,
    ) -> None:
        super().__init__()
        self.preferences = preferences or Preferences()
        application = QApplication.instance()
        if application is not None:
            apply_theme(application, self.preferences.dark_mode())
        self.setWindowTitle("Markdown Task Board")
        self.resize(1180, 760)
        self.workspace: Workspace | None = None
        self.current_category: CategoryContents | None = None
        self._categories: dict[str, CategoryContents] = {}
        self._build_ui()
        if workspace is not None:
            self.set_workspace(workspace)

    def set_workspace(self, workspace: Workspace) -> None:
        self.workspace = workspace
        self.preferences.set_last_workspace(str(workspace.root))
        self.refresh_workspace()

    def open_workspace(self, path: Path) -> bool:
        try:
            workspace = Workspace.open(path)
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not open workspace", str(error))
            return False
        self.set_workspace(workspace)
        return True

    def refresh_workspace(self, selected_category_id: str | None = None) -> None:
        if self.workspace is None:
            return
        snapshot = self.workspace.refresh()
        self._categories = {
            entry.category.id: entry for entry in snapshot.categories
        }

        self.category_list.blockSignals(True)
        self.category_list.clear()
        for entry in snapshot.categories:
            row = QListWidgetItem(entry.category.title)
            row.setData(Qt.ItemDataRole.UserRole, entry.category.id)
            row.setToolTip(entry.category.description)
            self.category_list.addItem(row)
        self.category_list.blockSignals(False)

        if snapshot.categories:
            row = next(
                (
                    index
                    for index in range(self.category_list.count())
                    if self.category_list.item(index).data(Qt.ItemDataRole.UserRole)
                    == selected_category_id
                ),
                0,
            )
            self.category_list.setCurrentRow(row)
        else:
            self.current_category = None
            self._render_items()

        if snapshot.issues:
            issue = snapshot.issues[0]
            self.statusBar().showMessage(
                f"{len(snapshot.issues)} workspace issue(s): {issue.path} - {issue.message}",
                15000,
            )
        else:
            self.statusBar().clearMessage()

    def select_category(self, category_id: str) -> None:
        for index in range(self.category_list.count()):
            row = self.category_list.item(index)
            if row.data(Qt.ItemDataRole.UserRole) == category_id:
                self.category_list.setCurrentRow(index)
                return

    def save_item(self, item: WorkspaceItem) -> bool:
        if self.workspace is None or self.current_category is None:
            return False
        existing_ids = {current.id for current in self.current_category.items}
        try:
            if item.id in existing_ids:
                self.workspace.update_item(self.current_category.category.id, item)
            else:
                self.workspace.create_item(self.current_category.category.id, item)
        except (OSError, WorkspaceError, WorkspaceFormatError) as error:
            QMessageBox.critical(self, "Could not save item", str(error))
            return False
        self.refresh_workspace(self.current_category.category.id)
        return True

    def _build_ui(self) -> None:
        toolbar = self.addToolBar("Workspace")
        toolbar.setMovable(False)
        open_action = toolbar.addAction("Open workspace")
        open_action.triggered.connect(self._choose_workspace)
        refresh_action = toolbar.addAction("Refresh")
        refresh_action.triggered.connect(lambda: self.refresh_workspace(
            self.current_category.category.id if self.current_category else None
        ))
        trash_action = toolbar.addAction("Trash")
        trash_action.triggered.connect(self._open_trash)
        spacer = QWidget()
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        toolbar.addWidget(spacer)
        self.appearance_button = QToolButton()
        self.appearance_button.setText("Appearance")
        self.appearance_button.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )
        self.appearance_menu = QMenu(self.appearance_button)
        self.appearance_button.setMenu(self.appearance_menu)
        self.dark_mode_action = self.appearance_menu.addAction("Dark mode")
        self.dark_mode_action.setCheckable(True)
        self.dark_mode_action.setChecked(self.preferences.dark_mode())
        self.dark_mode_action.toggled.connect(self._set_dark_mode)
        toolbar.addWidget(self.appearance_button)

        splitter = QSplitter()
        sidebar = QWidget()
        sidebar.setMinimumWidth(240)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_heading = QLabel("Categories")
        sidebar_heading.setStyleSheet("font-size: 18px; font-weight: 600;")
        sidebar_layout.addWidget(sidebar_heading)
        self.category_list = QListWidget()
        self.category_list.currentRowChanged.connect(self._category_row_changed)
        sidebar_layout.addWidget(self.category_list)

        category_buttons = QHBoxLayout()
        self.add_category_button = QPushButton("New category")
        self.add_category_button.clicked.connect(self._create_category)
        self.edit_category_button = QPushButton("Edit")
        self.edit_category_button.clicked.connect(self._edit_category)
        self.delete_category_button = QPushButton("Delete")
        self.delete_category_button.clicked.connect(self._delete_category)
        category_buttons.addWidget(self.add_category_button)
        category_buttons.addWidget(self.edit_category_button)
        category_buttons.addWidget(self.delete_category_button)
        sidebar_layout.addLayout(category_buttons)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        header = QHBoxLayout()
        self.category_title = QLabel("Choose or open a workspace")
        self.category_title.setStyleSheet("font-size: 22px; font-weight: 600;")
        header.addWidget(self.category_title)
        header.addStretch()
        self.add_item_button = QPushButton("New item")
        self.add_item_button.clicked.connect(self._create_item)
        header.addWidget(self.add_item_button)
        self.delete_item_button = QPushButton("Move to Trash")
        self.delete_item_button.clicked.connect(self._delete_selected_item)
        header.addWidget(self.delete_item_button)
        self.preview_button = QPushButton("Preview HTML")
        self.preview_button.clicked.connect(self._preview_selected_idea)
        header.addWidget(self.preview_button)
        content_layout.addLayout(header)

        self.category_description = QLabel("Markdown files remain in your selected folder.")
        self.category_description.setWordWrap(True)
        self.category_description.setStyleSheet("padding-bottom: 8px;")
        content_layout.addWidget(self.category_description)

        self.view_mode_combo = QComboBox()
        self.view_mode_combo.addItem("List", "list")
        self.view_mode_combo.addItem("Kanban", "kanban")
        self.view_mode_combo.currentIndexChanged.connect(self._view_mode_changed)
        header.insertWidget(header.count() - 1, self.view_mode_combo)
        self.group_by_combo = QComboBox()
        self.group_by_combo.addItem("Group by status", "status")
        self.group_by_combo.addItem("Group by priority", "priority")
        self.group_by_combo.currentIndexChanged.connect(self._grouping_changed)
        header.insertWidget(header.count() - 1, self.group_by_combo)

        self.items_stack = QStackedWidget()
        self.workflow_board = WorkflowBoardWidget()
        self.workflow_board.item_activated.connect(self._edit_item_by_id)
        self.workflow_board.item_drop_requested.connect(self._move_workflow_item)
        self.items_stack.addWidget(self.workflow_board)
        self.item_list = QListWidget()
        self.item_list.itemDoubleClicked.connect(self._edit_selected_item)
        self.item_list.currentRowChanged.connect(
            lambda _row: self._update_preview_button()
        )
        self.items_stack.addWidget(self.item_list)
        self.empty_view = QLabel("Select a category to see its items.")
        self.empty_view.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.items_stack.addWidget(self.empty_view)
        content_layout.addWidget(self.items_stack)

        splitter.addWidget(sidebar)
        splitter.addWidget(content)
        splitter.setStretchFactor(1, 1)
        central = QWidget()
        central_layout = QVBoxLayout(central)
        central_layout.addWidget(splitter)
        self.setCentralWidget(central)
        self.add_category_button.setEnabled(False)
        self.edit_category_button.setEnabled(False)
        self.delete_category_button.setEnabled(False)
        self.add_item_button.setEnabled(False)
        self.delete_item_button.setEnabled(False)
        self.preview_button.setEnabled(False)
        self.preview_button.hide()
        self.view_mode_combo.hide()
        self.group_by_combo.hide()

    def _set_dark_mode(self, enabled: bool) -> None:
        self.preferences.set_dark_mode(enabled)
        application = QApplication.instance()
        if application is not None:
            apply_theme(application, enabled)

    def _choose_workspace(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self,
            "Select Markdown workspace",
            self.preferences.last_workspace(),
        )
        if path:
            self.open_workspace(Path(path))

    def _category_row_changed(self, row_index: int) -> None:
        if row_index < 0:
            self.current_category = None
            self._render_items()
            return
        row = self.category_list.item(row_index)
        category_id = row.data(Qt.ItemDataRole.UserRole)
        self.current_category = self._categories.get(category_id)
        self._render_items()

    def _render_items(self) -> None:
        self.item_list.clear()
        has_workspace = self.workspace is not None
        has_category = self.current_category is not None
        self.add_category_button.setEnabled(has_workspace)
        self.edit_category_button.setEnabled(has_category)
        self.delete_category_button.setEnabled(has_category)
        self.add_item_button.setEnabled(has_category)
        self.delete_item_button.setEnabled(has_category)
        self.preview_button.setEnabled(False)
        self.preview_button.setVisible(
            has_category
            and self.current_category.category.type is CategoryType.IDEAS
        )

        if self.current_category is None:
            self.category_title.setText("Choose or open a workspace")
            self.category_description.setText(
                "Markdown files remain in your selected folder."
            )
            self.view_mode_combo.hide()
            self.group_by_combo.hide()
            self.items_stack.setCurrentWidget(self.empty_view)
            return

        category = self.current_category.category
        self.category_title.setText(category.title)
        self.category_description.setText(category.description)
        if category.type is CategoryType.WORKFLOW:
            self.view_mode_combo.show()
            self.group_by_combo.show()
            self.workflow_board.set_items(
                self.current_category.items,
                str(self.group_by_combo.currentData()),
            )
            self.workflow_board.set_view_mode(str(self.view_mode_combo.currentData()))
            self.items_stack.setCurrentWidget(self.workflow_board)
            return

        self.view_mode_combo.hide()
        self.group_by_combo.hide()
        for item in self.current_category.items:
            row = QListWidgetItem(item.title)
            row.setData(Qt.ItemDataRole.UserRole, item.id)
            row.setToolTip(item.description)
            self.item_list.addItem(row)
        self._update_preview_button()
        self.items_stack.setCurrentWidget(self.item_list)

    def _view_mode_changed(self, _index: int) -> None:
        if self.current_category and self.current_category.category.type is CategoryType.WORKFLOW:
            self.workflow_board.set_view_mode(str(self.view_mode_combo.currentData()))

    def _grouping_changed(self, _index: int) -> None:
        if self.current_category and self.current_category.category.type is CategoryType.WORKFLOW:
            self._render_items()

    def _move_workflow_item(self, item_id: str, target_group: str) -> None:
        if self.current_category is None:
            return
        item = next(
            (
                current
                for current in self.current_category.items
                if current.id == item_id and isinstance(current, WorkflowItem)
            ),
            None,
        )
        if item is None:
            return

        if self.workflow_board.group_by == "status":
            target_status = WorkflowStatus(target_group)
            if target_status is item.status:
                return
            updated = replace(item, status=target_status)
        else:
            target_priority = Priority(target_group)
            if target_priority is item.priority:
                return
            updated = replace(item, priority=target_priority)
        self.save_item(updated)

    def _create_category(self) -> None:
        if self.workspace is None:
            return
        dialog = CategoryDialog(parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            title, description, category_type = dialog.values()
            category = self.workspace.create_category(title, description, category_type)
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not create category", str(error))
            return
        self.refresh_workspace(category.id)

    def _edit_category(self) -> None:
        if self.workspace is None or self.current_category is None:
            return
        category = self.current_category.category
        dialog = CategoryDialog(category, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            title, description, category_type = dialog.values()
            updated = self.workspace.update_category(
                category.id,
                title,
                description,
                category_type,
            )
        except (OSError, ValueError) as error:
            QMessageBox.critical(self, "Could not update category", str(error))
            return
        self.refresh_workspace(updated.id)

    def _delete_category(self) -> None:
        if self.workspace is None or self.current_category is None:
            return
        category = self.current_category.category
        answer = QMessageBox.question(
            self,
            "Move category to Trash?",
            f"Move '{category.title}' and all its items to workspace Trash?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        try:
            self.workspace.delete_category(category.id)
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not delete category", str(error))
            return
        self.refresh_workspace()

    def _create_item(self) -> None:
        if self.current_category is None:
            return
        self._show_item_dialog(self.current_category.category.type)

    def _edit_selected_item(self, row: QListWidgetItem) -> None:
        if self.current_category is None:
            return
        item_id = row.data(Qt.ItemDataRole.UserRole)
        self._edit_item_by_id(item_id)

    def _edit_item_by_id(self, item_id: str) -> None:
        if self.workspace is None or self.current_category is None:
            return
        item = next(
            (item for item in self.current_category.items if item.id == item_id),
            None,
        )
        if item is not None:
            preview = ItemPreviewDialog(
                self.workspace,
                self.current_category.category.id,
                item,
                self,
            )
            preview.preview_requested.connect(self._open_item_html_preview)
            if preview.exec() == QDialog.DialogCode.Accepted:
                self._show_item_dialog(self.current_category.category.type, item)

    def _open_item_html_preview(self, asset: str) -> None:
        if (
            self.workspace is None
            or self.current_category is None
            or self.current_category.category.type is not CategoryType.IDEAS
        ):
            return
        item = next(
            (
                candidate
                for candidate in self.current_category.items
                if isinstance(candidate, IdeaItem)
                and asset in candidate.assets
            ),
            None,
        )
        if item is None:
            return
        HtmlPreviewDialog(
            self.workspace,
            self.current_category.category.id,
            item,
            self,
            initial_asset=asset,
        ).exec()

    def _delete_selected_item(self) -> None:
        if self.workspace is None or self.current_category is None:
            return
        if self.current_category.category.type is CategoryType.WORKFLOW:
            item_id = self.workflow_board.selected_item_id()
        else:
            row = self.item_list.currentItem()
            item_id = row.data(Qt.ItemDataRole.UserRole) if row is not None else None
        if item_id is None:
            self.statusBar().showMessage("Select an item to move to Trash.", 5000)
            return
        answer = QMessageBox.question(
            self,
            "Move item to Trash?",
            "The item and its assets can be restored from workspace Trash.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        category_id = self.current_category.category.id
        try:
            self.workspace.delete_item(category_id, item_id)
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not delete item", str(error))
            return
        self.refresh_workspace(category_id)

    def _update_preview_button(self) -> None:
        if (
            self.current_category is None
            or self.current_category.category.type is not CategoryType.IDEAS
        ):
            self.preview_button.setEnabled(False)
            return
        row = self.item_list.currentItem()
        item_id = row.data(Qt.ItemDataRole.UserRole) if row is not None else None
        selected = next(
            (
                item
                for item in self.current_category.items
                if item.id == item_id and isinstance(item, IdeaItem)
            ),
            None,
        )
        self.preview_button.setEnabled(
            selected is not None
            and any(asset.lower().endswith(".html") for asset in selected.assets)
        )

    def _preview_selected_idea(self) -> None:
        if (
            self.workspace is None
            or self.current_category is None
            or self.current_category.category.type is not CategoryType.IDEAS
        ):
            return
        row = self.item_list.currentItem()
        item_id = row.data(Qt.ItemDataRole.UserRole) if row is not None else None
        item = next(
            (
                candidate
                for candidate in self.current_category.items
                if candidate.id == item_id and isinstance(candidate, IdeaItem)
            ),
            None,
        )
        if item is None:
            return
        HtmlPreviewDialog(
            self.workspace,
            self.current_category.category.id,
            item,
            self,
        ).exec()

    def _open_trash(self) -> None:
        if self.workspace is None:
            return
        category_id = (
            self.current_category.category.id if self.current_category else None
        )
        TrashDialog(self.workspace, self).exec()
        self.refresh_workspace(category_id)

    def _show_item_dialog(
        self,
        category_type: CategoryType,
        item: WorkspaceItem | None = None,
    ) -> None:
        dialog = ItemDialog(category_type, item, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        updated = dialog.build_item()
        if not self.save_item(updated):
            return
        if isinstance(updated, IdeaItem):
            for asset_path in dialog.pending_assets:
                try:
                    updated = self.workspace.add_idea_asset(
                        self.current_category.category.id,
                        updated.id,
                        asset_path,
                    )
                except (OSError, WorkspaceError) as error:
                    QMessageBox.critical(self, "Could not add idea asset", str(error))
                    break
            self.refresh_workspace(self.current_category.category.id)

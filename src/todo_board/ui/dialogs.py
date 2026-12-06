from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..markdown_io import new_id
from ..models import (
    Category,
    CategoryType,
    IdeaItem,
    Priority,
    WorkflowItem,
    WorkflowStatus,
)
from ..workspace import Workspace, WorkspaceError, WorkspaceItem


class CategoryDialog(QDialog):
    def __init__(self, category: Category | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit category" if category else "New category")
        self.resize(480, 360)

        self.title_edit = QLineEdit(category.title if category else "")
        self.description_edit = QPlainTextEdit(category.description if category else "")
        self.type_combo = QComboBox()
        for category_type in CategoryType:
            self.type_combo.addItem(category_type.value.title(), category_type)
        if category:
            self.type_combo.setCurrentIndex(self.type_combo.findData(category.type))

        form = QFormLayout()
        form.addRow("Title", self.title_edit)
        form.addRow("Description", self.description_edit)
        form.addRow("Type", self.type_combo)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str, CategoryType]:
        category_type = CategoryType(self.type_combo.currentText().lower())
        return (
            self.title_edit.text(),
            self.description_edit.toPlainText(),
            category_type,
        )


class ItemDialog(QDialog):
    def __init__(
        self,
        category_type: CategoryType,
        item: WorkspaceItem | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.category_type = category_type
        self.item = item
        self.pending_assets: list[Path] = []
        self.setWindowTitle("Edit item" if item else "New item")
        self.resize(680, 640)

        self.title_edit = QLineEdit(item.title if item else "")
        self.description_edit = QPlainTextEdit(item.description if item else "")
        self.links_edit = QPlainTextEdit("\n".join(item.links) if item else "")
        form = QFormLayout()
        form.addRow("Title", self.title_edit)
        form.addRow("Description", self.description_edit)
        form.addRow("Links (one per line)", self.links_edit)

        if category_type is CategoryType.WORKFLOW:
            workflow_item = item if isinstance(item, WorkflowItem) else None
            self.status_combo = QComboBox()
            for status in WorkflowStatus:
                self.status_combo.addItem(status.value, status)
            self.priority_combo = QComboBox()
            for priority in Priority:
                self.priority_combo.addItem(priority.value, priority)
            if workflow_item:
                self.status_combo.setCurrentIndex(
                    self.status_combo.findData(workflow_item.status)
                )
                self.priority_combo.setCurrentIndex(
                    self.priority_combo.findData(workflow_item.priority)
                )
            self.people_edit = QPlainTextEdit(
                "\n".join(workflow_item.people) if workflow_item else ""
            )
            self.notes_edit = QPlainTextEdit(workflow_item.notes if workflow_item else "")
            self.devops_edit = QLineEdit(
                workflow_item.devops_task_id if workflow_item else ""
            )
            form.addRow("Status", self.status_combo)
            form.addRow("Priority", self.priority_combo)
            form.addRow("People (one per line)", self.people_edit)
            form.addRow("Notes", self.notes_edit)
            form.addRow("DevOps task ID", self.devops_edit)
        else:
            idea_item = item if isinstance(item, IdeaItem) else None
            self.content_edit = QPlainTextEdit(idea_item.content if idea_item else "")
            self.assets_list = QListWidget()
            if idea_item:
                self.assets_list.addItems(idea_item.assets)
            add_asset = QPushButton("Add image or HTML preview")
            add_asset.clicked.connect(self._select_assets)
            asset_widget = QWidget()
            asset_layout = QVBoxLayout(asset_widget)
            asset_layout.addWidget(self.assets_list)
            asset_layout.addWidget(add_asset)
            form.addRow("Content", self.content_edit)
            form.addRow("Assets", asset_widget)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def build_item(self) -> WorkspaceItem:
        item_id = self.item.id if self.item else new_id()
        title = self.title_edit.text()
        description = self.description_edit.toPlainText()
        links = tuple(
            line.strip()
            for line in self.links_edit.toPlainText().splitlines()
            if line.strip()
        )

        if self.category_type is CategoryType.WORKFLOW:
            return WorkflowItem(
                id=item_id,
                title=title,
                description=description,
                status=WorkflowStatus(self.status_combo.currentText()),
                priority=Priority(self.priority_combo.currentText()),
                links=links,
                people=tuple(
                    line.strip()
                    for line in self.people_edit.toPlainText().splitlines()
                    if line.strip()
                ),
                notes=self.notes_edit.toPlainText(),
                devops_task_id=self.devops_edit.text().strip(),
            )

        existing_assets = self.item.assets if isinstance(self.item, IdeaItem) else ()
        return IdeaItem(
            id=item_id,
            title=title,
            description=description,
            links=links,
            assets=existing_assets,
            content=self.content_edit.toPlainText(),
        )

    def _select_assets(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Add idea assets",
            "",
            "Images and HTML (*.bmp *.gif *.html *.jpeg *.jpg *.png *.webp)",
        )
        for path in paths:
            selected = Path(path)
            self.pending_assets.append(selected)
            self.assets_list.addItem(selected.name)


class TrashDialog(QDialog):
    def __init__(self, workspace: Workspace, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self.setWindowTitle("Workspace Trash")
        self.resize(620, 420)

        self.entry_list = QListWidget()
        self.restore_button = QPushButton("Restore")
        self.delete_button = QPushButton("Delete permanently")
        close_button = QPushButton("Close")
        self.restore_button.clicked.connect(self._restore_selected)
        self.delete_button.clicked.connect(self._delete_selected)
        close_button.clicked.connect(self.accept)

        actions = QHBoxLayout()
        actions.addWidget(self.restore_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()
        actions.addWidget(close_button)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Deleted content remains here until permanently removed."))
        layout.addWidget(self.entry_list)
        layout.addLayout(actions)
        self._refresh_entries()

    def _refresh_entries(self) -> None:
        try:
            entries = self.workspace.list_trash()
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not read Trash", str(error))
            entries = ()
        self.entry_list.clear()
        for entry in entries:
            row = QListWidgetItem(
                f"{entry.label} ({entry.kind})  |  {entry.deleted_at}"
            )
            row.setData(Qt.ItemDataRole.UserRole, entry.id)
            self.entry_list.addItem(row)
        enabled = bool(entries)
        self.restore_button.setEnabled(enabled)
        self.delete_button.setEnabled(enabled)

    def _restore_selected(self) -> None:
        entry_id = self._selected_entry_id()
        if entry_id is None:
            return
        try:
            self.workspace.restore_trash(entry_id)
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not restore content", str(error))
            return
        self._refresh_entries()

    def _delete_selected(self) -> None:
        entry_id = self._selected_entry_id()
        if entry_id is None:
            return
        answer = QMessageBox.question(
            self,
            "Delete permanently?",
            "This permanently removes the selected content and its assets.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is not QMessageBox.StandardButton.Yes:
            return
        try:
            self.workspace.permanently_delete_trash(entry_id)
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not delete content", str(error))
            return
        self._refresh_entries()

    def _selected_entry_id(self) -> str | None:
        row = self.entry_list.currentItem()
        return row.data(Qt.ItemDataRole.UserRole) if row is not None else None

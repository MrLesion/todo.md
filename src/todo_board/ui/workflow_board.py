from collections.abc import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QStackedWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import Priority, WorkflowItem, WorkflowStatus
from ..workspace import WorkspaceItem


class DropTreeWidget(QTreeWidget):
    item_dropped = Signal(str, str)

    def __init__(self) -> None:
        super().__init__()
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    def dropEvent(self, event: QDropEvent) -> None:
        target = self.itemAt(event.position().toPoint())
        if target is None:
            event.ignore()
            return
        group = target.parent() or target
        target_group = group.data(0, Qt.ItemDataRole.UserRole)
        source_item = _source_item(event.source())
        if not target_group or source_item is None:
            event.ignore()
            return
        if isinstance(event.source(), QTreeWidget):
            item_id = source_item.data(0, Qt.ItemDataRole.UserRole)
        else:
            item_id = source_item.data(Qt.ItemDataRole.UserRole)
        if item_id:
            self.item_dropped.emit(str(item_id), str(target_group))
            event.acceptProposedAction()
        else:
            event.ignore()


class DropListWidget(QListWidget):
    item_dropped = Signal(str, str)

    def __init__(self, group_value: str) -> None:
        super().__init__()
        self.group_value = group_value
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)

    def dropEvent(self, event: QDropEvent) -> None:
        source_item = _source_item(event.source())
        if source_item is None:
            event.ignore()
            return
        item_id = source_item.data(Qt.ItemDataRole.UserRole)
        if item_id:
            self.item_dropped.emit(str(item_id), self.group_value)
            event.acceptProposedAction()
        else:
            event.ignore()


def _source_item(source) -> QTreeWidgetItem | QListWidgetItem | None:
    if isinstance(source, QTreeWidget):
        return source.currentItem()
    if isinstance(source, QListWidget):
        return source.currentItem()
    return None


class WorkflowBoardWidget(QWidget):
    item_activated = Signal(str)
    item_drop_requested = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.view_mode = "list"
        self.group_by = "status"
        self._items: tuple[WorkflowItem, ...] = ()
        self.column_lists: dict[str, QListWidget] = {}

        self.list_view = DropTreeWidget()
        self.list_view.setHeaderLabels(["Item", "Status", "Priority"])
        self.list_view.setRootIsDecorated(True)
        self.list_view.setAlternatingRowColors(True)
        self.list_view.itemDoubleClicked.connect(self._activate_tree_item)
        self.list_view.item_dropped.connect(self.item_drop_requested)

        self.kanban_scroll = QScrollArea()
        self.kanban_scroll.setWidgetResizable(True)
        self.kanban_content = QWidget()
        self.kanban_layout = QHBoxLayout(self.kanban_content)
        self.kanban_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.kanban_scroll.setWidget(self.kanban_content)

        self.views = QStackedWidget()
        self.views.addWidget(self.list_view)
        self.views.addWidget(self.kanban_scroll)
        layout = QVBoxLayout(self)
        layout.addWidget(self.views)

    def set_items(self, items: Sequence[WorkspaceItem], group_by: str) -> None:
        self._items = tuple(item for item in items if isinstance(item, WorkflowItem))
        self.group_by = group_by if group_by in {"status", "priority"} else "status"
        self._render_list()
        self._render_kanban()

    def set_view_mode(self, view_mode: str) -> None:
        self.view_mode = view_mode if view_mode in {"list", "kanban"} else "list"
        self.views.setCurrentWidget(
            self.list_view if self.view_mode == "list" else self.kanban_scroll
        )

    def item_ids(self, view_mode: str | None = None) -> set[str]:
        mode = view_mode or self.view_mode
        if mode == "list":
            return {
                self.list_view.topLevelItem(group_index)
                .child(item_index)
                .data(0, Qt.ItemDataRole.UserRole)
                for group_index in range(self.list_view.topLevelItemCount())
                for item_index in range(
                    self.list_view.topLevelItem(group_index).childCount()
                )
            }
        return {
            column.item(index).data(Qt.ItemDataRole.UserRole)
            for column in self.column_lists.values()
            for index in range(column.count())
        }

    def selected_item_id(self) -> str | None:
        if self.view_mode == "list":
            selected = self.list_view.currentItem()
            if selected is None or selected.parent() is None:
                return None
            return selected.data(0, Qt.ItemDataRole.UserRole)
        for column in self.column_lists.values():
            selected = column.currentItem()
            if selected is not None:
                return selected.data(Qt.ItemDataRole.UserRole)
        return None

    def _groups(self) -> tuple[WorkflowStatus | Priority, ...]:
        if self.group_by == "priority":
            return tuple(Priority)
        return tuple(WorkflowStatus)

    def _group_key(self, item: WorkflowItem) -> str:
        return item.priority.value if self.group_by == "priority" else item.status.value

    def _render_list(self) -> None:
        self.list_view.clear()
        for group in self._groups():
            members = sorted(
                (item for item in self._items if self._group_key(item) == group.value),
                key=lambda item: item.title.casefold(),
            )
            heading = QTreeWidgetItem([f"{group.value} ({len(members)})", "", ""])
            heading.setData(0, Qt.ItemDataRole.UserRole, group.value)
            heading.setFlags(
                Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsDropEnabled
            )
            self.list_view.addTopLevelItem(heading)
            for item in members:
                row = QTreeWidgetItem(
                    [item.title, item.status.value, item.priority.value]
                )
                row.setData(0, Qt.ItemDataRole.UserRole, item.id)
                row.setToolTip(0, item.description)
                row.setFlags(
                    Qt.ItemFlag.ItemIsEnabled
                    | Qt.ItemFlag.ItemIsSelectable
                    | Qt.ItemFlag.ItemIsDragEnabled
                )
                heading.addChild(row)
            heading.setExpanded(True)

    def _render_kanban(self) -> None:
        while self.kanban_layout.count():
            child = self.kanban_layout.takeAt(0)
            widget = child.widget()
            if widget is not None:
                widget.deleteLater()
        self.column_lists.clear()

        for group in self._groups():
            members = sorted(
                (item for item in self._items if self._group_key(item) == group.value),
                key=lambda item: item.title.casefold(),
            )
            column = QWidget()
            column.setMinimumWidth(245)
            column_layout = QVBoxLayout(column)
            heading = QLabel(f"{group.value}  ({len(members)})")
            heading.setStyleSheet("font-size: 15px; font-weight: 600;")
            column_layout.addWidget(heading)
            cards = DropListWidget(group.value)
            cards.setMinimumHeight(380)
            cards.itemDoubleClicked.connect(self._activate_card)
            cards.item_dropped.connect(self.item_drop_requested)
            for item in members:
                card = QListWidgetItem(
                    f"{item.title}\n{item.status.value} | {item.priority.value}"
                )
                card.setData(Qt.ItemDataRole.UserRole, item.id)
                card.setToolTip(item.description)
                cards.addItem(card)
            column_layout.addWidget(cards)
            self.kanban_layout.addWidget(column)
            self.column_lists[group.value] = cards
        self.kanban_layout.addStretch()

    def _activate_tree_item(self, item: QTreeWidgetItem, _column: int) -> None:
        item_id = item.data(0, Qt.ItemDataRole.UserRole)
        if item_id:
            self.item_activated.emit(item_id)

    def _activate_card(self, item: QListWidgetItem) -> None:
        item_id = item.data(Qt.ItemDataRole.UserRole)
        if item_id:
            self.item_activated.emit(item_id)

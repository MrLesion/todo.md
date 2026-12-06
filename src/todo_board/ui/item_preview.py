import html
from pathlib import PurePosixPath
from urllib.parse import quote, unquote

import markdown
from PySide6.QtCore import QByteArray, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ..models import IdeaItem, WorkflowItem
from ..workspace import Workspace, WorkspaceError


_IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".webp"}


class _MarkdownPreview(QTextBrowser):
    def __init__(
        self,
        workspace: Workspace,
        category_id: str,
        item_id: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self.category_id = category_id
        self.item_id = item_id
        self.setOpenLinks(False)
        self.setOpenExternalLinks(False)
        self.anchorClicked.connect(self._open_link)

    def set_markdown(self, source: str) -> None:
        body = markdown.markdown(source, extensions=["fenced_code", "tables"])
        self.document().setBaseUrl(
            QUrl(f"workspace-asset://{quote(self.item_id, safe='')}/")
        )
        self.setHtml(
            "<html><head><style>"
            "body { color: #202b3c; font-family: 'Segoe UI', sans-serif; }"
            "h2, h3 { color: #202b3c; margin-top: 20px; }"
            "p, li { line-height: 1.5; }"
            "a { color: #1d4ed8; }"
            "img { max-width: 100%; max-height: 440px; }"
            "code, pre { background: #edf1f6; border-radius: 4px; }"
            "pre { padding: 10px; white-space: pre-wrap; }"
            "hr { border: 0; border-top: 1px solid #dce2eb; }"
            ".badge { color: #1e3a8a; background: #dbeafe; "
            "border-radius: 10px; padding: 4px 9px; font-weight: 600; }"
            "</style></head><body>"
            f"{body}</body></html>"
        )

    def loadResource(self, _resource_type, name):
        resource_url = QUrl(name)
        if resource_url.scheme() != "workspace-asset":
            return QByteArray()
        relative_path = unquote(
            resource_url.path(QUrl.ComponentFormattingOption.FullyEncoded)
        ).lstrip("/")
        try:
            path = self.workspace.resolve_idea_asset(
                self.category_id,
                self.item_id,
                relative_path,
            )
        except (OSError, WorkspaceError):
            return QByteArray()
        if path.suffix.lower() not in _IMAGE_EXTENSIONS:
            return QByteArray()
        return QByteArray(path.read_bytes())

    def _open_link(self, url: QUrl) -> None:
        if url.scheme() in {"http", "https"}:
            QDesktopServices.openUrl(url)


class ItemPreviewDialog(QDialog):
    preview_requested = Signal(str)

    def __init__(
        self,
        workspace: Workspace,
        category_id: str,
        item: WorkflowItem | IdeaItem,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self.category_id = category_id
        self.item = item
        self.setWindowTitle(item.title)
        self.resize(900, 720)

        title = QLabel(item.title)
        title.setStyleSheet("font-size: 24px; font-weight: 600;")
        self.edit_button = QPushButton("Edit")
        self.edit_button.clicked.connect(self.accept)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.reject)
        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.edit_button)
        header.addWidget(close_button)

        self.markdown_view = _MarkdownPreview(
            workspace,
            category_id,
            item.id,
            self,
        )
        self.markdown_view.setStyleSheet(
            "background: white; border: 1px solid #dce2eb; "
            "border-radius: 8px; padding: 14px;"
        )
        self.asset_actions = QWidget()
        self.asset_actions_layout = QHBoxLayout(self.asset_actions)
        self.asset_actions_layout.setContentsMargins(0, 0, 0, 0)
        self.asset_actions_layout.addWidget(
            QLabel("Interactive previews:", self.asset_actions)
        )
        self.asset_actions_layout.addStretch()
        self.asset_actions.hide()
        self._populate_content()

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.asset_actions)
        layout.addWidget(self.markdown_view, 1)

    def _populate_content(self) -> None:
        if isinstance(self.item, WorkflowItem):
            parts = [
                f'<p><span class="badge">{html.escape(self.item.status.value)}</span>'
                f' &nbsp; <span class="badge">{html.escape(self.item.priority.value)} priority</span></p>'
            ]
            if self.item.people:
                people = ", ".join(html.escape(person) for person in self.item.people)
                parts.append(f"<p><strong>People:</strong> {people}</p>")
            if self.item.links:
                links = ", ".join(
                    self._link_markup(link)
                    for link in self.item.links
                )
                parts.append(f"<p><strong>Links:</strong> {links}</p>")
            if self.item.devops_task_id:
                parts.append(
                    "<p><strong>DevOps task ID:</strong> "
                    f"{html.escape(self.item.devops_task_id)}</p>"
                )
            parts.append(f"## Description\n\n{self.item.description}")
            parts.append(f"## Notes\n\n{self.item.notes}")
            if self.item.links or self.item.people or self.item.devops_task_id:
                metadata = "\n\n".join(parts[:-2])
            else:
                metadata = "\n\n".join(parts[:1])
            source = f"{metadata}\n\n{parts[-2]}\n\n{parts[-1]}"
        else:
            parts = []
            if self.item.links:
                links = ", ".join(
                    self._link_markup(link)
                    for link in self.item.links
                )
                parts.append(f"<p><strong>Links:</strong> {links}</p>")
            parts.append(f"## Description\n\n{self.item.description}")
            parts.append(f"## Content\n\n{self.item.content}")

            html_assets = [
                asset
                for asset in self.item.assets
                if PurePosixPath(asset).suffix.lower() == ".html"
            ]
            self.asset_actions.setVisible(bool(html_assets))
            for asset in self.item.assets:
                if asset.lower().endswith(".html"):
                    button = QPushButton(PurePosixPath(asset).name, self.asset_actions)
                    button.clicked.connect(
                        lambda _checked=False, path=asset:
                        self.preview_requested.emit(path)
                    )
                    self.asset_actions_layout.insertWidget(
                        self.asset_actions_layout.count() - 1,
                        button,
                    )
                elif PurePosixPath(asset).suffix.lower() in _IMAGE_EXTENSIONS:
                    parts.append(
                        f'<p><img src="{html.escape(quote(asset, safe="/"), quote=True)}" '
                        f'alt="{html.escape(PurePosixPath(asset).name, quote=True)}"></p>'
                    )
            source = "\n\n".join(parts)
        self.markdown_view.set_markdown(source)

    @staticmethod
    def _link_markup(link: str) -> str:
        escaped = html.escape(link, quote=True)
        return f'<a href="{escaped}">{html.escape(link)}</a>'

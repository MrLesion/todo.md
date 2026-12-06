import html
import re
from urllib.parse import quote, unquote

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QObject, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
    QWebEngineUrlRequestInterceptor,
    QWebEngineUrlRequestJob,
    QWebEngineUrlScheme,
    QWebEngineUrlSchemeHandler,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..models import IdeaItem
from ..workspace import IdeaPreview, Workspace, WorkspaceError


_PREVIEW_SCHEME = b"task-preview"
_CONTENT_SECURITY_POLICY = (
    "default-src 'self' data:; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' data:; "
    "img-src 'self' data:; "
    "font-src 'self' data:; "
    "media-src 'self' data:; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "frame-src 'none'; "
    "base-uri 'self'; "
    "form-action 'none'"
)

_scheme = QWebEngineUrlScheme(_PREVIEW_SCHEME)
_scheme.setSyntax(QWebEngineUrlScheme.Syntax.Host)
_scheme.setFlags(
    QWebEngineUrlScheme.Flag.SecureScheme
    | QWebEngineUrlScheme.Flag.FetchApiAllowed
)
QWebEngineUrlScheme.registerScheme(_scheme)


class _PreviewRequestInterceptor(QWebEngineUrlRequestInterceptor):
    def interceptRequest(self, info) -> None:
        if info.requestUrl().scheme() != _PREVIEW_SCHEME.decode("ascii"):
            info.block(True)


class _PreviewSchemeHandler(QWebEngineUrlSchemeHandler):
    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._preview: IdeaPreview | None = None

    def set_preview(self, preview: IdeaPreview) -> None:
        self._preview = preview

    def requestStarted(self, job: QWebEngineUrlRequestJob) -> None:
        preview = self._preview
        url = job.requestUrl()
        if preview is None or url.host() != "preview":
            job.fail(QWebEngineUrlRequestJob.Error.UrlNotFound)
            return

        resource_path = unquote(url.path()).lstrip("/")
        resource = preview.resources.get(resource_path)
        if resource is None:
            job.fail(QWebEngineUrlRequestJob.Error.UrlNotFound)
            return

        content = resource.content
        content_type = resource.content_type
        if resource_path == preview.html_asset:
            content_type = "text/html; charset=utf-8"
            content = _add_preview_policy(preview.html).encode("utf-8")

        buffer = QBuffer(job)
        buffer.setData(QByteArray(content))
        buffer.open(QIODevice.OpenModeFlag.ReadOnly)
        job.reply(QByteArray(content_type.encode("ascii")), buffer)


class _PreviewPage(QWebEnginePage):
    external_navigation_requested = Signal(QUrl)

    def acceptNavigationRequest(
        self,
        url: QUrl,
        navigation_type: QWebEnginePage.NavigationType,
        is_main_frame: bool,
    ) -> bool:
        del navigation_type
        if (
            url.scheme() == _PREVIEW_SCHEME.decode("ascii")
            and url.host() == "preview"
        ):
            return True
        if is_main_frame and url.scheme() in {"http", "https"}:
            self.external_navigation_requested.emit(url)
        return False


def _add_preview_policy(source: str) -> str:
    policy = (
        '<meta http-equiv="Content-Security-Policy" content="'
        f"{html.escape(_CONTENT_SECURITY_POLICY, quote=True)}\">"
    )
    head = re.search(r"<head(?:\s[^>]*)?>", source, flags=re.IGNORECASE)
    if head is None:
        return policy + source
    return source[:head.end()] + policy + source[head.end():]


class HtmlPreviewDialog(QDialog):
    def __init__(
        self,
        workspace: Workspace,
        category_id: str,
        item: IdeaItem,
        parent: QWidget | None = None,
        *,
        initial_asset: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.workspace = workspace
        self.category_id = category_id
        self.item = item
        self.setWindowTitle(f"HTML Preview - {item.title}")
        self.resize(960, 720)

        self.asset_combo = QComboBox()
        for asset in item.assets:
            if asset.lower().endswith(".html"):
                self.asset_combo.addItem(asset, asset)
        if initial_asset is not None:
            index = self.asset_combo.findData(initial_asset)
            if index >= 0:
                self.asset_combo.setCurrentIndex(index)
        self.asset_combo.currentIndexChanged.connect(self._load_selected_preview)

        self.status_label = QLabel(
            "JavaScript is enabled. Files and network access are restricted to this preview."
        )
        self.view = QWebEngineView()
        self.profile = QWebEngineProfile(self)
        self.interceptor = _PreviewRequestInterceptor(self)
        self.profile.setUrlRequestInterceptor(self.interceptor)
        self.scheme_handler = _PreviewSchemeHandler(self.profile)
        self.profile.installUrlSchemeHandler(_PREVIEW_SCHEME, self.scheme_handler)
        self.page = _PreviewPage(self.profile, self.view)
        self.page.external_navigation_requested.connect(
            self._confirm_external_navigation
        )
        self.view.setPage(self.page)
        self.view.loadFinished.connect(self._load_finished)

        settings = self.view.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
            False,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,
            False,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.AllowRunningInsecureContent,
            False,
        )
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, False)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows,
            False,
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard,
            False,
        )
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, False)

        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        footer = QHBoxLayout()
        footer.addWidget(self.status_label)
        footer.addStretch()
        footer.addWidget(close_button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.asset_combo)
        layout.addWidget(self.view, 1)
        layout.addLayout(footer)

        self._load_selected_preview()

    def _load_selected_preview(self, _index: int = -1) -> None:
        asset = self.asset_combo.currentData()
        if not isinstance(asset, str):
            return
        try:
            preview = self.workspace.load_idea_preview(
                self.category_id,
                self.item.id,
                asset,
            )
        except (OSError, WorkspaceError) as error:
            QMessageBox.critical(self, "Could not open HTML preview", str(error))
            return

        self.scheme_handler.set_preview(preview)
        self.status_label.setText(
            "JavaScript is enabled. Files and network access are restricted to this preview."
        )
        self.view.setUrl(
            QUrl(
                f"{_PREVIEW_SCHEME.decode('ascii')}://preview/"
                f"{quote(preview.html_asset, safe='/')}"
            )
        )

    def _load_finished(self, succeeded: bool) -> None:
        if not succeeded:
            self.status_label.setText(
                "The preview could not load a page or one of its associated assets."
            )

    def _confirm_external_navigation(self, url: QUrl) -> None:
        answer = QMessageBox.question(
            self,
            "Open external link?",
            f"Open this link in your system browser?\n{url.toDisplayString()}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer is QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(url)

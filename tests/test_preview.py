import gc
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QTWEBENGINE_DISABLE_SANDBOX", "1")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu")

from PySide6.QtCore import QEvent, QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from todo_board.markdown_io import new_id
from todo_board.models import CategoryType, IdeaItem
from todo_board.ui.preview import HtmlPreviewDialog
from todo_board.workspace import Workspace


def _app() -> QApplication:
    return QApplication.instance() or QApplication([])


def _wait_for_callback(callback) -> object:
    result: list[object] = []
    loop = QEventLoop()
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(10000)
    callback(lambda value: (result.append(value), loop.quit()))
    loop.exec()
    timer.stop()
    assert result, "The WebEngine operation did not finish in time"
    return result[0]


def test_html_preview_runs_javascript_and_limits_access_to_associated_assets() -> None:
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
        item = IdeaItem(new_id(), "Interactive preview", "A small prototype")
        workspace.create_item(category.id, item)

        source_html = Path(directory) / "preview.html"
        source_html.write_text(
            """<!doctype html>
<html><head></head><body>
<button id="action" onclick="document.body.dataset.clicked = 'yes'">Run</button>
</body></html>
""",
            encoding="utf-8",
        )
        source_asset = Path(directory) / "linked.html"
        source_asset.write_text("<p>associated asset</p>", encoding="utf-8")
        item = workspace.add_idea_asset(category.id, item.id, source_html)
        item = workspace.add_idea_asset(category.id, item.id, source_asset)
        secret = root / "private.html"
        secret.write_text("<p>outside preview assets</p>", encoding="utf-8")

        dialog = HtmlPreviewDialog(workspace, category.id, item)
        assert dialog.profile.isOffTheRecord()
        loaded = _wait_for_callback(
            lambda done: dialog.view.loadFinished.connect(done)
        )
        assert loaded is True

        file_url = json.dumps(secret.resolve().as_uri())
        script = f"""
            document.getElementById('action').click();
            Promise.all([
                fetch('linked.html').then(r => r.text()).then(t => t.includes('associated asset')).catch(() => false),
                fetch({file_url}).then(() => false).catch(() => true)
            ]).then(results => window.previewResult = JSON.stringify([
                document.body.dataset.clicked === 'yes',
                ...results
            ]));
            'started';
        """
        dialog.page.runJavaScript(script)
        result = _wait_for_callback(
            lambda done: QTimer.singleShot(
                1000,
                lambda: dialog.page.runJavaScript(
                    "window.previewResult || ''",
                    done,
                ),
            )
        )

        dialog.close()
        dialog.view.stop()
        del dialog
        gc.collect()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        gc.collect()
        _wait_for_callback(lambda done: QTimer.singleShot(500, lambda: done(True)))
        assert json.loads(result) == [True, True, True]
    app.processEvents()

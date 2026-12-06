# Markdown Task Board

A local desktop task and ideas board backed by Markdown files in a workspace folder.

## Requirements

- Python 3.12 or newer
- Windows, macOS, or Linux with a desktop environment

## Install and launch

Create a virtual environment and install the app with its development and packaging tools:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\markdown-task-board.exe
```

On macOS or Linux, use the platform's Python 3.12+ executable and launch with:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
.venv/bin/markdown-task-board
```

The first launch opens the desktop shell. Choose **Open workspace** and select an empty folder to initialize Todo and Ideas categories, or select an existing task-board workspace.

## Workspace and recovery

The selected folder is the only source of task data. Categories, items, and attachments are stored as Markdown and files under `categories/`; deletions are moved to `.trash/`. Use **Refresh** after editing workspace files externally. Open **Trash** to restore deleted content or explicitly remove it permanently. Back up the entire workspace folder, including `.trash/`, to preserve both active and recoverable content.

See [docs/workspace-format.md](docs/workspace-format.md) for the file format and [docs/using-task-board.md](docs/using-task-board.md) for the UI.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

## Build a Windows application bundle

The PyInstaller spec collects the PySide6 Qt WebEngine modules and their runtime resources:

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean MarkdownTaskBoard.spec
.\dist\MarkdownTaskBoard\MarkdownTaskBoard.exe
```

Distribute the complete `dist/MarkdownTaskBoard/` folder. Keep workspace backups separate from application updates.

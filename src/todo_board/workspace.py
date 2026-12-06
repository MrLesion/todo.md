from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import tempfile
from typing import TypeAlias
import unicodedata
import uuid
from pathlib import PurePosixPath

from .markdown_io import (
    WorkspaceFormatError,
    new_id,
    parse_category,
    parse_idea_item,
    parse_workflow_item,
    serialize_category,
    serialize_idea_item,
    serialize_workflow_item,
)
from .models import Category, CategoryType, IdeaItem, WorkflowItem


WorkspaceItem: TypeAlias = WorkflowItem | IdeaItem
_IDEA_ASSET_EXTENSIONS = {".bmp", ".gif", ".html", ".jpeg", ".jpg", ".png", ".webp"}


@dataclass(frozen=True)
class WorkspaceIssue:
    path: Path
    message: str


@dataclass(frozen=True)
class CategoryContents:
    category: Category
    path: Path
    items: tuple[WorkspaceItem, ...]


@dataclass(frozen=True)
class WorkspaceSnapshot:
    root: Path
    categories: tuple[CategoryContents, ...]
    issues: tuple[WorkspaceIssue, ...]


class WorkspaceError(ValueError):
    """Raised when a selected folder cannot be used as a workspace."""


class WorkspaceConflictError(WorkspaceError):
    """Raised when a workspace file changed since it was read."""


@dataclass(frozen=True)
class TrashEntry:
    id: str
    kind: str
    label: str
    original_paths: tuple[str, ...]
    deleted_at: str


@dataclass(frozen=True)
class PreviewResource:
    content_type: str
    content: bytes


@dataclass(frozen=True)
class IdeaPreview:
    html_asset: str
    html: str
    resources: dict[str, PreviewResource]


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.categories_path = root / "categories"
        self.trash_path = root / ".trash"
        self._snapshot: WorkspaceSnapshot | None = None
        self._observed_versions: dict[Path, str] = {}

    @classmethod
    def open(cls, root: Path) -> "Workspace":
        selected = root.expanduser().resolve()
        if not selected.exists() or not selected.is_dir():
            raise WorkspaceError(f"Workspace folder does not exist: {selected}")

        categories_path = selected / "categories"
        if categories_path.is_symlink():
            raise WorkspaceError("The categories folder cannot be a symbolic link")
        entries = list(selected.iterdir())
        if not entries:
            categories_path.mkdir()
            cls._create_default_categories(categories_path)
        elif (
            categories_path.is_dir()
            and not any(categories_path.iterdir())
            and not (selected / ".trash").exists()
        ):
            cls._create_default_categories(categories_path)
        elif not categories_path.is_dir():
            raise WorkspaceError(
                f"Folder is not an empty folder or Markdown task workspace: {selected}"
            )

        workspace = cls(selected)
        workspace.refresh()
        return workspace

    def refresh(self) -> WorkspaceSnapshot:
        categories: list[CategoryContents] = []
        issues: list[WorkspaceIssue] = []
        self._observed_versions = {}

        for folder in sorted(self.categories_path.iterdir(), key=lambda path: path.name.casefold()):
            if folder.is_symlink():
                issues.append(WorkspaceIssue(folder, "Symbolic-link categories are not supported"))
                continue
            if not folder.is_dir():
                continue

            category_file = folder / "category.md"
            try:
                category = parse_category(self._read_text(category_file))
            except FileNotFoundError:
                issues.append(WorkspaceIssue(category_file, "Category metadata file is missing"))
                continue
            except (OSError, UnicodeError, WorkspaceFormatError) as error:
                issues.append(WorkspaceIssue(category_file, str(error)))
                continue

            category_items: list[WorkspaceItem] = []
            for item_file in sorted(folder.glob("*.md"), key=lambda path: path.name.casefold()):
                if item_file.name == "category.md":
                    continue
                if item_file.is_symlink():
                    issues.append(WorkspaceIssue(item_file, "Symbolic-link items are not supported"))
                    continue
                try:
                    text = self._read_text(item_file)
                    if category.type is CategoryType.WORKFLOW:
                        item = parse_workflow_item(text)
                    else:
                        item = parse_idea_item(text)
                except (OSError, UnicodeError, WorkspaceFormatError) as error:
                    issues.append(WorkspaceIssue(item_file, str(error)))
                    continue
                category_items.append(item)

            categories.append(CategoryContents(category, folder, tuple(category_items)))

        snapshot = WorkspaceSnapshot(self.root, tuple(categories), tuple(issues))
        self._snapshot = snapshot
        return snapshot

    def create_item(self, category_id: str, item: WorkspaceItem) -> WorkspaceItem:
        category = self._category_by_id(category_id)
        self._validate_item_type(category, item)
        item_path = category.path / f"{item.id}.md"
        if item_path.exists():
            raise WorkspaceError(f"An item with ID '{item.id}' already exists")
        self._write_item(item_path, item)
        self.refresh()
        return item

    def update_item(self, category_id: str, item: WorkspaceItem) -> WorkspaceItem:
        category = self._category_by_id(category_id)
        self._validate_item_type(category, item)
        item_path = category.path / f"{item.id}.md"
        if not item_path.is_file() or item_path.is_symlink():
            raise WorkspaceError(f"Item not found: {item.id}")
        self._ensure_unchanged(item_path)
        self._write_item(item_path, item)
        self.refresh()
        return item

    def add_idea_asset(
        self,
        category_id: str,
        item_id: str,
        source_path: Path,
    ) -> IdeaItem:
        category = self._category_by_id(category_id)
        item = self._item_by_id(category, item_id)
        if not isinstance(item, IdeaItem):
            raise WorkspaceError("Assets can only be added to idea items")

        source = source_path.expanduser()
        if source.is_symlink() or not source.is_file():
            raise WorkspaceError("The selected asset must be a regular file")
        extension = source.suffix.lower()
        if extension not in _IDEA_ASSET_EXTENSIONS:
            raise WorkspaceError(f"Unsupported idea asset type: {extension or '(none)'}")
        asset_directory = category.path / "assets" / item.id
        asset_directory.mkdir(parents=True, exist_ok=True)
        destination = asset_directory / source.name
        if destination.exists():
            raise WorkspaceError(f"An asset named '{source.name}' already exists")

        shutil.copy2(source, destination)
        reference = destination.relative_to(category.path).as_posix()
        updated = replace(item, assets=(*item.assets, reference))
        try:
            self.update_item(category_id, updated)
        except (OSError, WorkspaceError):
            destination.unlink(missing_ok=True)
            raise
        return updated

    def resolve_idea_asset(
        self,
        category_id: str,
        item_id: str,
        relative_path: str,
    ) -> Path:
        category = self._category_by_id(category_id)
        item = self._item_by_id(category, item_id)
        if not isinstance(item, IdeaItem) or relative_path not in item.assets:
            raise WorkspaceError("The asset is not associated with this idea")

        reference = Path(relative_path)
        if (
            reference.is_absolute()
            or ".." in reference.parts
            or len(reference.parts) < 3
            or reference.parts[:2] != ("assets", item.id)
        ):
            raise WorkspaceError("Idea asset paths must stay inside the item's assets folder")

        asset_root = (category.path / "assets" / item.id).resolve()
        candidate = category.path / reference
        if candidate.is_symlink():
            raise WorkspaceError("Symbolic-link assets are not supported")
        try:
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(asset_root)
        except (OSError, ValueError) as error:
            raise WorkspaceError(f"Idea asset is unavailable: {relative_path}") from error
        if not resolved.is_file():
            raise WorkspaceError(f"Idea asset is unavailable: {relative_path}")
        return resolved

    def load_idea_preview(
        self,
        category_id: str,
        item_id: str,
        html_asset: str,
    ) -> IdeaPreview:
        category = self._category_by_id(category_id)
        item = self._item_by_id(category, item_id)
        if not isinstance(item, IdeaItem):
            raise WorkspaceError("HTML previews are only available for idea items")
        if (
            html_asset not in item.assets
            or Path(html_asset).suffix.lower() != ".html"
        ):
            raise WorkspaceError("The selected HTML file is not associated with this idea")

        resources: dict[str, PreviewResource] = {}
        for relative_path in item.assets:
            asset_path = self.resolve_idea_asset(
                category_id,
                item_id,
                relative_path,
            )
            content_type, _ = mimetypes.guess_type(asset_path.name)
            resources[relative_path] = PreviewResource(
                content_type or "application/octet-stream",
                asset_path.read_bytes(),
            )
        try:
            html = resources[html_asset].content.decode("utf-8")
        except UnicodeError as error:
            raise WorkspaceError("The selected HTML preview is not valid UTF-8") from error
        return IdeaPreview(html_asset, html, resources)

    def _category_by_id(self, category_id: str) -> CategoryContents:
        snapshot = self._snapshot or self.refresh()
        for category in snapshot.categories:
            if category.category.id == category_id:
                return category
        raise WorkspaceError(f"Category not found: {category_id}")

    @staticmethod
    def _item_by_id(category: CategoryContents, item_id: str) -> WorkspaceItem:
        for item in category.items:
            if item.id == item_id:
                return item
        raise WorkspaceError(f"Item not found: {item_id}")

    @staticmethod
    def _validate_item_type(category: CategoryContents, item: WorkspaceItem) -> None:
        if category.category.type is CategoryType.WORKFLOW and not isinstance(item, WorkflowItem):
            raise WorkspaceError("Workflow categories only accept workflow items")
        if category.category.type is CategoryType.IDEAS and not isinstance(item, IdeaItem):
            raise WorkspaceError("Ideas categories only accept idea items")

    def _write_item(self, path: Path, item: WorkspaceItem) -> None:
        if isinstance(item, WorkflowItem):
            content = serialize_workflow_item(item)
        else:
            content = serialize_idea_item(item)
        self._write_text_atomic(path, content)

    def delete_item(self, category_id: str, item_id: str) -> TrashEntry:
        category = self._category_by_id(category_id)
        item = self._item_by_id(category, item_id)
        item_path = category.path / f"{item.id}.md"
        self._ensure_unchanged(item_path)
        paths = [item_path.relative_to(self.root).as_posix()]
        asset_directory = category.path / "assets" / item.id
        if asset_directory.exists() or asset_directory.is_symlink():
            self._reject_symlinks(asset_directory)
            paths.append(asset_directory.relative_to(self.root).as_posix())
        entry = self._move_to_trash("item", item.title, paths)
        self.refresh()
        return entry

    def delete_category(self, category_id: str) -> TrashEntry:
        category = self._category_by_id(category_id)
        self._ensure_unchanged(category.path / "category.md")
        self._reject_symlinks(category.path)
        path = category.path.relative_to(self.root).as_posix()
        entry = self._move_to_trash("category", category.category.title, [path])
        self.refresh()
        return entry

    def list_trash(self) -> tuple[TrashEntry, ...]:
        if not self.trash_path.exists():
            return ()
        if self.trash_path.is_symlink() or not self.trash_path.is_dir():
            raise WorkspaceError("Workspace Trash must be a regular folder")

        entries = []
        for folder in sorted(self.trash_path.iterdir(), key=lambda path: path.name):
            if folder.is_symlink():
                raise WorkspaceError(f"Trash entry cannot be a symbolic link: {folder}")
            if not folder.is_dir():
                continue
            entries.append(self._read_trash_entry(folder))
        return tuple(entries)

    def restore_trash(self, entry_id: str) -> None:
        entry_path = self._trash_entry_path(entry_id)
        entry = self._read_trash_entry(entry_path)
        payload = entry_path / "payload"
        moves: list[tuple[Path, Path]] = []

        for relative in entry.original_paths:
            original = self._workspace_path(relative)
            source = payload.joinpath(*Path(relative).parts)
            if original.exists() or original.is_symlink():
                raise WorkspaceConflictError(
                    f"Cannot restore because the original path is occupied: {relative}"
                )
            if not source.exists() or source.is_symlink():
                raise WorkspaceError(f"Trashed content is missing: {relative}")
            try:
                source.resolve(strict=True).relative_to(payload.resolve(strict=True))
            except (OSError, ValueError) as error:
                raise WorkspaceError(f"Invalid Trash payload path: {relative}") from error
            self._reject_symlinks(source)
            moves.append((source, original))

        completed: list[tuple[Path, Path]] = []
        try:
            for source, original in moves:
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(original))
                completed.append((source, original))
        except OSError as error:
            self._rollback_moves(completed, reverse=True)
            raise WorkspaceError(f"Could not restore Trash entry '{entry_id}': {error}") from error

        shutil.rmtree(entry_path)
        self.refresh()

    def permanently_delete_trash(self, entry_id: str) -> None:
        entry_path = self._trash_entry_path(entry_id)
        self._read_trash_entry(entry_path)
        shutil.rmtree(entry_path)

    def _move_to_trash(
        self,
        kind: str,
        label: str,
        original_paths: list[str],
    ) -> TrashEntry:
        self.trash_path.mkdir(exist_ok=True)
        if self.trash_path.is_symlink() or not self.trash_path.is_dir():
            raise WorkspaceError("Workspace Trash must be a regular folder")

        entry_id = new_id()
        entry_path = self.trash_path / entry_id
        payload = entry_path / "payload"
        payload.mkdir(parents=True)
        moves: list[tuple[Path, Path]] = []
        try:
            for relative in original_paths:
                original = self._workspace_path(relative)
                if not original.exists() or original.is_symlink():
                    raise WorkspaceError(f"Workspace content is unavailable: {relative}")
                destination = payload.joinpath(*Path(relative).parts)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(original), str(destination))
                moves.append((original, destination))

            entry = TrashEntry(
                id=entry_id,
                kind=kind,
                label=label,
                original_paths=tuple(original_paths),
                deleted_at=datetime.now(timezone.utc).isoformat(),
            )
            self._write_text_atomic(
                entry_path / "manifest.json",
                json.dumps(
                    {
                        "id": entry.id,
                        "kind": entry.kind,
                        "label": entry.label,
                        "original_paths": list(entry.original_paths),
                        "deleted_at": entry.deleted_at,
                    },
                    indent=2,
                )
                + "\n",
            )
            return entry
        except (OSError, WorkspaceError) as error:
            try:
                self._rollback_moves(moves, reverse=False)
                shutil.rmtree(entry_path)
            except OSError as rollback_error:
                raise WorkspaceError(
                    f"Trash operation failed and rollback was incomplete: {rollback_error}"
                ) from rollback_error
            raise

    def _read_trash_entry(self, folder: Path) -> TrashEntry:
        manifest_path = folder / "manifest.json"
        try:
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise WorkspaceError(f"Invalid Trash manifest: {manifest_path}") from error
        if not isinstance(data, dict):
            raise WorkspaceError(f"Invalid Trash manifest: {manifest_path}")

        entry_id = data.get("id")
        kind = data.get("kind")
        label = data.get("label")
        paths = data.get("original_paths")
        deleted_at = data.get("deleted_at")
        try:
            parsed_id = str(uuid.UUID(entry_id))
        except (ValueError, TypeError, AttributeError) as error:
            raise WorkspaceError(f"Invalid Trash entry ID: {manifest_path}") from error
        if (
            parsed_id != folder.name
            or kind not in {"item", "category"}
            or not isinstance(label, str)
            or not isinstance(paths, list)
            or not paths
            or any(not isinstance(path, str) for path in paths)
            or not isinstance(deleted_at, str)
        ):
            raise WorkspaceError(f"Invalid Trash manifest: {manifest_path}")
        for relative in paths:
            workspace_path = self._workspace_path(relative)
            if PurePosixPath(relative).parts[0] != "categories" or workspace_path == self.categories_path:
                raise WorkspaceError(f"Invalid Trash original path: {relative}")
        return TrashEntry(parsed_id, kind, label, tuple(paths), deleted_at)

    def _trash_entry_path(self, entry_id: str) -> Path:
        try:
            normalized_id = str(uuid.UUID(entry_id))
        except (ValueError, TypeError, AttributeError) as error:
            raise WorkspaceError("Invalid Trash entry ID") from error
        folder = self.trash_path / normalized_id
        if folder.is_symlink() or not folder.is_dir():
            raise WorkspaceError(f"Trash entry not found: {normalized_id}")
        return folder

    def _workspace_path(self, relative: str) -> Path:
        path = PurePosixPath(relative)
        if (
            path.is_absolute()
            or not path.parts
            or ".." in path.parts
            or "\\" in relative
            or ":" in relative
            or path.parts[0] in {".", ".trash"}
        ):
            raise WorkspaceError(f"Invalid workspace-relative path: {relative}")
        candidate = self.root.joinpath(*path.parts)
        try:
            candidate.resolve(strict=False).relative_to(self.root)
        except ValueError as error:
            raise WorkspaceError(f"Path escapes the workspace: {relative}") from error
        current = candidate
        while current != self.root:
            if current.is_symlink():
                raise WorkspaceError(f"Symbolic links are not allowed in workspace paths: {relative}")
            current = current.parent
        return candidate

    @staticmethod
    def _reject_symlinks(path: Path) -> None:
        if path.is_symlink():
            raise WorkspaceError(f"Symbolic links are not supported: {path}")
        if path.is_dir():
            for child in path.rglob("*"):
                if child.is_symlink():
                    raise WorkspaceError(f"Symbolic links are not supported: {child}")

    @staticmethod
    def _rollback_moves(moves: list[tuple[Path, Path]], reverse: bool) -> None:
        ordered_moves = reversed(moves) if reverse else moves
        for original, moved in ordered_moves:
            if moved.exists():
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(moved), str(original))

    def _read_text(self, path: Path) -> str:
        content = path.read_bytes()
        self._observed_versions[path] = hashlib.sha256(content).hexdigest()
        return content.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")

    def _ensure_unchanged(self, path: Path) -> None:
        expected = self._observed_versions.get(path)
        if expected is None:
            raise WorkspaceConflictError(
                f"Refresh the workspace before updating this file: {path}"
            )
        try:
            current = hashlib.sha256(path.read_bytes()).hexdigest()
        except FileNotFoundError as error:
            raise WorkspaceConflictError(
                f"File was removed outside the app; refresh before saving: {path}"
            ) from error
        if current != expected:
            raise WorkspaceConflictError(
                f"File changed outside the app; refresh before saving: {path}"
            )

    @staticmethod
    def _write_text_atomic(path: Path, content: str) -> None:
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                prefix=f".{path.name}.",
                suffix=".tmp",
                dir=path.parent,
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                temporary.write(content)
            os.replace(temporary_path, path)
        except (OSError, UnicodeError):
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass
            raise

    def create_category(
        self,
        title: str,
        description: str,
        category_type: CategoryType,
    ) -> Category:
        if not isinstance(category_type, CategoryType):
            raise WorkspaceError("Category type must be workflow or ideas")
        if not isinstance(description, str):
            raise WorkspaceError("Category description must be a string")

        slug = self._category_slug(title)
        if any(
            entry.name.casefold() == slug.casefold()
            for entry in self.categories_path.iterdir()
        ):
            raise WorkspaceError(f"A category folder named '{slug}' already exists")

        folder = self.categories_path / slug
        folder.mkdir()
        category = Category(new_id(), title.strip(), description, category_type)
        self._write_text_atomic(folder / "category.md", serialize_category(category))
        self.refresh()
        return category

    def update_category(
        self,
        category_id: str,
        title: str,
        description: str,
        category_type: CategoryType | None = None,
    ) -> Category:
        if not isinstance(description, str):
            raise WorkspaceError("Category description must be a string")
        match = self._category_by_id(category_id)

        selected_type = category_type or match.category.type
        if not isinstance(selected_type, CategoryType):
            raise WorkspaceError("Category type must be workflow or ideas")
        has_item_files = any(
            item_file.name != "category.md"
            for item_file in match.path.glob("*.md")
        )
        if selected_type is not match.category.type and has_item_files:
            raise WorkspaceError("A category with items cannot change type")

        category_file = match.path / "category.md"
        self._ensure_unchanged(category_file)
        updated = Category(
            id=match.category.id,
            title=title.strip(),
            description=description,
            type=selected_type,
        )
        self._write_text_atomic(category_file, serialize_category(updated))
        self.refresh()
        return updated

    @staticmethod
    def _category_slug(title: str) -> str:
        if not isinstance(title, str) or not title.strip():
            raise WorkspaceError("Category title must be a non-empty string")
        normalized = unicodedata.normalize("NFKD", title.strip())
        ascii_title = normalized.encode("ascii", "ignore").decode("ascii").lower()
        slug = re.sub(r"[^a-z0-9]+", "-", ascii_title).strip("-")
        reserved_names = {
            "aux", "con", "nul", "prn",
            *(f"com{number}" for number in range(1, 10)),
            *(f"lpt{number}" for number in range(1, 10)),
        }
        if not slug or slug in reserved_names:
            raise WorkspaceError("Category title cannot be used as a folder name")
        return slug

    @staticmethod
    def _create_default_categories(categories_path: Path) -> None:
        defaults = (
            ("todo", "Todo", "Work to do", CategoryType.WORKFLOW),
            ("ideas", "Ideas", "Ideas and prototypes", CategoryType.IDEAS),
        )
        for slug, title, description, category_type in defaults:
            folder = categories_path / slug
            folder.mkdir()
            category = Category(new_id(), title, description, category_type)
            Workspace._write_text_atomic(
                folder / "category.md",
                serialize_category(category),
            )

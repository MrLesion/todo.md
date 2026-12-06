from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace

import pytest

from todo_board.markdown_io import new_id, serialize_category, serialize_workflow_item
from todo_board.models import (
    Category,
    CategoryType,
    IdeaItem,
    Priority,
    WorkflowItem,
    WorkflowStatus,
)
from todo_board.workspace import Workspace, WorkspaceConflictError, WorkspaceError


def test_empty_folder_initializes_default_categories() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        snapshot = workspace.refresh()

        assert {entry.category.title for entry in snapshot.categories} == {"Ideas", "Todo"}
        assert {entry.category.type for entry in snapshot.categories} == {
            CategoryType.IDEAS,
            CategoryType.WORKFLOW,
        }
        assert not snapshot.issues


def test_existing_workspace_loads_categories_and_refreshes_items() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        category_folder = root / "categories" / "todo"
        category_folder.mkdir(parents=True)
        category = Category(new_id(), "Todo", "Current work", CategoryType.WORKFLOW)
        (category_folder / "category.md").write_text(
            serialize_category(category),
            encoding="utf-8",
        )
        workspace = Workspace.open(root)

        item = WorkflowItem(
            id=new_id(),
            title="Test feature",
            description="Check the workspace loader",
            status=WorkflowStatus.NOT_STARTED,
            priority=Priority.MEDIUM,
        )
        item_path = category_folder / f"{item.id}.md"
        item_path.write_text(serialize_workflow_item(item), encoding="utf-8")

        snapshot = workspace.refresh()

        assert len(snapshot.categories) == 1
        assert snapshot.categories[0].category == category
        assert snapshot.categories[0].items == (item,)
        assert not snapshot.issues


def test_category_creation_and_editing_preserve_its_folder_and_id() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)

        category = workspace.create_category(
            "Research Group",
            "Ideas for research",
            CategoryType.IDEAS,
        )
        folder = root / "categories" / "research-group"
        updated = workspace.update_category(
            category.id,
            "Research",
            "Updated description",
        )

        assert updated.id == category.id
        assert updated.title == "Research"
        assert (folder / "category.md").is_file()
        loaded = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.id == category.id
        )
        assert loaded == updated


def test_category_creation_rejects_duplicate_and_invalid_folder_names() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)

        workspace.create_category("Research Group", "", CategoryType.IDEAS)
        with pytest.raises(WorkspaceError, match="already exists"):
            workspace.create_category("Research-Group", "", CategoryType.WORKFLOW)
        with pytest.raises(WorkspaceError, match="folder name"):
            workspace.create_category("../", "", CategoryType.WORKFLOW)


def test_category_type_cannot_change_while_it_contains_items() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = workspace.create_category("Build", "", CategoryType.WORKFLOW)
        item = WorkflowItem(
            id=new_id(),
            title="Compile",
            description="",
            status=WorkflowStatus.NOT_STARTED,
            priority=Priority.MEDIUM,
        )
        folder = next(
            entry.path
            for entry in workspace.refresh().categories
            if entry.category.id == category.id
        )
        (folder / f"{item.id}.md").write_text(
            serialize_workflow_item(item),
            encoding="utf-8",
        )

        with pytest.raises(WorkspaceError, match="cannot change type"):
            workspace.update_category(
                category.id,
                category.title,
                category.description,
                CategoryType.IDEAS,
            )


def test_workflow_item_create_update_and_reload() -> None:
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
            id=new_id(),
            title="Review search",
            description="Check the search changes",
            status=WorkflowStatus.NOT_STARTED,
            priority=Priority.MEDIUM,
            links=("https://example.invalid/pr",),
            people=("Ada",),
            notes="Check keyboard behavior",
            devops_task_id="DEV-99",
        )
        workspace.create_item(category.id, item)
        updated = replace(item, status=WorkflowStatus.IN_TEST, priority=Priority.HIGH)
        workspace.update_item(category.id, updated)

        loaded = next(
            candidate
            for contents in workspace.refresh().categories
            if contents.category.id == category.id
            for candidate in contents.items
        )
        assert loaded == updated


def test_idea_asset_is_copied_and_resolved_inside_its_item_folder() -> None:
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
        item = IdeaItem(new_id(), "Prototype", "A clickable concept")
        workspace.create_item(category.id, item)
        source = base / "prototype.html"
        source.write_text("<h1>Prototype</h1>", encoding="utf-8")

        updated = workspace.add_idea_asset(category.id, item.id, source)
        resolved = workspace.resolve_idea_asset(
            category.id,
            item.id,
            updated.assets[0],
        )

        assert updated.assets == (f"assets/{item.id}/prototype.html",)
        assert resolved.read_text(encoding="utf-8") == "<h1>Prototype</h1>"
        assert resolved != source


def test_update_rejects_an_item_changed_outside_the_app() -> None:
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
            "Original",
            "",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        workspace.create_item(category.id, item)
        item_path = root / "categories" / "todo" / f"{item.id}.md"
        external_content = item_path.read_text(encoding="utf-8").replace(
            "Original", "External edit"
        )
        item_path.write_text(external_content, encoding="utf-8")

        with pytest.raises(WorkspaceConflictError, match="changed outside the app"):
            workspace.update_item(category.id, replace(item, title="App edit"))

        assert item_path.read_text(encoding="utf-8") == external_content


def test_deleted_item_and_assets_can_be_restored() -> None:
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
        item = IdeaItem(new_id(), "Prototype", "An interactive mockup")
        workspace.create_item(category.id, item)
        source = base / "preview.html"
        source.write_text("<button>Try it</button>", encoding="utf-8")
        updated = workspace.add_idea_asset(category.id, item.id, source)
        item_path = root / "categories" / "ideas" / f"{item.id}.md"
        asset_path = root / "categories" / "ideas" / updated.assets[0]

        entry = workspace.delete_item(category.id, item.id)
        assert not item_path.exists()
        assert not asset_path.exists()
        assert entry.kind == "item"
        assert len(workspace.list_trash()) == 1

        workspace.restore_trash(entry.id)

        assert item_path.is_file()
        assert asset_path.read_text(encoding="utf-8") == "<button>Try it</button>"
        assert workspace.list_trash() == ()


def test_trash_restore_rejects_occupied_destination_without_losing_entry() -> None:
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
            "Original",
            "",
            WorkflowStatus.NOT_STARTED,
            Priority.MEDIUM,
        )
        workspace.create_item(category.id, item)
        entry = workspace.delete_item(category.id, item.id)
        occupied = root / "categories" / "todo" / f"{item.id}.md"
        occupied.write_text("Do not overwrite", encoding="utf-8")

        with pytest.raises(WorkspaceConflictError, match="path is occupied"):
            workspace.restore_trash(entry.id)

        assert occupied.read_text(encoding="utf-8") == "Do not overwrite"
        assert [candidate.id for candidate in workspace.list_trash()] == [entry.id]


def test_trash_category_restore_and_permanent_item_deletion() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        workspace = Workspace.open(root)
        category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.IDEAS
        )
        workflow_category = next(
            entry.category
            for entry in workspace.refresh().categories
            if entry.category.type is CategoryType.WORKFLOW
        )
        category_path = root / "categories" / "ideas"

        workflow_entry = workspace.delete_category(workflow_category.id)
        category_entry = workspace.delete_category(category.id)
        assert not category_path.exists()
        reopened = Workspace.open(root)
        assert reopened.refresh().categories == ()
        reopened.restore_trash(category_entry.id)
        assert (category_path / "category.md").is_file()
        reopened.permanently_delete_trash(workflow_entry.id)

        item = IdeaItem(new_id(), "Discard this", "Permanent removal test")
        reopened.create_item(category.id, item)
        item_entry = reopened.delete_item(category.id, item.id)
        reopened.permanently_delete_trash(item_entry.id)

        assert reopened.list_trash() == ()
        assert not (category_path / f"{item.id}.md").exists()

from pathlib import Path
from tempfile import TemporaryDirectory
import uuid

import pytest

from todo_board.markdown_io import (
    WorkspaceFormatError,
    new_id,
    parse_category,
    parse_idea_item,
    parse_workflow_item,
    serialize_category,
    serialize_idea_item,
    serialize_workflow_item,
)
from todo_board.models import Category, CategoryType, IdeaItem, Priority, WorkflowItem, WorkflowStatus


def test_new_id_is_a_uuid() -> None:
    value = new_id()
    assert str(uuid.UUID(value)) == value


def test_category_round_trip_preserves_metadata() -> None:
    category = Category(
        id=new_id(),
        title="Todo",
        description="Work to complete",
        type=CategoryType.WORKFLOW,
    )

    assert parse_category(serialize_category(category)) == category


def test_workflow_item_round_trip_preserves_fields() -> None:
    item = WorkflowItem(
        id=new_id(),
        title="Ship feature",
        description="Complete implementation",
        status=WorkflowStatus.IN_TEST,
        priority=Priority.HIGH,
        links=("https://example.test/task",),
        people=("Ada", "Lin"),
        notes="Verify in staging",
        devops_task_id="DEV-42",
    )

    assert parse_workflow_item(serialize_workflow_item(item)) == item


def test_idea_item_round_trip_preserves_content_and_assets() -> None:
    item = IdeaItem(
        id=new_id(),
        title="New onboarding",
        description="An onboarding concept",
        links=("https://example.test/design",),
        assets=("assets/idea/screen.png", "assets/idea/demo.html"),
        content="## First step\n\nShow a short checklist.",
    )

    assert parse_idea_item(serialize_idea_item(item)) == item


def test_malformed_markdown_is_rejected_without_changing_file() -> None:
    with TemporaryDirectory(dir=Path.cwd()) as directory:
        path = Path(directory) / "broken.md"
        original = "---\nid: [invalid\n---\n"
        path.write_text(original, encoding="utf-8")

        with pytest.raises(WorkspaceFormatError, match="Invalid YAML"):
            parse_category(path.read_text(encoding="utf-8"))

        assert path.read_text(encoding="utf-8") == original


def test_unknown_workflow_status_is_rejected() -> None:
    text = serialize_workflow_item(
        WorkflowItem(
            id=new_id(),
            title="Test",
            description="",
            status=WorkflowStatus.NOT_STARTED,
            priority=Priority.MEDIUM,
        )
    ).replace("status: Not started", "status: Unknown")

    with pytest.raises(WorkspaceFormatError, match="Field 'status'"):
        parse_workflow_item(text)

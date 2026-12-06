import re
import uuid
from collections.abc import Mapping

import yaml

from .models import (
    Category,
    CategoryType,
    IdeaItem,
    Priority,
    WorkflowItem,
    WorkflowStatus,
)


class WorkspaceFormatError(ValueError):
    """Raised when a workspace Markdown document is invalid."""


_FRONT_MATTER_DELIMITER = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)
_SECTION_PATTERN = re.compile(r"(?m)^## (Description|Notes|Content)[ \t]*$")


def new_id() -> str:
    return str(uuid.uuid4())


def parse_category(text: str) -> Category:
    metadata, body = _parse_document(text)
    return Category(
        id=_required_id(metadata),
        title=_required_string(metadata, "title"),
        description=body.strip(),
        type=_enum_value(CategoryType, metadata, "type"),
    )


def serialize_category(category: Category) -> str:
    metadata = {
        "id": _validated_id(category.id),
        "title": _validated_string(category.title, "title"),
        "type": category.type.value,
    }
    return _serialize_document(metadata, category.description)


def parse_workflow_item(text: str) -> WorkflowItem:
    metadata, body = _parse_document(text)
    description, notes = _parse_sections(body, "Description", "Notes")
    return WorkflowItem(
        id=_required_id(metadata),
        title=_required_string(metadata, "title"),
        description=description,
        status=_enum_value(WorkflowStatus, metadata, "status"),
        priority=_enum_value(Priority, metadata, "priority"),
        links=_string_tuple(metadata, "links"),
        people=_string_tuple(metadata, "people"),
        notes=notes,
        devops_task_id=_optional_string(metadata, "devops_task_id"),
    )


def serialize_workflow_item(item: WorkflowItem) -> str:
    metadata = {
        "id": _validated_id(item.id),
        "title": _validated_string(item.title, "title"),
        "status": item.status.value,
        "priority": item.priority.value,
        "links": _validated_string_tuple(item.links, "links"),
        "people": _validated_string_tuple(item.people, "people"),
        "devops_task_id": item.devops_task_id,
    }
    if not isinstance(item.devops_task_id, str):
        raise WorkspaceFormatError("Field 'devops_task_id' must be a string")
    body = f"## Description\n\n{item.description.strip()}\n\n## Notes\n\n{item.notes.strip()}"
    return _serialize_document(metadata, body)


def parse_idea_item(text: str) -> IdeaItem:
    metadata, body = _parse_document(text)
    description, content = _parse_sections(body, "Description", "Content")
    return IdeaItem(
        id=_required_id(metadata),
        title=_required_string(metadata, "title"),
        description=description,
        links=_string_tuple(metadata, "links"),
        assets=_string_tuple(metadata, "assets"),
        content=content,
    )


def serialize_idea_item(item: IdeaItem) -> str:
    metadata = {
        "id": _validated_id(item.id),
        "title": _validated_string(item.title, "title"),
        "links": _validated_string_tuple(item.links, "links"),
        "assets": _validated_string_tuple(item.assets, "assets"),
    }
    body = f"## Description\n\n{item.description.strip()}\n\n## Content\n\n{item.content.strip()}"
    return _serialize_document(metadata, body)


def _parse_document(text: str) -> tuple[dict[str, object], str]:
    match = _FRONT_MATTER_DELIMITER.match(text)
    if match is None:
        raise WorkspaceFormatError("Markdown document must start with YAML front matter")

    try:
        metadata = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        raise WorkspaceFormatError(f"Invalid YAML front matter: {error}") from error

    if not isinstance(metadata, Mapping):
        raise WorkspaceFormatError("YAML front matter must contain a mapping")
    return dict(metadata), text[match.end():]


def _serialize_document(metadata: dict[str, object], body: str) -> str:
    front_matter = yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False).rstrip()
    return f"---\n{front_matter}\n---\n\n{body.rstrip()}\n"


def _parse_sections(body: str, first: str, second: str) -> tuple[str, str]:
    matches = list(_SECTION_PATTERN.finditer(body))
    if len(matches) < 2 or matches[0].group(1) != first or matches[1].group(1) != second:
        raise WorkspaceFormatError(f"Markdown body must contain '## {first}' followed by '## {second}'")

    first_content = body[matches[0].end():matches[1].start()].strip()
    second_content = body[matches[1].end():].strip()
    return first_content, second_content


def _required_id(metadata: Mapping[str, object]) -> str:
    return _validated_id(_required_string(metadata, "id"))


def _validated_id(value: str) -> str:
    if not isinstance(value, str):
        raise WorkspaceFormatError("Field 'id' must be a UUID string")
    try:
        return str(uuid.UUID(value))
    except ValueError as error:
        raise WorkspaceFormatError("Field 'id' must be a UUID string") from error


def _required_string(metadata: Mapping[str, object], field: str) -> str:
    value = metadata.get(field)
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceFormatError(f"Field '{field}' must be a non-empty string")
    return value


def _optional_string(metadata: Mapping[str, object], field: str) -> str:
    value = metadata.get(field, "")
    if not isinstance(value, str):
        raise WorkspaceFormatError(f"Field '{field}' must be a string")
    return value


def _validated_string(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise WorkspaceFormatError(f"Field '{field}' must be a non-empty string")
    return value


def _string_tuple(metadata: Mapping[str, object], field: str) -> tuple[str, ...]:
    value = metadata.get(field, [])
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise WorkspaceFormatError(f"Field '{field}' must be a list of strings")
    return tuple(value)


def _validated_string_tuple(values: tuple[str, ...], field: str) -> list[str]:
    if not isinstance(values, tuple) or any(not isinstance(value, str) for value in values):
        raise WorkspaceFormatError(f"Field '{field}' must be a tuple of strings")
    return list(values)


def _enum_value(enum_type: type, metadata: Mapping[str, object], field: str):
    value = _required_string(metadata, field)
    try:
        return enum_type(value)
    except ValueError as error:
        allowed = ", ".join(member.value for member in enum_type)
        raise WorkspaceFormatError(f"Field '{field}' must be one of: {allowed}") from error

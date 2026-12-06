from dataclasses import dataclass
from enum import Enum


class CategoryType(str, Enum):
    WORKFLOW = "workflow"
    IDEAS = "ideas"


class WorkflowStatus(str, Enum):
    NOT_STARTED = "Not started"
    IN_PROGRESS = "In progress"
    IN_TEST = "In test"
    COMPLETED = "Completed"


class Priority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


@dataclass(frozen=True)
class Category:
    id: str
    title: str
    description: str
    type: CategoryType


@dataclass(frozen=True)
class WorkflowItem:
    id: str
    title: str
    description: str
    status: WorkflowStatus
    priority: Priority
    links: tuple[str, ...] = ()
    people: tuple[str, ...] = ()
    notes: str = ""
    devops_task_id: str = ""


@dataclass(frozen=True)
class IdeaItem:
    id: str
    title: str
    description: str
    links: tuple[str, ...] = ()
    assets: tuple[str, ...] = ()
    content: str = ""

import re
from pathlib import Path

from todo_board.markdown_io import parse_category, parse_idea_item, parse_workflow_item


def test_documented_workspace_examples_parse() -> None:
    guide = Path(__file__).parents[1] / "docs" / "workspace-format.md"
    examples = re.findall(r"```markdown\s+(.*?)```", guide.read_text(encoding="utf-8"), re.DOTALL)

    assert len(examples) == 3
    category = parse_category(examples[0])
    workflow_item = parse_workflow_item(examples[1])
    idea_item = parse_idea_item(examples[2])

    assert category.title == "Todo"
    assert workflow_item.title == "Ship the search page"
    assert idea_item.title == "Guided onboarding"

"""Three families, one rule: contacts, calendars and task lists share one name helper.

SHARE-03 of phase 36.1: the rule that cuts the owner from the name of a shared collection is
defined once, in ``nextcloud/clients/shared_names.py``, and the three families call it
instead of carrying a copy. The test reads the source with ``ast`` and runs nothing; its own
counter-proof plants a copy of the rule in a source text and expects the checker to report it.
"""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "mcp_connector"
HELPER = SRC / "nextcloud" / "clients" / "shared_names.py"

#: Names of the helpers of the old bracket rule and of the rule itself: no module but the
#: helper module may define them.
RULE_FUNCTIONS = {"_balanced", "_group_start", "public_name"}

#: The neutral words of the three families: assigned only in the helper module.
NEUTRAL_WORDS = {"a shared address book", "a shared calendar", "a shared task list"}

#: Modules that may define a function of that name as a thin wrapper around the helper.
WRAPPERS = {"carddav.py": {"public_name"}}


def _calls(tree: ast.AST, owner: str, name: str) -> int:
    count = 0
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == name
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == owner
        ):
            count += 1
    return count


def copies_of_the_rule(source: str, filename: str) -> list[str]:
    """Every definition of a rule function and every neutral word outside the helper."""
    tree = ast.parse(source)
    allowed = WRAPPERS.get(filename, set())
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if node.name in RULE_FUNCTIONS and node.name not in allowed:
                found.append(f"def {node.name}")
        elif isinstance(node, ast.Constant) and node.value in NEUTRAL_WORDS:
            found.append(repr(node.value))
    return found


def _tree(relative: str) -> ast.AST:
    return ast.parse((SRC / relative).read_text(encoding="utf-8"))


def test_each_family_calls_the_shared_helper() -> None:
    for relative in (
        "nextcloud/clients/carddav.py",
        "nextcloud/clients/caldav.py",
        "nextcloud/clients/tasks.py",
    ):
        assert _calls(_tree(relative), "shared_names", "public_name") >= 1, relative


def test_the_contact_tools_go_through_the_carddav_wrapper() -> None:
    assert _calls(_tree("tools/contacts.py"), "carddav", "public_name") >= 1


def test_the_helper_module_holds_the_rule_and_the_neutral_words() -> None:
    tree = ast.parse(HELPER.read_text(encoding="utf-8"))
    names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    assert "public_name" in names
    words = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str)
    }
    assert words >= NEUTRAL_WORDS


def test_no_other_module_carries_a_copy_of_the_rule() -> None:
    files = sorted(SRC.rglob("*.py"))
    assert len(files) > 20, "the source tree was not found"
    found: dict[str, list[str]] = {}
    for path in files:
        if path == HELPER:
            continue
        copies = copies_of_the_rule(path.read_text(encoding="utf-8"), path.name)
        if copies:
            found[str(path.relative_to(SRC))] = copies
    assert found == {}


def test_the_checker_reports_a_planted_copy() -> None:
    planted = (
        "def _group_start(text):\n"
        "    return text.rfind('(')\n"
        "\n"
        "NEUTRAL = 'a shared calendar'\n"
        "\n"
        "def public_name(name):\n"
        "    return name\n"
    )
    assert sorted(copies_of_the_rule(planted, "calendar.py")) == [
        "'a shared calendar'",
        "def _group_start",
        "def public_name",
    ]
    assert sorted(copies_of_the_rule(planted, "carddav.py")) == [
        "'a shared calendar'",
        "def _group_start",
    ]
    assert copies_of_the_rule("NAME = 'a shared calendar list'\n", "calendar.py") == []

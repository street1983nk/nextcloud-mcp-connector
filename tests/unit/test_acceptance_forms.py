"""The acceptance run and the optional tools ``forms_browse`` and ``forms_create``.

``scripts/acceptance_all_tools.py`` runs against a real Nextcloud and is no test of this
suite. One of its decisions can be held without one: what it makes of tools whose app the
test instance does not carry. (Which switches it hands on to the server it starts is held by
``tests/contract/test_tool_surface.py``, beside the other lists of switches.) The instance
is replaced by a client that answers what this file tells it to; the question to the app
itself is replaced the same way.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from mcp.types import TextContent

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "acceptance_all_tools.py"
BROWSE = "forms_browse"
CREATE = "forms_create"

CREATED = json.dumps(
    {"created": True, "form": {"id": 7, "title": "acceptance", "question_count": 1}}
)
LISTED = json.dumps({"forms": [], "count": 0})


@pytest.fixture(scope="module")
def acceptance() -> ModuleType:
    """The script, loaded by path so ``scripts/`` stays off ``sys.path``."""
    spec = importlib.util.spec_from_file_location("acceptance_all_tools", SCRIPT)
    if spec is None or spec.loader is None:  # pragma: no cover - a missing script is a red test
        raise RuntimeError(f"{SCRIPT} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class FakeClient:
    """Answers each call the way the stdio client would, and keeps what it was asked."""

    def __init__(self, answers: dict[str, tuple[str, bool]]) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._answers = answers

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, arguments))
        text, is_error = self._answers[name]
        return SimpleNamespace(content=[TextContent(type="text", text=text)], is_error=is_error)


def app_answers(
    monkeypatch: pytest.MonkeyPatch, acceptance: ModuleType, status: int | None
) -> list[int]:
    """Replace the question to the app itself; the list counts how often it was asked."""
    asked: list[int] = []

    async def answer() -> int | None:
        asked.append(1)
        return status

    monkeypatch.setattr(acceptance, "_forms_app_status", answer)
    return asked


@pytest.mark.anyio
async def test_with_the_switch_off_the_tools_are_named_and_not_called(
    acceptance: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    client = FakeClient({})
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={"files_read"}, marker="MARKER")

    assert client.calls == []
    assert report.rows == []
    out = capsys.readouterr().out
    assert BROWSE in out
    assert CREATE in out


@pytest.mark.anyio
async def test_the_browse_and_the_create_are_one_call_each_and_an_ok(
    acceptance: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = app_answers(monkeypatch, acceptance, 200)
    client = FakeClient({BROWSE: (LISTED, False), CREATE: (CREATED, False)})
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={BROWSE, CREATE}, marker="MARKER")

    assert [(name, sorted(arguments)) for name, arguments in client.calls] == [
        (BROWSE, []),
        (CREATE, ["questions", "title"]),
    ]
    assert [(tool, verdict) for tool, verdict, _ in report.rows] == [
        (BROWSE, "OK"),
        (CREATE, "OK"),
    ]
    assert asked == [], "an answer needs no second opinion"


@pytest.mark.anyio
async def test_an_answer_that_is_no_list_of_forms_is_a_failure(
    acceptance: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_answers(monkeypatch, acceptance, 200)
    client = FakeClient({BROWSE: ("no json at all", False), CREATE: (CREATED, False)})
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={BROWSE, CREATE}, marker="MARKER")

    assert report.failures() == [BROWSE]


@pytest.mark.anyio
async def test_an_answer_that_is_no_created_form_is_a_failure(
    acceptance: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    app_answers(monkeypatch, acceptance, 200)
    client = FakeClient({BROWSE: (LISTED, False), CREATE: ("no json at all", False)})
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={BROWSE, CREATE}, marker="MARKER")

    assert report.failures() == [CREATE]


@pytest.mark.anyio
async def test_a_missing_app_is_a_prerequisite_and_neither_a_pass_nor_a_skip(
    acceptance: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    asked = app_answers(monkeypatch, acceptance, 404)
    client = FakeClient({BROWSE: ("Nextcloud answered with HTTP 404.", True)})
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={BROWSE, CREATE}, marker="MARKER")

    assert asked == [1]
    assert [(tool, verdict) for tool, verdict, _ in report.rows] == [
        (BROWSE, acceptance.PREREQ),
        (CREATE, acceptance.PREREQ),
    ]
    assert not {BROWSE, CREATE} & report.called(), "a missing prerequisite never counts as answered"
    assert report.failures() == []
    assert report.held_up() == {BROWSE, CREATE}
    browse_line, create_line = report.prerequisites()
    assert "forms is not installed or not enabled" in browse_line
    assert "occ app:install forms" in browse_line
    assert BROWSE in create_line


@pytest.mark.parametrize("status", [200, 401, 403, 500, None])
@pytest.mark.anyio
async def test_a_failed_call_with_the_app_in_place_stays_a_failure(
    acceptance: ModuleType, monkeypatch: pytest.MonkeyPatch, status: int | None
) -> None:
    """Only "no such route" is the instance; every other answer leaves the tool to explain."""
    app_answers(monkeypatch, acceptance, status)
    client = FakeClient(
        {
            BROWSE: ("the tool refused", True),
            CREATE: ("the tool refused", True),
        }
    )
    report = acceptance.Report()

    await acceptance._forms(client, report, registered={BROWSE, CREATE}, marker="MARKER")

    assert report.failures() == [BROWSE, CREATE]
    assert report.prerequisites() == []
    assert report.held_up() == set()

"""The acceptance run and the optional tool ``files_move`` (issue 52).

``scripts/acceptance_all_tools.py`` runs against a real Nextcloud and is no test of this
suite. What its move step makes of an answer can be held without one: the instance is
replaced by a client that answers in the order this file tells it to.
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
SOURCE = "/run/a.md"
FOLDER = "/run/target"
MOVED = (json.dumps({"path": f"{FOLDER}/a.md", "from": SOURCE, "etag": '"2"'}), False)
READ = (json.dumps({"path": SOURCE, "text": "x", "etag": '"1"'}), False)
REFUSED = ("ConflictError: refused", True)
AT_TARGET = (json.dumps({"path": f"{FOLDER}/a.md", "text": "x", "etag": '"2"'}), False)
GONE = ("ToolError: not found", True)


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


class Scripted:
    """Answers the calls in the given order, and keeps what it was asked."""

    def __init__(self, *answers: tuple[str, bool]) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self._answers = list(answers)

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        self.calls.append((name, arguments))
        text, is_error = self._answers.pop(0)
        return SimpleNamespace(content=[TextContent(type="text", text=text)], is_error=is_error)


async def run(acceptance: ModuleType, client: Scripted, *, on: bool = True) -> Any:
    setattr(acceptance, "ETAG_SECONDS_APART", 0.0)  # noqa: B010 - a module by path
    report = acceptance.Report()
    await acceptance._move_file(
        client, report, SOURCE, FOLDER, registered={"files_move"} if on else set()
    )
    return report


@pytest.mark.anyio
async def test_a_move_and_a_refused_stale_move_pass(acceptance: ModuleType) -> None:
    client = Scripted(READ, MOVED, GONE, AT_TARGET, REFUSED)

    report = await run(acceptance, client)

    assert report.failures() == []
    assert "files_move" in report.called()
    moves = [arguments for name, arguments in client.calls if name == "files_move"]
    assert moves[0] == {"path": SOURCE, "folder": FOLDER, "etag": '"1"'}
    # The second call starts at the new place and names an ETag the file never had.
    assert moves[1]["path"] == f"{FOLDER}/a.md"
    assert moves[1]["etag"] not in ('"1"', '"2"')


@pytest.mark.anyio
@pytest.mark.parametrize(
    "answers",
    [
        pytest.param((READ, REFUSED), id="the move fails"),
        pytest.param((READ, MOVED, READ, AT_TARGET, REFUSED), id="the source is still there"),
        pytest.param((READ, MOVED, GONE, GONE, REFUSED), id="nothing at the target"),
        pytest.param((READ, MOVED, GONE, AT_TARGET, MOVED), id="a stale etag is accepted"),
    ],
)
async def test_every_broken_answer_is_a_failure(
    acceptance: ModuleType, answers: tuple[tuple[str, bool], ...]
) -> None:
    report = await run(acceptance, Scripted(*answers))

    assert "files_move" in report.failures()


@pytest.mark.anyio
async def test_with_the_switch_off_the_tool_is_named_and_not_called(
    acceptance: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    client = Scripted()

    report = await run(acceptance, client, on=False)

    assert client.calls == []
    assert report.rows == []
    assert "files_move" in capsys.readouterr().out

"""Contract test for the tool bundles that ``NC_MCP_DISABLED_TOOLS`` switches off (issue #15).

The bundle names are public API: an administrator writes them into a deploy environment,
and a renamed ``server/reg_*.py`` file would turn a working configuration into a start
failure. So the names and the tools behind each of them are frozen here as literals. Who
renames a registration file or moves a tool from one bundle to another gets a red test and
has to decide that in a review, with a changelog entry.

The switch is read when ``mcp_connector.server`` is imported, so every case runs in a fresh
interpreter. That is slower than an in-process test and the only honest one.
"""

import json
import os
import subprocess
import sys

import pytest
from optional_surface import (
    OPTIONAL_TOOLS,
    SWITCHES,
    TASKS_UPDATE_SWITCH,
    switched_on_surface,
    tools_of_switch,
)
from test_tool_surface import EXPECTED_TOOLS

from mcp_connector.server import bundle_names

#: What each bundle registers with every switch off. The optional tools of a bundle are no
#: members here, because the union below has to be the frozen default surface; that they
#: leave with their bundle is held by the tests with a switch on.
BUNDLE_TOOLS: dict[str, frozenset[str]] = {
    "calendar": frozenset({"calendar_list_events", "calendar_create_event"}),
    "chatgpt": frozenset({"search", "fetch"}),
    "contacts": frozenset({"contacts_search", "contacts_create"}),
    "context": frozenset({"prepare_context"}),
    "deck": frozenset({"deck_browse", "deck_create_card"}),
    "files": frozenset(
        {
            "files_search",
            "files_list",
            "files_read",
            "files_download",
            "files_read_as_markdown",
            "files_upload",
            "files_create_folder",
        }
    ),
    "mail": frozenset({"mail_browse"}),
    "notes": frozenset({"notes_search", "notes_read", "notes_create"}),
    "search": frozenset({"unified_search"}),
    "tables": frozenset({"tables_browse", "tables_create_row"}),
    "talk": frozenset({"talk_browse", "talk_send"}),
    "tasks": frozenset({"tasks_create", "tasks_read", "tasks_search"}),
}

_LIST_TOOLS = """
import asyncio, json, sys
from mcp import Client
from mcp_connector.server import mcp
{extra}

async def main():
    async with Client(mcp, raise_exceptions=True) as client:
        return sorted(tool.name for tool in (await client.list_tools()).tools)

print(json.dumps(asyncio.run(main())))
"""


def _run(value: str | None, *, extra: str = "", **more: str) -> subprocess.CompletedProcess[str]:
    env = {
        key: val
        for key, val in os.environ.items()
        if key != "NC_MCP_DISABLED_TOOLS" and key not in SWITCHES
    }
    env["PYTHONUTF8"] = "1"
    if value is not None:
        env["NC_MCP_DISABLED_TOOLS"] = value
    env.update(more)
    return subprocess.run(  # noqa: S603 - the interpreter of this test run, a fixed snippet
        [sys.executable, "-c", _LIST_TOOLS.format(extra=extra)],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )


def _tools(value: str | None, *, extra: str = "", **more: str) -> set[str]:
    done = _run(value, extra=extra, **more)
    assert done.returncode == 0, done.stderr
    return set(json.loads(done.stdout.strip().splitlines()[-1]))


def test_the_bundle_names_are_frozen() -> None:
    assert bundle_names() == [
        "calendar",
        "chatgpt",
        "contacts",
        "context",
        "deck",
        "files",
        "mail",
        "notes",
        "search",
        "tables",
        "talk",
        "tasks",
    ]


def test_the_bundles_cover_the_tool_surface_exactly_once() -> None:
    assert set(BUNDLE_TOOLS) == set(bundle_names())
    union: set[str] = set()
    for tools in BUNDLE_TOOLS.values():
        assert union.isdisjoint(tools), f"{tools} overlaps another bundle"
        union |= tools
    assert union == EXPECTED_TOOLS


def test_without_the_variable_every_tool_is_registered() -> None:
    assert _tools(None) == EXPECTED_TOOLS


def test_mail_and_calendar_switched_off() -> None:
    expected = EXPECTED_TOOLS - BUNDLE_TOOLS["mail"] - BUNDLE_TOOLS["calendar"]
    assert _tools("mail,calendar") == expected


def test_chatgpt_can_be_switched_off_in_the_oauth_mode() -> None:
    tools = _tools("chatgpt", NC_MCP_AUTH_MODE="oauth")
    assert "search" not in tools
    assert "fetch" not in tools
    assert {"prepare_context", "unified_search"} <= tools
    assert tools == EXPECTED_TOOLS - BUNDLE_TOOLS["chatgpt"]


def test_switching_bundles_off_keeps_their_logic_importable() -> None:
    tools = _tools("talk,tables,notes,mail", extra="import mcp_connector.tools.chatgpt")
    assert {"prepare_context", "search", "fetch"} <= tools
    assert tools.isdisjoint(
        BUNDLE_TOOLS["talk"] | BUNDLE_TOOLS["tables"] | BUNDLE_TOOLS["notes"] | BUNDLE_TOOLS["mail"]
    )


def test_the_optional_update_tool_goes_off_with_the_files_bundle() -> None:
    """The READMEs list files_update under ``files`` with "only when enabled".

    It is registered in ``reg_files`` behind ``NC_MCP_FILES_UPDATE``, so it is no member of
    the frozen default surface above. Switched on, it has to appear (the positive control,
    without it the second half would pass for a tool that never registers), and it has to
    leave with the bundle it is documented in.
    """
    enabled = _tools(None, NC_MCP_FILES_UPDATE="true")
    assert enabled == EXPECTED_TOOLS | {"files_update"}

    without_files = _tools("files", NC_MCP_FILES_UPDATE="true")
    assert without_files == EXPECTED_TOOLS - BUNDLE_TOOLS["files"]


def test_the_optional_move_tool_hangs_on_its_own_switch_and_goes_with_the_files_bundle() -> None:
    """Issue 52: neither file switch arms the other tool, and the bundle takes both along."""
    enabled = _tools(None, NC_MCP_FILES_MOVE="true")
    assert enabled == EXPECTED_TOOLS | {"files_move"}

    without_files = _tools("files", NC_MCP_FILES_MOVE="true", NC_MCP_FILES_UPDATE="true")
    assert without_files == EXPECTED_TOOLS - BUNDLE_TOOLS["files"]


def test_the_optional_note_tool_hangs_on_its_own_switch_and_goes_with_the_notes_bundle() -> None:
    """Issue 58: exactly one tool more with the switch on, and none of it without the bundle.

    The switches of the files and the tasks do not arm it, and it does not arm theirs.
    """
    switch = OPTIONAL_TOOLS["notes_update"]
    assert switch == "NC_MCP_NOTES_UPDATE"
    enabled = _tools(None, **{switch: "true"})
    assert enabled == EXPECTED_TOOLS | {"notes_update"}

    others = {"NC_MCP_FILES_UPDATE": "true", "NC_MCP_FILES_MOVE": "true"}
    assert "notes_update" not in _tools(None, **others, **{TASKS_UPDATE_SWITCH: "true"})

    without_notes = _tools("notes", **{switch: "true"})
    assert without_notes == EXPECTED_TOOLS - BUNDLE_TOOLS["notes"]


@pytest.mark.parametrize("value", ["", "off", "vielleicht"])
def test_without_an_understood_on_value_the_note_tool_does_not_exist(value: str) -> None:
    """Off, empty or a typo: the surface is the frozen default, and only a typo says so."""
    done = _run(None, NC_MCP_NOTES_UPDATE=value)
    assert done.returncode == 0, done.stderr
    assert set(json.loads(done.stdout.strip().splitlines()[-1])) == EXPECTED_TOOLS

    said = [line for line in done.stderr.splitlines() if "NC_MCP_NOTES_UPDATE" in line]
    assert len(said) == (1 if value == "vielleicht" else 0), done.stderr
    assert "vielleicht" not in done.stderr


def test_the_tasks_update_switch_adds_exactly_its_own_tools() -> None:
    """D-33-01: switched on, the registry is the default plus the tools of this switch; the
    files switch stays out of it, so the answer is about this switch alone."""
    enabled = _tools(None, **{TASKS_UPDATE_SWITCH: "true"})
    assert enabled == EXPECTED_TOOLS | tools_of_switch(TASKS_UPDATE_SWITCH)
    assert "files_update" not in enabled


def test_the_tasks_bundle_takes_its_optional_tools_with_it() -> None:
    """With the bundle off and the switch on, the whole family is gone, optional tools too."""
    without_tasks = _tools("tasks", **{TASKS_UPDATE_SWITCH: "true"})
    assert without_tasks == EXPECTED_TOOLS - BUNDLE_TOOLS["tasks"]
    assert not without_tasks & tools_of_switch(TASKS_UPDATE_SWITCH)


def test_every_switch_on_adds_every_optional_tool_and_nothing_else() -> None:
    """The surface the other gates measure, held against the bundles: every optional tool
    is registered and none of them is a member of the frozen default surface."""
    assert set(switched_on_surface()) == EXPECTED_TOOLS | OPTIONAL_TOOLS.keys()
    assert not EXPECTED_TOOLS & OPTIONAL_TOOLS.keys()


def test_an_unknown_name_stops_the_start() -> None:
    done = _run("nope")
    assert done.returncode != 0
    assert "NC_MCP_DISABLED_TOOLS" in done.stderr
    assert "nope" in done.stderr
    assert "calendar" in done.stderr


@pytest.mark.parametrize("bundle", sorted(BUNDLE_TOOLS))
def test_each_bundle_switches_off_exactly_its_tools(bundle: str) -> None:
    assert _tools(bundle) == EXPECTED_TOOLS - BUNDLE_TOOLS[bundle]

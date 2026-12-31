"""Contract test for the tool surface exposed over MCP.

RED on purpose in plan 01-01: ``mcp_connector.server`` does not exist yet. Plan 01-02
delivers the walking skeleton (``files_read`` over stdio) and turns this file green.
Plan 01-14 closes the phase and widens the file to the full surface: the section
"the whole surface at once" below checks all tools in one pass instead of one
vertical at a time, so a new tool, a wrong annotation, a stray output schema or a
user parameter cannot slip in between two plans.

The sixteenth tool, ``prepare_context``, arrived in plan 04-02 and had to be entered here
on purpose: the frozen literal below refused it until then, which is exactly the job of
this file (D-58). The Tables pair of plan 08-04 and the Talk pair of plan 09-04 went through
the same door, and with them every other frozen number of this file, which is why they are
named in one place.
"""

import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from mcp import Client
from mcp.types import ToolAnnotations
from optional_surface import (
    OPTIONAL_TOOLS,
    SWITCHES,
    annotations_of,
    surface_findings,
    switched_on_surface,
)

from mcp_connector.audit.allowlist import FORBIDDEN_PARAMS, PARAM_ALLOWLIST
from mcp_connector.server import (
    CREATE_IDEMPOTENT,
    CREATE_ONLY,
    MODIFY_EXISTING,
    READ_ONLY,
    UPDATE_EXISTING,
    mcp,
)
from mcp_connector.tools import mail as mail_tools

README = Path(__file__).resolve().parents[2] / "README.md"
#: The three READMEs (EN, DE, FR); each carries the permission table (plan 33-09).
READMES = (README, README.with_name("README.de.md"), README.with_name("README.fr.md"))
DOCS = Path(__file__).resolve().parents[2] / "docs"

# The curated set (D-03 to D-09). A set comparison, not a subset check: a twenty-eighth tool
# fails this file just as loudly as a missing one. Counter proof for the reviewer: adding
# ``@mcp.tool`` for a ``files_delete`` anywhere under ``server/reg_*.py`` turns
# ``test_the_curated_set_is_complete_and_only_the_chatgpt_profile_has_a_schema`` and
# ``test_every_tool_carries_honest_annotations`` red, because both compare against this
# frozen literal and never against ``len(tools)`` alone.
EXPECTED_TOOLS = {
    "files_search",
    "files_list",
    "files_read",
    "files_download",
    "files_read_as_markdown",
    "files_upload",
    "files_create_folder",
    "calendar_list_events",
    "calendar_create_event",
    "notes_search",
    "notes_read",
    "notes_create",
    "deck_browse",
    "deck_create_card",
    "contacts_search",
    "contacts_create",
    "unified_search",
    "prepare_context",
    "tables_browse",
    "tables_create_row",
    "talk_browse",
    "talk_send",
    "mail_browse",
    "search",
    "fetch",
    "tasks_search",
    "tasks_read",
    "tasks_create",
}

# The create-only paths. files_update is separately gated and uses conditional overwrite.
# Mail added one tool and not one write path. The tasks bundle of phase 32 adds one: the
# create-only tools are seven; tasks_create added no PUT because it writes through the one
# generic CalDAV writer. Two different sixes stood here before, and only the number of tools
# moved: the count of PUT call sites in the source did not. EXPECTED_PUT_CALLS is seven since
# plan 33-03, and the seventh is the overwriting PUT of clients/tasks.py, not a create.
# Eight since issue 61: forms_create is the second optional create tool and hangs on
# NC_MCP_FORMS. It added no PUT either, so the PUT count above does not move: its one PATCH
# addresses the form that same call just created, pinned behaviourally in
# tests/unit/test_forms_client.py:311 (test_every_patch_targets_an_id_this_call_created).
# The static pin over the syntax tree lands with the no-destructive gate of Task 5
# (test_the_one_patch_of_the_code_lives_in_create_form).
# Nine since phase 36, which adds contacts_create: a new card with a new UID under
# If-None-Match, a second call is a second contact (D-36-02). That one does move the PUT
# count, because its PUT is a call site of its own, carddav.put_new_card (plan 36-04), which
# is why EXPECTED_PUT_CALLS in tests/contract/test_no_destructive_calls.py stands at eight.
CREATE_TOOLS = {
    "files_upload",
    "calendar_create_event",
    "notes_create",
    "deck_create_card",
    "tables_create_row",
    "talk_send",
    "tasks_create",
    "contacts_create",
    "forms_create",
}

# The two file tools and the note tool that need the ETag of an earlier read, each behind a
# switch of its own. A second identical call names a stale ETag or an old path and is refused,
# so none of them is idempotent (issues 9, 52 and 58).
CONDITIONAL_TOOLS: frozenset[str] = frozenset({"files_update", "files_move", "notes_update"})

# The one write that is a no-op the second time (E5, FOLD-03): the folder is there after the
# first call, a second call with the same path answers created false and changes nothing. It
# is a set of its own and not a member of CREATE_TOOLS, because that set promises
# "a second call is a second object", which would be a lie here.
IDEMPOTENT_CREATE_TOOLS = {"files_create_folder"}

# The tools that change an existing object in place (D-33-12): an overwrite of fields the
# caller names, so destructive in the words of the MCP specification ("false" means "only
# additive updates"), and idempotent, because the second identical call finds the target
# state and changes nothing. Empty in plan 33-02; plan 33-06 entered tasks_complete, plan
# 33-07 tasks_update, plan 33-08 tasks_move. Every member is optional, so the live
# registry this file freezes never lists one: they are checked on the switched-on surface
# below.
MODIFY_TOOLS: frozenset[str] = frozenset({"tasks_complete", "tasks_update", "tasks_move"})

# The documented exception to the schema diet: ChatGPT reads structured content (D-14).
STRUCTURED_TOOLS = {"search", "fetch"}

# A parameter that names a user turns this server into a confused deputy: the credentials
# come from the auth channel, so a tool that also accepts a user name would let the model
# ask for someone else's data (T-01-95).
FORBIDDEN_PROPERTIES = {"user", "username", "uid", "userid", "owner"}


@pytest.mark.anyio
async def test_files_read_is_exposed_with_honest_annotations() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "files_read" in tools, "the walking skeleton must expose files_read"

    tool = tools["files_read"]
    annotations = tool.annotations
    assert annotations is not None, "files_read has no annotations"
    assert annotations.read_only_hint is True, "files_read only reads"
    assert annotations.open_world_hint is False, "the tool talks to one known Nextcloud"
    assert tool.output_schema is None, (
        "files_read must run with structured_output=False (schema diet)"
    )


@pytest.mark.anyio
async def test_files_download_is_an_embedded_resource_read() -> None:
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    tool = tools["files_download"]
    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "binary content is an embedded resource, not JSON"
    assert set(tool.input_schema.get("properties", {})) == {"path", "offset", "chunk_bytes"}
    assert set(tool.input_schema.get("required", [])) == {"path"}
    description = tool.description or ""
    assert "next_offset" in description
    # Wording fix of plan 35-11: "any-size file" lacked its article; the claim is the same.
    assert "any size" in description


@pytest.mark.anyio
async def test_files_upload_is_annotated_as_create_only() -> None:
    """The only write tool of the phase must say out loud what it does and does not do."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "files_upload" in tools, "the create-only write path must be exposed"

    tool = tools["files_upload"]
    annotations = tool.annotations
    assert annotations is not None, "files_upload has no annotations"
    assert annotations.read_only_hint is False, "files_upload writes"
    assert annotations.destructive_hint is False, "it can only create, never replace"
    assert annotations.idempotent_hint is False, "a second call on the same path fails"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"
    # Issue #53: the constraint is a precondition the model reads, not an assurance.
    assert "Create a new file" in (tool.description or "")
    assert "must not exist" in tool.input_schema["properties"]["path"]["description"], (
        "the constraint belongs in the text the model reads"
    )

    assert tool.meta is not None
    assert tool.meta.get("openai/fileParams") == ["file"]
    file_schema = tool.input_schema["properties"]["file"]
    assert file_schema.get("type") == "object"
    assert set(file_schema["properties"]) >= {
        "download_url",
        "file_id",
        "mime_type",
        "file_name",
    }
    assert set(file_schema["required"]) == {"download_url", "file_id"}
    assert file_schema.get("additionalProperties") is False


@pytest.mark.anyio
async def test_the_seven_file_tools_are_complete_and_read_first() -> None:
    """D-03, TOOL-14 and FOLD-01: the six file tools before it plus create_folder.

    Only upload and create_folder write.
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    readers = (
        "files_search",
        "files_list",
        "files_read",
        "files_read_as_markdown",
        "files_download",
    )
    for name in (*readers, "files_upload", "files_create_folder"):
        assert name in tools, f"{name} is part of the curated file set (D-03)"
        assert tools[name].output_schema is None, "structured_output=False (schema diet)"

    for name in readers:
        annotations = tools[name].annotations
        assert annotations is not None
        assert annotations.read_only_hint is True, f"{name} only reads"
        assert annotations.open_world_hint is False


@pytest.mark.anyio
async def test_files_search_says_in_its_description_that_contents_are_not_matched() -> None:
    """Pitfall 5 belongs in the one sentence the model reads before it calls the tool."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    description = tools["files_search"].description or ""
    assert "not file contents" in description

    schema = tools["files_search"].input_schema
    assert set(schema.get("required", [])) >= {"query"}
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"


@pytest.mark.anyio
async def test_the_three_notes_tools_are_listed_with_honest_annotations() -> None:
    """``tools/list`` stays static: Notes appears here even where the app is not installed."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name in ("notes_search", "notes_read", "notes_create"):
        assert name in tools, f"{name} is part of the curated set (D-05)"
        assert tools[name].output_schema is None, "structured_output=False (schema diet)"

    for name in ("notes_search", "notes_read"):
        annotations = tools[name].annotations
        assert annotations is not None
        assert annotations.read_only_hint is True, f"{name} only reads"
        assert annotations.open_world_hint is False

    create = tools["notes_create"].annotations
    assert create is not None
    assert create.read_only_hint is False, "notes_create writes"
    assert create.destructive_hint is False, "it can only create, never replace or delete"
    assert create.idempotent_hint is False, "a second call creates a second note"
    assert create.open_world_hint is False


@pytest.mark.anyio
async def test_calendar_list_events_demands_a_window_with_a_timezone() -> None:
    """D-04: the window is not optional, and the model must see that in the schema."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "calendar_list_events" in tools, "the calendar read tool is part of the set"
    tool = tools["calendar_list_events"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "calendar_list_events only reads"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    schema = tool.input_schema
    assert set(schema.get("required", [])) >= {"start", "end"}
    assert "+02:00" in schema["properties"]["start"]["description"], (
        "the example value keeps the model from guessing the format"
    )


@pytest.mark.anyio
async def test_contacts_search_is_listed_as_a_pure_read() -> None:
    """contacts_search reads and nothing else, and the annotation has to say so.

    Since phase 36 the contacts bundle has a write tool as well (contacts_create); the search
    next to it stays a pure read.
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "contacts_search" in tools, "the contacts read tool is part of the curated set"
    tool = tools["contacts_search"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "contacts_search only reads"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    schema = tool.input_schema
    assert set(schema.get("required", [])) >= {"query"}


@pytest.mark.anyio
async def test_the_two_deck_tools_are_listed_and_browse_takes_an_enum_level() -> None:
    """D-06: one browse tool with a level parameter, never one tool per Deck level."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name in ("deck_browse", "deck_create_card"):
        assert name in tools, f"{name} is part of the curated set (D-06)"
        assert tools[name].output_schema is None, "structured_output=False (schema diet)"

    browse = tools["deck_browse"]
    annotations = browse.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "deck_browse only reads"
    assert annotations.open_world_hint is False

    schema = browse.input_schema
    assert schema["properties"]["level"]["enum"] == ["boards", "stacks", "cards"], (
        "the level is an enum in the schema, not a free string the model has to guess"
    )
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"

    create = tools["deck_create_card"].annotations
    assert create is not None
    assert create.read_only_hint is False, "deck_create_card writes"
    assert create.destructive_hint is False, "it can only create, never replace or delete"
    assert create.idempotent_hint is False, "a second call creates a second card"
    assert create.open_world_hint is False


@pytest.mark.anyio
async def test_there_is_no_tool_per_deck_level() -> None:
    """The anti-pattern D-06 rules out: three tools would cost slots without any gain."""
    async with Client(mcp, raise_exceptions=True) as client:
        names = {tool.name for tool in (await client.list_tools()).tools}

    forbidden = {"deck_list_boards", "deck_list_stacks", "deck_list_cards", "deck_read_card"}
    assert not (names & forbidden), f"deck_browse covers these levels: {names & forbidden}"


@pytest.mark.anyio
async def test_the_two_tables_tools_are_listed_and_browse_takes_an_enum_level() -> None:
    """D-06 for the Tables family: one browse tool, one create-only write, no more.

    ``tables_create_row`` is the fifth write path of this server, and its annotations are
    the whole security statement of the family: it writes, it cannot replace or delete, and
    a second call is a second row rather than a no-op. The client below has no update and no
    remove code at all, which is what makes those three flags honest (T-08-21).
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name in ("tables_browse", "tables_create_row"):
        assert name in tools, f"{name} is part of the curated set (TABLES-01, TABLES-02)"
        assert tools[name].output_schema is None, "structured_output=False (schema diet)"

    browse = tools["tables_browse"]
    annotations = browse.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "tables_browse only reads"
    assert annotations.open_world_hint is False

    schema = browse.input_schema
    assert schema["properties"]["level"]["enum"] == ["tables", "columns", "rows"], (
        "the level is an enum in the schema, not a free string the model has to guess"
    )
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"
    assert "$defs" not in tools["tables_create_row"].input_schema, (
        "values is a JSON string, exactly so that no nested model reaches the schema"
    )

    create = tools["tables_create_row"].annotations
    assert create is not None
    assert create.read_only_hint is False, "tables_create_row writes"
    assert create.destructive_hint is False, "it can only create, never replace or delete"
    assert create.idempotent_hint is False, "a second call creates a second row"
    assert create.open_world_hint is False


@pytest.mark.anyio
async def test_there_is_no_tool_per_tables_level() -> None:
    """The same anti-pattern one family later: three navigation tools buy nothing."""
    async with Client(mcp, raise_exceptions=True) as client:
        names = {tool.name for tool in (await client.list_tools()).tools}

    forbidden = {
        "tables_list_tables",
        "tables_list_columns",
        "tables_list_rows",
        "tables_read_row",
    }
    assert not (names & forbidden), f"tables_browse covers these levels: {names & forbidden}"


@pytest.mark.anyio
async def test_the_two_talk_tools_are_listed_and_browse_takes_an_enum_level() -> None:
    """D-06 for the Talk family: one browse tool, one create-only write, no more.

    ``talk_send`` is the sixth write path of this server, and its annotations are the whole
    security statement of the family: it writes, it cannot edit or delete a message, and a
    second call is a second message rather than a no-op. The client behind it has no update,
    no delete and no scheduling code at all, which is what makes those three flags honest
    (T-09-33).
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name in ("talk_browse", "talk_send"):
        assert name in tools, f"{name} is part of the curated set (TALK-01 to TALK-03)"
        assert tools[name].output_schema is None, "structured_output=False (schema diet)"

    browse = tools["talk_browse"]
    annotations = browse.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "talk_browse only reads"
    assert annotations.open_world_hint is False

    schema = browse.input_schema
    assert schema["properties"]["level"]["enum"] == ["conversations", "messages"], (
        "the level is an enum in the schema, not a free string the model has to guess"
    )
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"
    assert "$defs" not in tools["talk_send"].input_schema, (
        "the message is a plain string, exactly so that no nested model reaches the schema"
    )

    create = tools["talk_send"].annotations
    assert create is not None
    assert create.read_only_hint is False, "talk_send writes"
    assert create.destructive_hint is False, "it can only send, never edit or delete"
    assert create.idempotent_hint is False, "a second call is a second message"
    assert create.open_world_hint is False


@pytest.mark.anyio
async def test_there_is_no_tool_per_talk_level_and_no_second_send() -> None:
    """The same anti-pattern one family later, plus the name a second send path would take."""
    async with Client(mcp, raise_exceptions=True) as client:
        names = {tool.name for tool in (await client.list_tools()).tools}

    forbidden = {
        "talk_list_conversations",
        "talk_list_messages",
        "talk_read_message",
        "talk_send_message",
    }
    assert not (names & forbidden), f"talk_browse and talk_send cover these: {names & forbidden}"


@pytest.mark.anyio
async def test_the_one_mail_tool_is_a_pure_read_with_an_enum_level_and_has_no_send_beside_it() -> (
    None
):
    """D-06 for the Mail family, and the one family that contributes no write path at all.

    ``mail_browse`` and the existing ``fetch`` cover everything this server does with mail: the
    three navigation levels here, the full text of one message over ``mail:<databaseId>``
    there. The forbidden set below is therefore not a list of names nobody got round to yet.
    The absence of a send, a draft and a second read tool is a contract of this phase
    (MAIL-01), and the client one layer down has no code that could break it (T-10-37).
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "mail_browse" in tools, "the mail read tool is part of the curated set (MAIL-01)"
    browse = tools["mail_browse"]

    annotations = browse.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "mail_browse only reads"
    assert annotations.open_world_hint is False
    assert browse.output_schema is None, "structured_output=False (schema diet)"

    schema = browse.input_schema
    assert schema["properties"]["level"]["enum"] == ["accounts", "mailboxes", "messages"], (
        "the level is an enum in the schema, not a free string the model has to guess"
    )
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"

    limit = schema["properties"]["limit"]
    assert limit["minimum"] == 1, "a window of zero envelopes is not a window"
    assert limit["maximum"] == mail_tools.MAX_LIMIT, (
        "the ceiling lives in tools/mail.py, so the number stands at exactly one place"
    )
    assert limit["default"] == mail_tools.DEFAULT_LIMIT

    for name in ("account_id", "mailbox_id", "filter", "cursor"):
        parameter = schema["properties"][name]
        assert parameter.get("type") == "string", (name, parameter)
        assert "anyOf" not in parameter, (
            f"{name} defaults to an empty string, so no anyOf of string and null reaches the "
            "schema (D-14)"
        )

    forbidden = {
        "mail_send",
        "mail_list_messages",
        "mail_read_message",
        "mail_search",
        "mail_fetch",
        "mail_create_draft",
    }
    assert not (set(tools) & forbidden), (
        "mail_browse and fetch cover this family, and the missing send is a contract: "
        f"{set(tools) & forbidden}"
    )
    assert not (CREATE_TOOLS & {name for name in tools if name.startswith("mail")}), (
        "the Mail family contributes no write path"
    )


@pytest.mark.anyio
async def test_unified_search_is_listed_as_a_pure_read_over_all_providers() -> None:
    """D-08 and TOOL-06: one cloud wide read, and the expectation management is in the text."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "unified_search" in tools, "the cloud wide search is part of the curated set"
    tool = tools["unified_search"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "unified_search only reads"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    description = tool.description or ""
    assert "not file contents" not in description, (
        "the blanket claim is false the day a content provider answers (BL-15)"
    )
    assert "note" in description, (
        "the description defers to the per answer note, which carries the truth per call"
    )

    schema = tool.input_schema
    assert set(schema.get("required", [])) >= {"query"}
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"
    assert schema["properties"]["providers"]["type"] == "string", (
        "an optional string beats an anyOf of list and null (schema diet)"
    )


@pytest.mark.anyio
async def test_prepare_context_is_listed_as_a_bundling_read() -> None:
    """TOOL-08 and D-58: two parameters, no output schema, and an honest warning.

    The description carries the D-57 sentence for the same reason the unverified client
    callout exists in the consent page: the bundle lifts text other people wrote into the
    context of an assistant, and the client deserves to know that before it calls.

    Since phase 11 the enumeration itself is a contract as well. The bundle carries a Talk
    digest and Mail counters, and a description that names neither is an untruth in a schema
    rather than a wording detail: it is the only place a client learns that "what is waiting"
    is part of this one call. A gate instead of a reminder, because the enumeration is exactly
    the line that gets forgotten when the sixth source arrives.
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "prepare_context" in tools, "the bundling read is part of the curated set"
    tool = tools["prepare_context"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "prepare_context only reads"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    description = tool.description or ""
    assert "third parties" in description, (
        "D-57: the client is told that the bundle can contain content written by others"
    )
    for source in ("talk", "mail"):
        assert source in description.lower(), (
            f"the enumeration names every source the bundle carries, {source} included"
        )

    schema = tool.input_schema
    assert set(schema.get("required", [])) >= {"query"}
    assert set(schema.get("properties", {})) == {"query", "detail"}, (
        "two parameters and no more: every field is paid for in every session (D-56)"
    )
    assert "$defs" not in schema, "no nested models in the input schema (schema diet)"
    assert schema["properties"]["detail"]["type"] == "string", (
        "a string beats a literal enum, which would push an anyOf into the schema (D-14)"
    )
    for value in ("short", "full"):
        assert value in schema["properties"]["detail"]["description"], (
            "the two values that work belong in the sentence the model reads"
        )


@pytest.mark.anyio
async def test_the_curated_set_is_complete_and_only_the_chatgpt_profile_has_a_schema() -> None:
    """The whole surface in one assertion: 28 tools, and the diet holds for 26 of them."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert set(tools) == EXPECTED_TOOLS
    assert len(tools) == 28, "the curated set is twenty-eight tools, no more and no fewer"

    with_schema = {name for name, tool in tools.items() if tool.output_schema is not None}
    assert with_schema == STRUCTURED_TOOLS, (
        "an output schema exists exactly where a client reads it (D-14)"
    )


def _load_budget_gate() -> ModuleType:
    """The CI byte gate, loaded from ``scripts/`` by path.

    The same way ``tests/integration/test_oauth_flow_exapp.py`` loads its script half: by
    path, so ``scripts/`` stays off ``sys.path`` and the dependency of this file is visible
    in one place.
    """
    path = Path(__file__).resolve().parents[2] / "scripts" / "check_tool_budget.py"
    spec = importlib.util.spec_from_file_location("check_tool_budget", path)
    if spec is None or spec.loader is None:  # pragma: no cover - a missing gate is a red test
        raise RuntimeError(f"{path} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_the_byte_gate_measures_with_every_switch_on() -> None:
    """Pitfall 6 of phase 33: the gate weighs the surface an administrator who ticked every box
    gets, and keeps the default state as a control. Its switches are the ones of the gates."""
    gate = _load_budget_gate()

    assert set(gate.SWITCHES) == set(SWITCHES)
    switched = {tool["name"] for tool in gate.measure(switched_on=True)["tools"]}
    standard = {tool["name"] for tool in gate.measure(switched_on=False)["tools"]}

    assert switched == EXPECTED_TOOLS | OPTIONAL_TOOLS.keys()
    assert standard == EXPECTED_TOOLS


def test_the_acceptance_run_hands_on_every_switch_of_the_gates() -> None:
    """A switch the acceptance run does not hand on to the server it starts is a tool that
    run never sees, and it says nothing about it: the expected set of the run is the registry
    of that server. ``NC_MCP_PROFILE_FIELDS_READ`` was missing there until 0.9.0."""
    path = Path(__file__).resolve().parents[2] / "scripts" / "acceptance_all_tools.py"
    spec = importlib.util.spec_from_file_location("acceptance_all_tools", path)
    if spec is None or spec.loader is None:  # pragma: no cover - a missing script is a red test
        raise RuntimeError(f"{path} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    assert set(module.FORWARDED_SWITCHES) == set(SWITCHES)
    assert len(module.FORWARDED_SWITCHES) == len(set(module.FORWARDED_SWITCHES))


def test_the_byte_gate_refuses_a_planted_size() -> None:
    """Counter proof through the check the gate runs: one byte over a limit is a finding."""
    gate = _load_budget_gate()
    ceiling = gate.MAX_TOOL_BYTES
    budget = gate.BUDGET_BYTES

    assert gate.findings(budget, [(ceiling, "tasks_update"), (10, "files_read")]) == []
    assert gate.findings(budget, [(ceiling + 1, "tasks_update"), (10, "files_read")]) == [
        f"tasks_update is {ceiling + 1} bytes, above the per tool ceiling of {ceiling}"
    ]
    assert gate.findings(budget + 1, [(10, "files_read")]) == [
        f"tools/list is {budget + 1} bytes and exceeds the token budget of {budget}"
    ]


@pytest.mark.anyio
async def test_the_byte_gate_counts_exactly_as_many_tools_as_this_file_freezes() -> None:
    """T-11-50: a tool can be registered and frozen nowhere, and then no gate holds it.

    The two gates of this repository count differently on purpose. This file compares a set
    of names against the registry, and ``scripts/check_tool_budget.py`` counts whatever the
    registry answers and weighs it. A tool that reaches the second count without entering the
    first slips past both: the set comparison never hears about it, and the byte gate measures
    it without complaint as long as the total still fits under the budget. So the two numbers
    are asserted to be one number, and the gate's own verdict is asserted next to it, because
    the gate is the half of the pair that CI runs outside pytest.
    """
    gate = _load_budget_gate()

    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.list_tools()

    # The expression the gate uses, on the payload shape the gate builds. ``main`` returns an
    # exit code and not a count, so the count is taken from the same path rather than from a
    # second one that could drift away from it.
    payload = result.model_dump(by_alias=True, exclude_none=True, mode="json")
    counted = len(payload["tools"])

    assert counted == len(EXPECTED_TOOLS), (
        f"the byte gate measures {counted} tools, {len(EXPECTED_TOOLS)} are frozen here"
    )
    assert {tool["name"] for tool in payload["tools"]} == EXPECTED_TOOLS
    assert gate.main() == 0, (
        "the surface is over its byte budget or one tool is over the per tool ceiling; "
        "the gate prints which one"
    )


@pytest.mark.anyio
async def test_no_tool_schema_carries_a_derived_title_key() -> None:
    """The title diet of 2026-10-06 stays taken: no schema sells a parameter name twice.

    Pydantic derives a ``title`` for every model and property ("upload_id" grows
    ``"title": "Upload Id"``), ~2.3 kB across the surface that no model can act on. The
    check here is deliberately not the recursion that does the stripping: a string-valued
    ``title`` anywhere in the serialised schema fails, however deeply pydantic nested it,
    so a stripper that misses a new schema keyword is caught instead of mirrored. The two
    tools whose *parameter* is named ``title`` are asserted to keep it: the diet removes
    the annotation, never the argument.
    """
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.list_tools()

    payload = result.model_dump(by_alias=True, exclude_none=True, mode="json")
    derived = re.compile(r'"title":"')
    for tool in payload["tools"]:
        for schema_key in ("inputSchema", "outputSchema"):
            schema = tool.get(schema_key)
            if schema is None:
                continue
            blob = json.dumps(schema, separators=(",", ":"), ensure_ascii=False)
            assert not derived.search(blob), (
                f"{tool['name']}.{schema_key} still carries a derived title key"
            )

    by_name = {tool["name"]: tool for tool in payload["tools"]}
    for name in ("deck_create_card", "notes_create"):
        assert "title" in by_name[name]["inputSchema"]["properties"], (
            f"{name} lost its title *parameter*; the diet may only remove annotations"
        )


@pytest.mark.anyio
async def test_fetch_is_a_read_tool_with_the_openai_parameter_name() -> None:
    """TOOL-07: the parameter is called ``id``, and a connector that renames it breaks."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    tool = tools["fetch"]
    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "fetch only reads"
    assert annotations.open_world_hint is False

    assert set(tool.input_schema.get("properties", {})) == {"id"}
    assert set(tool.input_schema.get("required", [])) == {"id"}


@pytest.mark.anyio
async def test_search_is_a_read_tool_and_the_documented_exception_to_the_schema_diet() -> None:
    """D-14: an output schema exists exactly where a client reads it, and ChatGPT does."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "search" in tools, "the ChatGPT profile tool is named exactly search (TOOL-07)"
    tool = tools["search"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is True, "search only reads"
    assert annotations.open_world_hint is False

    assert tool.output_schema is not None, "ChatGPT expects structured output from search"
    assert tools["unified_search"].output_schema is None, (
        "the exception stays an exception: the cloud wide search keeps the diet"
    )
    assert set(tool.input_schema.get("properties", {})) == {"query"}


@pytest.mark.anyio
async def test_calendar_create_event_is_annotated_as_create_only() -> None:
    """Not idempotent, and honestly so: If-None-Match refuses the second identical call."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "calendar_create_event" in tools, "the calendar write path must be exposed"
    tool = tools["calendar_create_event"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is False, "calendar_create_event writes"
    assert annotations.destructive_hint is False, "it can only create, never replace or delete"
    assert annotations.idempotent_hint is False, "a second call creates a second event"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    schema = tool.input_schema
    assert set(schema.get("required", [])) >= {"summary", "start", "end"}


@pytest.mark.anyio
async def test_contacts_create_is_annotated_as_create_only() -> None:
    """Not idempotent: every call writes a new card with a new UID under If-None-Match."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert "contacts_create" in tools, "the contacts write path must be exposed (D-36-02)"
    tool = tools["contacts_create"]

    annotations = tool.annotations
    assert annotations is not None
    assert annotations.read_only_hint is False, "contacts_create writes"
    assert annotations.destructive_hint is False, "it can only create, never replace or delete"
    assert annotations.idempotent_hint is False, "a second call creates a second contact"
    assert annotations.open_world_hint is False
    assert tool.output_schema is None, "structured_output=False (schema diet)"

    schema = tool.input_schema
    assert set(schema.get("required", [])) == {"full_name"}
    assert set(schema.get("properties", {})) == {
        "full_name",
        "emails",
        "phones",
        "organization",
        "addressbook",
    }, "no account, owner, principal or uid parameter: the target is the caller's own"


# ---------------------------------------------------------------------------
# The whole surface at once (plan 01-14, phase acceptance)
#
# The tests above pin one vertical each, which is the right granularity while a
# vertical is being built. These four walk the complete registry instead, so the
# checks hold for a tool nobody thought about when this file was written.
# ---------------------------------------------------------------------------


def _properties(schema: dict[str, Any]) -> list[tuple[str, Any]]:
    """Every property name in a JSON schema, including nested ones and ``$defs``.

    A shallow pass over ``properties`` would miss exactly the case worth catching: a
    parameter that arrives as a nested model and therefore lives under ``$defs``.
    """
    found: list[tuple[str, Any]] = []
    stack: list[Any] = [schema]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if key in ("properties", "$defs", "definitions") and isinstance(value, dict):
                    found.extend(value.items())
                stack.append(value)
        elif isinstance(node, list):
            stack.extend(node)
    return found


def _check_annotations(name: str, annotations: ToolAnnotations | None) -> None:
    """Hold the annotations of one tool against the class its name belongs to.

    One function for the live registry and for the planted counter proof below, so the
    gate that runs and the gate that is proven to bite are the same lines.
    """
    assert annotations is not None, f"{name} has no annotations"
    assert annotations.open_world_hint is False, (
        f"{name} talks to one known Nextcloud, never to the open web"
    )
    if name in CONDITIONAL_TOOLS:
        assert annotations.read_only_hint is False
        assert annotations.destructive_hint is True
        assert annotations.idempotent_hint is False
    elif name in MODIFY_TOOLS:
        assert annotations.read_only_hint is False, f"{name} writes and must say so"
        assert annotations.destructive_hint is True, (
            f"{name} overwrites fields of an existing object, which the MCP specification "
            "calls destructive: false would promise only additive updates (D-33-12)"
        )
        assert annotations.idempotent_hint is True, (
            f"a second identical {name} call finds the target state and changes nothing"
        )
    elif name in IDEMPOTENT_CREATE_TOOLS:
        assert annotations.read_only_hint is False, f"{name} writes and must say so"
        assert annotations.destructive_hint is False, (
            f"{name} can only create, never replace or delete"
        )
        assert annotations.idempotent_hint is True, (
            f"a second {name} call with the same path changes nothing and answers "
            "created false (E5), so the tool is idempotent and must say so"
        )
    elif name in CREATE_TOOLS:
        assert annotations.read_only_hint is False, f"{name} writes and must say so"
        assert annotations.destructive_hint is False, (
            f"{name} can only create, never replace or delete"
        )
        assert annotations.idempotent_hint is False, (
            f"a second {name} call is a second object, not a no-op"
        )
    else:
        assert annotations.read_only_hint is True, f"{name} only reads"


@pytest.mark.anyio
async def test_every_tool_carries_honest_annotations() -> None:
    """D-16 over the whole registry: nine create-only tools and one idempotent create tool.

    The write count did **not** move in phase 10 (Mail is a family with one tool, and that
    tool reads) and moved by one in phase 32 (``tasks_create``), once more with issue 61
    (``forms_create``, optional behind ``NC_MCP_FORMS``) and once more in phase 36
    (``contacts_create``, part of the default). The assertion below compares
    against the frozen ``CREATE_TOOLS`` as well as the literal, so either change is a decision
    and not a drift.
    """
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert set(tools) == EXPECTED_TOOLS, "the curated set is frozen (D-03 to D-09)"
    assert CREATE_TOOLS - OPTIONAL_TOOLS.keys() < EXPECTED_TOOLS, (
        "every write tool that does not hang on a switch is part of the curated set"
    )
    assert len(CREATE_TOOLS) == 9, "the create-only tools are nine; a folder is not a tenth"
    assert IDEMPOTENT_CREATE_TOOLS < EXPECTED_TOOLS, (
        "the idempotent create tool must be part of the curated set"
    )
    assert not (CREATE_TOOLS & IDEMPOTENT_CREATE_TOOLS), "a tool belongs to one class only"

    for name, tool in sorted(tools.items()):
        _check_annotations(name, tool.annotations)


def test_every_tool_of_the_switched_on_surface_carries_honest_annotations() -> None:
    """Pitfall 5 of phase 33: the gate above reads the default registry and never saw an
    optional tool. The same check over the surface with every switch on."""
    surface = switched_on_surface()

    assert surface_findings(surface, EXPECTED_TOOLS) == []
    assert set(surface) == EXPECTED_TOOLS | OPTIONAL_TOOLS.keys()
    assert OPTIONAL_TOOLS.keys() >= MODIFY_TOOLS, "a modifying tool always hangs on a switch"
    assert not MODIFY_TOOLS & (CREATE_TOOLS | IDEMPOTENT_CREATE_TOOLS | CONDITIONAL_TOOLS), (
        "a tool belongs to one class only"
    )

    for name, entry in sorted(surface.items()):
        _check_annotations(name, annotations_of(entry))


def test_notes_update_takes_a_note_its_whole_text_and_the_etag_and_nothing_else() -> None:
    """Issue 58: no title, no category and no folder, because a write with one of them makes
    the Notes app relocate the file (docs/spike-notes-move.md, M-N6). The audit log may name
    the note and its ETag, and never that a text was sent."""
    entry = switched_on_surface()["notes_update"]

    assert set(entry["input_schema"]["properties"]) == {"note_id", "content", "etag"}
    assert set(entry["input_schema"]["required"]) == {"note_id", "content", "etag"}
    for part in ("whole text", "Title, category and location stay unchanged", "read it again"):
        assert part in entry["description"], part
    assert PARAM_ALLOWLIST["notes_update"] == {"etag", "note_id"}
    assert "content" in FORBIDDEN_PARAMS


def test_the_surface_check_reports_a_missing_and_an_unknown_tool() -> None:
    """Counter proof of the check above, through the same function."""
    standard = sorted(EXPECTED_TOOLS)

    assert surface_findings(standard, EXPECTED_TOOLS) == [
        f"optional tool missing with its switch on: {name}" for name in sorted(OPTIONAL_TOOLS)
    ]
    planted = [*standard, *OPTIONAL_TOOLS, "tasks_probe"]
    assert surface_findings(planted, EXPECTED_TOOLS) == [
        "registered but neither standard nor optional: tasks_probe"
    ]


def test_the_modify_class_carries_the_values_of_d_33_12() -> None:
    """Literal values, not a comparison with a neighbour: the class is its own promise."""
    assert MODIFY_EXISTING.read_only_hint is False
    assert MODIFY_EXISTING.destructive_hint is True
    assert MODIFY_EXISTING.idempotent_hint is True
    assert MODIFY_EXISTING.open_world_hint is False


def test_the_live_modify_class_passes_the_gate_for_a_modifying_tool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Positive control: the real class is accepted once a name stands in MODIFY_TOOLS, and
    refused while it does not (then the name falls into the read only branch)."""
    with pytest.raises(AssertionError):
        _check_annotations("tasks_probe", MODIFY_EXISTING)

    monkeypatch.setattr(sys.modules[__name__], "MODIFY_TOOLS", frozenset({"tasks_probe"}))
    _check_annotations("tasks_probe", MODIFY_EXISTING)


@pytest.mark.parametrize(
    "planted",
    [
        ToolAnnotations(
            read_only_hint=False,
            destructive_hint=False,
            idempotent_hint=True,
            open_world_hint=False,
        ),
        ToolAnnotations(
            read_only_hint=False,
            destructive_hint=True,
            idempotent_hint=False,
            open_world_hint=False,
        ),
        ToolAnnotations(
            read_only_hint=True, destructive_hint=True, idempotent_hint=True, open_world_hint=False
        ),
        ToolAnnotations(
            read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=True
        ),
    ],
    ids=["not_destructive", "not_idempotent", "read_only", "open_world"],
)
def test_the_gate_refuses_a_planted_class_for_a_modifying_tool(
    monkeypatch: pytest.MonkeyPatch, planted: ToolAnnotations
) -> None:
    """T-33-02-04: a modifying tool that claims another promise turns the gate red."""
    monkeypatch.setattr(sys.modules[__name__], "MODIFY_TOOLS", frozenset({"tasks_probe"}))

    with pytest.raises(AssertionError):
        _check_annotations("tasks_probe", planted)


@pytest.mark.parametrize(
    "planted",
    [READ_ONLY, CREATE_ONLY, CREATE_IDEMPOTENT, UPDATE_EXISTING],
    ids=["read_only", "create_only", "create_idempotent", "update_existing"],
)
@pytest.mark.parametrize("tool", ["tasks_complete", "tasks_update", "tasks_move"])
def test_a_modifying_task_tool_with_a_planted_class_turns_the_gate_red(
    tool: str, planted: ToolAnnotations
) -> None:
    """Plans 33-06 to 33-08: the tool stands in MODIFY_TOOLS, so only MODIFY_EXISTING
    passes; the positive control is the live class, which the switched-on gate above
    accepts."""
    assert tool in MODIFY_TOOLS
    _check_annotations(tool, MODIFY_EXISTING)
    with pytest.raises(AssertionError):
        _check_annotations(tool, planted)


def test_the_live_class_of_files_create_folder_passes_the_gate() -> None:
    """Positive control of the counter proof below: the real class is accepted."""
    for name in sorted(IDEMPOTENT_CREATE_TOOLS):
        _check_annotations(name, CREATE_IDEMPOTENT)


@pytest.mark.parametrize(
    "planted",
    [CREATE_ONLY, UPDATE_EXISTING, READ_ONLY],
    ids=["create_only", "update_existing", "read_only"],
)
def test_the_gate_refuses_a_planted_class_for_files_create_folder(
    planted: ToolAnnotations,
) -> None:
    """T-31-14: a folder tool that claims another class turns the gate red.

    CREATE_ONLY would deny the no-op of a second call (E5), UPDATE_EXISTING would announce a
    destruction that cannot happen, and READ_ONLY would hide the write altogether.
    """
    for name in sorted(IDEMPOTENT_CREATE_TOOLS):
        with pytest.raises(AssertionError):
            _check_annotations(name, planted)


@pytest.mark.anyio
async def test_every_tool_has_a_non_empty_description_and_only_two_have_an_output_schema() -> None:
    """The description is what the model reads before it decides; empty is not an option."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    for name, tool in sorted(tools.items()):
        description = (tool.description or "").strip()
        assert description, f"{name} has no description"
        assert len(description) >= 20, f"{name} has a description too short to be useful"

    with_schema = {name for name, tool in tools.items() if tool.output_schema is not None}
    assert with_schema == STRUCTURED_TOOLS, (
        "an output schema exists exactly at search and fetch, nowhere else (D-14)"
    )


@pytest.mark.anyio
async def test_no_input_schema_accepts_a_user_parameter() -> None:
    """T-01-95: the caller is the auth channel, never a tool argument."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}

    assert set(tools) == EXPECTED_TOOLS, "the confused deputy check must cover all 28 schemas"

    findings: list[str] = []
    for name, tool in sorted(tools.items()):
        schema = tool.input_schema or {}
        for property_name, _definition in _properties(schema):
            if property_name.lower() in FORBIDDEN_PROPERTIES:
                findings.append(f"{name}.{property_name}")

    assert findings == [], (
        "a tool that takes a user name lets the model act as someone else: " + ", ".join(findings)
    )


# The gate above compares five exact names on the default registry. Two things escaped it: a
# tool behind a switch, and a name that says the same in other letters (``user_uid``,
# ``target_user``, ``on_behalf_of``). The gate below reads the surface with every switch on and
# asks of every property name whether it can name an account at all. It replaces nothing: the
# five exact names stay refused without any exception, here and above.

#: Pieces that make a parameter name one for an account wherever they stand in it, read on
#: the name without its separators: ``user`` (username, user_id, targetUser), ``owner``,
#: ``account``, ``principal``, ``login``, ``identity``, and the three ways to ask for somebody
#: else's rights, ``impersonat`` (impersonate, impersonation), ``behalf`` (on_behalf_of) and
#: ``sudo``.
ACCOUNT_FRAGMENTS = (
    "user",
    "owner",
    "account",
    "principal",
    "login",
    "identity",
    "impersonat",
    "behalf",
    "sudo",
)

#: Words that mean the same only as a whole word of the name: ``uid`` inside ``uuid`` and
#: ``actor`` inside ``factor`` name nothing.
ACCOUNT_WORDS = frozenset({"uid", "uids", "actor", "runas", "actas"})

#: A word that ends in ``uid`` names an account as well (``targetuid``), these two apart.
NOT_AN_ACCOUNT_UID = frozenset({"uuid", "guid"})

#: The second word of ``run_as`` and ``act_as``, after one of the first two.
AS_AFTER = frozenset({"run", "act"})

#: The parameters that name an account on purpose: tool, parameter, why this is no change of
#: identity, and the live test that holds exactly that. Narrow by construction: an entry
#: covers one parameter of one tool, a new parameter of the same kind is a finding until
#: somebody decides about it here, an entry without its parameter or without its test is a
#: finding too, and none of the five exact names of ``FORBIDDEN_PROPERTIES`` can be entered.
ACCOUNT_PARAMETER_EXCEPTIONS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("mail_browse", "account_id"): (
        (
            "the number of a mail account of the Mail app, taken from level=accounts, and not a "
            "Nextcloud account: the request runs as the caller, and the Mail app hands out "
            "nothing of an account the caller does not own"
        ),
        "tests/integration/test_mail_read.py",
        "test_the_second_account_reaches_neither_mailbox_nor_message_nor_full_text",
    ),
    ("profile_fields_browse", "user_uid"): (
        (
            "names whose values to read and never whom to act as: the request runs as the "
            "caller, and the app profile_fields answers for a foreign UID only to an "
            "administrator"
        ),
        "tests/integration/test_profile_fields_live.py",
        "test_bob_gets_no_value_of_alice_over_any_level",
    ),
}


def _names_an_account(property_name: str) -> bool:
    """Whether a parameter of this name can say which account is meant."""
    words = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", property_name).lower()
    parts = [part for part in re.split(r"[^a-z0-9]+", words) if part]
    joined = "".join(parts)
    if any(fragment in joined for fragment in ACCOUNT_FRAGMENTS):
        return True
    if any(
        part in ACCOUNT_WORDS or (part.endswith("uid") and part not in NOT_AN_ACCOUNT_UID)
        for part in parts
    ):
        return True
    return any(first in AS_AFTER and second == "as" for first, second in itertools.pairwise(parts))


def _account_parameter_findings(
    schemas: dict[str, dict[str, Any]],
    exceptions: dict[tuple[str, str], tuple[str, str, str]],
) -> list[str]:
    """What the confused deputy gate has to say about a surface, in the printed form.

    One function for the gate and its counter proofs. A parameter that can name an account
    is a finding unless it is entered as an exception; an exception is a finding itself when
    it would cover an exact forbidden name, when its parameter is gone, or when it carries
    no reason or names a test that does not exist.
    """
    root = Path(__file__).resolve().parents[2]
    findings: list[str] = []
    seen: set[tuple[str, str]] = set()
    for name, schema in sorted(schemas.items()):
        for property_name in sorted({found for found, _definition in _properties(schema)}):
            if not _names_an_account(property_name):
                continue
            seen.add((name, property_name))
            if property_name.lower() in FORBIDDEN_PROPERTIES:
                findings.append(f"{name}.{property_name} is a user parameter, never an exception")
            elif (name, property_name) not in exceptions:
                findings.append(f"{name}.{property_name} can name an account, no exception")
    for (name, property_name), (reason, evidence, test) in sorted(exceptions.items()):
        entry = f"{name}.{property_name}"
        if (name, property_name) not in seen:
            findings.append(f"exception without such a parameter: {entry}")
        if not reason.strip():
            findings.append(f"exception without a reason: {entry}")
        proof = root / evidence
        if not proof.is_file() or f"def {test}(" not in proof.read_text(encoding="utf-8"):
            findings.append(f"exception without its live test: {entry} ({evidence}::{test})")
    return findings


def test_no_input_schema_of_the_switched_on_surface_names_an_account_unexplained() -> None:
    """T-01-95 over all 33 schemas and over every spelling, with the exceptions by name."""
    surface = switched_on_surface()

    assert surface_findings(surface, EXPECTED_TOOLS) == []
    assert set(surface) == EXPECTED_TOOLS | OPTIONAL_TOOLS.keys(), (
        "the confused deputy check must cover every schema of the switched-on surface"
    )
    assert all(_names_an_account(name) for name in FORBIDDEN_PROPERTIES), (
        "the wide reading must contain the five exact names"
    )

    schemas = {name: entry["input_schema"] or {} for name, entry in surface.items()}
    findings = _account_parameter_findings(schemas, ACCOUNT_PARAMETER_EXCEPTIONS)

    assert findings == [], (
        "a parameter that names an account needs a decision (T-01-95): " + "; ".join(findings)
    )


@pytest.mark.parametrize(
    "property_name",
    [
        "user",
        "USERNAME",
        "userId",
        "user_uid",
        "target_user",
        "targetuid",
        "uids",
        "owner_id",
        "account",
        "principal_uri",
        "login_name",
        "on_behalf_of",
        "onBehalfOf",
        "impersonate",
        "impersonation_target",
        "run_as",
        "actAs",
        "sudo",
        "actor_id",
    ],
)
def test_a_parameter_name_for_an_account_is_recognised(property_name: str) -> None:
    assert _names_an_account(property_name)


@pytest.mark.parametrize(
    "property_name",
    ["upload_id", "uuid", "guid", "factor", "task_id", "field_key", "value", "as", "run", "list"],
)
def test_a_parameter_name_for_something_else_is_left_alone(property_name: str) -> None:
    assert not _names_an_account(property_name)


def test_the_account_gate_reports_a_planted_parameter_and_a_worn_out_exception() -> None:
    """Counter proof through the function the gate runs, on schemas written out here."""
    plain = {"type": "object", "properties": {"task_id": {"type": "string"}}}
    reading = {"type": "object", "properties": {"user_uid": {"type": "string"}}}
    nested = {
        "type": "object",
        "properties": {"user_uid": {"type": "string"}, "target": {"$ref": "#/$defs/Target"}},
        "$defs": {"Target": {"type": "object", "properties": {"on_behalf_of": {}}}},
    }
    key = next(entry for entry in ACCOUNT_PARAMETER_EXCEPTIONS if entry[1] == "user_uid")
    assert key == ("profile_fields_browse", "user_uid")
    entered = {key: ACCOUNT_PARAMETER_EXCEPTIONS[key]}
    reason, evidence, test = entered[key]

    assert _account_parameter_findings({"profile_fields_browse": reading}, entered) == []
    assert _account_parameter_findings({"profile_fields_browse": reading}, {}) == [
        "profile_fields_browse.user_uid can name an account, no exception"
    ]
    # The exception belongs to one tool: the same name on another tool is a finding, and so
    # is a second such parameter on the tool that has the exception.
    assert _account_parameter_findings(
        {"profile_fields_browse": reading, "tasks_move": reading}, entered
    ) == ["tasks_move.user_uid can name an account, no exception"]
    assert _account_parameter_findings({"profile_fields_browse": nested}, entered) == [
        "profile_fields_browse.on_behalf_of can name an account, no exception"
    ]
    assert _account_parameter_findings({"profile_fields_browse": plain}, entered) == [
        "exception without such a parameter: profile_fields_browse.user_uid"
    ]
    assert _account_parameter_findings(
        {"profile_fields_browse": reading}, {key: (" ", evidence, test)}
    ) == ["exception without a reason: profile_fields_browse.user_uid"]
    assert _account_parameter_findings(
        {"profile_fields_browse": reading}, {key: (reason, evidence, "test_nobody_wrote")}
    ) == [
        (
            "exception without its live test: profile_fields_browse.user_uid "
            f"({evidence}::test_nobody_wrote)"
        )
    ]
    # An exact forbidden name stays forbidden even with an entry made for it.
    owner = {"type": "object", "properties": {"owner": {"type": "string"}}}
    assert _account_parameter_findings(
        {"tasks_move": owner}, {("tasks_move", "owner"): (reason, evidence, test)}
    ) == ["tasks_move.owner is a user parameter, never an exception"]


#: The permission levels of the README table, one per class of tool.
LEVELS = ("read", "create-only", "conditional-update", "modify")


def _documented_levels(text: str) -> dict[str, str]:
    """Tool name to permission level, read from the table rows of one README."""
    documented: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 2 or cells[1] not in LEVELS:
            continue
        documented[cells[0].strip("`")] = cells[1]
    return documented


def _readme_levels(readme: Path) -> dict[str, str]:
    """The permission levels of one README file."""
    return _documented_levels(readme.read_text(encoding="utf-8"))


def _expected_level(name: str) -> str:
    return (
        "conditional-update"
        if name in CONDITIONAL_TOOLS
        else "modify"
        if name in MODIFY_TOOLS
        else "create-only"
        if name in CREATE_TOOLS or name in IDEMPOTENT_CREATE_TOOLS
        else "read"
    )


def _permission_findings(documented: dict[str, str], default_tools: set[str]) -> list[str]:
    """What separates one README table from the registry, in the printed form.

    One function for the gate and its counter proofs. Derived from the one list of optional
    tools, so a tool of plans 33-06 to 33-08 is expected in every README the day it enters
    that list, and with it its level ``modify``.
    """
    optional_tools = set(OPTIONAL_TOOLS)
    findings = [
        f"{name} is registered by default but not documented"
        for name in sorted(default_tools - set(documented))
    ]
    findings += [
        f"{name} is documented but neither registered by default nor optional"
        for name in sorted(set(documented) - default_tools - optional_tools)
    ]
    findings += [
        f"{name} is optional but not documented"
        for name in sorted(optional_tools - set(documented))
    ]
    findings += [
        f"{name} is documented as {level}, the registry says {_expected_level(name)}"
        for name, level in sorted(documented.items())
        if level != _expected_level(name)
    ]
    return findings


async def _default_tool_names() -> set[str]:
    async with Client(mcp, raise_exceptions=True) as client:
        return {tool.name for tool in (await client.list_tools()).tools}


@pytest.mark.anyio
@pytest.mark.parametrize("readme", READMES, ids=lambda path: path.name)
async def test_the_readme_permission_table_matches_the_live_registry(readme: Path) -> None:
    """D-16: the documented permission level is generated from the same truth, or it lies.

    All three READMEs since plan 33-09, because each of them is a promise to its reader.
    """
    documented = _readme_levels(readme)

    findings = _permission_findings(documented, await _default_tool_names())

    assert findings == [], f"{readme.name}: " + "; ".join(findings)


@pytest.mark.anyio
async def test_the_permission_gate_reports_a_wrong_level_and_a_missing_row() -> None:
    """Counter proof through the same function: a planted level and a dropped row are named."""
    default_tools = await _default_tool_names()
    documented = _readme_levels(README)
    assert _permission_findings(documented, default_tools) == []

    planted = {**documented, "tasks_move": "create-only"}
    assert _permission_findings(planted, default_tools) == [
        "tasks_move is documented as create-only, the registry says modify"
    ]
    dropped = {name: level for name, level in documented.items() if name != "tasks_update"}
    assert _permission_findings(dropped, default_tools) == [
        "tasks_update is optional but not documented"
    ]
    softened = {**documented, "tasks_complete": "conditional-update"}
    assert _permission_findings(softened, default_tools) == [
        "tasks_complete is documented as conditional-update, the registry says modify"
    ]


#: The admin label of the switch in the language of each README (D-33-01, plan 33-02).
SWITCH_LABELS = {
    "README.md": "Allow changing existing tasks",
    "README.de.md": "Bestehende Aufgaben ändern erlauben",
    "README.fr.md": "Autoriser la modification des tâches existantes",
}


def _bundle_entry(text: str, bundle: str) -> str:
    """The entry of one bundle in the bundle list, continuation lines included."""
    lines = text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.lstrip().startswith(f"- `{bundle}`")), None
    )
    if start is None:
        return ""
    entry = [lines[start]]
    for line in lines[start + 1 :]:
        if line.lstrip().startswith("- ") or not line.startswith("    "):
            break
        entry.append(line)
    return " ".join(entry)


@pytest.mark.parametrize("readme", READMES, ids=lambda path: path.name)
def test_each_readme_lists_the_optional_note_tool_in_its_bundle(readme: Path) -> None:
    """Issue 58: the tool leaves with the notes bundle, so the bundle list has to name it."""
    entry = _bundle_entry(readme.read_text(encoding="utf-8"), "notes")
    assert "`notes_create`" in entry, "positive control: the entry of the bundle was found"
    assert "`notes_update`" in entry


def _switch_findings(name: str, text: str) -> list[str]:
    """What one README misses of the tasks_update switch, in the printed form."""
    findings: list[str] = []
    label = SWITCH_LABELS[name]
    switch_lines = [line for line in text.splitlines() if "NC_MCP_TASKS_UPDATE" in line]
    if not any(label in line for line in text.splitlines()):
        findings.append(f"{name}: the label {label!r} of the switch is missing")
    if not any("tasks_complete" not in line for line in switch_lines):
        findings.append(f"{name}: NC_MCP_TASKS_UPDATE appears only in the permission table")
    entry = _bundle_entry(text, "tasks")
    findings += [
        f"{name}: the tasks bundle does not name {tool}"
        for tool in sorted(MODIFY_TOOLS)
        if f"`{tool}`" not in entry
    ]
    return findings


@pytest.mark.parametrize("readme", READMES, ids=lambda path: path.name)
def test_each_readme_documents_the_tasks_update_switch(readme: Path) -> None:
    """Plan 33-09: the switch with its label, and the tasks bundle with its optional tools."""
    assert _switch_findings(readme.name, readme.read_text(encoding="utf-8")) == []


def test_the_switch_gate_reports_a_missing_label_and_bundle_tool() -> None:
    """Counter proof through the same function, on a text built for it."""
    text = (
        "- `tasks`: `tasks_search`, `tasks_read`, `tasks_create`, and `tasks_complete`,\n"
        "    `tasks_update` (only when enabled)\n"
        "- `talk`: `talk_browse`\n"
        "| `tasks_complete` | modify | ... `NC_MCP_TASKS_UPDATE` |\n"
    )
    assert _switch_findings("README.md", text) == [
        "README.md: the label 'Allow changing existing tasks' of the switch is missing",
        "README.md: NC_MCP_TASKS_UPDATE appears only in the permission table",
        "README.md: the tasks bundle does not name tasks_move",
    ]


def test_a_documented_tool_count_is_the_current_one_or_says_which_run_it_is_from() -> None:
    """IN-04: a page may record a run with an old count, it may not leave it unexplained.

    Two kinds of number live in ``docs/``. A statement about the product ("all 22 tools")
    has to be the number this registry answers. A dated evidence line ("connected, 15 tools
    listed") is a record of a run and stays as it was recorded, and a reader who counts both
    holds one of them for wrong unless the page says which is which. So a page that names a
    count other than the current one has to point at the file that holds the truth, and that
    pointer is this one: the number lives in a test, never in a document.
    """
    holder = "tests/contract/test_tool_surface.py"
    current = len(EXPECTED_TOOLS)
    unexplained: list[str] = []

    for page in [*sorted(DOCS.glob("*.md")), *READMES]:
        text = page.read_text(encoding="utf-8")
        explained = holder in text
        for number, line in _counted_tools(text):
            if number != current and not explained:
                unexplained.append(f"{page.name}: {line.strip()}")

    assert unexplained == [], (
        "a page naming a tool count other than "
        f"{current} has to point at {holder}: " + "; ".join(unexplained)
    )


def _counted_tools(text: str) -> Iterator[tuple[int, str]]:
    """Every place a page names a number of tools, with the line it stands in.

    The three words, because the three READMEs are one statement in three languages: an
    English page says "28 tools", the German one "28 Tools" and the French one
    "28 outils". Until 2026-12-06 this pattern knew the English word only, so the German
    and the French count could go stale while the gate stayed green, which is exactly what
    happened when contacts_create joined the default.
    """
    counts = re.compile(r"tools=(\d+)|(\d+)\s+(?:tools|Tools|outils)\b")
    for line in text.splitlines():
        for match in counts.finditer(line):
            yield int(match.group(1) or match.group(2)), line


def test_files_update_registration_respects_feature_flag():
    code = (
        "from mcp_connector.server import mcp; "
        "print(any(t.name == 'files_update' "
        "for t in mcp._tool_manager.list_tools()))"
    )

    env = os.environ.copy()
    env.pop("NC_MCP_FILES_UPDATE", None)
    disabled = subprocess.run(  # noqa: S603
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert disabled.stdout.strip() == "False"

    env["NC_MCP_FILES_UPDATE"] = "true"
    enabled = subprocess.run(  # noqa: S603
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    assert enabled.stdout.strip() == "True"


@pytest.mark.anyio
async def test_files_read_as_markdown_names_its_formats_and_is_read_only() -> None:
    """TOOL-14: a client that reads descriptions learns which four formats to send."""
    async with Client(mcp, raise_exceptions=True) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
    tool = tools["files_read_as_markdown"]
    for fmt in ("DOCX", "XLSX", "PPTX", "PDF"):
        assert fmt in (tool.description or ""), f"the description must name {fmt}"
    assert tool.annotations is not None
    assert tool.annotations.read_only_hint is True
    assert set(tool.input_schema["properties"]) == {"path", "offset"}


#: The instruction the server hands every client with the modifying task tools switched off:
#: the text before phase 33 (plan 33-09) plus the delete limit for tasks (plan 34-01, DOC-05).
#: Issue 84 adds the tool boundary of the reporter right after the first sentence, in his
#: measured wording: without it an assistant opened the web interface in 3 of 3 runs, with it
#: in 0 of 3.
TOOL_BOUNDARY_SENTENCE = (
    "Work on this Nextcloud only through these tools. If a request needs something they do "
    "not offer, such as sharing details or file versions, tell the user what is missing and "
    "stop. Do not open the Nextcloud web interface in a browser unless the user explicitly "
    "asks for it: opening a file there can modify it."
)
BASE_INSTRUCTION = (
    "Read and create content in the user's own Nextcloud. "
    + TOOL_BOUNDARY_SENTENCE
    + " Files are never deleted, moved, renamed or unconditionally overwritten."
    " Tasks are never deleted."
)
FILES_UPDATE_SENTENCE = (
    " Existing UTF-8 text files can be replaced with files_update, and only with a matching ETag."
)
#: With the attachment switch on as well (pull request 54) the sentence names both ways.
FILES_UPDATE_ATTACHMENT_SENTENCE = (
    " Existing files can be replaced with files_update (text as content, files of a supported "
    "known type as a ChatGPT attachment, PDF and images checked by their first bytes only), "
    "and only with a matching ETag."
)
FILES_MOVE_SENTENCE = (
    " A file can be moved into an existing folder with files_move, and only with a matching ETag."
)
TASKS_UPDATE_SENTENCE = (
    " Existing tasks can be completed, changed or moved with tasks_complete, tasks_update "
    "and tasks_move, and only with the ETag from tasks_read."
)


_PRINT_INSTRUCTIONS = (
    "import json; from mcp_connector.server import mcp; print(json.dumps(mcp.instructions))"
)


def _instructions(switches: dict[str, str]) -> str:
    """The server instruction of a fresh interpreter with exactly these switches set."""
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in SWITCHES and key != "NC_MCP_DISABLED_TOOLS"
    }
    env["PYTHONUTF8"] = "1"
    env.update(switches)
    done = subprocess.run(  # noqa: S603 - the interpreter of this test run, a fixed snippet
        [sys.executable, "-c", _PRINT_INSTRUCTIONS],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize(
    ("files", "attachment", "tasks", "expected"),
    [
        ("off", "off", "off", BASE_INSTRUCTION),
        ("on", "off", "off", BASE_INSTRUCTION + FILES_UPDATE_SENTENCE),
        # The attachment switch hangs on files_update: alone it changes nothing.
        ("off", "on", "off", BASE_INSTRUCTION),
        ("on", "on", "off", BASE_INSTRUCTION + FILES_UPDATE_ATTACHMENT_SENTENCE),
        ("off", "off", "on", BASE_INSTRUCTION + TASKS_UPDATE_SENTENCE),
        ("on", "off", "on", BASE_INSTRUCTION + FILES_UPDATE_SENTENCE + TASKS_UPDATE_SENTENCE),
        (
            "on",
            "on",
            "on",
            BASE_INSTRUCTION + FILES_UPDATE_ATTACHMENT_SENTENCE + TASKS_UPDATE_SENTENCE,
        ),
    ],
)
def test_the_instruction_names_the_modifying_task_tools_only_with_their_switch_on(
    files: str, attachment: str, tasks: str, expected: str
) -> None:
    """Plan 33-09: one sentence per switch, and the switch-off text stays byte for byte."""
    instruction = _instructions(
        {
            "NC_MCP_FILES_UPDATE": files,
            "NC_MCP_FILES_UPDATE_ATTACHMENT": attachment,
            "NC_MCP_TASKS_UPDATE": tasks,
        }
    )

    assert instruction == expected
    if tasks == "on":
        # Only the tools that are built are named, and every one of them is.
        for name in MODIFY_TOOLS:
            assert name in instruction


@pytest.mark.parametrize("others", ["off", "on"])
def test_the_instruction_names_files_move_only_with_its_switch_on(others: str) -> None:
    """Issue 52: with the switch on, "never moved" would be untrue and leaves the text."""
    switches = {
        "NC_MCP_FILES_UPDATE": others,
        "NC_MCP_FILES_UPDATE_ATTACHMENT": others,
        "NC_MCP_TASKS_UPDATE": others,
    }
    never = " Files are never deleted, moved, renamed or unconditionally overwritten."
    assert never in BASE_INSTRUCTION
    base = BASE_INSTRUCTION.replace(
        never, " Files are never deleted, renamed or unconditionally overwritten."
    )
    update = FILES_UPDATE_ATTACHMENT_SENTENCE if others == "on" else ""
    tasks = TASKS_UPDATE_SENTENCE if others == "on" else ""

    assert _instructions({**switches, "NC_MCP_FILES_MOVE": "on"}) == (
        base + update + FILES_MOVE_SENTENCE + tasks
    )
    assert "files_move" not in _instructions({**switches, "NC_MCP_FILES_MOVE": "off"})


@pytest.mark.parametrize("others", ["off", "on"])
def test_the_notes_update_switch_leaves_the_instruction_alone(others: str) -> None:
    """Issue 58: byte for byte the same text, so the 512 character check below, which leaves
    this switch out, holds with it on as well."""
    switches: dict[str, str] = dict.fromkeys(_INSTRUCTION_SWITCHES, others)

    assert _instructions({**switches, "NC_MCP_NOTES_UPDATE": "on"}) == _instructions(switches)


_WIRE_INSTRUCTIONS = """
import asyncio, json
from mcp import Client
from mcp_connector.server import mcp

async def main():
    async with Client(mcp, raise_exceptions=True) as client:
        return client.instructions

print(json.dumps(asyncio.run(main())))
"""

#: Every switch that can change the instructions (config.py, pull request 54), and the two
#: of Profile Fields and Forms. NC_MCP_NOTES_UPDATE changes tools/list only, see the test above.
_INSTRUCTION_SWITCHES = (
    "NC_MCP_FILES_UPDATE",
    "NC_MCP_FILES_UPDATE_ATTACHMENT",
    "NC_MCP_FILES_MOVE",
    "NC_MCP_TASKS_UPDATE",
    "NC_MCP_PROFILE_FIELDS_READ",
    "NC_MCP_FORMS",
)


@pytest.mark.parametrize(
    "combination",
    list(itertools.product(("off", "on"), repeat=len(_INSTRUCTION_SWITCHES))),
    ids=lambda combination: "-".join(combination),
)
def test_the_tool_boundary_sentence_ends_within_the_first_512_characters(
    combination: tuple[str, ...],
) -> None:
    """Issue 84: some clients read only the first 512 characters of the instructions.

    Read from the initialize answer of the in-memory client in a fresh interpreter, so the
    test sees what a client gets and not a constant of the code.
    """
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in _INSTRUCTION_SWITCHES and key != "NC_MCP_DISABLED_TOOLS"
    }
    env["PYTHONUTF8"] = "1"
    env.update(zip(_INSTRUCTION_SWITCHES, combination, strict=True))
    done = subprocess.run(  # noqa: S603 - the interpreter of this test run, a fixed snippet
        [sys.executable, "-c", _WIRE_INSTRUCTIONS],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    instruction = json.loads(done.stdout.strip().splitlines()[-1])

    first = "Read and create content in the user's own Nextcloud. "
    assert instruction.startswith(first + TOOL_BOUNDARY_SENTENCE)
    end = instruction.index("opening a file there can modify it.") + len(
        "opening a file there can modify it."
    )
    assert end <= 512, f"the tool boundary ends at character {end}, after the first 512"

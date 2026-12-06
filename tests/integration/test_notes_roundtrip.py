"""Notes round trip against a real Nextcloud 34 with the Notes app (opt-in).

The unit tests pin the shapes; only a real instance answers the two questions that matter
here: does the unified search provider ``notes`` exist and find a note that was created
seconds earlier, and is the title the server reports back really the truth (it sanitises
and numbers titles, so a second note with the same title comes back renamed).

Run it with::

    docker compose -f compose.test.yml up -d --wait
    bash scripts/bootstrap_test_nc.sh
    set -a && . ./.env.test && set +a && uv run pytest -m integration -q
"""

import os
import time
import uuid
from collections.abc import Iterator
from typing import Any

import canary_world as cw
import httpx
import pytest

from mcp_connector.config import normalize_base_url
from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients, capabilities
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import notes as notes_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


#: Every note this module creates (plan 36.1-13): its id without the prefix and its title.
#: The module removes exactly these at its end, never a note a run before it left behind.
_NOTES: list[tuple[str, str]] = []
#: The category of the notes of this module; Notes makes a folder of that name.
CATEGORY = "MCP"


def _note_made(created: dict[str, Any], title: str) -> dict[str, Any]:
    _NOTES.append((str(created["id"]).removeprefix("note:"), title))
    return created


def _children(harness: cw.Harness, folder: str) -> int:
    response = harness.request(
        "PROPFIND", harness.dav_url(folder), headers={"Depth": "1"}, content=b""
    )
    if response.status_code != 207:
        return -1
    return response.text.count("<d:response>") - 1


def _remove_notes(harness: cw.Harness, folder: str, folder_before: int) -> int:
    """Delete the notes of this module, their trash bin entries, and the category folder
    when the module made it and it is empty again; the rest that is left."""
    deleted = purged = rest = 0
    for note_id, title in dict.fromkeys(_NOTES):
        if harness.note_status(note_id) == 200:
            deleted += 1 if harness.delete_note(note_id) in (200, 204) else 0
        purged += len(harness.trash_entries(title))
        harness.purge_trash(title)
        rest += (1 if harness.note_status(note_id) == 200 else 0) + len(
            harness.trash_entries(title)
        )
    state = "vorher-da" if folder_before == 207 else "fehlt"
    if folder and folder_before == 404 and harness.stat(folder)[0] == 207:
        if _children(harness, folder) == 0:
            known = set(harness.trash_entries(CATEGORY))
            harness.delete(folder)
            origin = httpx.URL(harness.base_url)
            for href in harness.trash_entries(CATEGORY):
                if href not in known:
                    harness.request("DELETE", str(origin.copy_with(path=href, query=None)))
            gone = harness.stat(folder)[0] != 207
            state = "entfernt" if gone else "noch-da"
            rest += 0 if gone else 1
        else:
            state = "nicht-leer"
    print(
        f"RUECKBAU modul=notes_roundtrip notizen={len(_NOTES)} geloescht={deleted} "
        f"papierkorb={purged} kategorie_ordner={state} rest={rest}"
    )
    return rest


@pytest.fixture(scope="module", autouse=True)
def _remove_what_this_module_made() -> Iterator[None]:
    """Through the harness with the app password of the account, never through a tool."""
    url, user, password = (
        (os.environ.get(name) or "").strip()
        for name in ("NC_MCP_URL", "NC_MCP_USER", "NC_MCP_APP_PASSWORD")
    )
    if not (url and user and password):
        yield
        return
    harness = cw.Harness(cw.LiveEnv(normalize_base_url(url), user, password))
    folder, folder_before = "", 0
    settings = harness.request(
        "GET", f"{harness.base_url}{cw.NOTES_API}/settings", headers=_OCS_JSON
    )
    if settings.status_code == 200:
        notes_path = str(settings.json().get("notesPath") or "").strip("/")
        folder = f"/{notes_path}/{CATEGORY}" if notes_path else f"/{CATEGORY}"
        folder_before = harness.stat(folder)[0]
    try:
        yield
        rest = _remove_notes(harness, folder, folder_before) if _NOTES else 0
    finally:
        harness.close()
    assert rest == 0, f"{rest} notes of this module are still in the account or its trash bin"


_OCS_JSON = {"OCS-APIRequest": "true", "Accept": "application/json"}


def unique_title() -> str:
    return f"MCP-Test {time.strftime('%Y%m%d-%H%M%S')} {uuid.uuid4().hex[:8]}"


@pytest.fixture
def clients(live_env: dict[str, str | None]) -> NcClients:
    missing = [name for name, value in live_env.items() if not value]
    if missing:
        pytest.skip(f"no test Nextcloud configured (missing: {', '.join(sorted(missing))})")

    user = live_env["user"]
    assert user != "admin", "integration tests run as a normal user, never as admin"

    capabilities.clear_cache()
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False, timeout=30.0),
        creds=Credentials(
            base_url=normalize_base_url(str(live_env["base_url"])),
            user=str(user),
            secret=str(live_env["secret"]),
        ),
    )


async def test_capabilities_report_the_installed_notes_app(clients: NcClients) -> None:
    caps = await capabilities.load(clients)

    assert caps.notes_available is True, "the bootstrap installs the Notes app"
    assert any(version.startswith("1.") for version in caps.notes_api_versions), (
        f"assumption A5: Notes still speaks the v1 API (got {caps.notes_api_versions})"
    )


async def test_create_search_and_read_are_one_round_trip(clients: NcClients) -> None:
    title = unique_title()
    content = f"# {title}\nGrüße aus Hamburg, Straße 1\n"

    created = _note_made(
        await notes_tools.create(clients, title=title, content=content, category=CATEGORY),
        title,
    )
    assert created["title"] == title
    assert created["id"].startswith("note:")

    found = await notes_tools.search(clients, query=title.split()[-1])
    ids = [hit["id"] for hit in found["results"]]
    assert created["id"] in ids, f"the note must be findable via the notes search provider: {found}"

    read = await notes_tools.read(clients, note_id=created["id"])
    assert read["id"] == created["id"]
    assert read["content"] == content
    assert read["title"] == created["title"]
    assert read["category"] == CATEGORY


async def test_the_server_title_wins_over_the_requested_one(clients: NcClients) -> None:
    """Notes numbers a colliding title; whatever it answers is what the model must see."""
    title = unique_title()
    first = _note_made(
        await notes_tools.create(clients, title=title, content="erste Notiz\n"), title
    )
    second = _note_made(
        await notes_tools.create(clients, title=title, content="zweite Notiz\n"), title
    )

    assert first["id"] != second["id"]
    read_second = await notes_tools.read(clients, note_id=second["id"])
    assert read_second["title"] == second["title"], (
        "the title returned by create must be the one stored on the server"
    )


async def test_reading_an_unknown_note_reports_not_found(clients: NcClients) -> None:
    with pytest.raises(ToolError) as excinfo:
        await notes_tools.read(clients, note_id="note:99999999")

    assert excinfo.value.hint

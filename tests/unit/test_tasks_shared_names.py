"""The task tools name shared lists without their owner, on every way out.

D-36.1-01, D-36.1-02 and D-36.1-04 with ENTSCHEID t-36-f-07=b: a task list another account
shared into this one keeps its name only without exactly " (<owner-displayname>)" at its
end. When that suffix does not match or the owner name is missing, the name is the part of
the URI in front of the share marker, and the key when nothing is left of it (D-32-14); the
raw display name is never used. Own lists keep their names.

The owner names of the second audit of phase 36 (unbalanced parentheses, T-36-F-07) and of
the live run stand in the discovery below. Every answer, ``degraded`` entry, message and
hint goes through the scanner of this file, never through ``shared_names.public_name`` or
``TaskList.name`` (R9). Each test names the line of the inventory
``raw/36.1-01-inventur.txt`` it covers in a comment ``ort=``.
"""

import ast
import base64
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape

import guard_routes
import httpx
import pytest
import respx
import task_store

from mcp_connector import ids
from mcp_connector.errors import ConflictError, ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import tasks as tasks_client
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import chatgpt
from mcp_connector.tools import search as search_tools
from mcp_connector.tools import tasks as tasks_tools

BASE = task_store.BASE
HOME = task_store.CALENDAR_HOME
HOME_PATH = task_store.HOME_PATH
NX = "http://nextcloud.com/ns"
SRC = Path(__file__).resolve().parents[2] / "src" / "mcp_connector"
PROVIDERS_URL = f"{BASE}/ocs/v2.php/search/providers"

#: The account id of the owner of every shared list; it must not show up anywhere.
OWNER_ID = "aliceSECRETID"
UMLAUT_A = chr(0xE4)
BAERBEL = "B" + UMLAUT_A + "rbel"

OWNER_FORMS = [
    "Bob :)",
    "Bob)",
    "(Bob",
    "Bob ((x)",
    "x) (y",
    "Bob) Team2 (Al",
    BAERBEL + ") (Probe :)",
    BAERBEL + " Probe",
    OWNER_ID,
]


@dataclass(frozen=True)
class TaskListEntry:
    """One task list of the discovery fixture and the name every answer must carry."""

    uri: str
    display: str | None
    owner: str | None
    label: str
    writable: bool = True

    @property
    def shared(self) -> bool:
        return "_shared_by_" in self.uri

    @property
    def key(self) -> str:
        return ids.task_list_key(self.uri)

    @property
    def url(self) -> str:
        return f"{HOME}{quote(self.uri, safe='')}/"


def _shared(stem: str) -> str:
    return f"{stem}_shared_by_{OWNER_ID}"


EINKAUF = TaskListEntry("einkauf", "Einkauf", None, "Einkauf")
TEAM = TaskListEntry(_shared("team"), "Team (Bob :))", "Bob :)", "Team")
KLAMMER = TaskListEntry(_shared("klammer"), "Klammer (Bob))", "Bob)", "Klammer")
OFFEN = TaskListEntry(_shared("offen"), "Offen ((Bob)", "(Bob", "Offen")
TIEF = TaskListEntry(_shared("tief"), "Tief (Bob ((x))", "Bob ((x)", "Tief")
XY = TaskListEntry(_shared("xy"), "Xy (x) (y)", "x) (y", "Xy")
ZWEI = TaskListEntry(_shared("team2"), "Zwei (Bob) Team2 (Al)", "Bob) Team2 (Al", "Zwei")
FREMD = TaskListEntry(_shared("fremd"), f"Fremd ({BAERBEL} Probe)", None, "fremd")
LEER = TaskListEntry(_shared("leer"), None, None, "leer")
NAMENLOS = TaskListEntry(_shared(""), None, None, "")  # label: the key, see test below
KONTO = TaskListEntry(_shared("konto"), f"Konto ({OWNER_ID})", OWNER_ID, "Konto")
MESSE = TaskListEntry(
    _shared("messe"), f"Messe ({BAERBEL}) (Probe :))", f"{BAERBEL}) (Probe :)", "Messe"
)
LESEN = TaskListEntry(_shared("lesen"), "Lesen (Bob :))", "Bob :)", "Lesen", writable=False)
BACKSLASH = TaskListEntry("a\\b_shared_by_" + OWNER_ID, "Backslash (Bob :))", "Bob :)", "Backslash")

#: Only for the name rule itself: an own list whose name looks like a share, and a shared
#: list whose name is honestly "Falsch (x)" of an owner "y". Both names would trip the
#: scanner on purpose, so they stay out of the tool answers.
PRIVAT = TaskListEntry("privat", "Privat (Bob))", None, "Privat (Bob))")
FALSCH = TaskListEntry(_shared("falsch"), "Falsch (x) (y)", "y", "Falsch (x)")

TOOL_LISTS = [
    EINKAUF,
    TEAM,
    KLAMMER,
    OFFEN,
    TIEF,
    XY,
    ZWEI,
    FREMD,
    LEER,
    NAMENLOS,
    KONTO,
    MESSE,
    LESEN,
    BACKSLASH,
]
READABLE = [entry for entry in TOOL_LISTS if entry is not BACKSLASH]
SHARED_ONLY = [entry for entry in TOOL_LISTS if entry.shared]


# --------------------------------------------------------------------------------------
# The scanner of this file
# --------------------------------------------------------------------------------------

_SPLIT = re.compile(r"[()\s:]+")
_SEGMENT = re.compile(r"[A-Za-z0-9+/=_%-]{8,}")
_LABELS = " ".join(entry.label for entry in TOOL_LISTS)


def _decoded_views(text: str) -> list[str]:
    views = [text, unquote(text)]
    for candidate in _SEGMENT.findall(text) + _SEGMENT.findall(unquote(text)):
        for piece in candidate.split("/"):
            if len(piece) < 8:
                continue
            padded = piece + "=" * (-len(piece) % 4)
            for decoder in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    views.append(decoder(padded).decode("utf-8", errors="ignore"))
                except ValueError:
                    continue
    return views


def _needles() -> set[str]:
    needles = {"_shared_by_", OWNER_ID}
    for owner in OWNER_FORMS:
        needles.add(owner.strip())
        for part in _SPLIT.split(owner):
            if len(part) >= 3 and part.casefold() not in _LABELS.casefold():
                needles.add(part)
    return needles


def leaks(output: str) -> list[str]:
    """Every owner form, each part of it from three characters, the account id, the marker."""
    found: list[str] = []
    for view in _decoded_views(output):
        folded = view.casefold()
        for needle in _needles():
            if needle and needle.casefold() in folded and needle not in found:
                found.append(needle)
    return found


def dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def error_text(error: ToolError) -> str:
    return f"{error.message} {error.hint}"


def test_the_scanner_finds_the_owner_raw_and_in_a_base64_link() -> None:
    assert leaks("Team (Bob :))")
    assert leaks("Xy (x) (y)")
    assert leaks("Zwei (Bob) Team2 (Al)")
    assert leaks(f"Fremd ({BAERBEL} Probe)")
    assert leaks(quote(TEAM.uri))
    path = f"{HOME_PATH}{TEAM.uri}/"
    link = "http://nc.test/x/" + base64.urlsafe_b64encode(path.encode()).decode()
    assert "_shared_by_" not in link
    assert leaks(link)
    assert not leaks("Team, Klammer, Offen, Tief, Xy, Zwei, fremd, leer, Konto, Messe, Lesen")


# --------------------------------------------------------------------------------------
# Fixtures: discovery, tasks
# --------------------------------------------------------------------------------------

_OK = "<d:status>HTTP/1.1 200 OK</d:status>"
_MISSING = "<d:status>HTTP/1.1 404 Not Found</d:status>"


def _response(entry: TaskListEntry) -> str:
    name = f"<d:displayname>{escape(entry.display)}</d:displayname>" if entry.display else ""
    owner = (
        f"<nx:owner-displayname>{escape(entry.owner)}</nx:owner-displayname>" if entry.owner else ""
    )
    privilege = "<d:privilege><d:write/></d:privilege>" if entry.writable else ""
    share = (
        f"<oc:read-only>{'0' if entry.writable else '1'}</oc:read-only>"
        if entry.shared
        else "<oc:invite/>"
    )
    missing = ("" if entry.display else "<d:displayname/>") + (
        "" if entry.owner else "<nx:owner-displayname/>"
    )
    found = (
        f"{name}<d:resourcetype><d:collection/><cal:calendar/></d:resourcetype>"
        '<cal:supported-calendar-component-set><cal:comp name="VTODO"/>'
        "</cal:supported-calendar-component-set>"
        "<d:current-user-privilege-set><d:privilege><d:read/></d:privilege>"
        f"{privilege}</d:current-user-privilege-set>{share}{owner}"
    )
    parts = [f"<d:propstat><d:prop>{found}</d:prop>{_OK}</d:propstat>"]
    if missing:
        parts.append(f"<d:propstat><d:prop>{missing}</d:prop>{_MISSING}</d:propstat>")
    href = f"{HOME_PATH}{quote(entry.uri, safe='')}/"
    return f"<d:response><d:href>{href}</d:href>{''.join(parts)}</d:response>"


def discovery(entries: list[TaskListEntry]) -> str:
    home = (
        f"<d:response><d:href>{HOME_PATH}</d:href><d:propstat><d:prop>"
        f"<d:resourcetype><d:collection/></d:resourcetype></d:prop>{_OK}</d:propstat>"
        "</d:response>"
    )
    return (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:cal="urn:ietf:params:xml:ns:caldav" xmlns:oc="http://owncloud.org/ns" '
        f'xmlns:nx="{NX}">{home}{"".join(_response(entry) for entry in entries)}'
        "</d:multistatus>"
    )


def dav(body: str, status: int = 207) -> httpx.Response:
    return httpx.Response(status, text=body, headers={"Content-Type": "application/xml"})


def vtodo(uid: str, summary: str, *lines: str) -> str:
    body = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//test//EN",
        "BEGIN:VTODO",
        f"UID:{uid}",
        "DTSTAMP:20261111T120000Z",
        "LAST-MODIFIED:20261111T120000Z",
        f"SUMMARY:{summary}",
        "STATUS:NEEDS-ACTION",
        *lines,
        "END:VTODO",
        "END:VCALENDAR",
    ]
    return "\r\n".join(body) + "\r\n"


@pytest.fixture(autouse=True)
def _no_kein_ki_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, task_store.USER, "app-password-test"),
    )


def mock_discovery(
    mock: respx.MockRouter, entries: list[TaskListEntry] | None = None
) -> respx.Route:
    return mock.route(method="PROPFIND", url=HOME).mock(
        return_value=dav(discovery(TOOL_LISTS if entries is None else entries))
    )


class OpaqueStore(task_store.TaskStore):
    """A task store whose ETags are opaque like the ones of Nextcloud, not built from the URI."""

    def _fresh_etag(self) -> str:
        self._counter += 1
        return f'"etag-{self._counter}"'


def object_name(entry: TaskListEntry) -> str:
    """One object name per list, so a relocation never meets a taken name."""
    return f"t-{entry.key}.ics"


def stores(mock: respx.MockRouter, *entries: TaskListEntry) -> dict[str, task_store.TaskStore]:
    """One store per list with one task; REPORT, GET, PUT and the relocation."""
    found: dict[str, task_store.TaskStore] = {}
    for entry in entries:
        store = OpaqueStore(entry.uri)
        store.add(object_name(entry), vtodo(f"uid-{entry.key}", f"Aufgabe {entry.label}"))
        found[entry.uri] = store
    task_store.mount(mock, *found.values())
    return found


def task_id(entry: TaskListEntry, name: str | None = None) -> str:
    return ids.encode_task(entry.key, name if name is not None else object_name(entry))


def etag_of(found: dict[str, task_store.TaskStore], entry: TaskListEntry) -> str:
    return found[entry.uri].etag(object_name(entry))


# --------------------------------------------------------------------------------------
# The name rule in the discovery
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        (TEAM, "Team"),
        (KLAMMER, "Klammer"),
        (OFFEN, "Offen"),
        (TIEF, "Tief"),
        (XY, "Xy"),
        (ZWEI, "Zwei"),
        (FALSCH, "Falsch (x)"),
        (FREMD, "fremd"),
        (LEER, "leer"),
        (KONTO, "Konto"),
        (MESSE, "Messe"),
        (LESEN, "Lesen"),
        (BACKSLASH, "Backslash"),
        (PRIVAT, "Privat (Bob))"),
        (EINKAUF, "Einkauf"),
    ],
    ids=lambda value: value if isinstance(value, str) else value.uri.split("_shared_by_")[0],
)
def test_the_discovery_names_each_list_after_the_rule(entry: TaskListEntry, expected: str) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:357 (own), :361 (rule), :367 (fallback)
    (found,) = tasks_client.parse_task_home(discovery([entry]), home_path=HOME_PATH)
    assert found.name == expected
    assert found.shared is entry.shared
    if entry.shared and entry is not FALSCH:
        assert not leaks(found.name)


def test_a_shared_list_without_anything_in_front_of_the_marker_is_named_by_its_key() -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:368
    (found,) = tasks_client.parse_task_home(discovery([NAMENLOS]), home_path=HOME_PATH)
    assert re.fullmatch(r"s[0-9a-f]{16}", found.name)
    assert found.name == found.key


def test_no_list_of_the_tool_fixture_carries_an_owner_in_its_name_or_repr() -> None:
    lists = tasks_client.parse_task_home(discovery(TOOL_LISTS), home_path=HOME_PATH)
    assert len(lists) == len(TOOL_LISTS)
    for found in lists:
        if found.shared:
            assert not leaks(found.name)
            assert not leaks(found.key)
            assert not leaks(repr(found))


def test_tasks_names_lists_through_the_shared_helper() -> None:
    tree = ast.parse((SRC / "nextcloud" / "clients" / "tasks.py").read_text(encoding="utf-8"))
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "public_name"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "shared_names"
    ]
    assert calls
    assert "SHARED_TASK_LIST" in (SRC / "nextcloud" / "clients" / "tasks.py").read_text(
        encoding="utf-8"
    )


# --------------------------------------------------------------------------------------
# tasks_search
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_search_names_every_list_by_its_public_name(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:560 (_list_info) and :307 (degraded, backslash)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        stores(mock, *READABLE)
        result = await tasks_tools.search_tasks(clients)

    names = {hit["list"]["name"] for hit in result["tasks"]}
    expected = {entry.label for entry in READABLE if entry is not NAMENLOS}
    assert expected <= names
    assert result["degraded"] == [{"list": "Backslash", "reason": result["degraded"][0]["reason"]}]
    assert not leaks(dump(result))


@pytest.mark.anyio
@pytest.mark.parametrize(
    "failure",
    [httpx.Response(403), httpx.Response(503), httpx.ReadTimeout("slow")],
    ids=["403", "503", "timeout"],
)
async def test_a_failing_shared_list_is_degraded_without_its_owner(
    clients: NcClients, failure: httpx.Response | Exception
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:307 and src/mcp_connector/nextcloud/clients/tasks.py:465
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, [EINKAUF, TEAM, XY])
        found = stores(mock, EINKAUF, TEAM, XY)
        found[TEAM.uri].report_answer = failure
        result = await tasks_tools.search_tasks(clients)

    assert [item["list"] for item in result["degraded"]] == ["Team"]
    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_when_every_list_fails_the_error_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:465
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, [TEAM, KLAMMER, BACKSLASH])
        found = stores(mock, TEAM, KLAMMER)
        for store in found.values():
            store.report_answer = httpx.Response(403)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.search_tasks(clients)

    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_an_unknown_list_name_lists_only_public_names(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:377
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.search_tasks(clients, list_name="Nirgends")

    text = error_text(caught.value)
    assert "Team" in text
    assert not leaks(text)


@pytest.mark.anyio
async def test_the_raw_name_with_the_owner_is_not_echoed(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:377 (the caller sends the raw display name)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.search_tasks(clients, list_name=TEAM.uri)

    assert not leaks(error_text(caught.value))


# --------------------------------------------------------------------------------------
# tasks_read and fetch
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("entry", [TEAM, XY, FREMD, LESEN], ids=lambda e: e.label)
async def test_read_names_the_shared_list_without_its_owner(
    clients: NcClients, entry: TaskListEntry
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:560 and src/mcp_connector/ids.py:149
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        stores(mock, entry)
        result = await tasks_tools.read_task(clients, task_id=task_id(entry))

    assert result["list"]["name"] == entry.label
    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_an_unknown_task_in_a_shared_list_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:594 and src/mcp_connector/nextcloud/clients/tasks.py:505
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        stores(mock, TEAM)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.read_task(clients, task_id=task_id(TEAM, "fehlt.ics"))

    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
@pytest.mark.parametrize("entry", [TEAM, ZWEI, FREMD], ids=lambda e: e.label)
async def test_fetch_of_a_shared_task_names_the_list_and_links_the_start_page(
    clients: NcClients, entry: TaskListEntry
) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:361 via chatgpt.fetch
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        stores(mock, entry)
        result = await chatgpt.fetch(clients, task_id(entry))

    assert result["metadata"]["list"] == entry.label
    assert result["url"] == f"{BASE}/index.php/apps/tasks/"
    assert not leaks(dump(result))


# --------------------------------------------------------------------------------------
# tasks_create
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_without_own_list_the_candidates_name_shared_lists_by_key(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:401 and :1038
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, SHARED_ONLY)
        put = mock.route(method="PUT").mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError) as caught:
            await tasks_tools.create_task(clients, summary="Neu")

    assert put.call_count == 0
    text = error_text(caught.value)
    assert f"Team (shared, key {TEAM.key})" in text or f"Team (key {TEAM.key}, shared)" in text
    assert not leaks(text)


@pytest.mark.anyio
@pytest.mark.parametrize("status", [403, 404, 412])
async def test_a_refused_write_into_a_shared_list_names_no_owner(
    clients: NcClients, status: int
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:2007 (and :988 to :1012)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock.route(method="PUT", url__startswith=TEAM.url).mock(return_value=httpx.Response(status))
        with pytest.raises(ToolError) as caught:
            await tasks_tools.create_task(clients, summary="Neu", list_name="Team")

    if status == 412:
        assert isinstance(caught.value, ConflictError)
    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_a_write_into_a_shared_list_answers_with_its_public_name(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:560
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        put = mock.route(method="PUT", url__startswith=TEAM.url).mock(
            return_value=httpx.Response(201, headers={"ETag": '"e1"'})
        )
        mock.route(method="GET", url__startswith=TEAM.url).mock(return_value=httpx.Response(404))
        result = await tasks_tools.create_task(clients, summary="Neu", list_name="Team")

    assert put.call_count == 1
    assert result["list"]["name"] == "Team"
    assert result["id"].startswith(f"task:{TEAM.key}:")
    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_a_read_only_shared_list_is_refused_without_its_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:2007
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        put = mock.route(method="PUT").mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError) as caught:
            await tasks_tools.create_task(clients, summary="Neu", list_name="Lesen")

    assert put.call_count == 0
    assert "Lesen" in error_text(caught.value)
    assert not leaks(error_text(caught.value))


# --------------------------------------------------------------------------------------
# tasks_complete, tasks_update, tasks_move
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_complete_in_a_shared_list_names_it_without_its_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:538
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, TEAM)
        result = await tasks_tools.complete_task(
            clients,
            task_id=task_id(TEAM),
            etag=etag_of(found, TEAM),
            completed=True,
        )

    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_complete_in_a_read_only_shared_list_is_refused_without_its_owner(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:1522
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, LESEN)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.complete_task(
                clients,
                task_id=task_id(LESEN),
                etag=etag_of(found, LESEN),
                completed=True,
            )

    assert found[LESEN.uri].writes == []
    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_a_stale_etag_in_a_shared_list_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:1522
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        stores(mock, KLAMMER)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.complete_task(
                clients, task_id=task_id(KLAMMER), etag='"alt"', completed=True
            )

    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_update_in_a_shared_list_names_it_without_its_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:538 and src/mcp_connector/tools/tasks.py:560
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, OFFEN)
        result = await tasks_tools.update_task(
            clients,
            task_id=task_id(OFFEN),
            etag=etag_of(found, OFFEN),
            summary="Neuer Titel",
        )

    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_update_with_a_server_refusal_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:629 (_check_change)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, TIEF)
        found[TIEF.uri].fail[object_name(TIEF)] = 403
        with pytest.raises(ToolError) as caught:
            await tasks_tools.update_task(
                clients,
                task_id=task_id(TIEF),
                etag=etag_of(found, TIEF),
                summary="Neuer Titel",
            )

    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_move_between_shared_lists_names_both_without_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:572 and src/mcp_connector/tools/tasks.py:1985
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, TEAM, ZWEI)
        result = await tasks_tools.move_task(
            clients,
            task_id=task_id(TEAM),
            etag=etag_of(found, TEAM),
            list_name="Zwei",
        )

    assert object_name(TEAM) in found[ZWEI.uri].objects
    assert not leaks(dump(result))


@pytest.mark.anyio
async def test_move_into_a_read_only_shared_list_is_refused_without_owner(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:2039
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, EINKAUF, LESEN)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.move_task(
                clients,
                task_id=task_id(EINKAUF),
                etag=etag_of(found, EINKAUF),
                list_name="Lesen",
            )

    assert not found[EINKAUF.uri].writes
    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_move_to_an_unknown_target_lists_public_names_only(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/tasks.py:2045
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, MESSE)
        with pytest.raises(ToolError) as caught:
            await tasks_tools.move_task(
                clients,
                task_id=task_id(MESSE),
                etag=etag_of(found, MESSE),
                list_name="Nirgends",
            )

    assert not leaks(error_text(caught.value))


@pytest.mark.anyio
async def test_a_failed_relocation_out_of_a_shared_list_names_no_owner(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:650 (_check_relocation)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        found = stores(mock, KONTO, EINKAUF)
        found[KONTO.uri].fail[object_name(KONTO)] = 403
        try:
            outcome = dump(
                await tasks_tools.move_task(
                    clients,
                    task_id=task_id(KONTO),
                    etag=etag_of(found, KONTO),
                    list_name="Einkauf",
                )
            )
        except ToolError as error:
            outcome = error_text(error)

    assert [method for method, _name, _match in found[KONTO.uri].writes] == ["MOVE"]
    assert not leaks(outcome)


# --------------------------------------------------------------------------------------
# unified_search: the subline of a hit (D-32-17)
# --------------------------------------------------------------------------------------


def _hit(entry: TaskListEntry, subline: str) -> dict[str, Any]:
    return {
        "title": f"Aufgabe {entry.label}",
        "subline": subline,
        "resourceUrl": f"{BASE}/apps/tasks/calendars/{entry.uri}/tasks/t1.ics",
        "attributes": [],
    }


def _ocs(data: Any) -> dict[str, Any]:
    return {"ocs": {"meta": {"status": "ok", "statuscode": 200}, "data": data}}


@pytest.mark.anyio
async def test_unified_search_hits_of_shared_lists_name_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/tasks.py:391 via src/mcp_connector/tools/search.py:530
    entries = [
        _hit(TEAM, "Due on Nov 20, 2026 (Team (Bob :)))"),
        _hit(KLAMMER, "(Klammer (Bob)))"),
        _hit(ZWEI, "Due on Nov 21, 2026 (Zwei (Bob) Team2 (Al))"),
        _hit(FREMD, f"Due on Nov 22, 2026 (Fremd ({BAERBEL} Probe))"),
        _hit(MESSE, f"Due on Nov 23, 2026 (Messe ({BAERBEL}) (Probe :)))"),
    ]
    page = {"name": "Tasks", "isPaginated": False, "entries": entries, "cursor": None}
    with respx.mock(assert_all_called=False) as mock:
        mock.get(PROVIDERS_URL).mock(
            return_value=httpx.Response(200, json=_ocs([{"id": "tasks", "name": "Tasks"}]))
        )
        mock.get(f"{PROVIDERS_URL}/tasks/search").mock(
            return_value=httpx.Response(200, json=_ocs(page))
        )
        mock_discovery(mock)
        result = await search_tools.unified_search(clients, query="Aufgabe")

    sublines = {hit["title"]: hit.get("subline") for hit in result["results"]}
    assert sublines["Aufgabe Team"] == "Due on Nov 20, 2026 (Team)"
    assert sublines["Aufgabe Klammer"] == "(Klammer)"
    assert sublines["Aufgabe Zwei"] == "Due on Nov 21, 2026 (Zwei)"
    assert sublines["Aufgabe Messe"] == "Due on Nov 23, 2026 (Messe)"
    assert sublines["Aufgabe fremd"] is None
    for hit in result["results"]:
        assert hit["url"] == f"{BASE}/index.php/apps/tasks/"
    assert not leaks(dump(result))

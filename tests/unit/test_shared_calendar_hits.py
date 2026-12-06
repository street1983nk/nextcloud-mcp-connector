"""fetch, search, unified_search and prepare_context name shared calendars without their owner.

SHARE-01 of phase 36.1 for the ways that cross the tool families, after the owner decisions
q-361-01=a (the event id of a shared calendar carries the key ``s`` plus sixteen hex
characters, ``fetch`` resolves it through the discovery and still takes the old id with the
URI) and q-361-03=a (a search hit whose link carries the marker gets the neutral start page of
the Calendar app, the guard holds for every ``url`` hit, also percent encoded and inside a
base64 segment). Own calendars keep their answers.

The link form of the calendar provider follows the inventory (``raw/36.1-01-inventur.txt``,
QUELLE stable34 and stable35): ``/apps/calendar/edit/<base64 of the DAV path>`` with the
subline "<date> (<calendar display name>)".

Every answer, message and hint goes through the scanner of this file, never through a helper
of the implementation (R9). Each test names the inventory line it covers in a comment ``ort=``.
"""

import base64
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape

import guard_routes
import httpx
import pytest
import respx

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import chatgpt
from mcp_connector.tools import context as context_tools
from mcp_connector.tools import mail as mail_tools
from mcp_connector.tools import search as search_tools
from mcp_connector.tools import talk as talk_tools

BASE = "http://nc.test"
HOME_PATH = "/remote.php/dav/calendars/alice/"
HOME = f"{BASE}{HOME_PATH}"
PROVIDERS_URL = f"{BASE}/ocs/v2.php/search/providers"
NX = "http://nextcloud.com/ns"
CALENDAR_START = f"{BASE}/index.php/apps/calendar/"
TASKS_START = f"{BASE}/index.php/apps/tasks/"

OWNER_ID = "aliceSECRETID"
UMLAUT_A = chr(0xE4)
UMLAUT_O = chr(0xF6)
BAERBEL = "B" + UMLAUT_A + "rbel"

#: The owner names every scan looks for (36.1-RULES.md section 9a) plus the two of this file.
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
class Cal:
    uri: str
    display: str
    owner: str
    label: str

    @property
    def key(self) -> str:
        if "_shared_by_" not in self.uri:
            return self.uri
        return "s" + hashlib.sha256(self.uri.encode("utf-8")).hexdigest()[:16]

    @property
    def url(self) -> str:
        return f"{HOME}{quote(self.uri, safe='')}/"


PERSONAL = Cal(
    "personal", "Pers" + UMLAUT_O + "nlich", "Alice Example", "Pers" + UMLAUT_O + "nlich"
)
PROJEKT = Cal(
    f"projekt_shared_by_{OWNER_ID}", f"Projekt ({BAERBEL} Probe)", f"{BAERBEL} Probe", "Projekt"
)
XY = Cal(f"xy_shared_by_{OWNER_ID}", "Xy (x) (y)", "x) (y", "Xy")
ALL = [PERSONAL, PROJEKT, XY]


# --------------------------------------------------------------------------------------
# The scanner of this file
# --------------------------------------------------------------------------------------

_SPLIT = re.compile(r"[()\s:]+")
_TOKEN = re.compile(r"[A-Za-z0-9+/=_%.\-]{8,}")
_NAMES = " ".join(entry.label for entry in ALL) + " a shared calendar"


def _unquoted(text: str) -> list[str]:
    views = [text]
    for _ in range(3):
        views.append(unquote(views[-1]))
    return views


def _decoded(token: str) -> list[str]:
    pieces = token.split("/")
    found: list[str] = []
    for start in range(len(pieces)):
        for stop in range(start + 1, len(pieces) + 1):
            candidate = "/".join(pieces[start:stop]).rstrip("=")
            if len(candidate) < 8:
                continue
            padded = candidate + "=" * (-len(candidate) % 4)
            for decoder in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    found.append(decoder(padded).decode("utf-8", errors="ignore"))
                except ValueError:
                    continue
    return found


def _views(text: str) -> list[str]:
    views = _unquoted(text)
    for view in list(views):
        for token in _TOKEN.findall(view):
            for decoded in _decoded(token):
                views.extend(_unquoted(decoded))
    return views


def _needles() -> set[str]:
    needles = {"_shared_by_", OWNER_ID}
    for owner in OWNER_FORMS:
        needles.add(owner.strip())
        for part in _SPLIT.split(owner):
            if len(part) >= 3 and part.casefold() not in _NAMES.casefold():
                needles.add(part)
    return needles


def leaks(output: str) -> list[str]:
    found: list[str] = []
    needles = _needles()
    for view in _views(output):
        folded = view.casefold()
        for needle in needles:
            if needle.casefold() in folded and needle not in found:
                found.append(needle)
    return found


def dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def error_text(error: ToolError) -> str:
    return f"{error.message} {error.hint}"


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _b64url(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii").rstrip("=")


def _dav_path(entry: Cal, object_name: str) -> str:
    return f"{HOME_PATH}{entry.uri}/{object_name}"


def _slash_object() -> str:
    """An object name whose standard base64 path carries a ``/`` and a ``+``."""
    for number in range(1000):
        name = f"ev-{number}~?~?~?.ics"
        encoded = _b64(_dav_path(PROJEKT, name))
        if "/" in encoded and "+" in encoded:
            return name
    raise AssertionError("no object name gives a slash and a plus")


SLASH_OBJECT = _slash_object()


def test_the_scanner_finds_the_owner_raw_encoded_and_in_a_base64_link() -> None:
    assert leaks(f"Projekt ({BAERBEL} Probe)")
    assert leaks("Xy (x) (y)")
    assert leaks(f"{BASE}/apps/calendar/p/projekt%5Fshared%5Fby%5Fx")
    path = _dav_path(PROJEKT, "x.ics")
    for link in (
        f"{BASE}/index.php/apps/calendar/edit/{_b64(path)}",
        f"{BASE}/index.php/apps/calendar/edit/{_b64url(path)}",
        f"{BASE}/index.php/apps/calendar/edit/{_b64(_dav_path(PROJEKT, SLASH_OBJECT))}",
        f"{BASE}/index.php/apps/calendar/edit/{quote(_b64(path), safe='')}",
    ):
        assert "_shared_by_" not in link
        assert OWNER_ID not in link
        assert leaks(link), link
    assert not leaks(f"Projekt, Xy, a shared calendar, {CALENDAR_START}, {TASKS_START}")
    own = f"{BASE}/index.php/apps/calendar/edit/{_b64(_dav_path(PERSONAL, 'x.ics'))}"
    assert not leaks(own)


# --------------------------------------------------------------------------------------
# Fixtures
# --------------------------------------------------------------------------------------

_EVENT_PROPS = (
    "<d:resourcetype><d:collection/><cal:calendar/></d:resourcetype>"
    '<cal:supported-calendar-component-set><cal:comp name="VEVENT"/>'
    "</cal:supported-calendar-component-set>"
)
_OK = "<d:status>HTTP/1.1 200 OK</d:status>"


def _response(entry: Cal) -> str:
    props = (
        f"<d:displayname>{escape(entry.display)}</d:displayname>{_EVENT_PROPS}"
        f"<nx:owner-displayname>{escape(entry.owner)}</nx:owner-displayname>"
    )
    href = f"{HOME_PATH}{quote(entry.uri, safe='')}/"
    return (
        f"<d:response><d:href>{href}</d:href>"
        f"<d:propstat><d:prop>{props}</d:prop>{_OK}</d:propstat></d:response>"
    )


def discovery(entries: list[Cal]) -> str:
    home = (
        f"<d:response><d:href>{HOME_PATH}</d:href><d:propstat><d:prop>"
        f"<d:resourcetype><d:collection/></d:resourcetype></d:prop>{_OK}</d:propstat>"
        "</d:response>"
    )
    return (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:cal="urn:ietf:params:xml:ns:caldav" xmlns:cs="http://calendarserver.org/ns/" '
        f'xmlns:nx="{NX}">{home}{"".join(_response(entry) for entry in entries)}'
        "</d:multistatus>"
    )


def dav(body: str, status: int = 207) -> httpx.Response:
    return httpx.Response(status, text=body, headers={"Content-Type": "application/xml"})


def ics(summary: str, start: datetime | None = None) -> str:
    begin = start or datetime(2026, 9, 10, 8, 0, tzinfo=UTC)
    end = begin + timedelta(hours=1)
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//test//EN\r\nBEGIN:VEVENT\r\n"
        f"UID:u-{summary}\r\nDTSTAMP:20260901T000000Z\r\n"
        f"DTSTART:{begin.strftime('%Y%m%dT%H%M%SZ')}\r\n"
        f"DTEND:{end.strftime('%Y%m%dT%H%M%SZ')}\r\n"
        f"SUMMARY:{summary}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )


def report(entry: Cal, start: datetime) -> str:
    href = f"{HOME_PATH}{quote(entry.uri, safe='')}/ev-1.ics"
    return (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:cal="urn:ietf:params:xml:ns:caldav"><d:response>'
        f"<d:href>{href}</d:href><d:propstat><d:prop>"
        f"<cal:calendar-data>{escape(ics('Termin', start))}</cal:calendar-data>"
        f"</d:prop>{_OK}</d:propstat></d:response></d:multistatus>"
    )


def object_url(entry: Cal, object_name: str = "x.ics") -> str:
    return f"{entry.url}{object_name}"


@pytest.fixture(autouse=True)
def _no_kein_ki_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, "alice", "app-password-test"),
    )


def mock_discovery(mock: respx.MockRouter, entries: list[Cal] | None = None) -> respx.Route:
    return mock.route(method="PROPFIND", url=HOME).mock(
        return_value=dav(discovery(ALL if entries is None else entries))
    )


def mock_object(
    mock: respx.MockRouter, entry: Cal, response: httpx.Response | None = None
) -> respx.Route:
    return mock.get(object_url(entry)).mock(
        return_value=response
        or httpx.Response(200, text=ics("Termin"), headers={"Content-Type": "text/calendar"})
    )


# --------------------------------------------------------------------------------------
# fetch of an event (q-361-01=a)
# --------------------------------------------------------------------------------------


def _assert_projekt_answer(result: dict[str, Any]) -> None:
    assert result["id"] == f"event:{PROJEKT.key}:x.ics"
    assert re.fullmatch(r"event:s[0-9a-f]{16}:x\.ics", result["id"])
    assert "Calendar: Projekt" in result["text"].splitlines()
    assert result["metadata"]["calendar"] == PROJEKT.key
    assert result["title"] == "Termin"
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_fetch_of_a_key_id_reads_the_shared_calendar_without_its_owner(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:523 (line "Calendar:")
    # ort=src/mcp_connector/tools/chatgpt.py:525 (metadata.calendar)
    # ort=src/mcp_connector/tools/chatgpt.py:536 (id)
    with respx.mock(assert_all_called=False) as mock:
        propfind = mock_discovery(mock)
        get = mock_object(mock, PROJEKT)
        result = await chatgpt.fetch(clients, f"event:{PROJEKT.key}:x.ics")

    assert propfind.call_count == 1
    assert get.call_count == 1
    _assert_projekt_answer(result)


@pytest.mark.anyio
async def test_fetch_of_an_old_id_with_the_uri_answers_with_the_key(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:536 (old id form is still taken, q-361-01)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        get = mock_object(mock, PROJEKT)
        result = await chatgpt.fetch(clients, f"event:{PROJEKT.uri}:x.ics")

    assert get.call_count == 1
    _assert_projekt_answer(result)


@pytest.mark.anyio
async def test_fetch_names_a_calendar_with_an_unpaired_owner_by_its_public_name(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:523
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_object(mock, XY)
        result = await chatgpt.fetch(clients, f"event:{XY.key}:x.ics")

    assert "Calendar: Xy" in result["text"].splitlines()
    assert result["metadata"]["calendar"] == XY.key
    assert result["id"] == f"event:{XY.key}:x.ics"
    assert leaks(dump(result)) == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    "segment",
    ["s0123456789abcdef", f"gone_shared_by_{OWNER_ID}"],
    ids=["unknown-key", "unknown-old-uri"],
)
async def test_fetch_of_an_unknown_shared_calendar_is_an_error_without_owner(
    clients: NcClients, segment: str
) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:536 (refusal without echoing the segment)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        get = mock.get(url__regex=r".*\.ics$").mock(return_value=httpx.Response(404))
        with pytest.raises(ToolError) as caught:
            await chatgpt.fetch(clients, f"event:{segment}:x.ics")

    assert get.call_count == 0
    assert caught.value.message == "No calendar of this account matches this event id."
    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
@pytest.mark.parametrize("status", [403, 404])
async def test_a_refused_get_on_a_shared_calendar_names_no_owner(
    clients: NcClients, status: int
) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:523
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_object(mock, PROJEKT, httpx.Response(status))
        with pytest.raises(ToolError) as caught:
            await chatgpt.fetch(clients, f"event:{PROJEKT.key}:x.ics")

    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
async def test_fetch_of_an_own_event_asks_no_discovery_and_answers_as_before(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        propfind = mock_discovery(mock)
        mock_object(mock, PERSONAL)
        result = await chatgpt.fetch(clients, "event:personal:x.ics")

    assert propfind.call_count == 0
    assert result["id"] == "event:personal:x.ics"
    assert result["metadata"]["calendar"] == "personal"
    assert "Calendar: personal" in result["text"].splitlines()
    assert result["url"] == f"{BASE}/index.php/apps/calendar/dayGridMonth/2026-09-10"


# --------------------------------------------------------------------------------------
# unified_search, search and the url id of a hit (q-361-03=a)
# --------------------------------------------------------------------------------------


def _calendar_entry(title: str, link: str, subline: str) -> dict[str, Any]:
    return {"title": title, "subline": subline, "resourceUrl": link, "attributes": []}


def _ocs(data: Any) -> dict[str, Any]:
    return {"ocs": {"meta": {"status": "ok", "statuscode": 200}, "data": data}}


def _page(name: str, entries: list[dict[str, Any]]) -> dict[str, Any]:
    return _ocs({"name": name, "isPaginated": False, "entries": entries, "cursor": None})


EDIT = "/index.php/apps/calendar/edit/"
SUBLINE = f"Sep 10, 2026 (Projekt ({BAERBEL} Probe))"
OWN_LINK = f"{BASE}{EDIT}{_b64(_dav_path(PERSONAL, 'x.ics'))}"
SHARED_CALENDAR_ENTRIES = [
    _calendar_entry("Base64", f"{EDIT}{_b64(_dav_path(PROJEKT, 'x.ics'))}", SUBLINE),
    _calendar_entry("Base64url", f"{EDIT}{_b64url(_dav_path(PROJEKT, 'x.ics'))}", SUBLINE),
    _calendar_entry("Slash", f"{EDIT}{_b64(_dav_path(PROJEKT, SLASH_OBJECT))}", SUBLINE),
    _calendar_entry(
        "Quoted", f"{EDIT}{quote(_b64(_dav_path(XY, SLASH_OBJECT)), safe='')}", "Xy (x) (y)"
    ),
    _calendar_entry(
        "Percent",
        f"/index.php/apps/calendar/p/projekt%5Fshared%5Fby%5F{quote(OWNER_ID)}/x.ics",
        SUBLINE,
    ),
]
OWN_CALENDAR_ENTRY = _calendar_entry("Own", OWN_LINK, f"Sep 10, 2026 ({PERSONAL.display})")
FORMS_ENTRY = _calendar_entry(
    "Forms", f"/index.php/apps/forms/{_b64url(_dav_path(PROJEKT, 'x.ics'))}", "Formular"
)
TASK_ENTRY = _calendar_entry(
    "Aufgabe",
    f"/apps/tasks/calendars/team_shared%5Fby_{OWNER_ID}/tasks/t1.ics",
    "Due on Nov 20, 2026 (Team (Bob :)))",
)


def mock_search(mock: respx.MockRouter) -> None:
    providers = [
        {"id": "calendar", "name": "Events"},
        {"id": "forms", "name": "Forms"},
        {"id": "tasks", "name": "Tasks"},
    ]
    mock.get(PROVIDERS_URL).mock(return_value=httpx.Response(200, json=_ocs(providers)))
    mock.get(f"{PROVIDERS_URL}/calendar/search").mock(
        return_value=httpx.Response(
            200, json=_page("Events", [*SHARED_CALENDAR_ENTRIES, OWN_CALENDAR_ENTRY])
        )
    )
    mock.get(f"{PROVIDERS_URL}/forms/search").mock(
        return_value=httpx.Response(200, json=_page("Forms", [FORMS_ENTRY]))
    )
    mock.get(f"{PROVIDERS_URL}/tasks/search").mock(
        return_value=httpx.Response(200, json=_page("Tasks", [TASK_ENTRY]))
    )


@pytest.mark.anyio
async def test_unified_search_gives_shared_calendar_hits_a_neutral_link(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/provider_map.py:210 (url:<link> with base64 path)
    # ort=src/mcp_connector/provider_map.py:224 (hit_url of a calendar hit)
    # ort=src/mcp_connector/tools/search.py:499 (subline with the raw calendar name)
    # ort=src/mcp_connector/tools/search.py:500 (hit id and url)
    with respx.mock(assert_all_called=False) as mock:
        mock_search(mock)
        mock_discovery(mock)
        result = await search_tools.unified_search(clients, query="Termin")

    by_title = {hit["title"]: hit for hit in result["results"]}
    for entry in SHARED_CALENDAR_ENTRIES:
        hit = by_title[entry["title"]]
        assert hit["url"] == CALENDAR_START, entry["title"]
        assert hit["id"] == f"url:{CALENDAR_START}"
        assert hit["kind"] == "url"
        assert hit["resolvable"] is False
        assert leaks(dump(hit)) == [], entry["title"]
    own = by_title["Own"]
    assert own["url"] == OWN_LINK
    assert own["id"] == f"url:{OWN_LINK}"
    assert own["subline"] == OWN_CALENDAR_ENTRY["subline"]
    assert by_title["Forms"]["url"] == f"{BASE}/"
    assert by_title["Forms"]["id"] == f"url:{BASE}/"
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_a_task_link_with_a_percent_encoded_marker_is_held_back(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/provider_map.py:220 (task link, marker only checked raw)
    # ort=src/mcp_connector/tools/search.py:496 (task subline, marker only checked raw)
    with respx.mock(assert_all_called=False) as mock:
        mock_search(mock)
        mock_discovery(mock)
        result = await search_tools.unified_search(clients, query="Termin")

    task = next(hit for hit in result["results"] if hit["title"] == "Aufgabe")
    assert task["url"] == TASKS_START
    assert task["kind"] == "task"
    assert leaks(dump(task)) == []


@pytest.mark.anyio
async def test_chatgpt_search_carries_no_owner_of_a_shared_calendar(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:225 (id, url and text of _as_hit)
    with respx.mock(assert_all_called=False) as mock:
        mock_search(mock)
        mock_discovery(mock)
        result = await chatgpt.search(clients, "Termin")

    urls = {hit["title"]: hit["url"] for hit in result}
    for entry in SHARED_CALENDAR_ENTRIES:
        assert urls[entry["title"]] == CALENDAR_START
    assert urls["Own"] == OWN_LINK
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_fetch_of_a_url_id_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/chatgpt.py:285 (hint "Open the url in a browser")
    old = f"{BASE}{EDIT}{_b64(_dav_path(PROJEKT, 'x.ics'))}"
    for identifier in (f"url:{CALENDAR_START}", f"url:{old}"):
        with pytest.raises(ToolError) as caught:
            await chatgpt.fetch(clients, identifier)
        assert leaks(error_text(caught.value)) == [], identifier
        assert CALENDAR_START in str(caught.value.hint)
    with pytest.raises(ToolError) as own:
        await chatgpt.fetch(clients, f"url:{OWN_LINK}")
    assert OWN_LINK in str(own.value.hint)


# --------------------------------------------------------------------------------------
# prepare_context: the search leg and the calendar leg
# --------------------------------------------------------------------------------------


async def _empty_talk(*_: Any, **__: Any) -> dict[str, Any]:
    return {"level": "conversations", "count": 0, "results": []}


async def _empty_mail(*_: Any, **__: Any) -> dict[str, Any]:
    return {"level": "accounts", "count": 0, "results": []}


@pytest.mark.anyio
async def test_prepare_context_shows_shared_calendars_only_by_public_name(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    # ort=src/mcp_connector/tools/context.py:314 (events of the calendar leg)
    # ort=src/mcp_connector/tools/context.py:589 (degraded of the calendar leg)
    # ort=src/mcp_connector/tools/context.py:564 (_short id of a search hit)
    monkeypatch.setattr(talk_tools, "browse", _empty_talk)
    monkeypatch.setattr(mail_tools, "browse", _empty_mail)
    soon = (datetime.now(UTC) + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
    with respx.mock(assert_all_called=False) as mock:
        mock_search(mock)
        mock_discovery(mock)
        for entry in (PERSONAL, PROJEKT):
            mock.route(method="REPORT", url=entry.url).mock(return_value=dav(report(entry, soon)))
        mock.route(method="REPORT", url=XY.url).mock(return_value=httpx.Response(403))
        result = await context_tools.prepare_context(clients, query="Termin")

    names = sorted(event["calendar"] for event in result["events"])
    assert names == sorted([PERSONAL.label, PROJEKT.label])
    ids_of = {event["calendar"]: event["id"] for event in result["events"]}
    assert ids_of["Projekt"] == f"event:{PROJEKT.key}:ev-1.ics"
    assert result.get("degraded"), "the refused calendar is reported"
    text = dump(result)
    assert CALENDAR_START in text
    assert leaks(text) == []

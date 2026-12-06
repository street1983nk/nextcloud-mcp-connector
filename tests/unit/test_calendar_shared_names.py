"""calendar_list_events and calendar_create_event name shared calendars without their owner.

D-36.1-01, D-36.1-03 and the owner decisions q-361-01=a, q-361-02=a and t-36-f-07=b: a
calendar another account shared into this one is shown with its public name (exactly
" (<owner-displayname>)" cut from the end) or as "a shared calendar"; its URI, which carries
``_shared_by_<account id>``, appears nowhere. The event id of such a calendar carries the
key ``s`` plus sixteen hex characters instead of the URI, and the candidates of a create name
a shared calendar as "<public name> (key <key>)". Own calendars keep their answers.

Every answer, ``degraded`` entry, message and hint goes through the scanner of this file,
never through ``shared_names.public_name`` or ``CalendarRef.label`` (R9). Each test names
the line of the inventory ``raw/36.1-01-inventur.txt`` it covers in a comment ``ort=``.
"""

import ast
import base64
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape

import httpx
import pytest
import respx
from lxml import etree

from mcp_connector import ids
from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import caldav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import calendar as calendar_tools

BASE = "http://nc.test"
HOME_PATH = "/remote.php/dav/calendars/alice/"
HOME = f"{BASE}{HOME_PATH}"
WINDOW = ("2026-09-01T00:00:00+02:00", "2026-11-01T00:00:00+01:00")
NEUTRAL = "a shared calendar"
NX = "http://nextcloud.com/ns"
SRC = Path(__file__).resolve().parents[2] / "src" / "mcp_connector"

#: The account id of the owner of every shared calendar; it must not show up anywhere.
OWNER_ID = "aliceSECRETID"
UMLAUT_A = chr(0xE4)
UMLAUT_O = chr(0xF6)
OWN_DISPLAY = "Alice Example"

OWNER_FORMS = [
    "Bob :)",
    "Bob)",
    "(Bob",
    "Bob ((x)",
    "x) (y",
    "Bob) Team2 (Al",
    "B" + UMLAUT_A + "rbel) (Probe :)",
    OWNER_ID,
    "Bob",
    "Carl",
]


@dataclass(frozen=True)
class Cal:
    """One calendar of the discovery fixture and the name the answer must carry."""

    uri: str
    display: str | None
    owner: str | None
    label: str
    separate: bool = False

    @property
    def shared(self) -> bool:
        return "_shared_by_" in self.uri

    @property
    def key(self) -> str:
        if not self.shared:
            return self.uri
        return "s" + hashlib.sha256(self.uri.encode("utf-8")).hexdigest()[:16]

    @property
    def url(self) -> str:
        return f"{HOME}{quote(self.uri, safe='')}/"


def _shared(stem: str) -> str:
    return f"{stem}_shared_by_{OWNER_ID}"


PERSONAL = Cal("personal", "Pers" + UMLAUT_O + "nlich", OWN_DISPLAY, "Pers" + UMLAUT_O + "nlich")
PRIVAT = Cal("privat", f"Privat ({OWN_DISPLAY})", OWN_DISPLAY, f"Privat ({OWN_DISPLAY})")
TEAM = Cal(_shared("team"), "Team (Bob :))", "Bob :)", "Team", separate=True)
PROJEKT = Cal(_shared("projekt"), "Projekt (x) (y)", "x) (y", "Projekt")
ZWEI = Cal(_shared("zwei"), "Zwei (Bob) Team2 (Al)", "Bob) Team2 (Al", "Zwei")
OHNE = Cal(_shared("ohne"), "Ohne (B" + UMLAUT_A + "rbel)", None, NEUTRAL)
LEER = Cal(_shared("leer"), None, "Bob)", NEUTRAL)
BACKSLASH = Cal("a\\b_shared_by_" + OWNER_ID, "Backslash (Bob :))", "Bob :)", "Backslash")
GLEICH_BOB = Cal(_shared("gleich1"), "Gleich (Bob)", "Bob", "Gleich")
GLEICH_CARL = Cal(_shared("gleich2"), "Gleich (Carl)", "Carl", "Gleich")
KLAMMER = Cal(_shared("klammer"), "Klammer (Bob))", "Bob)", "Klammer")
AUF = Cal(_shared("auf"), "Auf ((Bob)", "(Bob", "Auf")
DOPPEL = Cal(_shared("doppel"), "Doppel (Bob ((x))", "Bob ((x)", "Doppel")
MESSE = Cal(
    _shared("messe"),
    "Messe (B" + UMLAUT_A + "rbel) (Probe :))",
    "B" + UMLAUT_A + "rbel) (Probe :)",
    "Messe",
)
KONTO = Cal(_shared("konto"), f"Konto ({OWNER_ID})", OWNER_ID, "Konto")

ALL = [
    PERSONAL,
    PRIVAT,
    TEAM,
    PROJEKT,
    ZWEI,
    OHNE,
    LEER,
    BACKSLASH,
    GLEICH_BOB,
    GLEICH_CARL,
    KLAMMER,
    AUF,
    DOPPEL,
    MESSE,
    KONTO,
]
READABLE = [entry for entry in ALL if entry is not BACKSLASH]


# --------------------------------------------------------------------------------------
# The scanner of this file
# --------------------------------------------------------------------------------------

_SPLIT = re.compile(r"[()\s:]+")
_SEGMENT = re.compile(r"[A-Za-z0-9+/=_%-]{8,}")
_LABELS = " ".join(entry.label for entry in ALL)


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
    assert leaks("Projekt (x) (y)")
    assert leaks("Zwei (Bob) Team2 (Al)")
    path = f"{HOME_PATH}{TEAM.uri}/"
    link = "http://nc.test/x/" + base64.urlsafe_b64encode(path.encode()).decode()
    assert "_shared_by_" not in link
    assert leaks(link)
    assert not leaks("Team, Projekt, Zwei, a shared calendar")


# --------------------------------------------------------------------------------------
# Fixtures: discovery, reports, objects
# --------------------------------------------------------------------------------------

_EVENT_PROPS = (
    "<d:resourcetype><d:collection/><cal:calendar/></d:resourcetype>"
    '<cal:supported-calendar-component-set><cal:comp name="VEVENT"/>'
    "</cal:supported-calendar-component-set>"
)
_OK = "<d:status>HTTP/1.1 200 OK</d:status>"
_MISSING = "<d:status>HTTP/1.1 404 Not Found</d:status>"


def _response(entry: Cal) -> str:
    name = f"<d:displayname>{escape(entry.display)}</d:displayname>" if entry.display else ""
    owner = (
        f"<nx:owner-displayname>{escape(entry.owner)}</nx:owner-displayname>" if entry.owner else ""
    )
    missing = ("" if entry.display else "<d:displayname/>") + (
        "" if entry.owner else "<nx:owner-displayname/>"
    )
    first = name + _EVENT_PROPS + ("" if entry.separate else owner)
    parts = [f"<d:propstat><d:prop>{first}</d:prop>{_OK}</d:propstat>"]
    if entry.separate:
        parts.append(f"<d:propstat><d:prop>{owner}</d:prop>{_OK}</d:propstat>")
    if missing:
        parts.append(f"<d:propstat><d:prop>{missing}</d:prop>{_MISSING}</d:propstat>")
    href = f"{HOME_PATH}{quote(entry.uri, safe='')}/"
    return f"<d:response><d:href>{href}</d:href>{''.join(parts)}</d:response>"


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


def ics(summary: str, uid: str = "u-1") -> str:
    return (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//test//test//EN\r\nBEGIN:VEVENT\r\n"
        f"UID:{uid}\r\nDTSTAMP:20260901T000000Z\r\nDTSTART:20260910T080000Z\r\n"
        f"DTEND:20260910T090000Z\r\nSUMMARY:{summary}\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )


def report(entry: Cal) -> str:
    href = f"{HOME_PATH}{quote(entry.uri, safe='')}/ev-1.ics"
    return (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:cal="urn:ietf:params:xml:ns:caldav"><d:response>'
        f"<d:href>{href}</d:href><d:propstat><d:prop>"
        f"<cal:calendar-data>{escape(ics('Termin'))}</cal:calendar-data>"
        f"</d:prop>{_OK}</d:propstat></d:response></d:multistatus>"
    )


def dav(body: str, status: int = 207) -> httpx.Response:
    return httpx.Response(status, text=body, headers={"Content-Type": "application/xml"})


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


def mock_reports(
    mock: respx.MockRouter, failing: dict[str, httpx.Response | Exception] | None = None
) -> None:
    failing = failing or {}
    for entry in READABLE:
        outcome = failing.get(entry.uri)
        route = mock.route(method="REPORT", url=entry.url)
        if isinstance(outcome, Exception):
            route.mock(side_effect=outcome)
        else:
            route.mock(return_value=outcome or dav(report(entry)))


def _event_id_of(entry: Cal, object_name: str = "ev-1.ics") -> str:
    return f"event:{entry.key}:{object_name}"


# --------------------------------------------------------------------------------------
# calendar_list_events
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_list_events_names_every_calendar_by_its_public_name(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:237 (calendar=entry.display_name per event)
    # ort=src/mcp_connector/tools/calendar.py:443 (id and calendar of _as_output)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:476 (id with the URI)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:232 (URI as display name fallback)
    # ort=src/mcp_connector/ids.py:124 (encode_event with the URI)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_reports(mock)
        result = await calendar_tools.list_events(clients, start=WINDOW[0], end=WINDOW[1])

    names = sorted(event["calendar"] for event in result["events"])
    assert names == sorted(entry.label for entry in READABLE)
    by_id = {event["id"]: event["calendar"] for event in result["events"]}
    for entry in READABLE:
        if entry in (GLEICH_BOB, GLEICH_CARL):
            assert by_id[_event_id_of(entry)] == "Gleich"
            continue
        assert by_id[_event_id_of(entry)] == entry.label
    assert _event_id_of(PERSONAL) == "event:personal:ev-1.ics"
    for event in result["events"]:
        if event["calendar"] not in (PERSONAL.label, PRIVAT.label):
            assert re.fullmatch(r"event:s[0-9a-f]{16}:ev-1\.ics", event["id"]), event["id"]
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_own_calendars_keep_their_names_even_with_an_owner_display(
    clients: NcClients,
) -> None:
    # D-36.1-01: own names unchanged, also when they end with the own display name.
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_reports(mock)
        result = await calendar_tools.list_events(
            clients, start=WINDOW[0], end=WINDOW[1], calendar="privat"
        )
    assert [event["calendar"] for event in result["events"]] == [f"Privat ({OWN_DISPLAY})"]
    assert [event["id"] for event in result["events"]] == ["event:privat:ev-1.ics"]


@pytest.mark.anyio
async def test_the_backslash_calendar_is_degraded_under_its_public_name(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:101 (degraded calendar)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_reports(mock)
        result = await calendar_tools.list_events(clients, start=WINDOW[0], end=WINDOW[1])

    degraded = result["degraded"]
    assert [item["calendar"] for item in degraded] == ["Backslash"]
    assert degraded[0]["reason"] == "The calendar name contains a path separator."
    assert leaks(dump(degraded)) == []


@pytest.mark.parametrize(
    ("outcome", "reason"),
    [
        (dav("", 403), "No permission to read the calendar Projekt."),
        (dav("", 404), "Nextcloud does not know the calendar Projekt."),
        (dav("", 503), "Nextcloud reported a server error (503) for the calendar Projekt."),
        (dav("", 302), "Nextcloud answered the request for the calendar Projekt with a redirect"),
        (httpx.ReadTimeout("slow"), "The calendar did not answer within 20 seconds."),
    ],
)
@pytest.mark.anyio
async def test_a_failing_shared_calendar_is_degraded_without_its_owner(
    clients: NcClients, outcome: httpx.Response | Exception, reason: str
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:101 (degraded calendar)
    # ort=src/mcp_connector/tools/calendar.py:244 (_reason passes the message on)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:297 (_check with the URI)
    failing: dict[str, httpx.Response | Exception] = {
        PROJEKT.uri: outcome,
        ZWEI.uri: dav("", 403),
        OHNE.uri: dav("", 404),
        TEAM.uri: dav("", 503),
    }
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_reports(mock, failing)
        result = await calendar_tools.list_events(clients, start=WINDOW[0], end=WINDOW[1])

    degraded = {item["calendar"]: item["reason"] for item in result["degraded"]}
    assert degraded["Projekt"].startswith(reason)
    assert degraded["Zwei"] == "No permission to read the calendar Zwei."
    assert degraded[NEUTRAL] == f"Nextcloud does not know the calendar {NEUTRAL}."
    assert degraded["Team"] == "Nextcloud reported a server error (503) for the calendar Team."
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_when_every_calendar_fails_the_error_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:110 (None of the calendars could be read)
    entries = [TEAM, PROJEKT, ZWEI, LEER, BACKSLASH]
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, entries)
        for entry in entries:
            if entry is not BACKSLASH:
                mock.route(method="REPORT", url=entry.url).mock(return_value=dav("", 403))
        with pytest.raises(ToolError) as caught:
            await calendar_tools.list_events(clients, start=WINDOW[0], end=WINDOW[1])

    assert caught.value.message == "None of the calendars could be read."
    assert "No permission to read the calendar Projekt." in caught.value.hint
    assert f"No permission to read the calendar {NEUTRAL}." in caught.value.hint
    assert leaks(error_text(caught.value)) == []


@pytest.mark.parametrize(
    "wanted",
    ["Projekt", "projekt (x) (y)", PROJEKT.key, PROJEKT.uri],
)
@pytest.mark.anyio
async def test_the_calendar_parameter_takes_public_name_raw_name_key_and_uri(
    clients: NcClients, wanted: str
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:180 (_select)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock_reports(mock)
        result = await calendar_tools.list_events(
            clients, start=WINDOW[0], end=WINDOW[1], calendar=wanted
        )
    assert [event["calendar"] for event in result["events"]] == ["Projekt"]
    assert [event["id"] for event in result["events"]] == [_event_id_of(PROJEKT)]
    assert "degraded" not in result


@pytest.mark.anyio
async def test_an_unknown_calendar_lists_only_public_names(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:180 (Available calendars)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as caught:
            await calendar_tools.list_events(
                clients, start=WINDOW[0], end=WINDOW[1], calendar="gibt es nicht"
            )
    hint = caught.value.hint
    assert hint.startswith("Available calendars: ")
    for name in ("Projekt", "Team", "Zwei", "Gleich", NEUTRAL, PERSONAL.label, "Konto"):
        assert name in hint
    assert leaks(error_text(caught.value)) == []


# --------------------------------------------------------------------------------------
# calendar_create_event
# --------------------------------------------------------------------------------------


async def create(clients: NcClients, calendar: str | None = None) -> dict[str, Any]:
    return await calendar_tools.create_event(
        clients,
        summary="Abstimmung",
        start="2026-09-10T10:00:00Z",
        end="2026-09-10T11:00:00Z",
        calendar=calendar,
    )


@pytest.mark.anyio
async def test_without_personal_the_candidates_name_shared_calendars_by_key(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:215 (candidates without personal)
    entries = [PRIVAT, TEAM, PROJEKT, ZWEI, OHNE, LEER]
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, entries)
        with pytest.raises(ToolError) as caught:
            await create(clients)

    hint = caught.value.hint
    assert f"Privat ({OWN_DISPLAY}) (privat)" in hint
    assert f"Projekt (key {PROJEKT.key})" in hint
    assert f"Team (key {TEAM.key})" in hint
    assert f"Zwei (key {ZWEI.key})" in hint
    assert f"{NEUTRAL} (key {OHNE.key})" in hint
    assert f"{NEUTRAL} (key {LEER.key})" in hint
    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
async def test_an_ambiguous_shared_name_lists_both_keys(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:201 (ambiguous candidates)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as caught:
            await create(clients, "Gleich")

    assert caught.value.message == "'Gleich' matches more than one calendar."
    assert f"Gleich (key {GLEICH_BOB.key})" in caught.value.hint
    assert f"Gleich (key {GLEICH_CARL.key})" in caught.value.hint
    assert leaks(error_text(caught.value)) == []


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (403, "No permission to write to the calendar Projekt."),
        (404, "The calendar Projekt does not exist."),
        (409, "The calendar Projekt does not exist."),
        (503, "Nextcloud reported a server error (503) for the calendar Projekt."),
        (302, "Nextcloud answered the request for the calendar Projekt with a redirect (302)."),
        (418, "Nextcloud answered with an unexpected status 418 for the calendar Projekt."),
    ],
)
@pytest.mark.anyio
async def test_a_refused_write_names_the_shared_calendar_by_its_public_name(
    clients: NcClients, status: int, message: str
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:302 (put_event with the URI as label)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:433 (EVENT_WORDING label)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock.route(method="PUT", url__startswith=PROJEKT.url).mock(
            return_value=httpx.Response(status)
        )
        with pytest.raises(ToolError) as caught:
            await create(clients, "Projekt")

    assert caught.value.message == message
    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
async def test_a_write_into_a_shared_calendar_answers_with_name_and_key(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:336 (read back with the raw name)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:436 (put_event result keeps the URI)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        put = mock.route(method="PUT", url__startswith=PROJEKT.url).mock(
            return_value=httpx.Response(201, headers={"ETag": '"e1"'})
        )
        mock.route(method="GET", url__startswith=PROJEKT.url).mock(
            return_value=httpx.Response(200, text=ics("Abstimmung", uid="u-2"))
        )
        result = await create(clients, PROJEKT.key)

    assert put.call_count == 1
    object_name = str(put.calls.last.request.url).rsplit("/", 1)[-1]
    assert result["calendar"] == "Projekt"
    assert result["confirmed"] is True
    assert result["id"] == _event_id_of(PROJEKT, object_name)
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_the_fallback_answer_without_read_back_names_no_owner(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:306 (fallback id with the URI)
    # ort=src/mcp_connector/tools/calendar.py:313 (fallback calendar with the raw name)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        put = mock.route(method="PUT", url__startswith=ZWEI.url).mock(
            return_value=httpx.Response(201)
        )
        mock.route(method="GET", url__startswith=ZWEI.url).mock(return_value=httpx.Response(404))
        result = await create(clients, "Zwei")

    object_name = str(put.calls.last.request.url).rsplit("/", 1)[-1]
    assert result["calendar"] == "Zwei"
    assert result["confirmed"] is False
    assert result["id"] == _event_id_of(ZWEI, object_name)
    assert leaks(dump(result)) == []


@pytest.mark.anyio
async def test_an_own_calendar_keeps_its_uri_in_a_refused_write(clients: NcClients) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        mock.route(method="PUT", url__startswith=PERSONAL.url).mock(
            return_value=httpx.Response(403)
        )
        with pytest.raises(ToolError) as caught:
            await create(clients)
    assert caught.value.message == "No permission to write to the calendar personal."


# --------------------------------------------------------------------------------------
# The CalDAV client itself
# --------------------------------------------------------------------------------------


def test_parse_ics_without_a_name_falls_back_to_the_neutral_word() -> None:
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:483 (calendar or calendar_uri)
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:476 (id)
    events = caldav.parse_ics(ics("Termin"), calendar_uri=TEAM.uri, object_name="ev-1.ics")
    assert [event["calendar"] for event in events] == [NEUTRAL]
    assert [event["id"] for event in events] == [_event_id_of(TEAM)]
    assert leaks(dump(events)) == []


def test_parse_ics_of_an_own_calendar_keeps_uri_and_id() -> None:
    events = caldav.parse_ics(ics("Termin"), calendar_uri="personal", object_name="ev-1.ics")
    assert [event["calendar"] for event in events] == ["personal"]
    assert [event["id"] for event in events] == ["event:personal:ev-1.ics"]


@pytest.mark.anyio
async def test_query_events_without_a_name_reports_the_neutral_word(clients: NcClients) -> None:
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:297
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="REPORT", url=TEAM.url).mock(return_value=dav("", 403))
        with pytest.raises(ToolError) as caught:
            await caldav.query_events(
                clients.client,
                clients.creds,
                TEAM.uri,
                datetime(2026, 9, 1, tzinfo=UTC),
                datetime(2026, 10, 1, tzinfo=UTC),
            )
    assert caught.value.message == f"No permission to read the calendar {NEUTRAL}."
    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
async def test_put_event_without_a_label_names_a_shared_calendar_neutrally(
    clients: NcClients,
) -> None:
    # ort=src/mcp_connector/nextcloud/clients/caldav.py:433
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PUT", url__startswith=TEAM.url).mock(return_value=httpx.Response(404))
        with pytest.raises(ToolError) as caught:
            await caldav.put_event(clients.client, clients.creds, TEAM.uri, "x.ics", b"BEGIN")
    assert caught.value.message == f"The calendar {NEUTRAL} does not exist."
    assert leaks(error_text(caught.value)) == []


@pytest.mark.anyio
async def test_put_event_takes_the_public_name_as_label(clients: NcClients) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PUT", url__startswith=TEAM.url).mock(return_value=httpx.Response(403))
        with pytest.raises(ToolError) as caught:
            await caldav.put_event(
                clients.client, clients.creds, TEAM.uri, "x.ics", b"BEGIN", label="Team"
            )
    assert caught.value.message == "No permission to write to the calendar Team."


def test_the_discovery_body_asks_for_the_owner_display_name() -> None:
    # DISCOVERY rumpf=caldav.py:build_discovery_body (t-36-f-07=b), read with an own reader.
    root = etree.fromstring(caldav.build_discovery_body())
    prop = root.find("{DAV:}prop")
    assert prop is not None
    names = [str(child.tag) for child in prop]
    assert names == [
        "{DAV:}displayname",
        "{DAV:}resourcetype",
        "{http://calendarserver.org/ns/}getctag",
        "{urn:ietf:params:xml:ns:caldav}supported-calendar-component-set",
        f"{{{NX}}}owner-displayname",
    ]


@pytest.mark.anyio
async def test_the_sent_discovery_carries_the_owner_display_name(clients: NcClients) -> None:
    with respx.mock(assert_all_called=False) as mock:
        route = mock_discovery(mock)
        await caldav.discover_calendars(clients.client, clients.creds)
    body = route.calls.last.request.content.decode("utf-8")
    lines = [line for line in body.replace(">", ">\n").splitlines() if "owner-displayname" in line]
    assert len(lines) == 1
    assert NX in body


def test_caldav_names_calendars_through_the_shared_helper() -> None:
    tree = ast.parse((SRC / "nextcloud" / "clients" / "caldav.py").read_text(encoding="utf-8"))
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


# --------------------------------------------------------------------------------------
# Event ids (q-361-01=a)
# --------------------------------------------------------------------------------------


def test_the_calendar_key_matches_the_rule_of_q_361_01() -> None:
    # ort=src/mcp_connector/ids.py:124
    calendar_key = getattr(ids, "calendar_key", None)
    assert callable(calendar_key)
    assert calendar_key("personal") == "personal"
    assert calendar_key(TEAM.uri) == TEAM.key
    assert re.fullmatch(r"s[0-9a-f]{16}", str(calendar_key(TEAM.uri)))


def test_an_old_event_id_of_a_shared_calendar_still_parses() -> None:
    assert ids.parse(f"event:{TEAM.uri}:ev-1.ics") == ("event", (TEAM.uri, "ev-1.ics"))


@pytest.mark.parametrize(
    "raw",
    [
        f"event:{TEAM.uri}:a:b",
        f"event:{TEAM.uri}: ",
        f"event{TEAM.uri}",
    ],
)
def test_a_broken_old_event_id_is_refused_without_echoing_it(raw: str) -> None:
    # ort=src/mcp_connector/ids.py:259 (raw!r in the refusal)
    with pytest.raises(ToolError) as caught:
        ids.parse(raw)
    assert leaks(error_text(caught.value)) == []


# --------------------------------------------------------------------------------------
# The calendar parameter is not repeated when it carries the marker (36.1-09)
# --------------------------------------------------------------------------------------

#: An account id planted into a calendar parameter; no refusal may repeat it.
PLANTED = "zoePLANTED7"


def echoes(error: ToolError) -> list[str]:
    """The planted id or the marker in message or hint, raw, percent-decoded or base64."""
    found = leaks(error_text(error))
    for view in _decoded_views(error_text(error)):
        folded = view.casefold()
        for needle in (PLANTED, "_shared_by_"):
            if needle.casefold() in folded and needle not in found:
                found.append(needle)
    return found


def test_the_echo_scanner_finds_the_planted_id_raw_and_in_a_base64_link() -> None:
    raw = ToolError(message=f"no calendar called 'weg_shared_by_{PLANTED}'.", hint="")
    assert PLANTED in echoes(raw)
    link = base64.urlsafe_b64encode(f"{HOME_PATH}x{PLANTED}/".encode()).decode()
    encoded = ToolError(message="refused", hint=f"http://nc.test/x/{link}")
    assert PLANTED in echoes(encoded)
    assert echoes(ToolError(message="This account has no calendar called 'Arbeit'.", hint="")) == []


_UNKNOWN_SHARED = [
    f"weg_shared_by_{PLANTED}",
    f"  personal_shared_by_{PLANTED}  ",
    f"{HOME_PATH}weg_shared_by_{PLANTED}/",
]


@pytest.mark.parametrize("wanted", _UNKNOWN_SHARED)
@pytest.mark.anyio
async def test_list_events_does_not_repeat_an_unknown_shared_uri(
    clients: NcClients, wanted: str
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:190 (_select quotes the calendar parameter)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as caught:
            await calendar_tools.list_events(
                clients, start=WINDOW[0], end=WINDOW[1], calendar=wanted
            )
    assert caught.value.message == "This account has no calendar with the given name."
    assert caught.value.hint.startswith("Available calendars: ")
    assert echoes(caught.value) == []


@pytest.mark.parametrize("wanted", _UNKNOWN_SHARED)
@pytest.mark.anyio
async def test_create_event_does_not_repeat_an_unknown_shared_uri(
    clients: NcClients, wanted: str
) -> None:
    # ort=src/mcp_connector/tools/calendar.py:190 (_select, reached through _pick_target)
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        put = mock.route(method="PUT").mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError) as caught:
            await create(clients, wanted)
    assert put.call_count == 0
    assert caught.value.message == "This account has no calendar with the given name."
    assert echoes(caught.value) == []


_ECHO_NAME = f"Echo_shared_by_{PLANTED}"
ECHO_ONE = Cal(_shared("echo1"), _ECHO_NAME, "Bob", NEUTRAL)
ECHO_TWO = Cal(_shared("echo2"), _ECHO_NAME, "Carl", NEUTRAL)


@pytest.mark.anyio
async def test_an_ambiguous_name_with_the_marker_is_not_repeated(clients: NcClients) -> None:
    # ort=src/mcp_connector/tools/calendar.py:212 (_pick_target quotes the calendar parameter)
    # Two shared calendars whose raw display name carries the marker: both match the value.
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock, [PERSONAL, ECHO_ONE, ECHO_TWO])
        put = mock.route(method="PUT").mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError) as caught:
            await create(clients, _ECHO_NAME)
    assert put.call_count == 0
    assert caught.value.message == "The given name matches more than one calendar."
    assert f"{NEUTRAL} (key {ECHO_ONE.key})" in caught.value.hint
    assert f"{NEUTRAL} (key {ECHO_TWO.key})" in caught.value.hint
    assert echoes(caught.value) == []


def test_pick_target_does_not_repeat_a_shared_uri_that_matches_twice() -> None:
    # ort=src/mcp_connector/tools/calendar.py:212, called directly with two refs of one uri.
    uri = f"doppelt_shared_by_{PLANTED}"
    refs = [
        caldav.CalendarRef(uri=uri, display_name="Doppelt (Bob :))", owner_display="Bob :)"),
        caldav.CalendarRef(uri=uri, display_name="Doppelt (Carl)", owner_display="Carl"),
    ]
    with pytest.raises(ToolError) as caught:
        calendar_tools._pick_target(refs, uri)
    assert caught.value.message == "The given name matches more than one calendar."
    assert "Doppelt (key s" in caught.value.hint
    assert echoes(caught.value) == []


@pytest.mark.anyio
async def test_a_value_without_the_marker_is_still_quoted(clients: NcClients) -> None:
    # Control: every other value keeps its message byte for byte.
    with respx.mock(assert_all_called=False) as mock:
        mock_discovery(mock)
        with pytest.raises(ToolError) as listed:
            await calendar_tools.list_events(
                clients, start=WINDOW[0], end=WINDOW[1], calendar="Arbeit"
            )
        with pytest.raises(ToolError) as created:
            await create(clients, " Arbeit ")
    assert listed.value.message == "This account has no calendar called 'Arbeit'."
    assert created.value.message == "This account has no calendar called ' Arbeit '."
    assert echoes(listed.value) == []

"""Changing a note in the tool layer: what is checked before the write, and what a refusal says.

Four properties carry this file, and each has a test that turns red without its guard:

*   A tagged note, a note below a tagged category, an unknown id and a stale etag get one and
    the same answer, compared field by field and not with "contains" (threat T-43-31).
*   When the check cannot be answered, no request leaves at all (threat T-43-32).
*   No text of the stored note reaches the answer, a refusal, the audit log or a log line
    (threat T-43-33).
*   A change of the running server second is refused, and a missing time stops the write.

The guard is a double here: ``exclusion.load_scope`` answers with a fixed scope and sends
nothing, so every counted request is one this tool sent. One test runs the real guard.
"""

import asyncio
import email.utils
import io
import json
import logging
import re
import sqlite3
import traceback
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import guard_routes
import httpx
import pytest
import respx
from mcp.server.mcpserver.exceptions import ToolError as McpToolError
from starlette.requests import Request

from mcp_connector.audit import AUDIT_STATE_ATTR
from mcp_connector.audit.record import Recorder
from mcp_connector.audit.store import AuditStore
from mcp_connector.errors import REASON_UNSPECIFIED, AppMissingError, ConflictError, ToolError
from mcp_connector.nextcloud import NcClients, capabilities, exclusion
from mcp_connector.nextcloud.clients import xml as davxml
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.nextcloud.exclusion import UNTAGGED, TagScope
from mcp_connector.oauth.verifier import OAUTH_STATE_ATTR, OAuthIdentity
from mcp_connector.server import graceful
from mcp_connector.tools import notes as notes_tools
from mcp_connector.tools import withhold

BASE = "http://nc.test"
USER = "alice"
CREDS = Credentials(BASE, USER, "app-password-test")

CAPABILITIES_PATH = "/ocs/v2.php/cloud/capabilities"
NOTE_PATH = "/index.php/apps/notes/api/v1/notes/933"
DAV_SEARCH_PATH = "/remote.php/dav/"

#: The bare form the JSON answer of Notes carries and the quoted form the server compares.
BARE = "0123456789abcdef0123456789abcdef"
QUOTED = f'"{BARE}"'
STALE = '"ffffffffffffffffffffffffffffffff"'
NEW_BARE = "fedcba9876543210fedcba9876543210"

#: What the stored note holds. It must never leave this tool.
CANARY = "canary-3c9e57-stored-note-text"
#: What the caller writes. It belongs into the body of the one PUT and nowhere else.
NEW_TEXT = "# Protocol\nnew-text-51d0aa, with an umlaut: ü\n"

SECOND = 1755180000
STORED_NOTE = {
    "id": 933,
    "etag": BARE,
    "readonly": False,
    "title": f"title {CANARY}",
    "content": f"first line\n{CANARY}\n",
    "category": f"category {CANARY}",
    "favorite": False,
    "modified": SECOND,
}
CHANGED_NOTE = {**STORED_NOTE, "etag": NEW_BARE, "content": NEW_TEXT, "modified": SECOND + 90}

TAGGED = TagScope("active", fileids=frozenset({"933"}))
BELOW_TAGGED = TagScope(
    "active",
    paths=frozenset({"/Notes/Geheim"}),
    fileids=frozenset({"932"}),
    has_folders=True,
)
UNVERIFIABLE = TagScope("unverifiable", reason="status")

#: The one sentence, spelled out here so that a changed wording is a decision.
CONFLICT = (
    ConflictError,
    "The note 933 is locked or has changed since it was read; nothing was written.",
    (
        "Read the note again with notes_read, then decide with its new etag. If the etag is still "
        "the same, the note is locked: try again in a moment."
    ),
    REASON_UNSPECIFIED,
)


def http_date(second: int) -> str:
    return email.utils.formatdate(second, usegmt=True)


def answer(status: int, payload: Any, *, date: str | None = None) -> httpx.Response:
    headers = {} if date is None else {"Date": date}
    return httpx.Response(status, json=payload, headers=headers)


def stored(date: str | None = http_date(SECOND + 60), **fields: Any) -> httpx.Response:
    """The GET answer: the stored note, and by default a clock one minute past its change."""
    return answer(200, {**STORED_NOTE, **fields}, date=date)


def without(field: str) -> httpx.Response:
    note = {name: value for name, value in STORED_NOTE.items() if name != field}
    return answer(200, note, date=http_date(SECOND + 60))


def missing(detail: str = "Note not found") -> httpx.Response:
    return answer(404, {"status": 404, "message": detail}, date=http_date(SECOND + 60))


def located(*entries: tuple[str, str]) -> httpx.Response:
    """The answer of the file id SEARCH; each entry is (path below the home, file id)."""
    found = "".join(
        f"<d:response><d:href>/remote.php/dav/files/{USER}/{path}</d:href><d:propstat><d:prop>"
        f"<oc:fileid>{fileid}</oc:fileid><d:resourcetype/></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        for path, fileid in entries
    )
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<d:multistatus xmlns:d="DAV:" xmlns:oc="{davxml.OC}">{found}</d:multistatus>'
    )
    return httpx.Response(207, content=body.encode(), headers={"Content-Type": "application/xml"})


class Nextcloud:
    """A mock transport that keeps every request and answers the four routes a change needs."""

    def __init__(
        self,
        get: httpx.Response | None = None,
        put: httpx.Response | Exception | None = None,
        search: httpx.Response | None = None,
        apps: dict[str, Any] | None = None,
    ) -> None:
        self.get = get if get is not None else stored()
        self.put = put if put is not None else answer(200, CHANGED_NOTE)
        self.search = search if search is not None else located(("Notes/Offen/a.md", "933"))
        self.apps = apps if apps is not None else {"notes": {"api_version": ["1.3"]}}
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        route = (request.method, request.url.path)
        if route == ("GET", CAPABILITIES_PATH):
            data = {"capabilities": {"core": {}, **self.apps}}
            meta = {"status": "ok", "statuscode": 200, "message": "OK"}
            return httpx.Response(200, json={"ocs": {"meta": meta, "data": data}})
        if route == ("SEARCH", DAV_SEARCH_PATH):
            return self.search
        if route == ("GET", NOTE_PATH):
            return self.get
        if route == ("PUT", NOTE_PATH):
            if isinstance(self.put, Exception):
                raise self.put
            return self.put
        raise AssertionError(f"unexpected request {route}")

    def sent(self, method: str, path: str = NOTE_PATH) -> list[httpx.Request]:
        return [r for r in self.requests if (r.method, r.url.path) == (method, path)]


@pytest.fixture(autouse=True)
def _fresh_state(monkeypatch: pytest.MonkeyPatch) -> None:
    capabilities.clear_cache()
    guard_routes.reset()
    monkeypatch.delenv("NC_MCP_FILES_ROOT", raising=False)


@pytest.fixture
def guard(monkeypatch: pytest.MonkeyPatch) -> Callable[[TagScope], list[int]]:
    """Set what the guard answers; the returned list grows by one with every question."""

    def answers(scope: TagScope) -> list[int]:
        asked: list[int] = []

        async def fixed(_clients: object) -> TagScope:
            asked.append(1)
            return scope

        monkeypatch.setattr(exclusion, "load_scope", fixed)
        return asked

    answers(UNTAGGED)
    return answers


async def change(server: Nextcloud, **overrides: Any) -> dict[str, Any]:
    """One tool call: a fresh client bundle, as the registration builds it per call."""
    arguments: dict[str, Any] = {"note_id": "note:933", "content": NEW_TEXT, "etag": QUOTED}
    arguments.update(overrides)
    capabilities.clear_cache()
    async with httpx.AsyncClient(transport=httpx.MockTransport(server)) as client:
        return await notes_tools.update(NcClients(client=client, creds=CREDS), **arguments)


async def refusal(server: Nextcloud, **overrides: Any) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await change(server, **overrides)
    return caught.value


def told(error: ToolError) -> tuple[type[ToolError], str, str, str]:
    return (type(error), error.message, error.hint, error.reason)


def everything_visible(error: BaseException) -> str:
    """All text an error can hand on: its fields, its repr and the chain behind it."""
    chain = "".join(traceback.format_exception(error))
    return "\n".join([str(error), repr(error), repr(error.args), repr(vars(error)), chain])


# --- The one sentence ---------------------------------------------------------------------

#: name: (what the guard says, NC_MCP_FILES_ROOT, the server, the etag of the caller). Every
#: note the caller may not see gets the etag that is really stored: a right guess gains nothing.
Cause = tuple[TagScope, str, Callable[[], Nextcloud], str]
CAUSES: dict[str, Cause] = {
    "tagged": (TAGGED, "/", Nextcloud, QUOTED),
    "below_a_tagged_category": (
        BELOW_TAGGED,
        "/",
        lambda: Nextcloud(search=located(("Notes/Geheim/a.md", "933"))),
        QUOTED,
    ),
    "unknown": (UNTAGGED, "/", lambda: Nextcloud(get=missing()), QUOTED),
    "stale_etag": (UNTAGGED, "/", Nextcloud, STALE),
    "outside_the_root": (UNTAGGED, "/Shared/KI", lambda: Nextcloud(search=located()), QUOTED),
    "a_file_that_is_no_note": (
        TAGGED,
        "/",
        lambda: Nextcloud(get=missing(f"File is not a note: {CANARY}.pdf")),
        QUOTED,
    ),
    "changed_in_this_second": (
        UNTAGGED,
        "/",
        lambda: Nextcloud(get=stored(http_date(SECOND))),
        QUOTED,
    ),
}


@pytest.mark.anyio
async def test_four_causes_and_their_neighbours_get_the_same_sentence(
    guard: Callable[[TagScope], list[int]], monkeypatch: pytest.MonkeyPatch
) -> None:
    """T-43-31: every pair is compared, so no cause can be told from another one."""
    answers: dict[str, tuple[type[ToolError], str, str, str]] = {}
    for name, (scope, root, server_of, etag) in CAUSES.items():
        guard(scope)
        monkeypatch.setenv("NC_MCP_FILES_ROOT", root)
        server = server_of()

        error = await refusal(server, etag=etag)

        answers[name] = told(error)
        assert server.sent("PUT") == [], f"{name}: nothing may be written"
        assert CANARY not in everything_visible(error), name

    for first, one in answers.items():
        for second, other in answers.items():
            assert one == other, f"{first} and {second} can be told apart"
    assert answers["stale_etag"] == CONFLICT


@pytest.mark.anyio
@pytest.mark.parametrize("status", [404, 412])
async def test_a_refusal_of_the_server_is_the_same_sentence_again(
    guard: Callable[[TagScope], list[int]], status: int
) -> None:
    """The window between the comparison and the write: the server decides, same sentence."""
    server = Nextcloud(put=answer(status, {**STORED_NOTE, "etag": NEW_BARE}))

    error = await refusal(server)

    assert told(error) == CONFLICT
    assert CANARY not in everything_visible(error)
    assert len(server.sent("PUT")) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("spelling", ["note:0933", "0933", "note:000933"])
async def test_a_tagged_note_stays_withheld_under_another_spelling_of_its_id(
    guard: Callable[[TagScope], list[int]], spelling: str
) -> None:
    """PHP reads 0933 as 933, the tagged set holds 933: the guard has to ask about that id."""
    guard(TAGGED)
    server = Nextcloud()

    error = await refusal(server, note_id=spelling)

    assert told(error) == CONFLICT
    assert server.sent("PUT") == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("named", "writable"),
    [
        ("/SMB/Notizen/GEHEIM.md", False),
        ("/smb/NOTIZEN/geheim.md", False),
        ("/SMB/Notizen/GEHEIM~1.MD", False),
        ("/SMB/Notizen/Offen.md", True),
        ("SMB/Notizen/Offen.md", True),
        (None, True),
        (5, True),
    ],
)
async def test_a_second_id_of_a_tagged_note_is_withheld_by_the_path_notes_names(
    guard: Callable[[TagScope], list[int]], named: object, writable: bool
) -> None:
    """A storage without case gives another spelling of a tagged note an id of its own."""
    guard(TagScope("active", paths=frozenset({"/SMB/Notizen/Geheim.md"}), fileids=frozenset({"7"})))
    server = Nextcloud(get=stored(internalPath=named))

    if writable:
        await change(server)
    else:
        assert told(await refusal(server)) == CONFLICT

    assert len(server.sent("PUT")) == (1 if writable else 0)


@pytest.mark.anyio
@pytest.mark.parametrize("status", [403, 500, 503])
async def test_a_failing_read_answers_a_tagged_and_a_free_note_alike(
    guard: Callable[[TagScope], list[int]], status: int
) -> None:
    """The order of ``read`` (D-28-17): the error of the Notes app comes before the tag."""
    answers = []
    for scope in (TAGGED, UNTAGGED):
        guard(scope)
        server = Nextcloud(get=answer(status, {}))
        answers.append(told(await refusal(server)))
        assert server.sent("PUT") == []

    assert answers[0] == answers[1]
    assert answers[0] != CONFLICT


# --- No request without an answer of the guard --------------------------------------------


@pytest.mark.anyio
async def test_an_unanswered_check_is_request_free(
    guard: Callable[[TagScope], list[int]],
) -> None:
    """T-43-32: not one request, not even the capabilities, for a note that exists or not."""
    for get in (stored(), missing()):
        guard(UNVERIFIABLE)
        server = Nextcloud(get=get)

        error = await refusal(server)

        assert len(server.requests) == 0
        assert told(error) == told(withhold.unavailable_error())


@pytest.mark.anyio
async def test_the_real_guard_without_an_answer_keeps_the_notes_app_untouched() -> None:
    """The same with the guard itself: its own two questions go out and nothing after them."""
    async with httpx.AsyncClient(follow_redirects=False) as client:
        with respx.mock(assert_all_called=False) as mock:
            listing, report = guard_routes.unverifiable(mock)
            others = mock.route().mock(return_value=httpx.Response(200, json=STORED_NOTE))
            with pytest.raises(ToolError) as caught:
                await notes_tools.update(
                    NcClients(client=client, creds=CREDS), "note:933", NEW_TEXT, QUOTED
                )

    assert told(caught.value) == told(withhold.unavailable_error())
    assert listing.called
    assert report.called
    assert others.call_count == 0


@pytest.mark.anyio
async def test_a_failed_path_lookup_is_no_permission_to_write(
    guard: Callable[[TagScope], list[int]],
) -> None:
    guard(BELOW_TAGGED)
    server = Nextcloud(search=httpx.Response(500))

    error = await refusal(server)

    assert told(error) == told(withhold.unavailable_error())
    assert server.sent("PUT") == []


@pytest.mark.anyio
async def test_a_rejected_app_password_is_named_before_any_request(
    guard: Callable[[TagScope], list[int]],
) -> None:
    guard(TagScope("unverifiable", reason="credentials"))
    server = Nextcloud()

    error = await refusal(server)

    assert "app password" in error.message
    assert server.requests == []


# --- Arguments no request can carry -------------------------------------------------------

BAD_ETAGS = {
    "empty": "",
    "blank": "  ",
    "star": "*",
    "quoted_star_list": f'{QUOTED}, "x"',
    "weak": f"W/{QUOTED}",
    "umlaut": '"abc-ü"',
    "surrogate": '"abc-\ud800"',
    "nul": '"abc\x00def"',
    "escape": '"abc\x1bdef"',
    "delete": '"abc\x7fdef"',
}


@pytest.mark.anyio
@pytest.mark.parametrize("etag", list(BAD_ETAGS.values()), ids=list(BAD_ETAGS))
async def test_an_unusable_etag_stops_before_anything_leaves(
    guard: Callable[[TagScope], list[int]], etag: str
) -> None:
    """An ordinary refusal for every form, also for those a header cannot carry (DI-43-03)."""
    asked = guard(UNTAGGED)
    server = Nextcloud()

    error = await refusal(server, etag=etag)

    assert "etag" in error.message.lower()
    assert "nknown" not in error.message, "nothing was sent, so nothing about it is open"
    assert server.requests == []
    assert asked == []


@pytest.mark.anyio
async def test_text_that_is_not_utf8_stops_before_anything_leaves(
    guard: Callable[[TagScope], list[int]],
) -> None:
    asked = guard(UNTAGGED)
    server = Nextcloud()

    error = await refusal(server, content=f"{NEW_TEXT}\ud800")

    assert "UTF-8" in error.message
    assert "new-text-51d0aa" not in everything_visible(error)
    assert server.requests == []
    assert asked == []


@pytest.mark.anyio
@pytest.mark.parametrize("note_id", ["card:1", "note:abc", "note:933\u00b3", "933\u00b3", ""])
async def test_an_id_that_is_no_note_id_stops_before_anything_leaves(
    guard: Callable[[TagScope], list[int]], note_id: str
) -> None:
    asked = guard(UNTAGGED)
    server = Nextcloud()

    await refusal(server, note_id=note_id)

    assert server.requests == []
    assert asked == []


@pytest.mark.anyio
async def test_a_missing_notes_app_is_named_and_nothing_else_is_asked(
    guard: Callable[[TagScope], list[int]],
) -> None:
    server = Nextcloud(apps={"files": {}})

    error = await refusal(server)

    assert isinstance(error, AppMissingError)
    assert [request.url.path for request in server.requests] == [CAPABILITIES_PATH]


# --- The running server second ------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("ahead", [0, 1, 3600])
async def test_a_change_of_the_running_second_or_later_is_refused(
    guard: Callable[[TagScope], list[int]], ahead: int
) -> None:
    server = Nextcloud(get=stored(http_date(SECOND), modified=SECOND + ahead))

    assert told(await refusal(server)) == CONFLICT
    assert server.sent("PUT") == []


@pytest.mark.anyio
@pytest.mark.parametrize("modified", [SECOND, str(SECOND)], ids=["number", "digits"])
async def test_a_change_one_second_ago_is_old_enough(
    guard: Callable[[TagScope], list[int]], modified: int | str
) -> None:
    """The times come from the one GET: no second read, and no clock of this process."""
    server = Nextcloud(get=stored(http_date(SECOND + 1), modified=modified))

    await change(server)

    assert len(server.sent("GET")) == 1
    assert len(server.sent("PUT")) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "get",
    [
        stored(date=None),
        stored(date="yesterday"),
        stored(date=str(SECOND + 60)),
        without("modified"),
        stored(modified=None),
        stored(modified=http_date(SECOND)),
        stored(modified=True),
    ],
    ids=["no_date", "word", "date_as_number", "no_modified", "null", "modified_as_date", "bool"],
)
async def test_a_missing_time_stops_the_change_and_says_so(
    guard: Callable[[TagScope], list[int]], get: httpx.Response
) -> None:
    server = Nextcloud(get=get)

    error = await refusal(server)

    assert "second" in error.message
    assert "Date header" in error.hint
    assert told(error) != CONFLICT
    assert CANARY not in everything_visible(error)
    assert server.sent("PUT") == []


@pytest.mark.parametrize(
    ("value", "second"),
    [
        (SECOND, SECOND),
        (str(SECOND), SECOND),
        (None, None),
        ("", None),
        ("soon", None),
        (http_date(SECOND), None),
        ("1" * 5000, None),
        ("175518000\u00b3", None),
        (True, None),
        (1755180000.5, None),
        ([SECOND], None),
    ],
)
def test_the_time_of_a_note_is_a_unix_second_or_unknown(value: object, second: int | None) -> None:
    assert notes_tools._unix_second(value) == second


@pytest.mark.parametrize(
    ("value", "second"),
    [
        (http_date(SECOND), SECOND),
        ("Thu, 14 Aug 2025 14:00:00 -0000", SECOND),
        (str(SECOND), None),
        ("", None),
        ("never", None),
        ("Fri, 01 Jan 10000 00:00:00 GMT", None),
    ],
)
def test_the_date_header_is_an_http_date_or_unknown(value: str, second: int | None) -> None:
    assert notes_tools._http_second(value) == second


def test_the_second_check_is_named_as_measured() -> None:
    """``BEFUND A3``: folge=vorsicht. A necessity would be a claim the measurement denies."""
    doc = " ".join((notes_tools._changed_this_second.__doc__ or "").split())

    assert "additional precaution, not a necessity" in doc
    assert "53 of 53" in doc


# --- Accepted -----------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("etag", [QUOTED, BARE], ids=["quoted", "bare"])
async def test_a_change_sends_one_guarded_put_and_answers_without_the_text(
    guard: Callable[[TagScope], list[int]], etag: str
) -> None:
    asked = guard(UNTAGGED)
    server = Nextcloud()

    result = await change(server, etag=etag)

    assert result == {
        "id": "note:933",
        "etag": f'"{NEW_BARE}"',
        "modified": SECOND + 90,
        "url": f"{BASE}/index.php/apps/notes/note/933",
    }
    puts = server.sent("PUT")
    assert len(puts) == 1
    assert puts[0].headers["If-Match"] == QUOTED
    assert json.loads(puts[0].content) == {"content": NEW_TEXT}
    assert [(r.method, r.url.path) for r in server.requests] == [
        ("GET", CAPABILITIES_PATH),
        ("GET", NOTE_PATH),
        ("PUT", NOTE_PATH),
    ]
    assert asked == [1]


@pytest.mark.anyio
async def test_a_free_note_beside_a_tagged_folder_can_be_changed(
    guard: Callable[[TagScope], list[int]],
) -> None:
    """The positive half of the category check: it withholds the folder, not every note."""
    guard(BELOW_TAGGED)
    server = Nextcloud(search=located(("Notes/Offen/a.md", "933")))

    await change(server)

    assert len(server.sent("PUT")) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "get",
    [without("etag"), stored(etag=""), stored(etag=None), stored(etag=7), stored(etag="ü")],
    ids=["missing", "empty", "null", "number", "umlaut"],
)
async def test_a_note_without_a_usable_validator_is_never_written(
    guard: Callable[[TagScope], list[int]], get: httpx.Response
) -> None:
    server = Nextcloud(get=get)

    assert told(await refusal(server)) == CONFLICT
    assert server.sent("PUT") == []


@pytest.mark.anyio
async def test_an_answer_that_is_no_note_is_never_written_over(
    guard: Callable[[TagScope], list[int]],
) -> None:
    server = Nextcloud(get=answer(200, [CANARY], date=http_date(SECOND + 60)))

    error = await refusal(server)

    assert "not a note" in error.message
    assert CANARY not in everything_visible(error)
    assert server.sent("PUT") == []


@pytest.mark.anyio
async def test_an_unanswered_write_stays_an_open_outcome(
    guard: Callable[[TagScope], list[int]],
) -> None:
    server = Nextcloud(put=httpx.ReadTimeout("slow"))

    error = await refusal(server)

    assert error.message.startswith("Outcome unknown")
    assert len(server.sent("PUT")) == 1


# --- No text of a note in the audit log, a refusal or a log line ---------------------------


@graceful
async def notes_update(
    note_id: str, content: str, etag: str, server: Nextcloud, ctx: Any = None
) -> str:
    """A tool shaped function for the real recorder; plan 43-15 registers the real one."""
    return json.dumps(await change(server, note_id=note_id, content=content, etag=etag))


def recorded_context(path: Path, arguments: dict[str, str]) -> Any:
    """What the SDK and the transport boundary leave for one call, with a real store."""
    store = AuditStore(path)

    async def provider() -> AuditStore:
        return store

    request = Request(
        {"type": "http", "method": "POST", "path": "/mcp", "query_string": b"", "headers": []}
    )
    identity = OAuthIdentity(
        nc_user=USER,
        principal=USER,
        app_password="aaaaa-bbbbb-ccccc-ddddd-eeeee",
        auth_id="flow",
        client_id="9d0f8f1a-0b3c-4a0e-9f4c-000000000001",
        client_name="Claude",
        actor="",
    )
    setattr(request.state, OAUTH_STATE_ATTR, identity)
    setattr(request.state, AUDIT_STATE_ATTR, Recorder(store_provider=provider))
    params = {"name": "notes_update", "arguments": arguments}
    return SimpleNamespace(
        headers={}, request_context=SimpleNamespace(request=request, params=params)
    )


def rows_of(path: Path) -> list[dict[str, Any]]:
    connection = sqlite3.connect(path)
    try:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute("SELECT * FROM entries ORDER BY seq")]
    finally:
        connection.close()


@contextmanager
def every_log_line() -> Iterator[io.StringIO]:
    """Every line down to DEBUG, ours and those of httpx, whatever ran before this test.

    Not caplog: ``nextcloud.http.configure_logging`` cuts our logger off from the root and
    quiets httpx, for the rest of the process, so caplog would be blind after such a test.
    """
    text = io.StringIO()
    handler = logging.StreamHandler(text)
    loggers = [logging.getLogger(name) for name in ("", "mcp_connector", "httpx", "httpcore")]
    levels = [logger.level for logger in loggers]
    for logger in loggers:
        logger.addHandler(handler)
        logger.setLevel(logging.DEBUG)
    try:
        yield text
    finally:
        for logger, level in zip(loggers, levels, strict=True):
            logger.removeHandler(handler)
            logger.setLevel(level)


#: name: (what the guard says, the server, whether the call is refused)
OUTCOMES: dict[str, tuple[TagScope, Callable[[], Nextcloud], bool]] = {
    "changed": (UNTAGGED, Nextcloud, False),
    "tagged": (TAGGED, Nextcloud, True),
    "unverifiable": (UNVERIFIABLE, Nextcloud, True),
    "refused_by_the_server": (
        UNTAGGED,
        lambda: Nextcloud(put=answer(412, STORED_NOTE)),
        True,
    ),
    "answer_without_the_note": (
        UNTAGGED,
        lambda: Nextcloud(put=answer(200, {"error": CANARY})),
        True,
    ),
    "no_time": (UNTAGGED, lambda: Nextcloud(get=stored(date=None)), True),
}


@pytest.mark.anyio
@pytest.mark.parametrize("name", list(OUTCOMES))
async def test_no_text_of_a_note_reaches_the_audit_log_an_answer_or_a_log_line(
    guard: Callable[[TagScope], list[int]], tmp_path: Path, name: str
) -> None:
    """T-43-33: the whole row, the whole answer and every log line down to DEBUG."""
    scope, server_of, refused = OUTCOMES[name]
    guard(scope)
    path = tmp_path / "audit.sqlite3"
    arguments = {"note_id": "note:933", "content": NEW_TEXT, "etag": QUOTED}

    with every_log_line() as log:
        logging.getLogger("mcp_connector.tools.probe").debug("ours is heard")
        logging.getLogger("httpx").debug("httpx is heard")
        try:
            said = await notes_update(
                **arguments, server=server_of(), ctx=recorded_context(path, arguments)
            )
        except McpToolError as error:
            said = everything_visible(error)
            assert refused, said
        else:
            assert not refused

    rows = rows_of(path)
    assert len(rows) == 1
    assert rows[0]["tool"] == "notes_update"
    assert set(json.loads(rows[0]["params"])) <= {"etag", "note_id"}
    row = "\n".join(f"{column}={value!r}" for column, value in rows[0].items())
    assert "ours is heard" in log.getvalue(), "a log that captured nothing proves nothing"
    assert "httpx is heard" in log.getvalue()
    for place, text in {"audit": row, "answer": said, "log": log.getvalue()}.items():
        for secret in (CANARY, "new-text-51d0aa"):
            assert secret not in text, f"{secret} reached the {place}"
    assert BARE not in row


# --- On a real socket ---------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("ahead", [60, 0], ids=["older", "same_second"])
async def test_on_the_wire_the_date_header_of_the_read_decides(
    guard: Callable[[TagScope], list[int]], ahead: int
) -> None:
    """A mock hands objects around; here the header and both bodies cross a real socket."""
    lines: list[bytes] = []
    meta = {"status": "ok", "statuscode": 200, "message": "OK"}
    data = {"capabilities": {"notes": {"api_version": ["1.3"]}}}
    bodies = {
        b"capabilities": {"ocs": {"meta": meta, "data": data}},
        b"GET /index.php": STORED_NOTE,
        b"PUT /index.php": CHANGED_NOTE,
    }

    async def serve(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        head = await reader.readuntil(b"\r\n\r\n")
        length = re.search(rb"(?i)content-length: (\d+)", head)
        if length:
            await reader.readexactly(int(length.group(1)))
        first = head.split(b"\r\n", 1)[0]
        lines.append(first)
        body = json.dumps(next(v for k, v in bodies.items() if k in first)).encode()
        writer.write(
            f"HTTP/1.1 200 OK\r\nDate: {http_date(SECOND + ahead)}\r\nConnection: close\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n".encode()
            + body
        )
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(serve, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    creds = Credentials(f"http://127.0.0.1:{port}", USER, "app-password-test")
    try:
        async with httpx.AsyncClient(timeout=5.0, trust_env=False) as client:
            call: Awaitable[dict[str, Any]] = notes_tools.update(
                NcClients(client=client, creds=creds), "note:933", NEW_TEXT, QUOTED
            )
            if ahead:
                assert (await call)["etag"] == f'"{NEW_BARE}"'
            else:
                with pytest.raises(ConflictError) as caught:
                    await call
                assert told(caught.value) == CONFLICT
    finally:
        server.close()
        await server.wait_closed()

    writes = [line for line in lines if line.startswith(b"PUT ")]
    assert len(writes) == (1 if ahead else 0)

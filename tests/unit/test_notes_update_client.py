"""Changing a note in the transport layer: the answers of the server and what becomes of them.

Every status below was measured against Notes on Nextcloud 33 and 35 (docs/spike-notes-move.md,
part A). Three properties matter more than the wording and each has a test that turns red
without its guard: the body of a 412 is the whole stored note and never becomes text, a write
without an answer is never reported as a write that did not happen, and one call sends one
request, whatever comes back.
"""

import asyncio
import inspect
import json
import logging
import re
import traceback
from collections.abc import Callable
from typing import Any

import httpx
import pytest

from mcp_connector.errors import (
    REASON_PERMISSION_DENIED,
    REASON_TIMEOUT,
    REASON_UNREACHABLE,
    ConflictError,
    ToolError,
)
from mcp_connector.nextcloud.clients import notes as notes_client
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
CREDS = Credentials(BASE, "alice", "app-password-test")
NOTE_URL = f"{BASE}/index.php/apps/notes/api/v1/notes/12"

#: The bare form the JSON answer carries and the quoted form the server compares.
BARE = "0123456789abcdef0123456789abcdef"
QUOTED = f'"{BARE}"'
NEW_BARE = "fedcba9876543210fedcba9876543210"

NEW_TEXT = "# Protocol\nnew text, with an umlaut: ü\n"

#: What the stored note holds in the refusals below. It must never reach a caller.
CANARY = "canary-7f3a91-stored-note-text"

STORED_NOTE = {
    "id": 12,
    "etag": NEW_BARE,
    "readonly": False,
    "title": f"title {CANARY}",
    "content": f"first line\n{CANARY}\nlast line\n",
    "category": f"category {CANARY}",
    "favorite": False,
    "modified": 1755180000,
}

CHANGED_NOTE = {**STORED_NOTE, "title": "Protocol", "content": NEW_TEXT, "category": "Meetings"}

Answer = httpx.Response | Exception


class Transport:
    """A mock transport that keeps every request it saw and answers with one fixed thing."""

    def __init__(self, answer: Answer | Callable[[httpx.Request], httpx.Response]) -> None:
        self.answer = answer
        self.requests: list[httpx.Request] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if isinstance(self.answer, Exception):
            raise self.answer
        if isinstance(self.answer, httpx.Response):
            return self.answer
        return self.answer(request)


async def change(transport: Transport, **overrides: Any) -> dict[str, Any]:
    arguments: dict[str, Any] = {"note_id": "12", "content": NEW_TEXT, "etag": QUOTED}
    arguments.update(overrides)
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport)) as client:
        return await notes_client.update_note(
            client,
            CREDS,
            arguments["note_id"],
            content=arguments["content"],
            etag=arguments["etag"],
        )


async def refusal(transport: Transport, **overrides: Any) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await change(transport, **overrides)
    return caught.value


def everything_visible(error: BaseException) -> str:
    """All text an error can hand on: its fields, its repr and the chain behind it."""
    chain = "".join(traceback.format_exception(error))
    return "\n".join(
        [str(error), repr(error), repr(error.args), repr(vars(error)), chain],
    )


# --- Accepted -----------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_200_is_a_change_and_the_new_validator_comes_from_the_body() -> None:
    """The Notes PUT sets no ETag header, so one that is there must not win over the body."""
    transport = Transport(
        httpx.Response(200, json=CHANGED_NOTE, headers={"ETag": '"from-the-header"'})
    )

    note = await change(transport)

    assert NEW_BARE in note["etag"]
    assert note["content"] == NEW_TEXT
    assert len(transport.requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("status", [201, 202, 204, 206, 207])
async def test_no_other_success_status_counts_as_a_change(status: int) -> None:
    transport = Transport(httpx.Response(status, json=CHANGED_NOTE))

    error = await refusal(transport)

    assert str(status) in error.message
    assert "notes_read" in error.hint
    assert len(transport.requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(200, text=f"<html>{CANARY}</html>", headers={"Content-Type": "text/html"}),
        httpx.Response(200, text=f"not json {CANARY}"),
        httpx.Response(200, text=""),
        httpx.Response(200, json=[CANARY]),
        httpx.Response(200, json={"status": 412, "message": CANARY}),
    ],
    ids=["html", "no-json", "empty", "list", "embedded-status"],
)
async def test_a_200_without_the_changed_note_leaves_the_outcome_open(
    answer: httpx.Response,
) -> None:
    """The server may have stored the text already, so this is no failure and no success."""
    transport = Transport(answer)

    error = await refusal(transport)

    assert "outcome" in error.message.lower()
    assert "unknown" in error.message.lower()
    assert "notes_read" in error.hint
    assert CANARY not in everything_visible(error)
    assert len(transport.requests) == 1


# --- The one conflict sentence ------------------------------------------------------------


@pytest.mark.anyio
async def test_a_412_is_a_conflict_that_names_the_lock_and_the_change() -> None:
    """Notes answers 412 for a stale validator and for a running upload (precondition b)."""
    error = await refusal(Transport(httpx.Response(412, json=STORED_NOTE)))

    assert isinstance(error, ConflictError)
    assert "locked" in error.message
    assert "changed" in error.message
    assert "notes_read" in error.hint


@pytest.mark.anyio
async def test_the_canary_in_a_412_body_reaches_no_message_no_hint_and_no_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The body of a 412 is the complete stored note, content included (pitfall 3)."""
    transport = Transport(httpx.Response(412, json=STORED_NOTE))
    assert CANARY in json.dumps(STORED_NOTE), "without the canary this test proves nothing"

    with caplog.at_level(logging.DEBUG):
        error = await refusal(transport)

    assert CANARY not in error.message
    assert CANARY not in error.hint
    assert CANARY not in everything_visible(error)
    assert CANARY not in caplog.text
    assert len(error.message) < 200
    assert len(error.hint) < 300
    assert len(transport.requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("status", [302, 401, 403, 404, 412, 418, 423, 429, 500, 507])
async def test_the_body_of_a_refusal_is_never_opened(
    status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Not read, not parsed, not quoted: opening the body at all fails this test."""

    def opened(*_: object, **__: object) -> None:
        raise AssertionError("the body of a refusal was opened")

    monkeypatch.setattr(httpx.Response, "text", property(opened))
    monkeypatch.setattr(httpx.Response, "content", property(opened))
    monkeypatch.setattr(httpx.Response, "json", opened)

    await refusal(Transport(httpx.Response(status, json=STORED_NOTE)))


@pytest.mark.anyio
async def test_a_404_reads_exactly_like_a_412() -> None:
    """An unknown note and a changed one must not be told apart, in no field of the error."""
    changed = await refusal(Transport(httpx.Response(412, json=STORED_NOTE)))
    unknown = await refusal(
        Transport(httpx.Response(404, json={"status": 404, "message": "Note does not exist"}))
    )

    assert type(unknown) is type(changed)
    assert unknown.message == changed.message
    assert unknown.hint == changed.hint
    assert unknown.reason == changed.reason


# --- The refusals with a sentence of their own --------------------------------------------


@pytest.mark.anyio
async def test_a_403_names_the_missing_write_permission() -> None:
    error = await refusal(Transport(httpx.Response(403, json=STORED_NOTE)))

    assert "permission" in error.message.lower()
    assert error.reason == REASON_PERMISSION_DENIED
    assert not isinstance(error, ConflictError)


@pytest.mark.anyio
async def test_a_423_names_the_lock_and_when_to_try_again() -> None:
    error = await refusal(Transport(httpx.Response(423, json=STORED_NOTE)))

    assert "locked" in error.message
    assert "changed since" not in error.message, "a 423 is a lock and nothing else"
    assert "released" in error.hint
    assert not isinstance(error, ConflictError)


@pytest.mark.anyio
async def test_a_507_names_the_full_storage() -> None:
    error = await refusal(Transport(httpx.Response(507, json=STORED_NOTE)))

    assert "space" in error.message
    assert "quota" in error.hint


@pytest.mark.anyio
async def test_the_named_refusals_have_five_different_sentences() -> None:
    sentences = set()
    for status in (403, 412, 423, 500, 507):
        error = await refusal(Transport(httpx.Response(status, json=STORED_NOTE)))
        sentences.add((error.message, error.hint))

    assert len(sentences) == 5


@pytest.mark.anyio
@pytest.mark.parametrize("status", [400, 402, 405, 409, 413, 415, 418, 428, 500, 502, 503, 504])
async def test_any_other_status_is_named_without_the_server_text(status: int) -> None:
    transport = Transport(
        httpx.Response(status, json={**STORED_NOTE, "status": status, "message": CANARY})
    )

    error = await refusal(transport)

    assert str(status) in error.message
    assert CANARY not in everything_visible(error)
    assert len(transport.requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize("status", [500, 502, 503, 504])
async def test_a_server_error_leaves_the_outcome_open(status: int) -> None:
    """A gateway that gave up says nothing about the server behind it."""
    error = await refusal(Transport(httpx.Response(status, text=CANARY)))

    assert "unknown" in error.message.lower()
    assert "notes_read" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "word"), [(302, "redirect"), (401, "app password"), (429, "rate limiting")]
)
async def test_the_shared_transport_answers_keep_their_shared_sentence(
    status: int, word: str
) -> None:
    transport = Transport(
        httpx.Response(status, json=STORED_NOTE, headers={"Location": "http://evil.test/"})
    )

    error = await refusal(transport)

    assert word in error.message
    assert CANARY not in everything_visible(error)
    assert len(transport.requests) == 1, "never repeated and never followed"


# --- No answer at all: precondition 43-13 a -----------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "failure",
    [
        httpx.ReadTimeout("slow"),
        httpx.WriteTimeout("slow"),
        httpx.ConnectTimeout("slow"),
        httpx.PoolTimeout("slow"),
    ],
    ids=["read", "write", "connect", "pool"],
)
async def test_a_timeout_sends_one_request_and_asks_for_a_new_read(failure: Exception) -> None:
    """An aborted write was measured to land later (BEFUND VORBEDINGUNG-C), so: unknown."""
    transport = Transport(failure)

    error = await refusal(transport)

    assert len(transport.requests) == 1, "a write without an answer is never repeated"
    assert "outcome unknown" in error.message.lower()
    assert "notes_read" in error.hint
    assert "again" in error.hint
    assert error.reason == REASON_TIMEOUT
    assert not isinstance(error, ConflictError)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "failure",
    [httpx.ReadError("reset"), httpx.WriteError("reset"), httpx.RemoteProtocolError("closed")],
    ids=["read", "write", "closed"],
)
async def test_a_connection_lost_after_sending_sends_one_request_and_stays_open(
    failure: Exception,
) -> None:
    transport = Transport(failure)

    error = await refusal(transport)

    assert len(transport.requests) == 1, "a write without an answer is never repeated"
    assert "outcome unknown" in error.message.lower()
    assert "notes_read" in error.hint
    assert error.reason == REASON_UNREACHABLE


@pytest.mark.anyio
async def test_a_connection_that_never_opened_is_no_open_outcome_and_no_second_try() -> None:
    """Nothing left this process, so the shared "could not reach" answer is the honest one."""
    transport = Transport(httpx.ConnectError("refused"))

    with pytest.raises(httpx.ConnectError):
        await change(transport)

    assert len(transport.requests) == 1


# --- What leaves this process -------------------------------------------------------------


@pytest.mark.anyio
async def test_the_request_is_one_put_on_the_note_with_the_validator() -> None:
    transport = Transport(httpx.Response(200, json=CHANGED_NOTE))

    await change(transport)

    assert len(transport.requests) == 1
    request = transport.requests[0]
    assert request.method == "PUT"
    assert str(request.url) == NOTE_URL
    assert request.headers.get_list("If-Match") == [QUOTED]
    assert request.headers.get_list("Content-Type") == ["application/json"]
    assert request.headers["OCS-APIRequest"] == "true"
    assert request.headers["Accept"] == "application/json"
    assert request.headers["Authorization"].startswith("Basic ")
    assert "If-None-Match" not in request.headers


@pytest.mark.anyio
@pytest.mark.parametrize("content", [NEW_TEXT, "", '{"title": "x", "category": "y"}'])
async def test_only_content_is_written_and_the_body_keys_are_exactly_that(content: str) -> None:
    """The guard of D-43-03: a second field makes Notes relocate the file and drop folders.

    A set comparison on purpose. Any further key turns this red, whatever it is called.
    """
    transport = Transport(httpx.Response(200, json=CHANGED_NOTE))

    await change(transport, content=content)

    body = json.loads(transport.requests[0].content)
    assert set(body) == {"content"}
    assert body["content"] == content


def test_the_function_offers_no_second_field_and_no_way_around_the_validator() -> None:
    """No default for ``etag`` and no parameter that could reach the body besides content."""
    parameters = inspect.signature(notes_client.update_note).parameters

    assert list(parameters) == ["client", "creds", "note_id", "content", "etag"]
    assert all(entry.default is inspect.Parameter.empty for entry in parameters.values())
    assert all(entry.kind is not inspect.Parameter.VAR_KEYWORD for entry in parameters.values())


@pytest.mark.anyio
@pytest.mark.parametrize("given", [BARE, QUOTED, f"  {QUOTED}  "], ids=["bare", "quoted", "space"])
async def test_every_form_of_one_strong_validator_goes_out_quoted(given: str) -> None:
    """The JSON answer carries the bare form, and Notes refuses that one with 412 (pitfall 1)."""
    transport = Transport(httpx.Response(200, json=CHANGED_NOTE))

    await change(transport, etag=given)

    assert transport.requests[0].headers["If-Match"] == QUOTED


@pytest.mark.anyio
@pytest.mark.parametrize(
    "given",
    [
        "",
        "   ",
        '""',
        "*",
        '"*"x',
        f"W/{QUOTED}",
        f'"W/{BARE}"',
        f"{QUOTED}, {QUOTED}",
        "a,b",
        "a b",
    ],
)
async def test_anything_but_one_strong_validator_never_leaves_this_process(given: str) -> None:
    """Without a usable validator Notes checks nothing and overwrites silently (pitfall 2)."""
    transport = Transport(httpx.Response(200, json=CHANGED_NOTE))

    error = await refusal(transport, etag=given)

    assert transport.requests == []
    assert "ETag" in error.message


@pytest.mark.anyio
@pytest.mark.parametrize("given", ["", "abc", "12/../13", "12?x=1", "-1", "1.5"])
async def test_a_note_id_that_is_no_number_never_leaves_this_process(given: str) -> None:
    transport = Transport(httpx.Response(200, json=CHANGED_NOTE))

    error = await refusal(transport, note_id=given)

    assert transport.requests == []
    assert "numeric" in error.message


# --- What comes back ----------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_new_validator_comes_back_in_the_form_the_next_change_needs() -> None:
    first = Transport(httpx.Response(200, json=CHANGED_NOTE))
    note = await change(first)
    assert note["etag"] == f'"{NEW_BARE}"'

    second = Transport(httpx.Response(200, json=CHANGED_NOTE))
    await change(second, etag=note["etag"])
    assert second.requests[0].headers["If-Match"] == f'"{NEW_BARE}"'


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("stored_id", "asked"), [(12, "12"), ("12", "12"), (12, " 12 "), (12, "012")]
)
@pytest.mark.parametrize("stored_etag", [BARE, QUOTED], ids=["bare", "quoted"])
async def test_every_healthy_form_of_the_changed_note_is_a_change(
    stored_id: object, asked: str, stored_etag: str
) -> None:
    """Notes sends a JSON number and a bare hash; no other spelling of the same may fail."""
    payload = {**CHANGED_NOTE, "id": stored_id, "etag": stored_etag}

    note = await change(Transport(httpx.Response(200, json=payload)), note_id=asked)

    assert note == {**payload, "etag": f'"{BARE}"'}


@pytest.mark.anyio
@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"error": CANARY},
        {**CHANGED_NOTE, "id": 99, "title": CANARY},
        {**CHANGED_NOTE, "id": 120, "title": CANARY},
        {**CHANGED_NOTE, "id": True, "title": CANARY},
        {**CHANGED_NOTE, "id": None, "title": CANARY},
        {**CHANGED_NOTE, "id": [12], "title": CANARY},
        {key: value for key, value in CHANGED_NOTE.items() if key != "id"},
        {key: value for key, value in CHANGED_NOTE.items() if key != "etag"},
        *(
            {**CHANGED_NOTE, "etag": etag}
            for etag in (None, "", '""', "*", f"W/{QUOTED}", 7, ["x"])
        ),
        {**CHANGED_NOTE, "etag": f"{CANARY} {CANARY}"},
    ],
    ids=[
        "empty",
        "error-object",
        "other-id",
        "id-with-the-asked-prefix",
        "id-true",
        "id-null",
        "id-list",
        "no-id",
        "no-etag",
        "etag-null",
        "etag-empty",
        "etag-empty-quoted",
        "etag-star",
        "etag-weak",
        "etag-number",
        "etag-list",
        "etag-two-words",
    ],
)
async def test_a_200_that_is_not_the_changed_note_leaves_the_outcome_open(
    payload: dict[str, Any],
) -> None:
    """Any JSON object used to pass. Only the asked note with a usable validator does now."""
    transport = Transport(httpx.Response(200, json=payload))

    error = await refusal(transport)

    assert "outcome unknown" in error.message.lower()
    assert "notes_read" in error.hint
    assert "again" in error.hint
    assert CANARY not in everything_visible(error)
    assert "99" not in error.message, "the id of another note is server text as well"
    assert len(transport.requests) == 1


# --- The same over a real socket ----------------------------------------------------------


class Loopback:
    """A tiny HTTP server that keeps the raw requests and answers, stalls or hangs up."""

    def __init__(self, answer: bytes | None, *, stall: bool = False) -> None:
        self.answer = answer
        self.stall = stall
        self.raw: list[bytes] = []
        self.released = asyncio.Event()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        head = await reader.readuntil(b"\r\n\r\n")
        length = re.search(rb"(?i)content-length: (\d+)", head)
        body = await reader.readexactly(int(length.group(1))) if length else b""
        self.raw.append(head + body)
        if self.stall:
            await self.released.wait()
        elif self.answer is not None:
            writer.write(self.answer)
            await writer.drain()
        writer.close()

    async def change(self) -> dict[str, Any]:
        server = await asyncio.start_server(self._serve, "127.0.0.1", 0)
        port = server.sockets[0].getsockname()[1]
        creds = Credentials(f"http://127.0.0.1:{port}", "alice", "app-password-test")
        timeout = httpx.Timeout(5.0, read=0.3)
        try:
            async with httpx.AsyncClient(timeout=timeout, trust_env=False) as client:
                return await notes_client.update_note(
                    client, creds, "12", content=NEW_TEXT, etag=BARE
                )
        finally:
            self.released.set()
            server.close()
            await server.wait_closed()


def wire(status: str, payload: dict[str, Any]) -> bytes:
    body = json.dumps(payload).encode()
    head = f"HTTP/1.1 {status}\r\nContent-Type: application/json\r\nConnection: close\r\n"
    return f"{head}Content-Length: {len(body)}\r\n\r\n".encode() + body


@pytest.mark.anyio
async def test_on_the_wire_the_header_is_quoted_and_the_body_has_one_field() -> None:
    server = Loopback(wire("200 OK", CHANGED_NOTE))

    note = await server.change()

    assert note["etag"] == f'"{NEW_BARE}"'
    assert len(server.raw) == 1
    head, _, body = server.raw[0].partition(b"\r\n\r\n")
    lines = head.decode().split("\r\n")
    assert lines[0] == "PUT /index.php/apps/notes/api/v1/notes/12 HTTP/1.1"
    assert [line for line in lines if line.lower().startswith("if-match")] == [
        f"If-Match: {QUOTED}"
    ]
    assert json.loads(body) == {"content": NEW_TEXT}


@pytest.mark.anyio
async def test_on_the_wire_a_412_keeps_the_stored_note_to_itself() -> None:
    server = Loopback(wire("412 Precondition Failed", STORED_NOTE))

    with pytest.raises(ConflictError) as caught:
        await server.change()

    assert CANARY not in everything_visible(caught.value)
    assert len(server.raw) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("stall", "reason"), [(True, REASON_TIMEOUT), (False, REASON_UNREACHABLE)], ids=["slow", "gone"]
)
async def test_on_the_wire_a_missing_answer_means_one_request(stall: bool, reason: str) -> None:
    server = Loopback(None, stall=stall)

    with pytest.raises(ToolError) as caught:
        await server.change()

    assert len(server.raw) == 1
    assert "outcome unknown" in caught.value.message.lower()
    assert caught.value.reason == reason

"""Changing a note in the transport layer: the answers of the server and what becomes of them.

Every status below was measured against Notes on Nextcloud 33 and 35 (docs/spike-notes-move.md,
part A). Three properties matter more than the wording and each has a test that turns red
without its guard: the body of a 412 is the whole stored note and never becomes text, a write
without an answer is never reported as a write that did not happen, and one call sends one
request, whatever comes back.
"""

import json
import logging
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

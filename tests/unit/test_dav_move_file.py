"""``dav.move_file``: one request, three headers, and only 201 is a success (issue 52).

The refusals share one sentence on purpose. Nextcloud words a stale ETag and an occupied
target differently, and its statuses tell a missing folder from a closed one; the caller may
not be allowed to know which it was, so neither the status nor the server text gets through.
"""

import httpx
import pytest

from mcp_connector.errors import (
    REASON_TIMEOUT,
    REASON_UNREACHABLE,
    ConflictError,
    ToolError,
)
from mcp_connector.nextcloud.clients import dav
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
CREDS = Credentials(BASE, "alice", "move-secret")
SOURCE = "/Plans/old plan.md"
TARGET = "/Archive/old plan.md"
HOME = f"{BASE}/remote.php/dav/files/alice"
ETAG = '"abc123"'

STALE = "An If-Match header was specified, but none of the specified ETags matched."
OCCUPIED = "The destination node already exists, and the overwrite header is set to false"


def _client(answer: httpx.Response | Exception, seen: list[httpx.Request]) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)


async def _move(answer: httpx.Response | Exception, etag: str = ETAG) -> dict:
    return await dav.move_file(_client(answer, []), CREDS, SOURCE, TARGET, etag)


async def _refusal(answer: httpx.Response | Exception) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await _move(answer)
    return caught.value


@pytest.mark.anyio
async def test_one_request_with_exactly_the_three_headers() -> None:
    seen: list[httpx.Request] = []
    async with _client(httpx.Response(201), seen) as client:
        plain = set(client.build_request("MOVE", BASE).headers) | {"authorization"}
        await dav.move_file(client, CREDS, SOURCE, TARGET, ETAG)

    (request,) = seen
    assert request.method == "MOVE"
    assert str(request.url) == f"{HOME}/Plans/old%20plan.md"
    assert set(request.headers) - plain == {"destination", "overwrite", "if-match"}
    assert request.headers["destination"] == f"{HOME}/Archive/old%20plan.md"
    assert request.headers["overwrite"] == "F"
    assert request.headers["if-match"] == ETAG
    assert "depth" not in request.headers


@pytest.mark.anyio
async def test_the_answer_names_both_paths_and_the_new_etag() -> None:
    answer = httpx.Response(201, headers={"OC-ETag": '"new"'})
    assert await _move(answer) == {"path": TARGET, "from": SOURCE, "etag": '"new"'}
    assert (await _move(httpx.Response(201)))["etag"] == ""


@pytest.mark.anyio
@pytest.mark.parametrize("etag", ["", "*", 'W/"abc"', '"a", "b"'])
async def test_anything_but_one_strong_etag_sends_no_request(etag: str) -> None:
    seen: list[httpx.Request] = []
    async with _client(httpx.Response(201), seen) as client:
        with pytest.raises(ToolError, match="not one strong ETag"):
            await dav.move_file(client, CREDS, SOURCE, TARGET, etag)
    assert seen == []


@pytest.mark.anyio
async def test_a_204_is_reported_as_a_replaced_file_and_never_as_success() -> None:
    err = await _refusal(httpx.Response(204))
    assert "replaced an existing file" in err.message
    assert "Overwrite: F" in err.hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "body"), [(412, STALE), (412, OCCUPIED), (409, ""), (404, ""), (403, "Forbidden")]
)
async def test_every_refusal_of_the_server_reads_the_same(status: int, body: str) -> None:
    err = await _refusal(httpx.Response(status, text=body))
    expected = dav.move_refused(SOURCE)
    assert isinstance(err, ConflictError)
    assert (err.message, err.hint, err.reason) == (
        expected.message,
        expected.hint,
        expected.reason,
    )
    assert TARGET not in err.message + err.hint
    if body:
        assert body not in err.message + err.hint


@pytest.mark.anyio
@pytest.mark.parametrize(("status", "text"), [(423, "locked"), (507, "space")])
async def test_a_lock_and_a_full_storage_say_what_would_help(status: int, text: str) -> None:
    err = await _refusal(httpx.Response(status))
    assert not isinstance(err, ConflictError)
    assert text in err.message


@pytest.mark.anyio
@pytest.mark.parametrize("status", [500, 502, 504, 418])
async def test_any_other_status_leaves_the_outcome_open(status: int) -> None:
    err = await _refusal(httpx.Response(status, text="secret server text"))
    assert str(status) in err.message
    assert "not known" in err.message
    assert "files_list" in err.hint
    assert "secret server text" not in err.message + err.hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "text"), [(302, "redirect"), (401, "app password"), (429, "rate limiting")]
)
async def test_the_answers_every_dav_call_shares_keep_their_sentence(
    status: int, text: str
) -> None:
    assert text in (await _refusal(httpx.Response(status))).message


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (httpx.ReadTimeout("late"), REASON_TIMEOUT),
        (httpx.ReadError("cut"), REASON_UNREACHABLE),
        (httpx.RemoteProtocolError("cut"), REASON_UNREACHABLE),
    ],
)
async def test_a_request_without_an_answer_is_an_unknown_outcome(
    failure: Exception, reason: str
) -> None:
    err = await _refusal(failure)
    assert err.message.startswith("Outcome unknown")
    assert err.reason == reason
    assert "files_list" in err.hint


@pytest.mark.anyio
@pytest.mark.parametrize("failure", [httpx.ConnectError("no"), httpx.ConnectTimeout("no")])
async def test_a_connection_that_never_stood_keeps_its_plain_error(failure: Exception) -> None:
    with pytest.raises(type(failure)):
        await _move(failure)

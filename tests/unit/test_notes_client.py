"""The Notes client on its own: which request goes out and what an answer turns into.

The tool tests cover reading and creating through the tool layer. This module holds the
client functions directly, next to ``test_notes_update_client.py``, which holds the change.
"""

import json
from typing import Any

import httpx
import pytest

from mcp_connector.errors import REASON_UNKNOWN_ID, ToolError
from mcp_connector.nextcloud.clients import notes as notes_client
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
API = f"{BASE}/index.php/apps/notes/api/v1"
CREDS = Credentials(BASE, "alice", "app-password-test")

NOTE = {"id": 12, "etag": "abc123", "title": "Protocol", "content": "text", "category": ""}


def client_for(answer: httpx.Response, seen: list[httpx.Request]) -> httpx.AsyncClient:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return answer

    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


@pytest.mark.anyio
async def test_reading_a_note_sends_one_get_without_a_precondition() -> None:
    seen: list[httpx.Request] = []
    async with client_for(httpx.Response(200, json=NOTE), seen) as client:
        note = await notes_client.get_note(client, CREDS, "12")

    assert note == NOTE
    assert [(request.method, str(request.url)) for request in seen] == [("GET", f"{API}/notes/12")]
    assert seen[0].headers["OCS-APIRequest"] == "true"
    assert "If-Match" not in seen[0].headers


@pytest.mark.anyio
async def test_reading_an_unknown_note_carries_the_reason_the_tool_layer_looks_for() -> None:
    answer = httpx.Response(404, json={"status": 404, "message": "Note does not exist"})
    async with client_for(answer, []) as client:
        with pytest.raises(ToolError) as caught:
            await notes_client.get_note(client, CREDS, "12")

    assert caught.value.reason == REASON_UNKNOWN_ID


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("category", "expected"),
    [
        (None, {"title": "T", "content": "C"}),
        ("", {"title": "T", "content": "C"}),
        ("Work", {"title": "T", "content": "C", "category": "Work"}),
    ],
)
async def test_creating_a_note_sends_one_post_with_exactly_these_fields(
    category: str | None, expected: dict[str, str]
) -> None:
    seen: list[httpx.Request] = []
    async with client_for(httpx.Response(200, json=NOTE), seen) as client:
        await notes_client.create_note(client, CREDS, title="T", content="C", category=category)

    assert [(request.method, str(request.url)) for request in seen] == [("POST", f"{API}/notes")]
    assert json.loads(seen[0].content) == expected


@pytest.mark.anyio
@pytest.mark.parametrize("payload", [[], "text", None, 7])
async def test_an_answer_that_is_no_note_is_refused(payload: Any) -> None:
    async with client_for(httpx.Response(200, json=payload), []) as client:
        with pytest.raises(ToolError) as caught:
            await notes_client.get_note(client, CREDS, "12")

    assert "not a note" in caught.value.message

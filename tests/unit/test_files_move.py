"""files_move: one file, into an existing folder, only as it was last read (issue 52).

Every refusal path has a test here: a stale ETag, a missing target folder, an occupied name,
a tagged source and target, and a tool that is switched off. All of them but the last read
the same, so a caller cannot use a move to find out what lies in a folder it may not see.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import attachment_bytes as ab
import guard_routes
import httpx
import pytest
import respx

from mcp_connector import config
from mcp_connector.errors import ConflictError, ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import dav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools
from mcp_connector.tools import withhold

HOME = f"{guard_routes.BASE}/remote.php/dav/files/{guard_routes.USER}"
SOURCE = "/Plans/plan.md"
FOLDER = "/Archive"
TARGET = "/Archive/plan.md"
ETAG = '"read-before"'
CHANGED = "Wed, 16 Dec 2026 07:11:42 GMT"
SAMPLE = Path(__file__).resolve().parents[1] / "fixtures" / "documents" / "sample.docx"
LATER = "Wed, 16 Dec 2026 07:15:00 GMT"
MISSING = httpx.Response(404)


@pytest.fixture(autouse=True)
def _fresh_tag_cache() -> None:
    guard_routes.reset()


def _clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(guard_routes.BASE, guard_routes.USER, "move-secret"),
    )


def _node(
    fileid: str,
    *,
    folder: bool = False,
    etag: str = ETAG,
    changed: str = CHANGED,
    date: str | None = LATER,
) -> httpx.Response:
    kind = "<d:collection/>" if folder else ""
    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">'
        "<d:response><d:href>/x</d:href><d:propstat><d:prop>"
        f"<oc:fileid>{fileid}</oc:fileid><d:getlastmodified>{changed}</d:getlastmodified>"
        f"<d:getetag>{etag}</d:getetag><d:resourcetype>{kind}</d:resourcetype>"
        "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        "</d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={} if date is None else {"Date": date})


class _Cloud:
    """A Nextcloud with one file and one target folder; each answer can be replaced."""

    def __init__(self, mock: respx.MockRouter, **answers: httpx.Response) -> None:
        self.mock = mock
        self.reads = [
            mock.route(method="PROPFIND", url=f"{HOME}{path}").mock(
                return_value=answers.get(name, default)
            )
            for name, path, default in (
                ("source", SOURCE, _node("11")),
                ("folder", FOLDER, _node("12", folder=True)),
                ("target", TARGET, MISSING),
            )
        ]
        self.move = mock.route(method="MOVE", url=f"{HOME}{SOURCE}").mock(
            return_value=answers.get("move", httpx.Response(201, headers={"OC-ETag": '"new"'}))
        )


def _mock() -> respx.MockRouter:
    return respx.mock(assert_all_mocked=True, assert_all_called=False)


async def _call(**changes: str) -> dict:
    args = {"path": SOURCE, "folder": FOLDER, "etag": ETAG, **changes}
    return await files_tools.move(_clients(), **args)


async def _refused(**changes: str) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await _call(**changes)
    return caught.value


def _words(err: ToolError) -> tuple[type, str, str, str]:
    return (type(err), err.message, err.hint, err.reason)


@pytest.mark.anyio
async def test_an_unchanged_file_moves_under_its_own_name() -> None:
    with _mock() as mock:
        guard_routes.untagged(mock)
        cloud = _Cloud(mock)
        assert await _call() == {"path": TARGET, "from": SOURCE, "etag": '"new"'}

    assert cloud.move.call_count == 1
    request = cloud.move.calls[0].request
    assert request.headers["destination"] == f"{HOME}{TARGET}"
    assert request.headers["if-match"] == ETAG
    assert request.headers["overwrite"] == "F"


@pytest.mark.anyio
async def test_the_root_of_the_files_area_is_a_target_folder() -> None:
    with _mock() as mock:
        guard_routes.untagged(mock)
        _Cloud(mock)
        mock.route(method="PROPFIND", url=f"{HOME}/").mock(return_value=_node("1", folder=True))
        mock.route(method="PROPFIND", url=f"{HOME}/plan.md").mock(return_value=MISSING)
        assert (await _call(folder="/"))["path"] == "/plan.md"


@pytest.mark.anyio
async def test_the_configured_root_binds_both_sides(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(config.ENV_FILES_ROOT, "/AI")
    with _mock() as mock:
        guard_routes.untagged(mock)
        for path, answer in (
            ("/AI/Plans/plan.md", _node("11")),
            ("/AI/Archive", _node("12", folder=True)),
            ("/AI/Archive/plan.md", MISSING),
        ):
            mock.route(method="PROPFIND", url=f"{HOME}{path}").mock(return_value=answer)
        move = mock.route(method="MOVE", url=f"{HOME}/AI/Plans/plan.md").mock(
            return_value=httpx.Response(201)
        )
        await _call()
    assert move.calls[0].request.headers["destination"] == f"{HOME}/AI/Archive/plan.md"


# -- the refusals that share one sentence --------------------------------------------------

#: What the caller sees changed on the server, by name. The first three are the ones issue 52
#: asks for; the last two are races the check before the move cannot see.
CONFLICTS: dict[str, dict[str, httpx.Response]] = {
    "stale etag": {"source": _node("11", etag='"changed-since"')},
    "missing target folder": {"folder": MISSING},
    "occupied name": {"target": _node("13")},
    "missing source": {"source": MISSING},
    "target folder is a file": {"folder": _node("12")},
    "target folder is closed": {"folder": httpx.Response(403)},
    "folder of that name in the way": {"target": _node("13", folder=True)},
    "changed in the current second": {"source": _node("11", date=CHANGED)},
    "changed during the call": {"move": httpx.Response(412)},
    "no permission to move": {"move": httpx.Response(403)},
}


@pytest.mark.anyio
@pytest.mark.parametrize("case", sorted(CONFLICTS))
async def test_each_conflict_is_refused_with_the_one_sentence(case: str) -> None:
    answers = CONFLICTS[case]
    with _mock() as mock:
        guard_routes.untagged(mock)
        cloud = _Cloud(mock, **answers)
        err = await _refused()

    assert _words(err) == _words(dav.move_refused(SOURCE))
    assert isinstance(err, ConflictError)
    assert TARGET not in err.message + err.hint
    assert cloud.move.call_count == (1 if "move" in answers else 0)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "node",
    [
        ("Plans/plan.md", "11", False),
        ("Plans", "10", True),
        ("Archive", "12", True),
        ("Archive/plan.md", "13", False),
    ],
    ids=["tagged file", "file below a tagged folder", "tagged target folder", "tagged occupant"],
)
async def test_a_tagged_side_reads_like_any_other_conflict(node: tuple[str, str, bool]) -> None:
    """Same words and same requests, so neither the answer nor its cost tells the tag."""
    with _mock() as mock:
        guard_routes.active(mock, node)
        target = _node("13") if node[1] == "13" else MISSING
        cloud = _Cloud(mock, target=target)
        err = await _refused()

    assert _words(err) == _words(dav.move_refused(SOURCE))
    assert cloud.move.call_count == 0
    assert [route.call_count for route in cloud.reads] == [1, 1, 1]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("node", "moves"),
    [
        (("PLANS/Plan.md", "91", False), False),
        (("PLANS", "92", True), False),
        (("ARCHIVE", "93", True), False),
        (("archive/PLAN.md", "94", False), False),
        (("Archive/other.md", "95", False), True),
    ],
    ids=["source", "folder of the source", "target folder", "occupant", "neighbour"],
)
async def test_a_tag_covers_both_sides_in_another_spelling(
    node: tuple[str, str, bool], moves: bool
) -> None:
    """The tagged entry has an id of its own here, so only the spelling of the path decides."""
    with _mock() as mock:
        guard_routes.active(mock, node)
        cloud = _Cloud(mock)
        if moves:
            assert (await _call())["path"] == TARGET
        else:
            assert _words(await _refused()) == _words(dav.move_refused(SOURCE))

    assert cloud.move.call_count == (1 if moves else 0)


@pytest.mark.anyio
async def test_a_tag_wins_over_the_form_of_the_source() -> None:
    """A tagged folder must not be told apart from a missing file."""
    with _mock() as mock:
        guard_routes.active(mock, ("Plans/plan.md", "11", True))
        _Cloud(mock, source=_node("11", folder=True))
        assert _words(await _refused()) == _words(dav.move_refused(SOURCE))


# -- the refusals with a sentence of their own ---------------------------------------------


@pytest.mark.anyio
async def test_without_an_answer_about_tags_nothing_is_asked_and_nothing_moves() -> None:
    with _mock() as mock:
        guard_routes.unverifiable(mock)
        cloud = _Cloud(mock)
        err = await _refused()
    assert _words(err) == _words(withhold.unavailable_error())
    assert cloud.move.call_count == 0
    assert [route.call_count for route in cloud.reads] == [0, 0, 0]


@pytest.mark.anyio
async def test_a_folder_is_not_moved() -> None:
    with _mock() as mock:
        guard_routes.untagged(mock)
        cloud = _Cloud(mock, source=_node("11", folder=True))
        assert "is a folder, not a file" in (await _refused()).message
    assert cloud.move.call_count == 0


@pytest.mark.anyio
async def test_a_file_without_a_known_time_is_not_moved() -> None:
    with _mock() as mock:
        guard_routes.untagged(mock)
        cloud = _Cloud(mock, source=_node("11", date=None))
        assert "did not report when the file last changed" in (await _refused()).message
    assert cloud.move.call_count == 0


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("changes", "text"),
    [
        ({"path": "/Plans/"}, "names a folder"),
        ({"path": "."}, "names a folder"),
        ({"path": "/Plans/../plan.md"}, "outside the user's files"),
        ({"path": ""}, "No path"),
        ({"folder": "/Archive/.."}, "outside the user's files"),
        ({"folder": "/Archive\\x"}, "backslash"),
        ({"folder": ""}, "No path"),
        ({"folder": "/Plans"}, "already in"),
        ({"etag": ""}, "not one strong ETag"),
        ({"etag": "*"}, "not one strong ETag"),
    ],
)
async def test_a_wrong_argument_is_refused_before_any_request(
    changes: dict[str, str], text: str
) -> None:
    with _mock() as mock:
        assert text in (await _refused(**changes)).message
        assert len(mock.calls) == 0


# -- where the ETag of a binary file comes from ---------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("switch", ["on", "off"])
async def test_a_binary_file_hands_out_its_etag_only_while_moving_is_on(
    monkeypatch: pytest.MonkeyPatch, switch: str
) -> None:
    """files_read refuses a PDF or DOCX, so without this no such file could ever be moved."""
    monkeypatch.setenv(config.ENV_FILES_MOVE, switch)
    monkeypatch.delenv(config.ENV_FILES_UPDATE, raising=False)
    data = SAMPLE.read_bytes()
    path = "/Plans/plan.docx"
    stat = _node("11").text.replace(
        "<d:resourcetype>",
        f"<d:getcontentlength>{len(data)}</d:getcontentlength>"
        f"<d:getcontenttype>{ab.DOCX}</d:getcontenttype><d:resourcetype>",
    )

    def body(request: httpx.Request) -> httpx.Response:
        first, last = request.headers["range"].removeprefix("bytes=").split("-")
        return httpx.Response(206, content=data[int(first) : int(last) + 1])

    with _mock() as mock:
        guard_routes.untagged(mock)
        mock.route(method="PROPFIND", url=f"{HOME}{path}").mock(
            return_value=httpx.Response(207, text=stat)
        )
        mock.get(f"{HOME}{path}").mock(side_effect=body)
        first = [
            await files_tools.read_as_markdown(_clients(), path, max_chars=5),
            await files_tools.download(_clients(), path, max_bytes=5),
        ]
        later = [
            await files_tools.read_as_markdown(_clients(), path, offset=5),
            await files_tools.download(_clients(), path, offset=5),
        ]

    assert [answer.get("etag") for answer in first] == (
        [ETAG] * 2 if switch == "on" else [None] * 2
    )
    assert all("etag" not in answer for answer in later), "a later part may be a newer version"


# -- the tool behind its switch ------------------------------------------------------------


def _run(switch: str | None, code: str) -> Any:
    env = {name: value for name, value in os.environ.items() if not name.startswith("NC_MCP_")}
    env["PYTHONUTF8"] = "1"
    if switch is not None:
        env["NC_MCP_FILES_MOVE"] = switch
    done = subprocess.run(  # noqa: S603 - the interpreter of this test run, a fixed snippet
        [sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=120
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


_CALL = """
import asyncio, json
from mcp import Client
from mcp_connector.server import mcp

async def main():
    async with Client(mcp) as client:
        listed = {tool.name: tool for tool in (await client.list_tools()).tools}
        try:
            args = {"path": "/a.md", "folder": "/b", "etag": "x"}
            answer = await client.call_tool("files_move", args)
            text = answer.content[0].text
        except Exception as exc:
            text = str(exc)
    tool = listed.get("files_move")
    schema = None if tool is None else tool.input_schema
    return {"schema": schema, "count": len(listed), "text": text}

print(json.dumps(asyncio.run(main())))
"""


def test_switched_off_the_tool_is_neither_listed_nor_callable() -> None:
    off = _run(None, _CALL)
    on = _run("on", _CALL)

    assert off["schema"] is None
    assert "Unknown tool" in off["text"]
    assert _run("maybe", _CALL)["schema"] is None

    assert on["count"] == off["count"] + 1
    assert set(on["schema"]["properties"]) == {"path", "folder", "etag"}
    assert set(on["schema"]["required"]) == {"path", "folder", "etag"}
    assert "Unknown tool" not in on["text"]

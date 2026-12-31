"""A tagged file on a mount: another spelling has a file id of its own, so the path decides.

``nc:mount-type`` of the tagged file is filled (external storage, share, group folder), empty
(the home storage) or missing (an answer without the property). Only the empty one saves the
lookup of the paths.
"""

import json
from collections.abc import Awaitable, Callable
from typing import Any

import guard_routes
import httpx
import pytest
import respx

from mcp_connector.nextcloud import NcClients, capabilities, exclusion
from mcp_connector.nextcloud.clients import systemtags
from mcp_connector.nextcloud.clients import xml as davxml
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import forms as forms_tools
from mcp_connector.tools import notes as notes_tools
from mcp_connector.tools import search as search_tools
from mcp_connector.tools import tables as tables_tools
from mcp_connector.tools import talk as talk_tools
from mcp_connector.tools import withhold

BASE = guard_routes.BASE
USER = guard_routes.USER
PROVIDERS = f"{BASE}/ocs/v2.php/search/providers"

TAGGED = ("SMB/Notizen/Geheim.md", "933", False)
#: The same file under another spelling, and a file that is not tagged at all.
SECOND = ("SMB/Notizen/GEHEIM.md", "940")
OPEN = ("SMB/Notizen/Offen.md", "941")

#: The property as the answer carries it, and whether it stands for a mount.
MOUNTS = [
    pytest.param("<nc:mount-type>external</nc:mount-type>", True, id="external"),
    pytest.param("<nc:mount-type>shared</nc:mount-type>", True, id="shared"),
    pytest.param("<nc:mount-type>group</nc:mount-type>", True, id="group"),
    pytest.param("", True, id="missing"),
    pytest.param("<nc:mount-type/>", False, id="empty"),
]


@pytest.fixture(autouse=True)
def _fresh_caches() -> None:
    guard_routes.reset()
    capabilities.clear_cache()


def fresh() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, USER, "app-password-test"),
    )


def tagged(mock: respx.MockRouter, mount: str, *nodes: tuple[str, str, bool]) -> None:
    """``guard_routes.active`` with another ``nc:mount-type`` in the answer."""
    _, report = guard_routes.active(mock)
    body = guard_routes.report_207(*(nodes or (TAGGED,)))
    assert b"<nc:mount-type/>" in body
    report.mock(return_value=guard_routes.listed(body.replace(b"<nc:mount-type/>", mount.encode())))


def lookup(mock: respx.MockRouter) -> respx.Route:
    responses = "".join(
        f"<d:response><d:href>/remote.php/dav/files/{USER}/{path}</d:href><d:propstat>"
        f"<d:prop><oc:fileid>{fileid}</oc:fileid><d:resourcetype/></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        for path, fileid in (SECOND, OPEN)
    )
    body = f'<d:multistatus xmlns:d="DAV:" xmlns:oc="{davxml.OC}">{responses}</d:multistatus>'
    return mock.route(method="SEARCH", url=f"{BASE}/remote.php/dav/").mock(
        return_value=guard_routes.listed(body.encode())
    )


def ocs(data: Any) -> httpx.Response:
    meta = {"status": "ok", "statuscode": 200, "message": "OK"}
    return httpx.Response(200, json={"ocs": {"meta": meta, "data": data}})


@pytest.mark.anyio
@pytest.mark.parametrize(("mount", "on_mount"), MOUNTS)
async def test_the_scope_knows_whether_a_tagged_file_lies_on_a_mount(
    mount: str, on_mount: bool
) -> None:
    clients = fresh()
    with respx.mock as mock:
        tagged(mock, mount)
        scope = await clients.exclusion.scope(clients)

    assert (scope.on_mount, scope.needs_paths, scope.has_folders) == (on_mount, on_mount, False)
    assert withhold.needs_paths(scope) is on_mount


@pytest.mark.parametrize("first", [True, False])
def test_one_tagged_file_on_a_mount_is_enough(first: bool) -> None:
    nodes = [
        systemtags.TaggedNode(path=f"/{on}", fileid=str(n), is_collection=False, on_mount=on)
        for n, on in enumerate((first, not first))
    ]
    one_set = exclusion._active([systemtags.TaggedSet(status=207, nodes=tuple(nodes))])
    two_sets = exclusion._active([systemtags.TaggedSet(status=207, nodes=(n,)) for n in nodes])

    assert one_set.needs_paths is True
    assert two_sets.needs_paths is True


def _titles(answer: dict[str, Any]) -> list[str]:
    return [hit["title"] for hit in answer["results"]]


async def _notes_search(mock: respx.MockRouter) -> list[str]:
    mock.get(f"{BASE}/ocs/v2.php/cloud/capabilities").mock(
        return_value=ocs({"version": {"major": 33}, "capabilities": {"notes": {"version": "6"}}})
    )
    mock.get(f"{PROVIDERS}/notes/search").mock(return_value=ocs({"entries": _entries("notes")}))
    return _titles(await notes_tools.search(fresh(), "MARKER"))


def _entries(provider: str) -> list[dict[str, Any]]:
    route = {"notes": "index.php/apps/notes/note", "comments": "f"}[provider]
    return [
        {"title": fileid, "subline": "", "resourceUrl": f"{BASE}/{route}/{fileid}"}
        for _, fileid in (SECOND, OPEN)
    ]


async def _unified_search(mock: respx.MockRouter) -> list[str]:
    mock.get(PROVIDERS).mock(return_value=ocs([{"id": "comments", "name": "c", "order": 1}]))
    mock.get(f"{PROVIDERS}/comments/search").mock(
        return_value=ocs({"entries": _entries("comments"), "cursor": None})
    )
    return _titles(await search_tools.unified_search(fresh(), "MARKER"))


async def _rooms(_mock: respx.MockRouter) -> list[str]:
    ids = [fileid for _, fileid in (SECOND, OPEN)]
    screen = await talk_tools.file_screen(fresh(), (), room_fileids=ids)
    return [fileid for fileid in ids if not screen.hides_room(fileid)]


async def _table_links(_mock: respx.MockRouter) -> list[str]:
    ids = [fileid for _, fileid in (SECOND, OPEN)]
    cells = [
        json.dumps({"title": fileid, "value": f"{BASE}/f/{fileid}", "providerId": "files"})
        for fileid in ids
    ]
    screen = await tables_tools.screen_links(fresh(), [["Verweis"], *([cell] for cell in cells)])
    return [fileid for fileid in ids if fileid in json.dumps(screen.rows)]


async def _form_answers(_mock: respx.MockRouter) -> list[str]:
    ids = [fileid for _, fileid in (SECOND, OPEN)]
    rows = [
        {"id": n, "text": f"name-{f}", "fileId": int(f), "questionId": 3} for n, f in enumerate(ids)
    ]
    screen = await forms_tools.screen_file_answers(
        fresh(), [{"id": 1, "answers": rows}], [{"id": 3, "type": "file"}]
    )
    return [fileid for fileid in ids if f"name-{fileid}" in json.dumps(screen.submissions)]


ASKS = [_notes_search, _unified_search, _rooms, _table_links, _form_answers]
Search = Callable[[respx.MockRouter], Awaitable[list[str]]]


@pytest.mark.anyio
@pytest.mark.parametrize("ask", ASKS)
@pytest.mark.parametrize(("mount", "on_mount"), MOUNTS)
async def test_a_second_spelling_is_withheld_when_the_tagged_file_lies_on_a_mount(
    ask: Search, mount: str, on_mount: bool
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        tagged(mock, mount)
        resolved = lookup(mock)
        shown = await ask(mock)

    # The home storage knows one id per file, so there the id decides and no lookup goes out.
    assert shown == (["941"] if on_mount else ["940", "941"])
    assert resolved.call_count == int(on_mount)


@pytest.mark.anyio
@pytest.mark.parametrize("ask", ASKS)
async def test_a_failed_lookup_withholds_every_hit(ask: Search) -> None:
    with respx.mock(assert_all_called=False) as mock:
        tagged(mock, "<nc:mount-type>external</nc:mount-type>")
        mock.route(method="SEARCH", url=f"{BASE}/remote.php/dav/").mock(
            return_value=httpx.Response(500)
        )
        assert await ask(mock) == []

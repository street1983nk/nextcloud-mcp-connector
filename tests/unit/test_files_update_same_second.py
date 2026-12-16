"""files_update refuses an ETag that cannot tell two writes of the same second apart (ETAG-01).

Nextcloud keeps the ETag of a file when a second write lands in the same second as the one
before it, even when the size changes (measured live in plan 41-03 on Nextcloud 34 and
35). No property of the file or of its version listing tells the two writes apart either.
The update therefore refuses while the file's last change falls into the current second of
the server (``getlastmodified`` against the ``Date`` of the same PROPFIND answer), on the
text path and on both checks of the attachment path, with the one conflict sentence of
every other refused target. Every answer below is built here; nothing is shared with
``test_files_upload.py``.
"""

import attachment_bytes as ab
import guard_routes
import httpx
import pytest
import respx

from mcp_connector import config
from mcp_connector.errors import ConflictError, ToolError
from mcp_connector.nextcloud import NcClients, exclusion
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools

BASE = "http://nc.test"
USER = "alice"
HOME = f"{BASE}/remote.php/dav/files/{USER}"
NOTE = "/Notes/plan.md"
NOTE_URL = f"{HOME}/Notes/plan.md"
REPORT = "/Notes/report.docx"
REPORT_URL = f"{HOME}/Notes/report.docx"
VERSIONS = r".*/remote\.php/dav/versions/alice/versions/9001$"
ATTACHMENT_URL = "https://files.oaiusercontent.com/file-p41?sig=p41"
ETAG = '"shared-second"'
EDITED = ab.docx_bytes("p41 edited report " * 40)

#: The second the file was last changed, and server clocks in and after that second.
CHANGED = "Wed, 16 Dec 2026 07:11:42 GMT"
SAME_SECOND = "Wed, 16 Dec 2026 07:11:42 GMT"
NEXT_SECOND = "Wed, 16 Dec 2026 07:11:43 GMT"
EARLIER = "Wed, 16 Dec 2026 07:11:41 GMT"

#: The real flight of the guard, kept before the autouse fixture replaces it.
REAL_LOAD_SCOPE = exclusion.load_scope


@pytest.fixture(autouse=True)
def _untagged(monkeypatch: pytest.MonkeyPatch) -> None:
    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture(autouse=True)
def _switches(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.setenv(config.ENV_FILES_UPDATE_ATTACHMENT, "on")


def _fresh_clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, USER, "p41-secret"),
    )


@pytest.fixture
def clients() -> NcClients:
    return _fresh_clients()


def _propfind(
    *,
    date: str | None,
    changed: str | None = CHANGED,
    content_type: str = "text/markdown",
    etag: str = ETAG,
) -> httpx.Response:
    lastmod = f"<d:getlastmodified>{changed}</d:getlastmodified>" if changed is not None else ""
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"><d:response>'
        "<d:href>/x</d:href><d:propstat><d:prop>"
        f"<oc:fileid>9001</oc:fileid><d:getcontentlength>40</d:getcontentlength>"
        f"<d:getcontenttype>{content_type}</d:getcontenttype>{lastmod}"
        f"<d:getetag>{etag}</d:getetag><d:resourcetype/>"
        "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat>"
        "</d:response></d:multistatus>"
    )
    headers = {"Content-Type": "application/xml; charset=utf-8"}
    if date is not None:
        headers["Date"] = date
    return httpx.Response(207, text=body, headers=headers)


def _listing(entries: int) -> httpx.Response:
    rows = "".join(f"<d:response><d:href>/v/{n}</d:href></d:response>" for n in range(entries))
    return httpx.Response(
        207, text=f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">{rows}</d:multistatus>'
    )


def _download() -> httpx.Response:
    return httpx.Response(
        200, content=EDITED, headers={"Content-Length": str(len(EDITED)), "Content-Type": ab.DOCX}
    )


async def _text(clients: NcClients) -> dict:
    return await files_tools.update(clients, path=NOTE, content="p41 new text\n", etag=ETAG)


async def _attachment(clients: NcClients) -> dict:
    return await files_tools.update_attachment(
        clients,
        path=REPORT,
        etag=ETAG,
        download_url=ATTACHMENT_URL,
        file_id="file-p41",
        mime_type="",
    )


# -- Test 1 and 2: a write of the current second is refused on both paths, before any PUT --


@pytest.mark.anyio
async def test_text_path_refuses_while_the_last_change_is_in_the_current_second(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=NOTE_URL).mock(return_value=_propfind(date=SAME_SECOND))
        put = mock.route(method="PUT", url=NOTE_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ConflictError) as caught:
            await _text(clients)
    assert put.call_count == 0
    assert (
        caught.value.message
        == f"The file {NOTE!r} changed or was deleted before it could be updated."
    )
    assert caught.value.hint == "Re-read the file and decide whether to retry."


@pytest.mark.anyio
async def test_attachment_path_refuses_before_the_download_and_writes_nothing(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=REPORT_URL).mock(
            return_value=_propfind(date=SAME_SECOND, content_type=ab.DOCX)
        )
        source = mock.get(ATTACHMENT_URL).mock(return_value=_download())
        put = mock.route(method="PUT", url=REPORT_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await _attachment(clients)
    assert source.call_count == 0
    assert put.call_count == 0


@pytest.mark.anyio
async def test_attachment_path_refuses_when_a_write_of_the_same_second_lands_during_the_download(
    clients: NcClients,
) -> None:
    # The first check sees an older change; during the download somebody writes, and
    # Nextcloud keeps the ETag because that write shares the second of the check after it.
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=REPORT_URL).mock(
            side_effect=[
                _propfind(date=NEXT_SECOND, changed=EARLIER, content_type=ab.DOCX),
                _propfind(date=SAME_SECOND, content_type=ab.DOCX),
            ]
        )
        mock.route(method="PROPFIND", url__regex=VERSIONS).mock(return_value=_listing(2))
        source = mock.get(ATTACHMENT_URL).mock(return_value=_download())
        put = mock.route(method="PUT", url=REPORT_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await _attachment(clients)
    assert source.call_count == 1
    assert put.call_count == 0


# -- Test 3: a change of an earlier second writes exactly as before -----------------------


@pytest.mark.anyio
@pytest.mark.parametrize("date", [NEXT_SECOND, "Thu, 17 Dec 2026 09:00:00 GMT"])
async def test_text_path_writes_once_with_if_match_when_the_last_change_is_older(
    clients: NcClients, date: str
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        stat = mock.route(method="PROPFIND", url=NOTE_URL).mock(return_value=_propfind(date=date))
        mock.route(method="PROPFIND", url__regex=VERSIONS).mock(
            side_effect=[_listing(2), _listing(3)]
        )
        put = mock.route(method="PUT", url=NOTE_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"after"'})
        )
        result = await _text(clients)
    assert stat.call_count == 1
    assert put.call_count == 1
    assert put.calls[0].request.headers["if-match"] == ETAG
    assert result["etag"] == '"after"'


@pytest.mark.anyio
async def test_attachment_path_writes_once_when_both_checks_see_an_older_change(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        stat = mock.route(method="PROPFIND", url=REPORT_URL).mock(
            return_value=_propfind(date=NEXT_SECOND, content_type=ab.DOCX)
        )
        mock.route(method="PROPFIND", url__regex=VERSIONS).mock(
            side_effect=[_listing(2), _listing(3)]
        )
        mock.get(ATTACHMENT_URL).mock(return_value=_download())
        put = mock.route(method="PUT", url=REPORT_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"after"'})
        )
        result = await _attachment(clients)
    assert stat.call_count == 2
    assert put.call_count == 1
    assert put.calls[0].request.headers["if-match"] == ETAG
    assert result["versioned"] is True


@pytest.mark.anyio
async def test_a_change_stamped_after_the_server_clock_is_refused_too(clients: NcClients) -> None:
    # A sync client may set the time of a file; a change "from the future" proves nothing
    # about the order of writes either.
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=NOTE_URL).mock(return_value=_propfind(date=EARLIER))
        put = mock.route(method="PUT", url=NOTE_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ConflictError):
            await _text(clients)
    assert put.call_count == 0


# -- Test 4: the check fails closed when its inputs cannot be read ------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "answer",
    [
        pytest.param(httpx.Response(503), id="stat-5xx"),
        pytest.param(httpx.ConnectError("refused"), id="stat-network-error"),
        pytest.param(
            httpx.Response(207, text="<d:multistatus", headers={"Date": NEXT_SECOND}),
            id="stat-unreadable-xml",
        ),
    ],
)
async def test_error_branch_of_the_stat_never_reaches_a_put(
    clients: NcClients, answer: httpx.Response | Exception
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route(method="PROPFIND", url=NOTE_URL)
        if isinstance(answer, Exception):
            route.mock(side_effect=answer)
        else:
            route.mock(return_value=answer)
        put = mock.route(method="PUT", url=NOTE_URL).mock(return_value=httpx.Response(204))
        with pytest.raises((ToolError, httpx.HTTPError)):
            await _text(clients)
    assert put.call_count == 0


@pytest.mark.anyio
@pytest.mark.parametrize(
    "date",
    [pytest.param(None, id="date-missing"), pytest.param("not a date", id="date-unreadable")],
)
async def test_error_branch_without_a_readable_server_clock_fails_closed(
    clients: NcClients, date: str | None
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=NOTE_URL).mock(return_value=_propfind(date=date))
        put = mock.route(method="PUT", url=NOTE_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ToolError) as caught:
            await _text(clients)
    assert put.call_count == 0
    assert not isinstance(caught.value, ConflictError)
    assert "same second" in caught.value.message


# -- Test 5: the signal is missing --------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    "changed",
    [pytest.param(None, id="lastmodified-missing"), pytest.param("", id="lastmodified-empty")],
)
async def test_signal_missing_fails_closed_on_both_paths(
    clients: NcClients, changed: str | None
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=NOTE_URL).mock(
            return_value=_propfind(date=NEXT_SECOND, changed=changed)
        )
        mock.route(method="PROPFIND", url=REPORT_URL).mock(
            return_value=_propfind(date=NEXT_SECOND, changed=changed, content_type=ab.DOCX)
        )
        source = mock.get(ATTACHMENT_URL).mock(return_value=_download())
        puts = mock.route(method="PUT").mock(return_value=httpx.Response(204))
        for call in (_text, _attachment):
            with pytest.raises(ToolError) as caught:
                await call(clients)
            assert not isinstance(caught.value, ConflictError)
    assert puts.call_count == 0
    assert source.call_count == 0


# -- Test 6: the refusal reads exactly like every other refused target --------------------


@pytest.mark.anyio
async def test_the_refusal_is_indistinguishable_from_a_stale_a_deleted_and_a_hidden_target(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    answers: dict[str, tuple[str, str]] = {}

    async def refused(name: str, stat: httpx.Response, tagged: bool = False) -> None:
        with respx.mock(assert_all_called=False) as mock:
            if tagged:
                guard_routes.active(mock, ("Notes/plan.md", "9001", False))
            route = mock.route(method="PROPFIND", url=NOTE_URL)
            route.mock(return_value=stat)
            mock.route(method="PUT", url=NOTE_URL).mock(return_value=httpx.Response(204))
            with pytest.raises(ConflictError) as caught:
                # One bundle per tool call, as in production: the guard caches its scope
                # for exactly one call.
                await _text(_fresh_clients())
        answers[name] = (caught.value.message, caught.value.hint)

    await refused("same-second", _propfind(date=SAME_SECOND))
    await refused("stale", _propfind(date=NEXT_SECOND, etag='"newer"'))
    await refused("deleted", httpx.Response(404))
    monkeypatch.setattr(exclusion, "load_scope", REAL_LOAD_SCOPE)
    guard_routes.reset()
    try:
        await refused("hidden", _propfind(date=NEXT_SECOND), tagged=True)
    finally:
        guard_routes.reset()

    assert set(answers) == {"same-second", "stale", "deleted", "hidden"}
    assert len(set(answers.values())) == 1

"""Unit tests for the create-only upload (TOOL-09, threats T-01-15 and T-01-16).

The promise of this project is that the server cannot overwrite anything. That promise
rests on one header, so it gets its own assertion here, and on the server side it is
proven again against a real Nextcloud in tests/integration/test_files_roundtrip.py.

All paths are covered: created, conflict, no write permission, missing parent, rejected
app password, server error, path traversal, empty content and a payload that is not
encodable as UTF-8.
"""

import asyncio
import base64
import json
import os
import subprocess
import sys

import attachment_bytes as ab
import guard_routes
import httpx
import pytest
import respx

from mcp_connector import config
from mcp_connector.errors import ConflictError, ToolError
from mcp_connector.nextcloud import NcClients, exclusion
from mcp_connector.nextcloud.clients import dav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools

BASE = "http://nc.test"
USER = "alice"
SECRET = "app-password-test"
FILES_ROOT = f"{BASE}/remote.php/dav/files/{USER}"
TARGET = "/Docs/new-note.md"
TARGET_URL = f"{FILES_ROOT}/Docs/new-note.md"
CONTENT = "# Neue Notiz\nZeile zwei\n"
OPENAI_FILE_URL = "https://files.oaiusercontent.com/file-test?sig=test"
UPLOAD_ID = "upload-test"
UPLOAD_FOLDER_URL = dav.uploads_url(Credentials(BASE, USER, SECRET), UPLOAD_ID, path=TARGET)


@pytest.fixture(autouse=True)
def _no_kein_ki_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    """Existing tests assert the behaviour without any kein-ki tag; the guard states are
    tested in the *_exclusion test modules."""
    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, USER, SECRET),
    )


@pytest.mark.anyio
async def test_upload_creates_the_file_and_reports_stable_fields(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(201, headers={"etag": '"etag-new"'})
        )
        result = await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert result == {"path": TARGET, "etag": '"etag-new"', "created": True}


@pytest.mark.anyio
async def test_upload_sends_if_none_match_star_content_type_and_basic_auth(
    clients: NcClients,
) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await files_tools.upload(clients, path=TARGET, content=CONTENT)

    request = put.calls[0].request
    assert request.headers["if-none-match"] == "*", (
        "without this header the PUT would overwrite an existing file"
    )
    assert request.headers["content-type"] == "text/markdown"
    expected = base64.b64encode(f"{USER}:{SECRET}".encode()).decode()
    assert request.headers["authorization"] == f"Basic {expected}"
    assert request.content == CONTENT.encode("utf-8")


@pytest.mark.anyio
async def test_upload_does_not_probe_the_target_first(clients: NcClients) -> None:
    """The overwrite guard is server side, so a PROPFIND would only add a race window."""
    with respx.mock as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await files_tools.upload(clients, path=TARGET, content=CONTENT)
        methods = [call.request.method for call in mock.calls]

    assert methods == ["PUT"], "no PROPFIND probe: the guard is server side and race free"


@pytest.mark.anyio
async def test_existing_file_is_refused_with_the_no_overwrite_sentence(
    clients: NcClients,
) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(412))
        with pytest.raises(ConflictError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert put.call_count == 1, "a conflict is final; never retry it as an overwrite"
    text = f"{excinfo.value.message} {excinfo.value.hint}"
    assert f"A file already exists at {TARGET}." in text
    assert "The upload path must not exist yet." in text
    assert "Choose a different name." in text


@pytest.mark.anyio
async def test_missing_write_permission_names_the_path(clients: NcClients) -> None:
    with respx.mock as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(403))
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert TARGET in excinfo.value.message
    assert "permission" in (excinfo.value.message + excinfo.value.hint).lower()


@pytest.mark.anyio
async def test_missing_parent_folder_is_reported_without_creating_it(clients: NcClients) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(404))
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)
        methods = [call.request.method for call in mock.calls]

    assert "folder" in excinfo.value.message.lower()
    assert "/Docs" in excinfo.value.message
    headers = put.calls[0].request.headers
    assert "x-nc-webdav-automkcol" not in headers, "creating folders is not part of the contract"
    assert methods == ["PUT"], "no MKCOL, ever"


@pytest.mark.anyio
async def test_rejected_app_password_is_final_without_a_retry(clients: NcClients) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(401))
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert put.call_count == 1, "never retry a failed auth: it feeds the brute force guard"
    assert "app password" in excinfo.value.message.lower()
    assert SECRET not in excinfo.value.message + excinfo.value.hint


@pytest.mark.anyio
async def test_server_error_is_degraded_not_leaked(clients: NcClients) -> None:
    with respx.mock as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(500, text="<html>stack trace</html>")
        )
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert "500" in excinfo.value.message
    assert "stack trace" not in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_redirect_is_reported_as_a_configuration_error(clients: NcClients) -> None:
    with respx.mock as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(301, headers={"location": "https://elsewhere.test/"})
        )
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content=CONTENT)

    assert "redirect" in (excinfo.value.message + excinfo.value.hint).lower()
    assert "elsewhere.test" not in excinfo.value.hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path",
    ["/Docs/../../etc/passwd", "../secrets.txt", "/Docs\\note.md", "", "   "],
)
async def test_unsafe_paths_never_reach_the_network(clients: NcClients, path: str) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=path, content=CONTENT)
        assert len(mock.calls) == 0, "the path guard must run before any request"
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_folder_target_is_refused_before_the_request(clients: NcClients) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path="/Docs/", content=CONTENT)
        assert len(mock.calls) == 0

    assert "file" in (excinfo.value.message + excinfo.value.hint).lower()


@pytest.mark.anyio
async def test_empty_content_is_allowed(clients: NcClients) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        result = await files_tools.upload(clients, path=TARGET, content="")

    assert result["created"] is True
    assert put.calls[0].request.content == b""


@pytest.mark.anyio
async def test_content_that_is_not_utf8_encodable_is_refused(clients: NcClients) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(clients, path=TARGET, content="broken \ud800 surrogate")
        assert len(mock.calls) == 0

    assert "utf-8" in (excinfo.value.message + excinfo.value.hint).lower()


@pytest.mark.anyio
async def test_the_caller_can_choose_the_content_type(clients: NcClients) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT", url=f"{FILES_ROOT}/data.json").mock(
            return_value=httpx.Response(201)
        )
        await files_tools.upload(
            clients, path="/data.json", content="{}", content_type="application/json"
        )

    assert put.calls[0].request.headers["content-type"] == "application/json"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "content_type",
    ["text/markdown\r\nX-Injected: 1", "text/markdown; charset=utf-8", "markdown", ""],
)
async def test_a_content_type_that_is_not_a_bare_mimetype_is_refused(
    clients: NcClients, content_type: str
) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload(
                clients, path=TARGET, content=CONTENT, content_type=content_type
            )
        assert len(mock.calls) == 0, "a header value from the model never reaches httpx unchecked"

    assert "mimetype" in excinfo.value.message.lower()


@pytest.mark.anyio
async def test_put_new_file_quotes_special_characters_in_the_target(clients: NcClients) -> None:
    with respx.mock as mock:
        put = mock.route(method="PUT").mock(return_value=httpx.Response(201))
        await dav.put_new_file(
            clients.client,
            clients.creds,
            "/Docs/Jahres bericht & Anhang/ü.md",
            b"x",
            "text/markdown",
        )

    url = str(put.calls[0].request.url)
    assert url.startswith(f"{FILES_ROOT}/Docs/")
    assert " " not in url
    assert "&" not in url


@pytest.mark.anyio
async def test_binary_upload_assembles_a_pdf_without_replacing_an_existing_file(
    clients: NcClients,
) -> None:
    pdf = b"%PDF-1.7\nhandwritten scan\n"
    encoded = base64.b64encode(pdf).decode("ascii")
    with respx.mock(assert_all_called=True) as mock:
        mkcol = mock.route(method="MKCOL", url=UPLOAD_FOLDER_URL).mock(
            return_value=httpx.Response(201)
        )
        put = mock.route(method="PUT", url=f"{UPLOAD_FOLDER_URL}/00001").mock(
            return_value=httpx.Response(201)
        )
        move = mock.route(method="MOVE", url=f"{UPLOAD_FOLDER_URL}/.file").mock(
            return_value=httpx.Response(201, headers={"etag": '"pdf-etag"'})
        )

        result = await files_tools.upload_binary(
            clients,
            path=TARGET,
            content_base64=encoded,
            total_bytes=len(pdf),
            upload_id=UPLOAD_ID,
            final=True,
            content_type="application/pdf",
        )

    assert mkcol.calls[0].request.headers["destination"] == TARGET_URL
    assert put.calls[0].request.content == pdf
    assert put.calls[0].request.headers["oc-total-length"] == str(len(pdf))
    assert put.calls[0].request.headers["content-type"] == "application/pdf"
    assert move.calls[0].request.headers["destination"] == TARGET_URL
    assert move.calls[0].request.headers["overwrite"] == "F"
    assert result == {
        "path": TARGET,
        "etag": '"pdf-etag"',
        "created": True,
        "upload_id": UPLOAD_ID,
        "chunk_index": 1,
        "bytes": len(pdf),
        "total_bytes": len(pdf),
        "completed": True,
    }


@pytest.mark.anyio
async def test_binary_upload_returns_a_continuation_for_a_large_file(clients: NcClients) -> None:
    chunk = b"x" * files_tools.MIN_UPLOAD_CHUNK_BYTES
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="MKCOL", url=UPLOAD_FOLDER_URL).mock(return_value=httpx.Response(201))
        put = mock.route(method="PUT", url=f"{UPLOAD_FOLDER_URL}/00001").mock(
            return_value=httpx.Response(201)
        )

        result = await files_tools.upload_binary(
            clients,
            path=TARGET,
            content_base64=base64.b64encode(chunk).decode("ascii"),
            total_bytes=len(chunk) + 10,
            upload_id=UPLOAD_ID,
            final=False,
        )

    assert put.calls[0].request.content == chunk
    assert result == {
        "path": TARGET,
        "upload_id": UPLOAD_ID,
        "chunk_index": 1,
        "bytes": len(chunk),
        "total_bytes": len(chunk) + 10,
        "completed": False,
        "next_chunk": 2,
    }


@pytest.mark.anyio
async def test_binary_upload_rejects_invalid_base64_before_network(clients: NcClients) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload_binary(
                clients,
                path=TARGET,
                content_base64="not base64!",
                total_bytes=10,
                final=True,
            )
        assert len(mock.calls) == 0

    assert "base64" in excinfo.value.message.lower()


class _OneShotStream(httpx.AsyncByteStream):
    def __init__(self, data: bytes) -> None:
        self.data = data

    async def __aiter__(self):
        yield self.data


@pytest.mark.anyio
async def test_chatgpt_attachment_streams_to_create_only_put(clients: NcClients) -> None:
    pdf = b"%PDF-1.7\nattachment\n"
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(
            return_value=httpx.Response(
                200,
                stream=_OneShotStream(pdf),
                headers={"Content-Length": str(len(pdf)), "Content-Type": "application/pdf"},
            )
        )
        put = mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(201, headers={"etag": '"attachment-etag"'})
        )
        result = await files_tools.upload_attachment(
            clients,
            path=TARGET,
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
            mime_type="application/pdf",
        )

    assert source.call_count == 1
    request = put.calls[0].request
    assert request.headers["if-none-match"] == "*"
    assert request.headers["content-type"] == "application/pdf"
    assert request.headers["content-length"] == str(len(pdf))
    assert request.content == pdf
    assert result == {
        "path": TARGET,
        "etag": '"attachment-etag"',
        "created": True,
        "bytes": len(pdf),
        "content_type": "application/pdf",
    }


#: The Date header of every stat answer below: five seconds after the file's last change,
#: as a real server sends it. Without a Date the update cannot rule out a second write
#: within the same second and stops (ETAG-01, test_files_update_same_second.py).
SERVER_CLOCK = {"Date": "Thu, 08 Oct 2026 10:00:05 GMT"}


def _update_stat_xml(
    etag: str,
    *,
    fileid: str = "",
    content_type: str = "text/markdown",
    folder: bool = False,
) -> str:
    fileid_prop = f"<oc:fileid>{fileid}</oc:fileid>" if fileid else ""
    resourcetype = (
        "<d:resourcetype><d:collection/></d:resourcetype>" if folder else "<d:resourcetype/>"
    )
    return f"""<?xml version="1.0" encoding="utf-8"?>
<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns">
  <d:response>
    <d:propstat>
      <d:prop>
        {fileid_prop}
        <d:getcontentlength>13</d:getcontentlength>
        <d:getcontenttype>{content_type}</d:getcontenttype>
        <d:getlastmodified>Thu, 08 Oct 2026 10:00:00 GMT</d:getlastmodified>
        <d:getetag>{etag}</d:getetag>
        {resourcetype}
      </d:prop>
      <d:status>HTTP/1.1 200 OK</d:status>
    </d:propstat>
  </d:response>
</d:multistatus>"""


def _versions_xml(versions: int) -> str:
    """A DAV version listing: the collection itself plus one response per version."""
    responses = "".join(
        f"<d:response><d:href>/v/{index}</d:href></d:response>" for index in range(versions + 1)
    )
    return f'<?xml version="1.0"?><d:multistatus xmlns:d="DAV:">{responses}</d:multistatus>'


@pytest.mark.anyio
async def test_update_replaces_text_file_with_caller_etag(clients: NcClients) -> None:
    current_etag = '"caller-etag"'
    new_etag = '"new-etag"'
    with respx.mock(assert_all_called=True) as mock:
        put = mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": new_etag})
        )
        mock.route(method="PROPFIND", url=TARGET_URL).mock(
            return_value=httpx.Response(
                207, headers=SERVER_CLOCK, text=_update_stat_xml(current_etag, fileid="123")
            )
        )
        # The version listing is read before and after the PUT; one more entry afterwards
        # is the proof that the overwritten content was retained.
        mock.route(
            method="PROPFIND",
            url__regex=r".*/remote\.php/dav/versions/[^/]+/versions/123$",
        ).mock(
            side_effect=[
                httpx.Response(207, text=_versions_xml(1)),
                httpx.Response(207, text=_versions_xml(2)),
            ]
        )

        result = await files_tools.update(
            clients,
            path=TARGET,
            content="# Updated\n",
            etag=current_etag,
        )

    assert put.calls[0].request.headers["if-match"] == current_etag
    assert put.calls[0].request.content == b"# Updated\n"
    assert put.calls[0].request.headers["content-type"] == "text/markdown"
    assert result == {
        "path": TARGET,
        "etag": new_etag,
        "size": 10,
        "versioned": True,
    }


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [
        "http://files.oaiusercontent.com/file-test",
        "https://example.com/file-test",
        "https://files.oaiusercontent.com.evil.test/file-test",
        "https://blob.core.windows.net.evil.test/file-test",
        "https://attacker.blob.core.windows.net/file-test",
        "https://oaifakeaccount.blob.core.windows.net/file-test",
        "https://files.chatgpt.com/file-test",
        "https://files.openai.com/file-test",
        "https://community.openai.com/file-test",
        "https://user@files.oaiusercontent.com/file-test",
        "https://files.oaiusercontent.com:444/file-test",
    ],
)
async def test_chatgpt_attachment_rejects_untrusted_download_urls_before_network(
    clients: NcClients, url: str
) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError, match="allowed ChatGPT file host"):
            await files_tools.upload_attachment(
                clients,
                path=TARGET,
                download_url=url,
                file_id="file_test",
                mime_type="application/pdf",
            )
        assert not mock.calls


@pytest.mark.anyio
async def test_chatgpt_attachment_expired_url_never_writes_nextcloud(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(return_value=httpx.Response(403))
        with pytest.raises(ToolError, match="unavailable or expired"):
            await files_tools.upload_attachment(
                clients,
                path=TARGET,
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type="application/pdf",
            )

        assert source.call_count == 1
        assert all(call.request.url != httpx.URL(TARGET_URL) for call in mock.calls)


@pytest.mark.anyio
async def test_chatgpt_attachment_does_not_follow_redirects(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(
            return_value=httpx.Response(302, headers={"Location": "https://example.com/file"})
        )
        with pytest.raises(ToolError, match="redirected unexpectedly"):
            await files_tools.upload_attachment(
                clients,
                path=TARGET,
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
            )

        assert source.call_count == 1
        assert len(mock.calls) == 1


@pytest.mark.anyio
async def test_chatgpt_attachment_size_header_is_bounded_before_nextcloud_write(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(files_tools, "MAX_ATTACHMENT_BYTES", 3)
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(
            return_value=httpx.Response(200, content=b"abcd", headers={"Content-Length": "4"})
        )
        with pytest.raises(ToolError, match="maximum supported upload size"):
            await files_tools.upload_attachment(
                clients,
                path=TARGET,
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
            )

        assert source.call_count == 1
        assert len(mock.calls) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [
        "https://files.oaiusercontent.com/file-test?sig=test",
        "https://oaisdmntprdenmarkeast.blob.core.windows.net/chatgpt-upload/file-test?sig=test",
    ],
)
async def test_chatgpt_attachment_accepts_documented_chatgpt_domains(
    clients: NcClients, url: str
) -> None:
    payload = b"attachment"
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(url).mock(
            return_value=httpx.Response(
                200,
                stream=_OneShotStream(payload),
                headers={"Content-Length": str(len(payload))},
            )
        )
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        result = await files_tools.upload_attachment(
            clients,
            path=TARGET,
            download_url=url,
            file_id="file_test",
        )

    assert source.call_count == 1
    assert put.call_count == 1
    assert result["bytes"] == len(payload)


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("parts", "declared", "limit", "expected"),
    [
        ([b"ab", b"cd"], "4", 3, "maximum supported upload size"),
        ([b"abcd"], "3", 99, "larger than its declared size"),
        ([b"ab"], "5", 99, "ended before its declared size"),
    ],
)
async def test_attachment_source_stream_error_never_starts_put(
    clients: NcClients,
    monkeypatch: pytest.MonkeyPatch,
    parts: list[bytes],
    declared: str,
    limit: int,
    expected: str,
) -> None:
    monkeypatch.setattr(files_tools, "MAX_ATTACHMENT_BYTES", limit)

    class Parts(httpx.AsyncByteStream):
        async def __aiter__(self):
            for part in parts:
                yield part

    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(
            return_value=httpx.Response(200, stream=Parts(), headers={"Content-Length": declared})
        )
        with pytest.raises(ToolError, match=expected):
            await files_tools.upload_attachment(
                clients, path=TARGET, download_url=OPENAI_FILE_URL, file_id="file_test"
            )
        assert source.call_count == 1
        assert [call.request.method for call in mock.calls] == ["GET"]


@pytest.mark.anyio
async def test_attachment_staging_is_serialized(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    entered = asyncio.Event()
    release = asyncio.Event()
    second_entered = asyncio.Event()
    calls = 0

    async def writable(*args: object) -> None:
        return None

    async def staged(*args: object) -> dict[str, object]:
        nonlocal calls
        calls += 1
        if calls == 1:
            entered.set()
            await release.wait()
        else:
            second_entered.set()
        return {"created": True}

    monkeypatch.setattr(files_tools, "_writable", writable)
    monkeypatch.setattr(files_tools, "_stage_attachment", staged)

    async def one(path: str) -> dict[str, object]:
        return await files_tools.upload_attachment(
            clients, path=path, download_url=OPENAI_FILE_URL, file_id="file_test"
        )

    first = asyncio.create_task(one("/Docs/first.pdf"))
    await asyncio.wait_for(entered.wait(), timeout=1)
    second = asyncio.create_task(one("/Docs/second.pdf"))
    try:
        await asyncio.sleep(0)
        assert not second_entered.is_set()
    finally:
        release.set()
    await asyncio.gather(first, second)
    assert calls == 2


@pytest.mark.anyio
async def test_update_without_version_listing_reports_versioned_unknown(
    clients: NcClients,
) -> None:
    """A 404 version listing (app disabled, other backend) answers ``versioned: null``."""
    with respx.mock as mock:
        mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"next"'})
        )
        mock.route(method="PROPFIND", url=TARGET_URL).mock(
            return_value=httpx.Response(
                207, headers=SERVER_CLOCK, text=_update_stat_xml('"caller-etag"', fileid="9")
            )
        )
        mock.route(
            method="PROPFIND",
            url__regex=r".*/remote\.php/dav/versions/[^/]+/versions/9$",
        ).mock(return_value=httpx.Response(404))

        result = await files_tools.update(clients, path=TARGET, content="x", etag='"caller-etag"')

    assert result["versioned"] is None


@pytest.mark.anyio
async def test_update_stale_etag_is_refused_before_any_write(clients: NcClients) -> None:
    with respx.mock as mock:
        mock.route(method="PROPFIND", url=TARGET_URL).mock(
            return_value=httpx.Response(
                207, headers=SERVER_CLOCK, text=_update_stat_xml('"current-etag"')
            )
        )
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(204))

        with pytest.raises(ConflictError) as excinfo:
            await files_tools.update(
                clients,
                path=TARGET,
                content="# Unsafe update\n",
                etag='"stale-etag"',
            )

    assert put.call_count == 0
    text = f"{excinfo.value.message} {excinfo.value.hint}"
    assert "changed or was deleted" in text
    assert "Re-read the file" in text


@pytest.mark.anyio
async def test_update_lost_race_after_matching_read_is_one_conflict(clients: NcClients) -> None:
    """The window between the comparison and the PUT stays covered by ``If-Match``."""
    with respx.mock as mock:
        mock.route(method="PROPFIND", url=TARGET_URL).mock(
            return_value=httpx.Response(
                207, headers=SERVER_CLOCK, text=_update_stat_xml('"current-etag"')
            )
        )
        put = mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(412))

        with pytest.raises(ConflictError) as excinfo:
            await files_tools.update(
                clients,
                path=TARGET,
                content="# Racing update\n",
                etag='"current-etag"',
            )

    assert put.call_count == 1
    assert "changed or was deleted" in excinfo.value.message


@pytest.mark.anyio
@pytest.mark.parametrize(
    "bad",
    ["", "   ", "*", 'W/"abc"', '"W/abc"', '"stale", "current"', '"a" "b"', '"*", "x"', '""'],
)
async def test_update_refuses_everything_but_one_strong_etag(clients: NcClients, bad: str) -> None:
    """SabreDAV honours ``*``, empty values and lists, so they never reach it (GHSA-grade)."""
    with respx.mock as mock:
        with pytest.raises(ToolError) as excinfo:
            await files_tools.update(clients, path=TARGET, content="x", etag=bad)
        assert len(mock.calls) == 0

    assert "not one strong ETag" in excinfo.value.message


@pytest.mark.anyio
async def test_update_quotes_a_bare_etag_token(clients: NcClients) -> None:
    """The unquoted form a client copies out of a JSON answer is accepted and quoted."""
    with respx.mock as mock:
        mock.route(method="PROPFIND", url=TARGET_URL).mock(
            return_value=httpx.Response(
                207, headers=SERVER_CLOCK, text=_update_stat_xml('"abc123"')
            )
        )
        put = mock.route(method="PUT", url=TARGET_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"next"'})
        )

        await files_tools.update(clients, path=TARGET, content="x", etag="abc123")

    assert put.calls[0].request.headers["if-match"] == '"abc123"'


DOCX = ab.DOCX
DOCX_URL = f"{FILES_ROOT}/Docs/report.docx"
DOCX_BYTES = ab.docx_bytes("edited docx " * 50)


@pytest.fixture
def attachment_switch(monkeypatch: pytest.MonkeyPatch) -> None:
    """Both admin switches on: ``update_attachment`` refuses a call while the second is off."""
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.setenv(config.ENV_FILES_UPDATE_ATTACHMENT, "on")


def _attachment_response(data: bytes = DOCX_BYTES, status: int = 200) -> httpx.Response:
    return httpx.Response(
        status,
        stream=_OneShotStream(data),
        headers={"Content-Length": str(len(data)), "Content-Type": DOCX},
    )


def _stat_route(
    mock: respx.MockRouter, etag: str = '"caller-etag"', *, folder: bool = False
) -> respx.Route:
    return mock.route(method="PROPFIND", url=DOCX_URL).mock(
        return_value=httpx.Response(
            207,
            headers=SERVER_CLOCK,
            text=_update_stat_xml(etag, fileid="123", content_type=DOCX, folder=folder),
        )
    )


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_replaces_a_docx_with_the_existing_type(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        _stat_route(mock)
        put = mock.route(method="PUT", url=DOCX_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
        )
        mock.route(
            method="PROPFIND", url__regex=r".*/remote\.php/dav/versions/[^/]+/versions/123$"
        ).mock(
            side_effect=[
                httpx.Response(207, text=_versions_xml(1)),
                httpx.Response(207, text=_versions_xml(2)),
            ]
        )
        result = await files_tools.update_attachment(
            clients,
            path="/Docs/report.docx",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
            mime_type=DOCX,
        )

    assert source.call_count == 1
    request = put.calls[0].request
    assert request.headers["if-match"] == '"caller-etag"'
    assert request.headers["content-type"] == DOCX
    assert request.headers["content-length"] == str(len(DOCX_BYTES))
    assert request.content == DOCX_BYTES
    assert result == {
        "path": "/Docs/report.docx",
        "etag": '"new-etag"',
        "size": len(DOCX_BYTES),
        "versioned": True,
    }


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_with_a_stale_etag_downloads_and_writes_nothing(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock, etag='"current-etag"')
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"old-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert [call.request.method for call in mock.calls] == ["PROPFIND"]


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_rechecks_the_etag_after_the_download(
    clients: NcClients,
) -> None:
    stat = httpx.Response(
        207,
        headers=SERVER_CLOCK,
        text=_update_stat_xml('"caller-etag"', fileid="123", content_type=DOCX),
    )
    changed = httpx.Response(
        207,
        headers=SERVER_CLOCK,
        text=_update_stat_xml('"changed-etag"', fileid="123", content_type=DOCX),
    )
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        mock.route(method="PROPFIND", url=DOCX_URL).mock(side_effect=[stat, changed])
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert source.call_count == 1
        assert all(call.request.method != "PUT" for call in mock.calls)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_rechecks_the_tag_after_the_download(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    scopes = iter([exclusion.UNTAGGED, exclusion.TagScope("active", fileids=frozenset({"123"}))])

    async def tagged_during_the_download(_clients: object) -> exclusion.TagScope:
        return next(scopes)

    monkeypatch.setattr(exclusion, "load_scope", tagged_during_the_download)
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert source.call_count == 1
        assert all(call.request.method != "PUT" for call in mock.calls)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_has_no_request_between_the_last_check_and_the_put(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The version count is read before the last check, so a tag put on the file while it
    is read is seen by that check; counted after the check, the tag would arrive too late."""
    tagged = False

    async def load_scope(_clients: object) -> exclusion.TagScope:
        if tagged:
            return exclusion.TagScope("active", fileids=frozenset({"123"}))
        return exclusion.UNTAGGED

    def versions_while_the_tag_is_put(_request: httpx.Request) -> httpx.Response:
        nonlocal tagged
        tagged = True
        return httpx.Response(207, text=_versions_xml(1))

    monkeypatch.setattr(exclusion, "load_scope", load_scope)
    with respx.mock as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            side_effect=versions_while_the_tag_is_put
        )
        put = mock.route(method="PUT", url=DOCX_URL).mock(return_value=httpx.Response(204))
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert put.call_count == 0


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_puts_right_after_its_last_check(clients: NcClients) -> None:
    """In the order of the requests, the one before the PUT is the stat of the last check."""
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(207, text=_versions_xml(1))
        )
        mock.route(method="PUT", url=DOCX_URL).mock(return_value=httpx.Response(204))
        await files_tools.update_attachment(
            clients,
            path="/Docs/report.docx",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
        )

        before_the_put = next(
            mock.calls[n - 1].request
            for n, call in enumerate(mock.calls)
            if call.request.method == "PUT"
        )

    assert (before_the_put.method, str(before_the_put.url)) == ("PROPFIND", DOCX_URL)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_rejects_an_untrusted_url_before_any_request(
    clients: NcClients,
) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError, match="allowed ChatGPT file host"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url="https://example.com/file-test",
                file_id="file_test",
                mime_type=DOCX,
            )
        assert not mock.calls


def _typed_download(content_type: str | None, data: bytes = DOCX_BYTES) -> httpx.Response:
    headers = {"Content-Length": str(len(data))}
    if content_type is not None:
        headers["Content-Type"] = content_type
    return httpx.Response(200, stream=_OneShotStream(data), headers=headers)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
@pytest.mark.parametrize(
    ("declared", "data", "accepted"),
    [
        # Right bytes pass whatever the attachment says it is, parameters included.
        ("application/octet-stream", ab.docx_bytes("one"), True),
        ("application/pdf", ab.docx_bytes("a different text"), True),
        (DOCX.upper(), ab.docx_bytes(), True),
        ("", ab.docx_bytes("x" * 500), True),
        ("image/png", ab.docx_bytes("png"), True),
        ("text/plain; charset=utf-8", ab.docx_bytes("parameters"), True),
        (DOCX + "; charset=binary", ab.docx_bytes("more parameters"), True),
        # Wrong bytes are refused whatever the attachment says it is.
        (DOCX, ab.PDF_BYTES, False),
        (DOCX, ab.xlsx_bytes(), False),
        (DOCX, ab.docm_bytes(), False),
        ("application/pdf", ab.TEXT_BYTES, False),
    ],
)
async def test_update_attachment_decides_by_the_bytes_and_not_by_the_declared_type(
    clients: NcClients, declared: str, data: bytes, accepted: bool
) -> None:
    """The declared type is not an input: the bytes alone decide, and the type that is stored
    stays the one of the existing file."""
    with respx.mock as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response(data))
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        put = mock.route(method="PUT", url=DOCX_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
        )
        call = files_tools.update_attachment(
            clients,
            path="/Docs/report.docx",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
            mime_type=declared,
        )
        if not accepted:
            with pytest.raises(ToolError, match="The attachment is not a Word"):
                await call
            assert put.call_count == 0
            return
        result = await call

    assert put.calls[0].request.headers["content-type"] == DOCX
    assert put.calls[0].request.content == data
    assert result["etag"] == '"new-etag"'


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
@pytest.mark.parametrize("served", ["application/octet-stream", "application/pdf", None])
async def test_update_attachment_does_not_read_the_type_the_download_is_served_with(
    clients: NcClients, served: str | None
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_typed_download(served))
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        put = mock.route(method="PUT", url=DOCX_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
        )
        await files_tools.update_attachment(
            clients,
            path="/Docs/report.docx",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
        )

    assert put.calls[0].request.headers["content-type"] == DOCX


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_replaces_a_generic_existing_type_by_its_extension(
    clients: NcClients,
) -> None:
    """The server reports ``application/octet-stream`` for the .docx: the extension tells what
    to expect, and the stored type stays the generic one of the existing file."""
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        mock.route(method="PROPFIND", url=DOCX_URL).mock(
            return_value=httpx.Response(
                207,
                headers=SERVER_CLOCK,
                text=_update_stat_xml(
                    '"caller-etag"', fileid="123", content_type="application/octet-stream"
                ),
            )
        )
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        put = mock.route(method="PUT", url=DOCX_URL).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
        )
        await files_tools.update_attachment(
            clients,
            path="/Docs/report.docx",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
            mime_type="application/octet-stream",
        )

    assert put.calls[0].request.headers["content-type"] == "application/octet-stream"


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_replaces_a_text_file_and_keeps_its_parameters(
    clients: NcClients,
) -> None:
    text = b"a,b\n1,2\n"
    csv_url = f"{FILES_ROOT}/Docs/table.csv"
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_typed_download(None, text))
        mock.route(method="PROPFIND", url=csv_url).mock(
            return_value=httpx.Response(
                207,
                headers=SERVER_CLOCK,
                text=_update_stat_xml(
                    '"caller-etag"', fileid="123", content_type="text/csv; charset=utf-8"
                ),
            )
        )
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        put = mock.route(method="PUT", url=csv_url).mock(
            return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
        )
        await files_tools.update_attachment(
            clients,
            path="/Docs/table.csv",
            etag='"caller-etag"',
            download_url=OPENAI_FILE_URL,
            file_id="file_test",
            mime_type="TEXT/CSV",
        )

    assert put.calls[0].request.headers["content-type"] == "text/csv; charset=utf-8"
    assert put.calls[0].request.content == text


#: What the existing file is (type reported by WebDAV, path) and what is attached; every row
#: has to end in a refusal that names the type and writes nothing.
_REFUSED = [
    pytest.param(DOCX, "report.docx", ab.xlsx_bytes(), "Word (docx)", id="xlsx-over-docx"),
    pytest.param(DOCX, "report.docx", ab.plain_zip_bytes(), "Word (docx)", id="any-zip-over-docx"),
    pytest.param(DOCX, "report.docx", ab.PDF_BYTES, "Word (docx)", id="pdf-over-docx"),
    pytest.param(DOCX, "report.docx", ab.TEXT_BYTES, "Word (docx)", id="text-over-docx"),
    pytest.param(
        "application/octet-stream", "report.docx", ab.PDF_BYTES, "Word (docx)", id="generic-docx"
    ),
    pytest.param(
        ab.ODT, "letter.odt", ab.odf_bytes(ab.ODS), "OpenDocument text (odt)", id="ods-over-odt"
    ),
    pytest.param(ab.PPTX, "deck.pptx", ab.docx_bytes(), "PowerPoint (pptx)", id="docx-over-pptx"),
    pytest.param("application/pdf", "scan.pdf", ab.docx_bytes(), "PDF", id="docx-over-pdf"),
    pytest.param("image/png", "logo.png", ab.JPEG_BYTES, "PNG", id="jpeg-over-png"),
    pytest.param(
        "text/markdown", "notes.md", "Grüße".encode("latin-1"), "UTF-8 text", id="latin-1-over-md"
    ),
    pytest.param("text/markdown", "notes.md", b"a\x00b", "UTF-8 text", id="nul-over-md"),
    pytest.param("text/markdown", "notes.md", ab.docx_bytes(), "UTF-8 text", id="docx-over-md"),
    pytest.param("text/markdown", "notes.md", ab.PDF_BYTES, "UTF-8 text", id="ascii-pdf-over-md"),
    pytest.param(DOCX, "report.docx", ab.docm_bytes(), "Word (docx)", id="docm-over-docx"),
    pytest.param(
        DOCX, "report.docx", ab.docx_marker_only_bytes(), "Word (docx)", id="marker-only-over-docx"
    ),
    pytest.param(
        ab.ODT,
        "letter.odt",
        ab.odf_bytes(ab.ODT + "-template"),
        "OpenDocument text (odt)",
        id="ott-over-odt",
    ),
    pytest.param(
        ab.ODT,
        "letter.odt",
        ab.odf_bytes(ab.ODT, deflated=True),
        "OpenDocument text (odt)",
        id="compressed-mimetype-over-odt",
    ),
    pytest.param(
        DOCX,
        "report.docx",
        ab.many_entries_zip_bytes(10_001),
        "Word (docx)",
        id="too-many-entries-over-docx",
    ),
]


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
@pytest.mark.parametrize(("existing", "name", "data", "label"), _REFUSED)
async def test_update_attachment_refuses_bytes_of_another_type_and_writes_nothing(
    clients: NcClients, existing: str, name: str, data: bytes, label: str
) -> None:
    url = f"{FILES_ROOT}/Docs/{name}"
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(return_value=_typed_download(existing, data))
        mock.route(method="PROPFIND", url=url).mock(
            return_value=httpx.Response(
                207,
                headers=SERVER_CLOCK,
                text=_update_stat_xml('"caller-etag"', fileid="123", content_type=existing),
            )
        )
        with pytest.raises(ToolError) as excinfo:
            await files_tools.update_attachment(
                clients,
                path=f"/Docs/{name}",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=existing,
            )

        assert source.call_count == 1
        assert [
            call.request.method for call in mock.calls if call.request.url != OPENAI_FILE_URL
        ] == ["PROPFIND"]
    assert f"The attachment is not a {label} file" in excinfo.value.message
    assert f"/Docs/{name}" in excinfo.value.hint


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
@pytest.mark.parametrize(
    ("existing", "name"),
    [
        ("application/zip", "archive.zip"),
        ("application/octet-stream", "blob.bin"),
        ("application/vnd.ms-outlook", "mail.msg"),
        ("application/msword", "old.doc"),
        ("application/vnd.ms-excel", "old.xls"),
        ("application/vnd.ms-powerpoint", "old.ppt"),
        ("application/octet-stream", "old.doc"),
    ],
)
async def test_update_attachment_refuses_an_existing_type_without_a_signature_before_any_download(
    clients: NcClients, existing: str, name: str
) -> None:
    url = f"{FILES_ROOT}/Docs/{name}"
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=url).mock(
            return_value=httpx.Response(
                207,
                headers=SERVER_CLOCK,
                text=_update_stat_xml('"caller-etag"', fileid="123", content_type=existing),
            )
        )
        with pytest.raises(ToolError, match="cannot replace it with an attachment") as excinfo:
            await files_tools.update_attachment(
                clients,
                path=f"/Docs/{name}",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=existing,
            )

        assert [call.request.method for call in mock.calls] == ["PROPFIND"]
    assert "docx" in excinfo.value.hint
    assert "PDF" in excinfo.value.hint


@pytest.mark.anyio
async def test_update_attachment_with_the_switch_off_names_the_switch_and_makes_no_request(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.delenv(config.ENV_FILES_UPDATE_ATTACHMENT, raising=False)
    with respx.mock as mock:
        with pytest.raises(ToolError, match="switched off") as excinfo:
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )
        assert not mock.calls
    assert config.ENV_FILES_UPDATE_ATTACHMENT in excinfo.value.hint


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_conflicts_when_the_type_of_the_file_changes_during_the_download(
    clients: NcClients,
) -> None:
    """The existing file became another type while the attachment was coming down: the bytes
    were checked against the old one, so the replacement is the conflict sentence."""
    first = httpx.Response(
        207,
        headers=SERVER_CLOCK,
        text=_update_stat_xml('"caller-etag"', fileid="123", content_type=DOCX),
    )
    second = httpx.Response(
        207,
        headers=SERVER_CLOCK,
        text=_update_stat_xml('"caller-etag"', fileid="123", content_type="application/pdf"),
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        mock.route(method="PROPFIND", url=DOCX_URL).mock(side_effect=[first, second])
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert all(call.request.method != "PUT" for call in mock.calls)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_refuses_a_folder_without_a_put(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock, folder=True)
        with pytest.raises(ToolError, match="is a folder"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert [call.request.method for call in mock.calls] == ["PROPFIND"]


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_lost_race_gives_the_conflict_sentence(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=_attachment_response())
        _stat_route(mock)
        mock.route(method="PROPFIND", url__regex=r".*/dav/versions/.*").mock(
            return_value=httpx.Response(404)
        )
        mock.route(method="PUT", url=DOCX_URL).mock(return_value=httpx.Response(412))
        with pytest.raises(ConflictError, match="changed or was deleted"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_without_a_file_id_makes_no_request(clients: NcClients) -> None:
    with respx.mock as mock:
        with pytest.raises(ToolError, match="no file id"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="  ",
                mime_type=DOCX,
            )
        assert not mock.calls


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_update_attachment_with_an_expired_link_never_writes(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(return_value=httpx.Response(403))
        _stat_route(mock)
        with pytest.raises(ToolError, match="unavailable or expired"):
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )

        assert all(call.request.method != "PUT" for call in mock.calls)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_download_returns_the_etag(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock, etag='"dl-etag"')
        mock.route(method="GET", url=DOCX_URL).mock(
            return_value=httpx.Response(206, content=b"PK\x03\x04")
        )
        result = await files_tools.download(clients, path="/Docs/report.docx", max_bytes=4)

    assert result["etag"] == '"dl-etag"'


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
async def test_download_returns_the_etag_only_in_the_first_chunk(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock, etag='"dl-etag"')
        mock.route(method="GET", url=DOCX_URL).mock(
            return_value=httpx.Response(206, content=b"\x03\x04")
        )
        result = await files_tools.download(
            clients, path="/Docs/report.docx", offset=2, max_bytes=2
        )

    assert "etag" not in result


#: What files_download answers without the attachment switch, as before that switch existed.
DOWNLOAD_KEYS = {"path", "size", "content_type", "offset", "bytes", "truncated", "content"}


@pytest.mark.anyio
async def test_download_without_the_attachment_switch_answers_as_without_it(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Review of pull request 54: with the switch off, no ETag joins the first chunk."""
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.delenv(config.ENV_FILES_UPDATE_ATTACHMENT, raising=False)
    monkeypatch.delenv(config.ENV_FILES_MOVE, raising=False)
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock, etag='"dl-etag"')
        mock.route(method="GET", url=DOCX_URL).mock(
            return_value=httpx.Response(206, content=b"PK\x03\x04")
        )
        result = await files_tools.download(clients, path="/Docs/report.docx", max_bytes=4)

    assert set(result) - {"next_offset"} == DOWNLOAD_KEYS


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("switch", "hint"),
    [
        (None, "files_update only replaces UTF-8 text files in v1."),
        ("on", "Send the edited file as a ChatGPT attachment in file to replace a non-text file."),
    ],
)
async def test_update_of_a_non_text_file_hints_by_the_attachment_switch(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch, switch: str | None, hint: str
) -> None:
    """Review of pull request 54: with the switch off, the hint is the one of 0.9.x."""
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    if switch is None:
        monkeypatch.delenv(config.ENV_FILES_UPDATE_ATTACHMENT, raising=False)
    else:
        monkeypatch.setenv(config.ENV_FILES_UPDATE_ATTACHMENT, switch)
    with respx.mock(assert_all_called=True) as mock:
        _stat_route(mock)
        with pytest.raises(ToolError, match="and not text") as excinfo:
            await files_tools.update(
                clients, path="/Docs/report.docx", content="x", etag='"caller-etag"'
            )
        assert all(call.request.method != "PUT" for call in mock.calls)

    assert excinfo.value.hint == hint


_TOOL_CALL = """
import asyncio, json
from mcp import Client
from mcp_connector.server import mcp

async def main():
    async with Client(mcp) as client:
        out = []
        for args in ({args}):
            result = await client.call_tool("files_update", args)
            out.append([result.is_error, result.content[0].text])
        return out

print(json.dumps(asyncio.run(main())))
"""


def test_the_registered_tool_wants_exactly_one_of_content_and_file() -> None:
    both = (
        '{"path": "/a.docx", "etag": "x", "content": "t", '
        '"file": {"download_url": "u", "file_id": "f"}}'
    )
    neither = '{"path": "/a.docx", "etag": "x"}'
    env = {
        **os.environ,
        "NC_MCP_FILES_UPDATE": "1",
        "NC_MCP_FILES_UPDATE_ATTACHMENT": "1",
        "PYTHONUTF8": "1",
    }
    done = subprocess.run(  # noqa: S603 - this interpreter, a fixed snippet
        [sys.executable, "-c", _TOOL_CALL.replace("{args}", f"{both}, {neither}")],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    (both_error, both_text), (neither_error, neither_text) = json.loads(
        done.stdout.strip().splitlines()[-1]
    )

    assert both_error
    assert "Send content or file, not both." in both_text
    assert neither_error
    assert "Send content for a text file or file for a ChatGPT" in neither_text


# Plan 42-07, BEFUND 42-07-01 (owner decision 16.12.2026): a download of the attachment that
# fails on the way to its source (TLS, connection, time) names the attachment source and asks
# the user to act, instead of reaching the model as "Could not reach Nextcloud". The message
# carries no host and no link of the attachment.
_SOURCE_FAILURES = [
    pytest.param(httpx.ConnectError("certificate verify failed"), "unreachable", id="connect"),
    pytest.param(httpx.ReadError("connection reset"), "unreachable", id="read"),
    pytest.param(httpx.ConnectTimeout("timed out"), "timeout", id="timeout"),
]


def _assert_names_the_source(err: ToolError, kind: str) -> None:
    from mcp_connector.errors import REASON_TIMEOUT, REASON_UNREACHABLE

    text = f"{err.message} {err.hint}"
    assert "ChatGPT attachment" in err.message
    assert "Nextcloud" not in err.message
    assert err.hint.startswith("Ask the user")
    assert "oaiusercontent" not in text
    assert "sig=" not in text
    assert err.reason == (REASON_TIMEOUT if kind == "timeout" else REASON_UNREACHABLE)


@pytest.mark.anyio
@pytest.mark.parametrize(("failure", "kind"), _SOURCE_FAILURES)
async def test_an_unreachable_attachment_source_names_the_source_on_upload(
    clients: NcClients, failure: Exception, kind: str
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(OPENAI_FILE_URL).mock(side_effect=failure)
        with pytest.raises(ToolError) as excinfo:
            await files_tools.upload_attachment(
                clients,
                path=TARGET,
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type="application/pdf",
            )
        assert source.call_count == 1
        assert all(call.request.url != httpx.URL(TARGET_URL) for call in mock.calls)
    _assert_names_the_source(excinfo.value, kind)


@pytest.mark.anyio
@pytest.mark.usefixtures("attachment_switch")
@pytest.mark.parametrize(("failure", "kind"), _SOURCE_FAILURES)
async def test_an_unreachable_attachment_source_names_the_source_on_update(
    clients: NcClients, failure: Exception, kind: str
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(OPENAI_FILE_URL).mock(side_effect=failure)
        _stat_route(mock)
        with pytest.raises(ToolError) as excinfo:
            await files_tools.update_attachment(
                clients,
                path="/Docs/report.docx",
                etag='"caller-etag"',
                download_url=OPENAI_FILE_URL,
                file_id="file_test",
                mime_type=DOCX,
            )
        assert all(call.request.method != "PUT" for call in mock.calls)
    _assert_names_the_source(excinfo.value, kind)

"""``files_move`` against a real Nextcloud (opt-in, marker ``integration``, issue 52).

What a mock cannot show: that Nextcloud itself refuses a stale ``If-Match`` and an occupied
target, and what it answers when it accepts. The tool reads both sides before it moves, so
the two header cases call the client function below the tool, where nothing stops first. The
tag cases live in ``test_canary.py``.

Run it with::

    docker compose -f compose.test.yml up -d --wait
    bash scripts/bootstrap_test_nc.sh
    set -a && . ./.env.test && set +a
    uv run pytest tests/integration/test_files_move_live.py -m integration -q

Everything lies below one folder per account, named after the run, and is removed at the end.
"""

import io
import os
import time
import uuid
import zipfile
from collections.abc import Iterator

import canary_world as cw
import httpx
import pytest

from mcp_connector import config
from mcp_connector.config import normalize_base_url
from mcp_connector.errors import ConflictError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import dav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

ROOT = f"/mcp-connector-move-{uuid.uuid4().hex[:8]}"
TARGET = f"{ROOT}/target"
#: Nextcloud keeps an ETag within one second, and the tool refuses a file changed in the
#: current one, so every case waits before it moves something that was just written.
SETTLE = 2.1


def _harness(user: str, password: str) -> cw.Harness:
    url = (os.environ.get("NC_MCP_URL") or "").strip()
    account = (os.environ.get(user) or "").strip()
    secret = (os.environ.get(password) or "").strip()
    if not (url and account and secret):
        pytest.skip(f"no test Nextcloud configured (NC_MCP_URL, {user}, {password})")
    return cw.Harness(cw.LiveEnv(normalize_base_url(url), account, secret))


def _remove(harness: cw.Harness) -> None:
    try:
        harness.delete(ROOT)
        harness.purge_trash(ROOT.strip("/"))
        assert harness.stat(ROOT)[0] == 404
        assert harness.trash_entries(ROOT.strip("/")) == []
    finally:
        harness.close()


@pytest.fixture(scope="module")
def alice() -> Iterator[cw.Harness]:
    harness = _harness("NC_MCP_USER", "NC_MCP_APP_PASSWORD")
    assert harness.user != "admin", "integration tests run as a normal user, never as admin"
    harness.mkcol(ROOT)
    harness.mkcol(TARGET)
    try:
        yield harness
    finally:
        _remove(harness)


@pytest.fixture
def clients(alice: cw.Harness) -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False, timeout=30.0),
        creds=Credentials(
            base_url=alice.base_url,
            user=alice.user,
            secret=(os.environ.get("NC_MCP_APP_PASSWORD") or "").strip(),
        ),
    )


def _write(harness: cw.Harness, *paths: str, data: bytes = b"original\n") -> None:
    for path in paths:
        harness.put(path, data)
    time.sleep(SETTLE)


def _content(harness: cw.Harness, path: str) -> bytes:
    response = harness.request("GET", harness.dav_url(path))
    assert response.status_code == 200, f"GET {path}: {response.status_code}"
    return response.content


async def test_a_file_moves_keeps_its_id_and_moves_back(
    clients: NcClients, alice: cw.Harness
) -> None:
    source = f"{ROOT}/Bericht Straße 1.md"
    _write(alice, source)
    fileid = alice.fileid(source)
    etag = (await files_tools.read(clients, path=source))["etag"]

    result = await files_tools.move(clients, path=source, folder=TARGET, etag=etag)

    moved = f"{TARGET}/Bericht Straße 1.md"
    assert (result["path"], result["from"]) == (moved, source)
    assert alice.stat(source)[0] == 404
    assert alice.stat(moved) == (207, fileid), "a move and not a copy: the file id stays"
    assert _content(alice, moved) == b"original\n"

    back = await files_tools.read(clients, path=moved)
    if result["etag"]:
        assert back["etag"] == result["etag"], "the ETag of the answer is the one of the file"
    await files_tools.move(clients, path=moved, folder=ROOT, etag=back["etag"])
    assert alice.stat(source) == (207, fileid)


async def test_nextcloud_itself_refuses_a_stale_etag(clients: NcClients, alice: cw.Harness) -> None:
    source = f"{ROOT}/stale.md"
    _write(alice, source)
    stale = (await files_tools.read(clients, path=source))["etag"]
    _write(alice, source, data=b"changed by somebody else\n")

    with pytest.raises(ConflictError):
        await dav.move_file(clients.client, clients.creds, source, f"{TARGET}/stale.md", stale)
    with pytest.raises(ConflictError):
        await files_tools.move(clients, path=source, folder=TARGET, etag=stale)

    assert _content(alice, source) == b"changed by somebody else\n"
    assert alice.stat(f"{TARGET}/stale.md")[0] == 404


async def test_nextcloud_itself_refuses_an_occupied_target(
    clients: NcClients, alice: cw.Harness
) -> None:
    source, taken = f"{ROOT}/taken.md", f"{TARGET}/taken.md"
    alice.put(taken, b"already here\n")
    _write(alice, source)
    etag = (await files_tools.read(clients, path=source))["etag"]

    with pytest.raises(ConflictError):
        await dav.move_file(clients.client, clients.creds, source, taken, etag)
    with pytest.raises(ConflictError):
        await files_tools.move(clients, path=source, folder=TARGET, etag=etag)

    assert _content(alice, source) == b"original\n"
    assert _content(alice, taken) == b"already here\n"


async def test_nextcloud_itself_refuses_a_missing_folder(
    clients: NcClients, alice: cw.Harness
) -> None:
    source, missing = f"{ROOT}/nowhere.md", f"{ROOT}/missing"
    _write(alice, source)
    etag = (await files_tools.read(clients, path=source))["etag"]

    with pytest.raises(ConflictError):
        await dav.move_file(clients.client, clients.creds, source, f"{missing}/nowhere.md", etag)
    with pytest.raises(ConflictError):
        await files_tools.move(clients, path=source, folder=missing, etag=etag)

    assert _content(alice, source) == b"original\n"
    assert alice.stat(missing)[0] == 404, "the folder is not created on the way"


async def test_a_share_without_write_permission_neither_takes_nor_gives_a_file(
    clients: NcClients, alice: cw.Harness
) -> None:
    """The assistant can move nothing the signed-in user could not move."""
    bob = _harness("NC_MCP_TEST_USER2", "NC_MCP_TEST_APP_PASSWORD2")
    shared = f"{ROOT}-bob"
    try:
        bob.mkcol(ROOT)
        bob.mkcol(f"{ROOT}/{shared.strip('/')}")
        bob.put(f"{ROOT}/{shared.strip('/')}/bobs.md", b"bob's\n")
        answer = bob.ocs_post(
            cw.SHARES_API,
            {
                "path": f"{ROOT}/{shared.strip('/')}",
                "shareType": cw.SHARE_USER,
                "shareWith": alice.user,
                "permissions": 1,
            },
        )
        assert answer.status_code < 300, answer.text[:200]
        source = f"{ROOT}/mine.md"
        _write(alice, source)
        assert alice.stat(shared)[0] == 207, "the share has to be mounted at alice"

        mine = (await files_tools.read(clients, path=source))["etag"]
        with pytest.raises(ConflictError):
            await files_tools.move(clients, path=source, folder=shared, etag=mine)
        bobs = (await files_tools.read(clients, path=f"{shared}/bobs.md"))["etag"]
        with pytest.raises(ConflictError):
            await files_tools.move(clients, path=f"{shared}/bobs.md", folder=TARGET, etag=bobs)

        assert _content(alice, source) == b"original\n"
        assert _content(alice, f"{shared}/bobs.md") == b"bob's\n"
        assert alice.stat(f"{TARGET}/bobs.md")[0] == 404
    finally:
        _remove(bob)


async def test_a_binary_file_moves_with_the_etag_of_a_download(
    clients: NcClients, alice: cw.Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    """``files_read`` refuses a binary file, so its ETag has to come from another reader."""
    monkeypatch.setenv(config.ENV_FILES_MOVE, "on")
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w") as packed:
        packed.writestr("a.txt", "x")
    source = f"{ROOT}/binary.zip"
    _write(alice, source, data=archive.getvalue())

    part = await files_tools.download(clients, path=source)
    result = await files_tools.move(clients, path=source, folder=TARGET, etag=part["etag"])

    assert _content(alice, result["path"]) == archive.getvalue()
    assert alice.stat(source)[0] == 404

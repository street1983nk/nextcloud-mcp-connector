"""Upload the DOCX fixture through WebDAV and read it back through the tool (opt-in).

Run it the way test_files_roundtrip.py describes. Without ``NC_MCP_URL`` the fixture skips.
The converters need the extra: ``uv sync --extra documents``.
"""

import os
import time
import uuid
from collections.abc import Iterator
from pathlib import Path

import canary_world as cw
import httpx
import pytest

from mcp_connector.config import normalize_base_url
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import dav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]


#: Every path this module writes into the home of the account (plan 36.1-13): the module
#: removes exactly these at its end, never anything a run before it left behind.
_MADE: list[str] = []


def _made(path: str) -> str:
    _MADE.append(path)
    return path


def _remove_files(harness: cw.Harness, paths: list[str]) -> int:
    """Delete the files of this module, then their trash bin entries; the rest that is left."""
    deleted = purged = rest = 0
    for path in paths:
        if harness.stat(path)[0] == 207:
            deleted += 1 if harness.delete(path) in (200, 204) else 0
        name = path.rsplit("/", 1)[-1]
        purged += len(harness.trash_entries(name))
        harness.purge_trash(name)
        rest += (1 if harness.stat(path)[0] == 207 else 0) + len(harness.trash_entries(name))
    print(
        f"RUECKBAU modul=files_read_as_markdown pfade={len(paths)} geloescht={deleted} "
        f"papierkorb={purged} rest={rest}"
    )
    return rest


@pytest.fixture(scope="module", autouse=True)
def _remove_what_this_module_made() -> Iterator[None]:
    """Through the harness with the app password of the account, never through a tool."""
    yield
    url, user, password = (
        (os.environ.get(name) or "").strip()
        for name in ("NC_MCP_URL", "NC_MCP_USER", "NC_MCP_APP_PASSWORD")
    )
    if not (url and user and password and _MADE):
        return
    harness = cw.Harness(cw.LiveEnv(normalize_base_url(url), user, password))
    try:
        rest = _remove_files(harness, list(dict.fromkeys(_MADE)))
    finally:
        harness.close()
    assert rest == 0, f"{rest} files of this module are still in the account or its trash bin"


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "documents" / "sample.docx"
DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
def clients(live_env: dict[str, str | None]) -> NcClients:
    missing = [name for name, value in live_env.items() if not value]
    if missing:
        pytest.skip(f"no test Nextcloud configured (missing: {', '.join(sorted(missing))})")

    user = live_env["user"]
    assert user != "admin", "integration tests run as a normal user, never as admin"

    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False, timeout=30.0),
        creds=Credentials(
            base_url=normalize_base_url(str(live_env["base_url"])),
            user=str(user),
            secret=str(live_env["secret"]),
        ),
    )


async def test_a_docx_uploaded_over_webdav_comes_back_as_markdown(clients: NcClients) -> None:
    path = _made(
        f"/mcp-connector-test-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.docx"
    )
    await dav.put_new_file(clients.client, clients.creds, path, FIXTURE.read_bytes(), DOCX_TYPE)

    result = await files_tools.read_as_markdown(clients, path=path)

    assert "# Quarterly Report" in result["content"]
    assert "| Servers | 12 |" in result["content"]

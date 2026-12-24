"""The admin switch of files_move reaches the tool registry of a started ExApp (issue 52).

The same check as ``test_exapp_files_update_switch.py``, with the start it already has: the
box in Nextcloud decides whether the tool exists, and an unticked box wins over the deploy
variable. A fresh interpreter per case, because the registry is fixed at the first import.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from test_exapp_files_update_switch import DRIVER

ENV_FILES_MOVE = "NC_MCP_FILES_MOVE"


def started_tools(tmp_path: Path, *, deploy: str | None, admin: str | None) -> set[str]:
    """Start the ExApp once with this deploy variable and this stored admin value."""
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("NC_MCP_", "APP_", "NEXTCLOUD_", "AA_", "HP_"))
    }
    env.update(
        {
            "APP_ID": "mcp_connector",
            "APP_SECRET": "s3cret-of-the-test",
            "APP_VERSION": "0.6.0",
            "NEXTCLOUD_URL": "http://nc.test",
            "APP_PERSISTENT_STORAGE": str(tmp_path),
            "HP_SHARED_KEY": "a" * 64,
            "NC_MCP_DISABLE_DNS_REBINDING_PROTECTION": "1",
            "PYTHONUTF8": "1",
            "TEST_ADMIN_OVERLAY": json.dumps({} if admin is None else {ENV_FILES_MOVE: admin}),
        }
    )
    if deploy is not None:
        env[ENV_FILES_MOVE] = deploy
    result = subprocess.run(  # noqa: S603 - a literal driver from this test, no user input
        [sys.executable, "-c", DRIVER],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return set(json.loads(result.stdout.strip().splitlines()[-1])["tools"])


@pytest.mark.parametrize(
    ("deploy", "admin", "expected"),
    [
        ("off", "on", True),
        # The one that matters for safety: an unticked box disarms the tool.
        ("on", "off", False),
        (None, "on", True),
        ("on", None, True),
        (None, None, False),
    ],
)
def test_the_resolved_switch_decides_whether_files_move_is_served(
    tmp_path: Path, deploy: str | None, admin: str | None, expected: bool
) -> None:
    tools = started_tools(tmp_path, deploy=deploy, admin=admin)

    assert ("files_move" in tools) is expected
    # Its own switch and no other one: the tools that edit stay away.
    assert "files_update" not in tools
    assert "files_read" in tools, "positive control: the registry really was read"

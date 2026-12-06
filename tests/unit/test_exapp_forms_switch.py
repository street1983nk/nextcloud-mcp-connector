"""The admin switch of the Forms tools reaches a started ExApp.

Built after ``test_exapp_profile_fields_read_switch.py``: the optional registration behind
``NC_MCP_FORMS`` is imported only when ``config.forms_enabled`` answers True at the moment
``mcp_connector.server`` is imported, so a stored admin value has to reach the process
environment before that import. Each check runs in a fresh interpreter, because inside this
test process the registry was fixed long ago.

A store installation gets no deploy variable at all, so the row with nothing deployed and
the box ticked is the one this file exists for: without the manifest declaration, the form
field and the write in ``entry_exapp.main`` the tools could not be switched on there.

The listing probe also reads what the two tools promise: their annotations, their parameter
lists and the ``FormQuestion`` model behind ``questions``. The model probe runs in the same
interpreter but after the listing, because importing the registration module registers its
tools and would pollute the registry the listing reads.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from mcp_connector.server import CREATE_ONLY, READ_ONLY

#: The tools that register only with the switch on.
SWITCHED_TOOLS: frozenset[str] = frozenset({"forms_browse", "forms_create"})

#: Counted at the code like in the live proof: the module level ``@mcp.tool`` decorators of
#: the twelve ``server/reg_*.py`` files. 28 since phase 36, which adds contacts_create to the
#: default (measured 2026-12-06: 28 default, 35 with every switch on).
DEFAULT_TOOL_COUNT = 28

#: One start of ``main`` in a fresh interpreter, the admin read and the data key answered
#: locally and ``uvicorn.run`` replaced. It prints what the started process believes about
#: the switch and the registry the built application serves, with the annotations and
#: schemas of the switched tools and one probe of the question model.
DRIVER = """
import asyncio, json, os, sys

from mcp_connector import config, entry_exapp
from mcp_connector.exapp import config_values
from mcp_connector.oauth import store

overlay = json.loads(os.environ.pop("TEST_ADMIN_OVERLAY"))

async def fake_admin_values(env):
    return config_values.AdminValues(overlay=dict(overlay), refused=frozenset())

async def fake_key(env=None):
    return bytes(range(32))

entry_exapp._admin_values = fake_admin_values
store.crypto.data_key = fake_key
entry_exapp.uvicorn.run = lambda app, **kwargs: None

entry_exapp.main()

from mcp_connector.server import mcp

listed = asyncio.run(mcp.list_tools())
entries = {
    tool.name: {
        "annotations": (
            None
            if tool.annotations is None
            else tool.annotations.model_dump(mode="json", exclude_none=True)
        ),
        "input_schema": tool.input_schema,
    }
    for tool in listed
}

# After the listing on purpose: importing the registration module registers its tools on
# this interpreter, which would pollute the registry the listing above reads.
from mcp_connector.server.opt_forms import FormQuestion

try:
    FormQuestion(type="short", text="x", required="false")
    strict_required = False
except ValueError:
    strict_required = True

print(json.dumps({
    "enabled": config.forms_enabled(),
    "tools": sorted(entries),
    "entries": entries,
    "strict_required": strict_required,
}))
"""

ENV_FORMS = "NC_MCP_FORMS"


def started(tmp_path: Path, *, deploy: str | None, admin: str | None) -> dict[str, Any]:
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
            "TEST_ADMIN_OVERLAY": json.dumps({} if admin is None else {ENV_FORMS: admin}),
        }
    )
    if deploy is not None:
        env[ENV_FORMS] = deploy
    result = subprocess.run(  # noqa: S603 - a literal driver from this test, no user input
        [sys.executable, "-c", DRIVER],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def standard_tools(tmp_path_factory: pytest.TempPathFactory) -> frozenset[str]:
    """The registry with the switch off and nothing stored: the shipped state."""
    answer = started(tmp_path_factory.mktemp("standard"), deploy=None, admin=None)
    tools = answer["tools"]
    assert isinstance(tools, list)
    return frozenset(str(name) for name in tools)


def test_the_shipped_state_serves_the_28_default_tools(standard_tools: frozenset[str]) -> None:
    """Opt-in means the registry of an installation that set nothing is the default one."""
    assert len(standard_tools) == DEFAULT_TOOL_COUNT
    assert not SWITCHED_TOOLS & standard_tools


@pytest.mark.parametrize(
    ("deploy", "admin", "expected"),
    [
        # Deploy off, the box ticked in Nextcloud: the stored value decides.
        ("off", "on", True),
        # The direction that matters for safety: an unticked box keeps the tools away even
        # when the deploy environment armed them.
        ("on", "off", False),
        # A store installation sets no variable at all; the stored value alone decides.
        (None, "on", True),
        # Nothing stored: the deploy variable keeps deciding.
        ("on", None, True),
        (None, None, False),
    ],
)
def test_the_resolved_switch_decides_whether_the_forms_tools_are_served(
    tmp_path: Path,
    standard_tools: frozenset[str],
    deploy: str | None,
    admin: str | None,
    expected: bool,
) -> None:
    answer = started(tmp_path, deploy=deploy, admin=admin)
    tools = answer["tools"]
    assert isinstance(tools, list)

    assert answer["enabled"] is expected
    assert frozenset(tools) == (standard_tools | SWITCHED_TOOLS if expected else standard_tools)
    assert len(tools) == DEFAULT_TOOL_COUNT + (2 if expected else 0)


def test_the_switched_tools_carry_their_annotations_and_parameter_lists(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """The interface of issue 61: READ_ONLY and CREATE_ONLY, and exactly these parameters."""
    answer = started(tmp_path_factory.mktemp("switched"), deploy="on", admin=None)
    entries: dict[str, Any] = answer["entries"]

    browse = entries["forms_browse"]
    assert browse["annotations"] == READ_ONLY.model_dump(mode="json", exclude_none=True)
    assert set(browse["input_schema"]["properties"]) == {
        "form_id",
        "submissions",
        "limit",
        "offset",
    }

    create = entries["forms_create"]
    assert create["annotations"] == CREATE_ONLY.model_dump(mode="json", exclude_none=True)
    assert set(create["input_schema"]["properties"]) == {"title", "questions", "description"}

    model = (create["input_schema"].get("$defs") or {})["FormQuestion"]
    assert set(model["properties"]) == {"type", "text", "required", "options", "name"}
    assert set(model.get("required") or []) == {"type", "text"}


def test_the_question_model_declares_required_as_a_strict_boolean(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    """A string must never reach the tool layer's bool() coercion (Task 3 review, ruling 6)."""
    answer = started(tmp_path_factory.mktemp("probe"), deploy=None, admin=None)

    assert answer["strict_required"] is True

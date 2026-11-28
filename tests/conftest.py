"""Shared test fixtures.

This module deliberately imports nothing from ``mcp_connector``: the contract tests
are red until the server layer exists, and a package import here would break
collection for the whole suite instead of only the red test file.
"""

import base64
import os
import re
from collections.abc import Iterator
from urllib.parse import quote

import pytest

#: Environment names whose values are secrets (the rule of ``scripts/tasks_spike.py``).
_SECRET_NAME = re.compile(r"(SECRET|PASSWORD|TOKEN|_KEY)")
#: The account names a secret may be paired with in a Basic header.
_USER_NAMES = ("NC_MCP_USER", "NC_MCP_TEST_USER", "NC_MCP_TEST_USER2")
REDACTED = "<redacted>"


def secret_values(environ: dict[str, str] | None = None) -> list[str]:
    """Every form a secret of the environment can take in a report, longest first.

    The raw value, its percent encoded form and the base64 of ``<user>:<value>`` for each
    account name of the environment. Values shorter than six characters are no secrets
    here (flags, ports).
    """
    env = os.environ if environ is None else environ
    users = [env.get(name, "") for name in _USER_NAMES if env.get(name)]
    forms: set[str] = set()
    for name, value in env.items():
        value = value.strip()
        if len(value) < 6 or not _SECRET_NAME.search(name):
            continue
        forms.update({value, quote(value, safe="")})
        for user in users:
            forms.add(base64.b64encode(f"{user}:{value}".encode()).decode())
    return sorted(forms, key=len, reverse=True)


def redact(text: str, secrets: list[str]) -> str:
    """``text`` with every secret replaced by :data:`REDACTED`."""
    for secret in secrets:
        text = text.replace(secret, REDACTED)
    return text


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo[None]) -> Iterator[None]:
    """No report of a failing test shows a secret of the environment (plan 36.1-13).

    A failing setup prints the arguments of the test, and a fixture that is a dict of
    connection values then shows its passwords in the terminal and in every CI log (found
    live with ``test_oauth_flow_exapp.py``, 28.11.2026). The hook rewrites the long report
    and the captured sections of every report before anything prints them.
    """
    outcome = yield
    report = outcome.get_result()  # type: ignore[attr-defined]
    secrets = secret_values()
    if not secrets:
        return
    if report.longrepr is not None:
        text = str(report.longrepr)
        cleaned = redact(text, secrets)
        if cleaned != text:
            report.longrepr = cleaned
    report.sections = [(key, redact(value, secrets)) for key, value in report.sections]


@pytest.fixture
def anyio_backend() -> str:
    """Run ``@pytest.mark.anyio`` tests on asyncio only (SDK documentation pattern)."""
    return "asyncio"


@pytest.fixture
def nc_env() -> dict[str, str]:
    """Fake Nextcloud connection values for unit tests. Plain strings on purpose."""
    return {
        "base_url": "http://nc.test",
        "user": "alice",
        "secret": "app-password-test",
    }


@pytest.fixture
def live_env() -> dict[str, str | None]:
    """Connection values of a real test Nextcloud, read from the environment."""
    return {
        "base_url": os.environ.get("NC_MCP_URL"),
        "user": os.environ.get("NC_MCP_USER"),
        "secret": os.environ.get("NC_MCP_APP_PASSWORD"),
    }


@pytest.fixture
def exapp_env() -> dict[str, str]:
    """The AppAPI deploy identity that ``scripts/bootstrap_exapp.sh`` writes into ``.env.exapp``.

    This is the seam of the DAV spike (D-30): the values here let a test build the fourth
    credential mode ``appapi`` and impersonate a user with ``APP_SECRET`` alone, exactly as
    the deployed ExApp does. ``AA_VERSION`` is the one optional value, because HaRP writes a
    hard coded placeholder into that header and nothing in this project evaluates it
    (02-RESEARCH.md, pitfall 8).

    When one of the required values is missing the caller skips with the variable named, the
    same shape ``test_permission_fidelity.py`` uses. The skip is what keeps the default suite
    green without the HaRP topology: ``pytest_collection_modifyitems`` deselects the
    integration marker anyway, and an explicit ``-m integration`` run without ``.env.exapp``
    lands here instead of erroring.
    """
    required = {
        "base_url": "NC_MCP_URL",
        "app_id": "APP_ID",
        "app_secret": "APP_SECRET",
        "app_version": "APP_VERSION",
        "alice": "NC_MCP_TEST_USER",
        "bob": "NC_MCP_TEST_USER2",
    }
    values = {key: (os.environ.get(name) or "").strip() for key, name in required.items()}
    missing = sorted(required[key] for key, value in values.items() if not value)
    if missing:
        pytest.skip(f"no ExApp topology configured (missing: {', '.join(missing)})")
    values["aa_version"] = (os.environ.get("AA_VERSION") or "").strip()
    return values


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip integration tests when no test Nextcloud is configured.

    The Linux Docker engine does not run on the development host, so the default
    suite must stay green without Docker. ``addopts`` already deselects the
    ``integration`` marker; this guard additionally turns an explicit
    ``-m integration`` run without ``NC_MCP_URL`` into skips instead of failures.

    Not under ``NC_MCP_REQUIRE_LIVE=1`` (W3 of phase 31, plan 32-05b): a CI step that sets
    it demands a live run, and a missing ``NC_MCP_URL`` there is a broken topology. The
    tests then reach their own ``skip_or_fail`` and fail with the variable named, instead of
    turning into green skips here. The name is spelled out because this module imports
    nothing from the test helpers either.
    """
    if os.environ.get("NC_MCP_URL"):
        return
    if (os.environ.get("NC_MCP_REQUIRE_LIVE") or "").strip() == "1":
        return
    skip_integration = pytest.mark.skip(
        reason="NC_MCP_URL is not set: no test Nextcloud available (Docker engine off)"
    )
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(skip_integration)

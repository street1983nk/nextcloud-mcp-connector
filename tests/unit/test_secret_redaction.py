"""No pytest report shows a secret of the environment (plan 36.1-13, tests/conftest.py).

Found live on 28.11.2026: a failing setup of ``test_oauth_flow_exapp.py`` printed its fixture
``flow_env`` with the login password of the test account. These tests run a small suite in
a subprocess with a planted secret, once with the conftest of this project and once without
it (positive control: the same suite does leak there), and scan the whole output.
"""

import base64
from pathlib import Path
from urllib.parse import quote

import pytest

pytest_plugins = ["pytester"]

SECRET = "planted-Secret/with+signs=and-length-40"
USER = "alice-redaction"
CONFTEST = Path(__file__).resolve().parents[1] / "conftest.py"

SUITE = """
import os

import pytest


@pytest.fixture
def flow_env():
    return {"alice": "alice", "alice_password": os.environ["NC_MCP_TEST_PASSWORD"]}


@pytest.fixture
def broken(flow_env):
    raise RuntimeError("setup fails")


def test_setup_error(flow_env, broken):
    pass


def test_assertion(flow_env):
    assert flow_env["alice_password"] == "something else"


def test_printed(flow_env):
    print("captured", flow_env)
    raise AssertionError("fails after a print")
"""


def _forms() -> list[str]:
    return [
        SECRET,
        quote(SECRET, safe=""),
        base64.b64encode(f"{USER}:{SECRET}".encode()).decode(),
    ]


def _run(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, *, with_hook: bool) -> str:
    monkeypatch.setenv("NC_MCP_TEST_PASSWORD", SECRET)
    monkeypatch.setenv("NC_MCP_TEST_USER", USER)
    monkeypatch.delenv("NC_MCP_URL", raising=False)
    pytester.makeconftest(CONFTEST.read_text(encoding="utf-8") if with_hook else "")
    pytester.makepyfile(test_suite=SUITE)
    result = pytester.runpytest_subprocess("-p", "no:xdist", "-p", "no:cacheprovider", "-rA")
    result.assert_outcomes(failed=2, errors=1)
    return result.stdout.str() + result.stderr.str()


def test_no_form_of_the_secret_reaches_the_output(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = _run(pytester, monkeypatch, with_hook=True)
    assert [form for form in _forms() if form in output] == []
    assert "<redacted>" in output


def test_positive_control_the_same_suite_leaks_without_the_hook(
    pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = _run(pytester, monkeypatch, with_hook=False)
    assert SECRET in output


def test_every_form_is_known_to_the_redaction(request: pytest.FixtureRequest) -> None:
    # The module under test is the conftest pytest itself loaded for this run, taken from the
    # plugin manager and not imported a second time. A plain ``import conftest`` cannot work
    # here: this project runs with ``--import-mode=importlib`` (pyproject.toml), so tests/ is
    # never put on the module path, and importing it by file would test a second copy rather
    # than the hook that is actually redacting this run.
    conftest = next(
        plugin
        for plugin in request.config.pluginmanager.get_plugins()
        if getattr(plugin, "__file__", None) == str(CONFTEST)
    )

    env = {"NC_MCP_TEST_PASSWORD": SECRET, "NC_MCP_TEST_USER": USER, "NC_MCP_PORT": "8081"}
    forms = conftest.secret_values(env)
    assert set(_forms()) <= set(forms)
    assert "8081" not in forms
    assert conftest.redact(f"x {SECRET} y", forms) == "x <redacted> y"

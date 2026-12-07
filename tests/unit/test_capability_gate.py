"""Unit tests for ``scripts/capability_gate.py``, the CI gate in front of a live proof.

The gate polls ``/cloud/capabilities`` until an optional app is advertised, so the race of
pitfall 8 (a PHP worker that started before the app was installed answers without the
section) shows up as a titled error of the workflow instead of an ``AppMissingError``
inside pytest that reads like a product fault. Measured on run 47732991210 of pull request
73: the install had worked and the first of the nine live cases still failed that way.

Every shape that is not the expected one has to answer "not yet" rather than raise, because
the caller polls and may read a half written file or an HTML error page. The positive
control stands in each case: the same payload with the section present answers True.
"""

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "capability_gate.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("capability_gate", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["capability_gate"] = module
    spec.loader.exec_module(module)
    return module


gate = _load()


def _answer(section: Any) -> dict[str, Any]:
    """An OCS capabilities answer whose ``forms`` section is ``section``."""
    capabilities: dict[str, Any] = {"files": {"bigfilechunking": True}}
    if section is not None:
        capabilities["forms"] = section
    return {"ocs": {"meta": {"status": "ok"}, "data": {"capabilities": capabilities}}}


def test_a_section_with_the_version_is_advertised() -> None:
    payload = _answer({"apiVersions": ["v2", "v3"], "version": "5.4.5"})
    assert gate.advertises(payload, "forms", "v3") is True


def test_a_missing_section_is_not_advertised() -> None:
    """The measured case: the worker knows every other app and not this one."""
    assert gate.advertises(_answer(None), "forms", "v3") is False
    assert gate.advertises(_answer({"apiVersions": ["v3"]}), "forms", "v3") is True


def test_a_section_without_the_asked_version_is_not_advertised() -> None:
    """A Forms that only offers v2, or a later one that dropped v3, is not a pass."""
    assert gate.advertises(_answer({"apiVersions": ["v2"]}), "forms", "v3") is False
    assert gate.advertises(_answer({"apiVersions": ["v2", "v3"]}), "forms", "v3") is True


def test_a_version_list_of_the_wrong_shape_is_not_advertised() -> None:
    for versions in ("v3", {"v3": True}, None, 3):
        assert gate.advertises(_answer({"apiVersions": versions}), "forms", "v3") is False
    assert gate.advertises(_answer({"apiVersions": ["v3"]}), "forms", "v3") is True


def test_numbers_in_the_list_are_compared_as_text() -> None:
    """``apiVersions: [3]`` answers for ``3``, so no answer shape is read as a refusal."""
    assert gate.advertises(_answer({"apiVersions": [3]}), "forms", "3") is True
    assert gate.advertises(_answer({"apiVersions": [3]}), "forms", "v3") is False


@pytest.mark.parametrize(
    "payload",
    [
        "<html>502 Bad Gateway</html>",
        [],
        {},
        {"ocs": None},
        {"ocs": {"data": None}},
        {"ocs": {"data": {"capabilities": None}}},
        {"ocs": {"data": {"capabilities": []}}},
    ],
)
def test_an_answer_that_is_not_a_capabilities_document_is_not_advertised(payload: Any) -> None:
    assert gate.advertises(payload, "forms", "v3") is False


def test_the_exit_code_says_yes_only_for_an_advertised_app(tmp_path: Path) -> None:
    good = tmp_path / "good.json"
    good.write_text(json.dumps(_answer({"apiVersions": ["v3"]})), encoding="utf-8")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(_answer(None)), encoding="utf-8")
    assert gate.main(["capability_gate.py", str(good), "forms", "v3"]) == 0
    assert gate.main(["capability_gate.py", str(bad), "forms", "v3"]) == 1


def test_an_unreadable_or_half_written_file_is_not_a_pass(tmp_path: Path) -> None:
    """A poll that reads the file while curl writes it has to say "not yet", never crash."""
    half = tmp_path / "half.json"
    half.write_text('{"ocs": {"data": {"capa', encoding="utf-8")
    assert gate.main(["capability_gate.py", str(half), "forms", "v3"]) == 1
    assert gate.main(["capability_gate.py", str(tmp_path / "absent.json"), "forms", "v3"]) == 1


def test_a_wrong_invocation_is_its_own_exit_code() -> None:
    """Two is neither "advertised" nor "not yet": a workflow typo must not look like a race."""
    assert gate.main(["capability_gate.py", "only-one-argument"]) == 2

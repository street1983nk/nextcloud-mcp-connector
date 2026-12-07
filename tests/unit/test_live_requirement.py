"""A live gate that cannot run fails in CI instead of skipping (review WR-04 of phase 28).

``canary_world.live_env`` and ``canary_world.canary_world`` skip without a live setup, which
is right on a laptop and wrong in the CI step of GATE-02/03: there a renamed container or a
changed ``.env.exapp`` would turn every live test into a skip and the step green.

Plan 32-05b adds the two runs of D-32-11 for the tasks bundle: one step in job ``exapp``
without the Tasks app, and in job ``canary-nc35`` an install step before the canary and a
measuring step after it. The switch stands at steps only, never at a job.
"""

import importlib.util
import re
from pathlib import Path
from typing import ClassVar

import canary_world as cw
import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def no_live_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in cw.REQUIRED_ENV:
        monkeypatch.delenv(name, raising=False)


def test_without_the_switch_a_missing_setup_skips(
    monkeypatch: pytest.MonkeyPatch, no_live_env: None
) -> None:
    monkeypatch.delenv(cw.ENV_REQUIRE_LIVE, raising=False)
    with pytest.raises(pytest.skip.Exception, match="no live run configured"):
        cw.live_env()


def test_with_the_switch_a_missing_setup_fails(
    monkeypatch: pytest.MonkeyPatch, no_live_env: None
) -> None:
    monkeypatch.setenv(cw.ENV_REQUIRE_LIVE, "1")
    with pytest.raises(pytest.fail.Exception, match="NC_MCP_REQUIRE_LIVE=1 but no live run"):
        cw.live_env()


def test_the_ci_step_of_the_gates_sets_the_switch() -> None:
    """The step that runs the canary and the pair proofs carries the switch in its env."""
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = re.split(r"\n      - name: ", workflow)
    gate_steps = [step for step in steps if "tests/integration/test_canary.py" in step]
    assert len(gate_steps) == 1, "exactly one CI step runs the canary"
    step = gate_steps[0]
    assert f'{cw.ENV_REQUIRE_LIVE}: "1"' in step
    # Plan 33-09: the canary calls the modifying task tools, which register only behind it.
    assert 'NC_MCP_TASKS_UPDATE: "on"' in step
    assert "test_pair_equality_live.py" in step
    assert "test_provider_classes_live.py" in step


def _job_blocks(workflow: str) -> list[str]:
    """The job blocks of ci.yml, each starting with its two-space job key."""
    return re.split(r"\n  (?=[a-z][a-z0-9-]*:\n)", workflow)


def test_the_gates_run_on_nextcloud_35_only() -> None:
    """The gate step lives in job canary-nc35, which pins 35.0.1 and checks it.

    Owner decision WR-04 of 2026-09-30: every live proof of phase 28 was measured on
    Nextcloud 35, so the CI gate has to measure the same version. A step moved back into the
    exapp job, or a job that lost its image pin or its version check, would silently measure
    34 and still go green.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    blocks = _job_blocks(workflow)
    gate_jobs = [block for block in blocks if "tests/integration/test_canary.py" in block]
    assert len(gate_jobs) == 1, "exactly one CI job runs the canary"
    job = gate_jobs[0]
    assert job.startswith("canary-nc35:")
    assert "NC_EXAPP_NEXTCLOUD_IMAGE: nextcloud:35.0.1-apache" in job
    assert "versionstring: 35" in job
    exapp_jobs = [block for block in blocks if block.startswith("exapp:")]
    assert len(exapp_jobs) == 1
    assert "test_canary.py" not in exapp_jobs[0]


TASKS_LIVE = "tests/integration/test_tasks_live.py"
EXPECT = "NC_MCP_EXPECT_TASKS_APP"


def _job(workflow: str, name: str) -> str:
    jobs = [block for block in _job_blocks(workflow) if block.startswith(f"{name}:")]
    assert len(jobs) == 1, f"exactly one job {name}"
    return jobs[0]


def _steps(job: str) -> list[str]:
    """The steps of one job block, the first entry being the job head before its steps."""
    return re.split(r"\n      - name: ", job)


def test_the_exapp_job_runs_the_tasks_live_test_without_the_tasks_app() -> None:
    """D-32-11, first run: Nextcloud 34.0.3 with the switch and without the Tasks app."""
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    job = _job(workflow, "exapp")
    steps = [step for step in _steps(job) if TASKS_LIVE in step]
    assert len(steps) == 1, "exactly one step of job exapp runs the tasks live test"
    step = steps[0]
    assert f'{cw.ENV_REQUIRE_LIVE}: "1"' in step
    assert f'{EXPECT}: "0"' in step
    assert "set -a && . ./.env.exapp && set +a" in step
    assert "app:install tasks" not in job, "the job without the Tasks app never installs it"


def test_the_canary_job_installs_the_tasks_app_before_the_canary_and_measures_after() -> None:
    """D-32-11, second run: install, restart and show the version, canary, then the test."""
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = _steps(_job(workflow, "canary-nc35"))
    install = [i for i, step in enumerate(steps) if "app:install tasks" in step]
    canary = [i for i, step in enumerate(steps) if "tests/integration/test_canary.py" in step]
    measured = [i for i, step in enumerate(steps) if TASKS_LIVE in step]
    assert len(install) == len(canary) == len(measured) == 1, (install, canary, measured)
    assert install[0] < canary[0] < measured[0], "install, canary, tasks live test in order"
    installing = steps[install[0]]
    assert "restart nextcloud" in installing, "a restart, or provider and navigation are stale"
    assert "status.php" in installing, "it waits until Nextcloud answers again"
    assert "grep -E '^  - tasks: '" in installing, "the version of the Tasks app in the log"
    step = steps[measured[0]]
    assert f'{cw.ENV_REQUIRE_LIVE}: "1"' in step
    assert f'{EXPECT}: "1"' in step


def test_no_job_sets_the_switch_for_all_its_steps() -> None:
    """The switch stands at steps only: the job integration has to keep skipping the file."""
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    head = workflow.split("\njobs:\n", 1)[0]
    assert cw.ENV_REQUIRE_LIVE not in head, "no workflow level switch"
    for block in _job_blocks(workflow)[1:]:
        assert cw.ENV_REQUIRE_LIVE not in _steps(block)[0], block.split(":", 1)[0]
    integration = _job(workflow, "integration")
    assert cw.ENV_REQUIRE_LIVE not in integration
    assert EXPECT not in integration


def test_the_switch_keeps_integration_tests_from_the_skip_of_the_shared_conftest(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without ``NC_MCP_URL`` the shared conftest skips, unless the run demands a live setup.

    Under the switch a missing URL has to reach ``skip_or_fail`` of the test and fail there
    (W3 of phase 31); a skip marker set at collection would turn the step green.
    """
    spec = importlib.util.spec_from_file_location("shared_conftest", ROOT / "tests" / "conftest.py")
    assert spec is not None
    assert spec.loader is not None
    shared = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(shared)

    class Item:
        keywords: ClassVar[dict[str, bool]] = {"integration": True}

        def __init__(self) -> None:
            self.markers: list[object] = []

        def add_marker(self, marker: object) -> None:
            self.markers.append(marker)

    monkeypatch.delenv("NC_MCP_URL", raising=False)
    monkeypatch.delenv(cw.ENV_REQUIRE_LIVE, raising=False)
    plain = Item()
    shared.pytest_collection_modifyitems(None, [plain])
    monkeypatch.setenv(cw.ENV_REQUIRE_LIVE, "1")
    demanded = Item()
    shared.pytest_collection_modifyitems(None, [demanded])
    assert len(plain.markers) == 1, "without the switch the run skips"
    assert demanded.markers == [], "with the switch the test decides, and fails"


def test_the_integration_job_proves_profile_fields_after_its_suite() -> None:
    """The live proof of ``profile_fields_browse``: suite, store install, then the measurement.

    The app is installed after the job-wide suite, so that suite keeps measuring the instance
    it was written against. The measuring step carries the demand of the file and the opt-in
    switch, and it reads the line of the measurement back, because the shared conftest would
    turn a run without ``NC_MCP_URL`` into a green skip (the job may not set the live switch).
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = _steps(_job(workflow, "integration"))
    suite = [i for i, step in enumerate(steps) if "uv run pytest -m integration" in step]
    install = [i for i, step in enumerate(steps) if "app:install profile_fields" in step]
    measured = [i for i, step in enumerate(steps) if "test_profile_fields_live.py" in step]
    assert len(suite) == len(install) == len(measured) == 1, (suite, install, measured)
    assert suite[0] < install[0] < measured[0], "suite, install, live proof in order"
    installing = steps[install[0]]
    assert "::error title=Profile Fields is not installable::" in installing
    assert "grep -E '^  - profile_fields: '" in installing, "the version of the app in the log"
    step = steps[measured[0]]
    assert 'NC_MCP_EXPECT_PROFILE_FIELDS: "1"' in step
    assert 'NC_MCP_PROFILE_FIELDS_READ: "on"' in step
    assert "NC_MCP_E2E_NEXTCLOUD: nc-mcp-test" in step
    assert "PROFILE-FIELDS tools without switch=28 with switch=29" in step
    # The search is measured with the switch off: who finds a private value, and who does not.
    assert (
        "PROFILE-FIELDS search without switch: private value admin=1 bob=0, shared value bob=1"
        in step
    )
    live = (ROOT / "tests" / "integration" / "test_profile_fields_live.py").read_text(
        encoding="utf-8"
    )
    assert "PROFILE-FIELDS search without switch: private value admin=" in live
    assert "(skipped|deselected)" in step


def test_the_integration_job_installs_the_forms_app_before_the_suite() -> None:
    """The live proof of ``forms_browse`` and ``forms_create`` needs the Forms app installed.

    ``tests/integration/test_forms_live.py`` runs in its own proof step below, and the
    job-wide suite runs without it (the deselect is pinned here: the proof may not run
    twice), so the app has to be there before either measures anything. The guard step is
    also pinned as the FIRST install attempt: the bootstrap script below it installs the
    app as its fallback, and a guard that runs second only ever meets "already installed".
    The step this test
    pins is the CI guard in the shape of the Profile Fields one (issue 61): a failing
    install, enable or listing is a finding and never a silent skip, so each failure point
    carries its own titled error and the step logs the version of record the suite measured.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = _steps(_job(workflow, "integration"))
    install = [i for i, step in enumerate(steps) if "app:install forms" in step]
    suite = [i for i, step in enumerate(steps) if "uv run pytest -m integration" in step]
    bootstrap = [i for i, step in enumerate(steps) if "bootstrap_test_nc.sh" in step]
    assert len(install) == len(suite) == len(bootstrap) == 1, (install, suite, bootstrap)
    assert install[0] < suite[0], "the Forms app is installed before the suite measures it"
    assert install[0] < bootstrap[0], "the guard step is the first install attempt"
    assert "--deselect tests/integration/test_forms_live.py" in steps[suite[0]]
    installing = steps[install[0]]
    assert "::error title=Forms is not installable::" in installing
    assert "::error title=Forms did not enable::" in installing
    assert "::error title=Forms is not in the enabled list::" in installing
    assert "grep -E '^  - forms: '" in installing, "the version of the app in the log"


def test_the_forms_live_proof_step_fails_when_the_tests_skip() -> None:
    """A green badge must mean executed tests (issue 61).

    The shared conftest turns a run without ``NC_MCP_URL`` into green skips and the
    scaffolding helpers of the file skip on a permission refusal, so the proof runs its
    own step and that step refuses a run that skipped or deselected anything: the
    skip-or-deselect check of the Profile Fields step, with its titled error. The step
    checks the connection first itself, because the conftest would skip without it.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = _steps(_job(workflow, "integration"))
    proof = [
        i
        for i, step in enumerate(steps)
        if "uv run pytest tests/integration/test_forms_live.py" in step
    ]
    install = [i for i, step in enumerate(steps) if "app:install forms" in step]
    sync = [i for i, step in enumerate(steps) if "uv sync --frozen" in step]
    assert len(proof) == len(install) == len(sync) == 1, (proof, install, sync)
    assert install[0] < proof[0], "the app is installed before the proof measures it"
    assert sync[0] < proof[0], "the locked environment exists before the proof step"
    proven = steps[proof[0]]
    assert 'test -n "${NC_MCP_URL}"' in proven
    assert "grep -E '[0-9]+ (skipped|deselected)'" in proven
    assert "::error title=Forms live proof incomplete::" in proven


def test_the_bootstrap_installs_the_forms_app_like_the_other_apps() -> None:
    """The other half of the same wiring: the bootstrap script carries ``ensure_app forms``.

    It is what gives local runs and the CI bootstrap the app the live proof creates its
    forms against; without the line the suite meets a Nextcloud without Forms and the proof
    fails on the app-missing error instead of measuring the tools.
    """
    bootstrap = (ROOT / "scripts" / "bootstrap_test_nc.sh").read_text(encoding="utf-8")
    assert "\nensure_app forms\n" in bootstrap


FORMS_LIVE = "tests/integration/test_forms_live.py"


def test_the_canary_job_runs_the_forms_live_proof_on_nextcloud_35() -> None:
    """The Forms proof also measures Nextcloud 35, with the skip lock of the 34 run (T-37-F-07).

    The version window of the app is 32 to 35, and until this step the proof only ever ran
    against 34. The connection file of this topology (``.env.exapp``) writes
    ``NC_MCP_TEST_USER`` and ``NC_MCP_TEST_APP_PASSWORD`` and not the two names the shared
    ``live_env`` fixture reads, so without the mapping of those two names the proof would
    skip silently here, which is exactly the gap this step closes. The container names of
    this topology are the defaults of ``topology.py``, so the job sets no
    ``NC_MCP_E2E_NEXTCLOUD``.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    steps = _steps(_job(workflow, "canary-nc35"))
    proof = [i for i, step in enumerate(steps) if FORMS_LIVE in step]
    assert len(proof) == 1, "exactly one step of job canary-nc35 runs the forms live proof"
    proven = steps[proof[0]]
    assert "set -a && . ./.env.exapp && set +a" in proven
    assert 'export NC_MCP_USER="$NC_MCP_TEST_USER"' in proven
    assert 'export NC_MCP_APP_PASSWORD="$NC_MCP_TEST_APP_PASSWORD"' in proven
    assert 'test -n "${NC_MCP_URL}"' in proven
    assert "grep -E '[0-9]+ (skipped|deselected)'" in proven
    assert "::error title=Forms live proof incomplete::" in proven
    assert "NC_MCP_E2E_NEXTCLOUD" not in proven, "the defaults of this topology already fit"


def test_the_canary_job_installs_forms_before_the_proof_and_names_every_failure() -> None:
    """The install guard of the 35 run carries the three titled errors of the 34 run.

    The same shape as in job ``integration``: not installable, not enabled, not in the
    enabled list, each with its own annotation, so a store install that fails is a finding
    and never a silent skip. The job ``integration`` keeps its single run of the proof and
    names the container of its own topology, which the throw-away administrator of the role
    cases reaches ``occ`` through.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    canary = _steps(_job(workflow, "canary-nc35"))
    install = [i for i, step in enumerate(canary) if "app:install forms" in step]
    proof = [i for i, step in enumerate(canary) if FORMS_LIVE in step]
    assert len(install) == len(proof) == 1, (install, proof)
    assert install[0] < proof[0], "the app is installed before the proof measures it"
    installing = canary[install[0]]
    assert "::error title=Forms is not installable::" in installing
    assert "::error title=Forms did not enable::" in installing
    assert "::error title=Forms is not in the enabled list::" in installing
    assert "grep -E '^  - forms: '" in installing, "the version of the app in the log"
    assert "auth.bruteforce.protection.enabled" in installing, "the role cases produce 403s"

    integration = _steps(_job(workflow, "integration"))
    runs = [i for i, step in enumerate(integration) if FORMS_LIVE in step and "pytest" in step]
    assert len(runs) == 2, "the proof step plus the deselect of the job-wide suite"
    proven = [step for step in integration if f"uv run pytest {FORMS_LIVE}" in step]
    assert len(proven) == 1
    assert "NC_MCP_E2E_NEXTCLOUD: nc-mcp-test" in proven[0]


def test_the_exapp_topology_stays_on_34_0_3_by_default() -> None:
    """Without an override compose.exapp.yml still starts Nextcloud 34.0.3.

    EXAPP-06 is measured on 34.0.3, and the only override is the canary-nc35 job (owner
    decision WR-04 of 2026-09-30); every other job and every local run keeps the default.
    """
    compose = (ROOT / "compose.exapp.yml").read_text(encoding="utf-8")
    assert "${NC_EXAPP_NEXTCLOUD_IMAGE:-nextcloud:34.0.3-apache}" in compose


def test_both_jobs_check_that_forms_is_advertised_before_the_proof_runs() -> None:
    """The capability gate stands between the install and the proof, in both jobs.

    Measured on run 47732991210: the install had worked and the first of the nine cases
    still failed with ``AppMissingError``, because a PHP worker that started before the
    install answers ``/cloud/capabilities`` without a forms section (pitfall 8) and every
    fixture of the proof clears the capabilities cache. Job ``canary-nc35``, where this was
    measured, replaces the workers and then polls; job ``integration`` only polls, which is
    deliberate and carried by the test below.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    for job, env_file in (("canary-nc35", ".env.exapp"), ("integration", ".env.test")):
        steps = _steps(_job(workflow, job))
        gates = [i for i, step in enumerate(steps) if "capability_gate.py" in step]
        proof = [i for i, step in enumerate(steps) if f"uv run pytest {FORMS_LIVE}" in step]
        install = [i for i, step in enumerate(steps) if "app:install forms" in step]
        assert len(gates) == 1, f"exactly one capability gate in job {job}"
        assert len(proof) == 1, (job, proof)
        assert len(install) == 1, (job, install)
        assert install[0] < gates[0] < proof[0], f"install, then gate, then proof in {job}"
        gate = steps[gates[0]]
        assert f"set -a && . ./{env_file} && set +a" in gate
        assert "capability_gate.py caps-forms.json forms v3" in gate
        assert "::error title=Forms is installed but not advertised::" in gate
        assert "/ocs/v2.php/cloud/capabilities" in gate
        assert "OCS-APIRequest: true" in gate


def test_only_the_canary_job_replaces_the_workers_for_the_forms_gate() -> None:
    """The restart stands where the race was measured, and the asymmetry is on purpose.

    On the topology of job ``integration`` the Forms install runs before
    ``scripts/bootstrap_test_nc.sh``, which installs four more apps and creates the accounts
    over ``occ``; a restart in front of that would have to be waited out twice for a race
    this job has never shown. So the reading half runs in both jobs and the restart in one,
    and a later run that moves the restart has to move this test with it.

    The comment of that step names the bootstrap step in words and not by its file name on
    purpose: ``test_the_integration_job_installs_the_forms_app_before_the_suite`` counts the
    steps that mention the script, and a second mention would make it see two bootstraps.
    """
    workflow = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    canary = _steps(_job(workflow, "canary-nc35"))
    gate = next(step for step in canary if "capability_gate.py" in step)
    assert "docker compose -f compose.exapp.yml restart nextcloud" in gate
    assert "::error title=Nextcloud did not come back::" in gate
    assert "status.php" in gate, "the restart is waited out before the endpoint is asked"

    integration = _steps(_job(workflow, "integration"))
    integration_gate = next(step for step in integration if "capability_gate.py" in step)
    assert "restart nextcloud" not in integration_gate

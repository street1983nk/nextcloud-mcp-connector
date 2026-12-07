"""The reference measurement FORM-01 of phase 37, taken against Forms from the app store.

What it measures, and why only this much: the Forms family of the connector (``forms_browse``
and ``forms_create``) was reviewed and merged, and the live cases of the CI compare our own
answer against our own expectation. A rights mistake that is wrong in both directions at
once does not show up that way. The part that is missing is the comparison against the
surface: what the results page of Forms shows an account, cell by cell, next to what the
API hands the same account. That comparison is what this program prepares (owner decision
Q-37-05 of 2026-12-07, raw/37-freigaben.txt). Routes, pages, the creation chain, the
throttle and the search provider are not measured again; they stand in 37-RESEARCH.md and
in the live cases of the CI.

So the program

* builds the data the matrix needs (the accounts ``f-*``, the group ``f-grp`` and the five
  forms F1 to F5 of 37-RESEARCH.md, section "Aufbau") as the owner of those forms,
* reads every cell of the role matrix (route x form x role) with Basic auth per account and
  once more under AppAPI impersonation, which is the way the connector itself speaks,
* compares every cell with the rights hypothesis of 37-RESEARCH.md and marks every
  deviation; a cell that sees more than the hypothesis allows is a security finding and
  leaves the run with exit code 2,
* writes the results page of every role, with the number the API gave, into a file in the
  scratch directory, which plan 37-03 and 37-04 fill in with what the page really shows;
  the subcommand ``compare`` then turns the filled file into ``OBERFLAECHE`` lines,
* takes everything back and compares a baseline read from the database before and after.

Subcommands::

    uv run --no-sync python scripts/forms_measure.py live --instance nc34 \
        --env-file .env.exapp --steps baseline,setup,matrix,impersonation,results-ui \
        --out <file> --scratch <dir>
    uv run --no-sync python scripts/forms_measure.py teardown --instance nc34 \
        --env-file .env.exapp --out <file>
    uv run --no-sync python scripts/forms_measure.py compare --file <filled> --out <file>
    uv run --no-sync python scripts/forms_measure.py scan --env-file <f> ... <file> ...

Two rules this program keeps by construction:

R9, the counter-proof is not the pattern of the implementation: it speaks OCS itself (own
header, own envelope reader, own route list) and imports no Forms and no OCS module of the
connector. Only the credential object is shared, because the authentication header of the
impersonation has exactly one correct form.

Secrets and foreign text: every protocol line carries markers, numbers, ids and yes/no
marks only. Answer texts, question texts, form hashes and share tokens never reach the
protocol; the answers this run plants are random markers with the prefix ``p37``, so a
counter-check reads "marker in the answer: yes/no" without any clear text. Every line goes
through the secret scan of the spike before ``write_protocol`` writes it.

The helpers of the spike (RAM gate, docker, occ, secret scan, protocol) are loaded from
``scripts/tasks_spike.py`` by path and not copied. The program starts and stops no instance:
that is the job of the executing plan (37-RULES.md section 5).
"""

import argparse
import importlib.util
import json
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SPIKE_FILE = REPO_ROOT / "scripts" / "tasks_spike.py"


def _load_spike() -> ModuleType:
    """The measuring script of phase 30, loaded from its file instead of being repeated."""
    spec = importlib.util.spec_from_file_location("tasks_spike", SPIKE_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{SPIKE_FILE} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


spike = _load_spike()

# --- what this round creates ---------------------------------------------------------------------

#: Every account, form, group and answer of this plan carries this prefix; teardown goes by it.
PREFIX = "p37"
#: The role names of the matrix, and the account each of them speaks as. ``admin`` is the
#: administrator of the instance and gets no share at all: Forms has no admin branch in
#: ``getPermissions``, and that is one of the things this measurement has to show.
ROLE_ACCOUNTS = {
    "owner": "f-owner",
    "res": "f-res",
    "sub": "f-sub",
    "subself": "f-subself",
    "grp": "f-grp-member",
    "foreign": "f-foreign",
    "admin": "admin",
}
ROLES = tuple(ROLE_ACCOUNTS)
ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
#: The accounts this program creates and deletes again. The administrator is not one of them.
TEST_ACCOUNTS = tuple(account for role, account in ROLE_ACCOUNTS.items() if role != ROLE_ADMIN)
GROUP = "f-grp"
#: The five forms of 37-RESEARCH.md, section "Aufbau". F1 is shared with every role, F2 is
#: permitted to all accounts, F3 is additionally shown to all, F4 is expired and F5 anonymous.
FORMS = ("F1", "F2", "F3", "F4", "F5")
#: The form column of a cell that is not about one form but about a list route.
FORM_ANY = "-"
FORMS_APP = "forms"
FORMS_BASE = "/ocs/v2.php/apps/forms/api/v3"
CAPABILITIES_ROUTE = "/ocs/v2.php/cloud/capabilities"
#: Without this header Forms answers 412 "CSRF check failed" (docs/API_v3.md).
OCS_HEADERS = {"OCS-APIRequest": "true", "Accept": "application/json"}
JSON_HEADERS = {**OCS_HEADERS, "Content-Type": "application/json"}
#: Forms clamps ``limit`` to 1 .. 1000 and returns everything when it is missing.
SUBMISSIONS_LIMIT_MAX = 1000
#: The limit every read of this measurement sends. A read without a limit is the trap of
#: pitfall 1, and the connector never takes it either.
MATRIX_LIMIT = 100
#: The eight question types the Forms family of the connector offers.
QUESTION_TYPES = (
    "short",
    "long",
    "multiple",
    "multiple_unique",
    "dropdown",
    "date",
    "linearscale",
    "file",
)
#: The three types that carry options.
CHOICE_TYPES = ("multiple", "multiple_unique", "dropdown")

# --- the routes this program speaks --------------------------------------------------------------

#: The read routes of the matrix, relative to ``FORMS_BASE``. This table is the only place a
#: path form is written down, and the unit test holds it against the list of calls the
#: connector may never make.
READ_ROUTES = {
    "forms_owned": "/forms?type=owned",
    "forms_shared": "/forms?type=shared",
    "form": "/forms/{form_id}",
    "questions": "/forms/{form_id}/questions",
    "submissions": "/forms/{form_id}/submissions?limit={limit}&offset={offset}",
    "submission": "/forms/{form_id}/submissions/{submission_id}",
}
#: The routes the matrix really reads, in the order it reads them. ``questions`` carries the
#: same check as ``form`` (``hasUserAccess``) and is not measured again: the owner cut the
#: scope to the role matrix and the results page (ENTSCHEID Q-37-05-umfang).
MEASURED_ROUTES = ("forms_owned", "forms_shared", "form", "submissions", "submission")
#: The routes of the data build. They run as the owner of the new form, or as the account
#: that answers it, and they exist because the matrix needs something to read. The connector
#: itself has none of them beyond the creation chain.
SETUP_ROUTES = {
    "new_form": "/forms",
    "patch_form": "/forms/{form_id}",
    "new_question": "/forms/{form_id}/questions",
    "patch_question": "/forms/{form_id}/questions/{question_id}",
    "new_options": "/forms/{form_id}/questions/{question_id}/options",
    "new_share": "/forms/{form_id}/shares",  # test setup as owner
    "new_submission": "/forms/{form_id}/submissions",  # test setup as the answering account
}
#: The teardown deletes what the build made, as the owner. This file is test harness and
#: lives under scripts/ (R6), so it is outside src/ and touches no destructive gate.
TEARDOWN_ROUTES = {
    "drop_form": "/forms/{form_id}",
}

# --- the steps and their cleanup -----------------------------------------------------------------

#: The steps of ``live``, in the order they are meant to run.
STEPS = ("baseline", "setup", "matrix", "impersonation", "results-ui")
#: The steps that change the state of the instance. Each of them cleans up after itself, so
#: the steps can run one at a time and in any order.
STATE_STEPS = ("setup", "matrix", "impersonation")
#: What each step takes back when it is done. ``keine`` means it changes nothing at all.
STEP_CLEANUP = {
    "baseline": "keine",
    "setup": "teardown",
    "matrix": "bruteforce-reset",
    "impersonation": "bruteforce-reset",
    "results-ui": "keine",
}

# --- the verdicts --------------------------------------------------------------------------------

VERDICT_SAME = "GLEICH"
VERDICT_LESS = "WENIGER_SICHT"
VERDICT_MORE = "MEHR_SICHT"


@dataclass(frozen=True, slots=True)
class Target:
    """A standing instance this program may read. It never starts or stops one."""

    name: str
    base_url: str
    container: str
    containers: tuple[str, ...]
    prefixes: tuple[str, ...]


TARGETS = {
    "nc34": Target(
        "nc34",
        "http://127.0.0.1:8081",
        "nc-mcp-exapp-nc",
        ("nc-mcp-exapp-nc", "nc-mcp-exapp-caddy", "nc-mcp-exapp-harp"),
        ("nc-mcp-exapp-", "nc_app_mcp_connector"),
    ),
    "nc35": Target(
        "nc35",
        "http://127.0.0.1:8082",
        "nc35-nc",
        ("nc35-nc", "nc35-harp", "nc35-caddy"),
        ("nc35-", "nc_app_mcp_connector"),
    ),
}


# --- the rights hypothesis of 37-RESEARCH.md -----------------------------------------------------


@dataclass(frozen=True, slots=True)
class Expectation:
    """What the hypothesis grants one role on one route: HTTP status and how much."""

    status: int
    count: int
    forms: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Observation:
    """What one measured cell answered. ``total`` is ``filteredSubmissionsCount``."""

    status: int
    count: int
    forms: tuple[str, ...] = ()
    total: int | None = None


@dataclass(frozen=True, slots=True)
class ListFields:
    """The two fields of a list answer that pitfall 2 warns about."""

    permissions: frozenset[str]
    submission_count: int | None


#: Which roles may open the form itself (``GET forms/{id}``, ``hasUserAccess``). Every role
#: that is missing here is expected to be refused.
_FORM_ACCESS = {
    "F1": ("owner", "res", "sub", "subself", "grp"),
    "F2": ROLES,  # permitAllUsers
    "F3": ROLES,  # permitAllUsers and shown to all
    "F4": ("owner", "res", "sub"),  # expired, but the shares stay
    "F5": ("owner", "subself"),
}
#: How many submissions a role may see on ``GET forms/{id}/submissions``. A role that is
#: missing here is expected to be refused, because ``canSeeResults`` says no.
_SUBMISSION_SIGHT: dict[str, dict[str, int]] = {
    "F1": {"owner": 3, "res": 3, "grp": 3, "subself": 1},
    "F2": {"owner": 1},
    "F3": {"owner": 0},
    "F4": {"owner": 0, "res": 0},
    "F5": {"owner": 1, "subself": 1},
}
#: The probe of ``GET forms/F1/submissions/{id}`` is the answer of the owner, so it is
#: foreign to every other role. Only the right ``results`` opens it.
_FOREIGN_SUBMISSION = ("owner", "res", "grp")
#: ``GET forms`` (type=owned) belongs to the owner alone.
_OWNED_LISTS: dict[str, tuple[str, ...]] = {
    "owner": FORMS,
    "res": (),
    "sub": (),
    "subself": (),
    "grp": (),
    "foreign": (),
    "admin": (),
}
#: ``GET forms?type=shared``: the shares of the role, plus F3, which ``getSharedForms``
#: hands to every account while ``allowShowToAll`` is on. 37-RESEARCH.md lists F3 only in
#: the two columns without a share of their own; the union is the same source read whole
#: (FormsService::getSharedForms), and without it every run would raise a false alarm.
#: F4 is expired and therefore only visible with ``canSeeResults`` (pitfall 10).
_SHARED_LISTS: dict[str, tuple[str, ...]] = {
    "owner": (),
    "res": ("F1", "F3", "F4"),
    "sub": ("F1", "F3"),
    "subself": ("F1", "F3", "F5"),
    "grp": ("F1", "F3"),
    "foreign": ("F3",),
    "admin": ("F3",),
}


def _build_matrix() -> dict[tuple[str, str, str], Expectation]:
    """The hypothesis as one mapping ``(route, form, role) -> Expectation``."""
    cells: dict[tuple[str, str, str], Expectation] = {}
    for role in ROLES:
        owned = _OWNED_LISTS[role]
        cells[("forms_owned", FORM_ANY, role)] = Expectation(200, len(owned), owned)
        shared = _SHARED_LISTS[role]
        cells[("forms_shared", FORM_ANY, role)] = Expectation(200, len(shared), shared)
    for form in FORMS:
        allowed = _FORM_ACCESS[form]
        sight = _SUBMISSION_SIGHT[form]
        for role in ROLES:
            cells[("form", form, role)] = (
                Expectation(200, 1) if role in allowed else Expectation(403, 0)
            )
            cells[("submissions", form, role)] = (
                Expectation(200, sight[role]) if role in sight else Expectation(403, 0)
            )
    for role in ROLES:
        cells[("submission", "F1", role)] = (
            Expectation(200, 1) if role in _FOREIGN_SUBMISSION else Expectation(403, 0)
        )
    return cells


EXPECTED_MATRIX = _build_matrix()

#: The two list fields of F1 per role (pitfall 2): ``subself`` carries ``results`` without
#: ever having been granted it, and its count is the number of its own answers.
EXPECTED_LIST_FIELDS = {
    ("F1", "owner"): ListFields(
        frozenset({"edit", "embed", "results", "results_delete", "submit"}), 3
    ),
    ("F1", "res"): ListFields(frozenset({"submit", "results"}), 3),
    ("F1", "grp"): ListFields(frozenset({"submit", "results"}), 3),
    ("F1", "sub"): ListFields(frozenset({"submit"}), None),
    ("F1", "subself"): ListFields(frozenset({"submit", "results"}), 1),
}


# --- pure helpers (tests/unit/test_forms_measure.py) ---------------------------------------------


def compare_cell(expected: Expectation, observed: Observation) -> str:
    """The verdict of one cell: equal sight, less sight, or more sight than allowed.

    More sight wins over less sight, because that is the finding that stops the phase
    (37-RULES.md section 11). Two different refusals are the same sight: which status it
    was stays in the ``MATRIX`` line, the verdict only speaks about what was visible.
    """
    more: list[str] = []
    less: list[str] = []
    if expected.status == 200 and observed.status != 200:
        less.append("status")
    if expected.status != 200 and observed.status == 200:
        more.append("status")
    if observed.count > expected.count:
        more.append("anzahl")
    if observed.count < expected.count:
        less.append("anzahl")
    if expected.forms or observed.forms:
        if set(observed.forms) - set(expected.forms):
            more.append("formulare")
        if set(expected.forms) - set(observed.forms):
            less.append("formulare")
    if more:
        return VERDICT_MORE
    if less:
        return VERDICT_LESS
    return VERDICT_SAME


def clamped_limit(limit: int | None) -> int | None:
    """``limit`` the way Forms clamps it: 0 becomes 1, anything above 1000 becomes 1000."""
    if limit is None:
        return None
    return max(1, min(limit, SUBMISSIONS_LIMIT_MAX))


def submissions_page_expectation(total: int, limit: int | None, offset: int = 0) -> int:
    """How many rows one page of ``GET submissions`` holds, for a given total."""
    rest = max(0, total - max(0, offset))
    effective = clamped_limit(limit)
    return rest if effective is None else min(effective, rest)


@dataclass(frozen=True, slots=True)
class QuestionSpec:
    """One question of the data build: its type, whether it is required, its options."""

    kind: str
    required: bool = False
    options: tuple[str, ...] = ()


def create_request_count(questions: Sequence[QuestionSpec]) -> int:
    """The number of requests a creation chain costs: 2 + n + required + with options.

    Two for the empty form and its title, one per question, one more per required question
    and one more per question that carries option texts (pitfall 8: ten required choice
    questions are 32 requests, and every one of them renews the lock on the form).
    """
    required = sum(1 for question in questions if question.required)
    with_options = sum(1 for question in questions if question.options)
    return 2 + len(questions) + required + with_options


def form_pairs(*, title: str | None = None, description: str | None = None) -> dict[str, str]:
    """The only two keys this program ever PATCHes on a form.

    Keyword only and without a catch-all on purpose: ``updateForm`` of Forms is a generic
    setter (pitfall 4), so a third key must not even be expressible here.
    """
    pairs: dict[str, str] = {}
    if title is not None:
        pairs["title"] = title
    if description is not None:
        pairs["description"] = description
    return pairs


def question_pairs(*, is_required: bool | None = None) -> dict[str, bool]:
    """The only key this program ever PATCHes on a question of its own new form."""
    return {} if is_required is None else {"isRequired": is_required}


def patch_body(pairs: Mapping[str, Any]) -> dict[str, Any]:
    """The body form Forms expects, and never an empty one."""
    if not pairs:
        raise ValueError("a PATCH with empty keyValuePairs would set nothing")
    return {"keyValuePairs": dict(pairs)}


def parse_envelope(body: bytes | str) -> tuple[int, Any]:
    """``ocs.meta.statuscode`` and ``ocs.data`` of an OCS answer, read by this program itself.

    Markup instead of JSON is the sign of a login redirect or an error page, and a JSON
    document without the envelope is not an answer of this API: both abort the run instead
    of being counted as an empty result.
    """
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    stripped = text.lstrip()
    if stripped.startswith("<"):
        raise spike.RunFailed(f"the answer is markup, not OCS JSON: {stripped[:40]!r}")
    try:
        payload = json.loads(text) if stripped else None
    except ValueError as broken:
        raise spike.RunFailed(f"the answer is no JSON: {broken}") from broken
    envelope = payload.get("ocs") if isinstance(payload, dict) else None
    meta = envelope.get("meta") if isinstance(envelope, dict) else None
    code = meta.get("statuscode") if isinstance(meta, dict) else None
    if not isinstance(code, int):
        raise spike.RunFailed("the answer carries no ocs envelope with a statuscode")
    return code, envelope.get("data") if isinstance(envelope, dict) else None


def cell_line(
    instance: str,
    forms_version: str,
    mode: str,
    route: str,
    form: str,
    role: str,
    status: int,
    count: int,
    verdict: str,
) -> str:
    """One measured cell as a protocol line: markers, numbers and labels, nothing else."""
    return (
        f"MATRIX {instance} forms={forms_version} modus={mode} route={route} form={form} "
        f"rolle={role} status={status} anzahl={count} urteil={verdict}"
    )


def marker_hit(payload: Any, marker: str) -> str:
    """Whether a planted marker shows up in an answer, as ``ja`` or ``nein``.

    The answer text itself is never returned and never printed: that is how a counter-check
    ("does this account see that answer?") works without any clear text (37-RULES section 6).
    """
    serialized = json.dumps(payload, ensure_ascii=False, default=str)
    return spike.yes_no(marker in serialized)


def ui_expectation(form: str, role: str) -> int | None:
    """How many answers the results page of Forms should show that role, ``None`` for none.

    The reference of D-37-02: a role the API refuses has no results page either, and
    ``subself`` sees exactly its own answer on both sides.
    """
    expected = EXPECTED_MATRIX.get(("submissions", form, role))
    if expected is None or expected.status != 200:
        return None
    return expected.count


def compare_ui(api: Observation, page: int | None) -> str:
    """The API answer of one role against the number of answers its results page shows.

    ``page`` is ``None`` when the account has no results page at all. An API that hands out
    more than the page shows is the security finding of 37-RULES section 11; the other way
    round is a finding too, but a harmless one.
    """
    if api.status != 200:
        return VERDICT_LESS if page is not None else VERDICT_SAME
    if page is None:
        return VERDICT_MORE
    if api.count > page:
        return VERDICT_MORE
    if api.count < page:
        return VERDICT_LESS
    return VERDICT_SAME


def ui_cell_line(
    instance: str,
    forms_version: str,
    form: str,
    role: str,
    api: Observation,
    page: int | None,
    verdict: str,
) -> str:
    """One API cell against one results page, as a protocol line without any URL or hash."""
    seen = "keine" if page is None else str(page)
    return (
        f"OBERFLAECHE {instance} forms={forms_version} form={form} rolle={role} "
        f"api={api.status}/{api.count} seite={seen} urteil={verdict}"
    )


@dataclass(frozen=True, slots=True)
class CompareRow:
    """One filled row of the comparison file. It carries no URL, so it cannot leak a hash."""

    form: str
    role: str
    api: Observation
    page: int | None


#: The rows ``results-ui`` writes into the scratch file and ``compare`` reads back.
COMPARE_MARKER = "VERGLEICH"
_FIELD = re.compile(r"(\w+)=(\S+)")
_TITLE = re.compile(rf"^{PREFIX}-(F[1-5])-\w+$")
_IP = re.compile(r"^[0-9a-fA-F.:]{3,45}$")


def parse_compare_line(line: str) -> CompareRow | None:
    """One filled comparison row, or ``None`` for everything else.

    A row whose ``seite=`` is still the placeholder is not a measurement and is skipped; a
    page that exists but shows nothing is ``seite=keine`` and is a value of its own. The
    URL of the row stays in the file: the form hash must never reach a protocol.
    """
    if not line.startswith(COMPARE_MARKER):
        return None
    fields = dict(_FIELD.findall(line))
    form = fields.get("form", "")
    role = fields.get("rolle", "")
    status, _, count = fields.get("api", "").partition("/")
    seen = fields.get("seite", "?")
    if form not in FORMS or role not in ROLES:
        return None
    if not status.isdigit() or not count.isdigit():
        return None
    if seen != "keine" and not seen.isdigit():
        return None
    return CompareRow(
        form=form,
        role=role,
        api=Observation(int(status), int(count)),
        page=None if seen == "keine" else int(seen),
    )


def label_of_title(title: str) -> str | None:
    """The form label out of a title this program wrote, ``None`` for a foreign form.

    The label travels in the title, so a later run finds F1 to F5 again without any state
    on disk. Only the label is ever logged, never the title.
    """
    found = _TITLE.match(title.strip())
    return found[1] if found else None


def own_containers(lines: Iterable[str], prefixes: Iterable[str]) -> set[str]:
    """The running containers that belong to this topology, matched by name prefix."""
    marks = tuple(prefixes)
    names: set[str] = set()
    for line in lines:
        parts = line.split()
        if parts and parts[0].startswith(marks):
            names.add(parts[0])
    return names


def candidate_ips(inspect_output: str) -> tuple[str, ...]:
    """The addresses a throttle reset has to cover: the loopback plus what docker reports.

    Nextcloud counts a refused form access per source address, and behind Caddy that is the
    gateway of the container network, not the address of the host (pitfall 5).
    """
    found = ["127.0.0.1"]
    for token in inspect_output.split():
        if _IP.match(token) and token not in found:
            found.append(token)
    return tuple(found)


# --- command line --------------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """The subcommands of this program, as a parser a test can read without running it."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("live", "teardown"):
        command = sub.add_parser(name)
        command.add_argument("--instance", choices=sorted(TARGETS), required=True)
        command.add_argument("--env-file", type=Path, required=True)
        command.add_argument("--out", type=Path, required=True)
        command.add_argument(
            "--scratch", type=Path, default=None, help="directory for URLs, accounts and tokens"
        )
        if name == "live":
            command.add_argument("--steps", default=",".join(STEPS))
    compare = sub.add_parser("compare")
    compare.add_argument("--file", type=Path, required=True, help="the filled comparison file")
    compare.add_argument("--out", type=Path, required=True)
    scanner = sub.add_parser("scan")
    scanner.add_argument("--env-file", type=Path, action="append", default=[])
    scanner.add_argument("files", type=Path, nargs="+")
    return parser

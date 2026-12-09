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
import asyncio
import base64
import importlib.util
import json
import re
import secrets
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from typing import Any

import httpx

from mcp_connector.nextcloud.credentials import MODE_APPAPI, MODE_BASIC, Credentials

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
#:
#: F5 carries no ``subself``, against the table of 37-RESEARCH.md. Plan 37-03 measured the
#: opposite on NC 34, on Forms 5.3.8 and 5.4.5 alike: the route answers 403, and the results
#: page shows the account nothing either. The reason is in the same protocol, one line above
#: the matrix: ``EINREICHUNGEN form=F5 zeilen=1 zugeordnet=0``. An answer to an anonymous
#: form belongs to no account, so not even the account that submitted it can be told apart
#: from any other. ``_FORM_ACCESS`` keeps ``subself`` on F5 on purpose: opening the form
#: itself was measured as 200 and is a different right (``hasUserAccess``).
_SUBMISSION_SIGHT: dict[str, dict[str, int]] = {
    "F1": {"owner": 3, "res": 3, "grp": 3, "subself": 1},
    "F2": {"owner": 1},
    "F3": {"owner": 0},
    "F4": {"owner": 0, "res": 0},
    "F5": {"owner": 1},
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


# --- protocol files of earlier runs --------------------------------------------------------------


def last_fields(text: str, marker: str, **must: str) -> dict[str, str]:
    """The ``key=value`` fields of the last line that starts with ``marker`` and matches ``must``.

    A later invocation of this program cannot remember what an earlier one measured, so the
    protocol file is the memory: the baseline before the build and the admin settings of
    Forms are read back out of it instead of being passed in by hand.
    """
    found: dict[str, str] = {}
    for line in text.splitlines():
        if not line.startswith(marker):
            continue
        fields = dict(_FIELD.findall(line))
        if all(fields.get(key) == value for key, value in must.items()):
            found = fields
    return found


def baseline_before(text: str) -> dict[str, str]:
    """The numbers of the last ``BASELINE ... phase=vorher`` line of a protocol file."""
    fields = last_fields(text, "BASELINE", phase="vorher")
    return {key: value for key, value in fields.items() if key != "phase"}


def forms_of(data: Any) -> tuple[tuple[str, ...], int]:
    """The labels of our own forms in a list answer, and how many foreign ones it carried.

    Only the label of a title this program wrote is kept; a form of the instance that is not
    ours is counted, never named and never compared against the hypothesis.
    """
    labels: list[str] = []
    foreign = 0
    for entry in data if isinstance(data, list) else []:
        title = str(entry.get("title", "")) if isinstance(entry, Mapping) else ""
        label = label_of_title(title)
        if label is None:
            foreign += 1
        else:
            labels.append(label)
    return tuple(sorted(labels)), foreign


def submissions_of(data: Any) -> tuple[int, int | None]:
    """The rows and the ``filteredSubmissionsCount`` of a submissions answer."""
    if isinstance(data, Mapping):
        rows = data.get("submissions")
        total = data.get("filteredSubmissionsCount")
        return (
            len(rows) if isinstance(rows, list) else 0,
            total if isinstance(total, int) else None,
        )
    if isinstance(data, list):
        return len(data), None
    return 0, None


# --- the state of one invocation -----------------------------------------------------------------


@dataclass
class FormRef:
    """One form of the data build: label, id, hash, its questions and its answers.

    The hash opens the results page of Forms and is therefore treated like a token: it goes
    into the file under ``--scratch`` and never into a protocol.
    """

    label: str
    form_id: int
    form_hash: str
    questions: dict[str, int] = field(default_factory=dict)
    submissions: dict[str, int] = field(default_factory=dict)
    markers: dict[str, str] = field(default_factory=dict)


@dataclass
class Run:
    """Everything one invocation carries: the target, the credentials it minted, the cells."""

    target: Target
    env: Mapping[str, str]
    out: Path
    scratch: Path | None
    forms_version: str
    passwords: dict[str, str] = field(default_factory=dict)
    tokens: dict[str, str] = field(default_factory=dict)
    refs: dict[str, FormRef] = field(default_factory=dict)
    basic: dict[tuple[str, str, str], Observation] = field(default_factory=dict)
    findings: list[str] = field(default_factory=list)


# --- the gates of 37-RULES section 5 -------------------------------------------------------------


def gates(target: Target) -> None:
    """The docker gate and the RAM gate, in that order, before anything is read.

    This program starts and stops nothing, that is the job of the executing plan. It only
    refuses to measure next to a foreign run, with too little free memory, or when the
    instance it should read is not up.
    """
    lines = spike.container_lines()
    own = own_containers(lines, target.prefixes)
    spike.note(
        f"DOCKER ziel={target.container} laeuft={spike.yes_no(target.container in own)} "
        f"eigene={len(own)}"
    )
    if target.container not in own:
        raise spike.RunFailed(
            f"{target.container} is not running; the executing plan starts the topology, "
            "this program never does"
        )
    spike.ram_gate(own)


# --- the instance: app state, settings, accounts, baseline ---------------------------------------

#: The two admin settings of Forms the data build depends on: without them F2 and F3 cannot
#: be permitted to all accounts at all (``getSharedForms`` checks both).
FORMS_SETTINGS = ("allowPermitAll", "allowShowToAll")
#: The names an environment file may use for the password of the administrator. Without one
#: of them the role ``admin`` is measured under impersonation only.
ADMIN_PASSWORD_KEYS = ("NC_MCP_ADMIN_PASSWORD", "NC_ADMIN_PASSWORD", "ADMIN_PASSWORD")
#: The counted tables of the baseline, in the order the PHP snippet prints them.
BASELINE_KEYS = ("forms", "fragen", "optionen", "einreichungen", "antworten", "freigaben")

PHP_BASELINE = (
    spike._PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$tables = ['forms_v2_forms', 'forms_v2_questions', 'forms_v2_options',
    'forms_v2_submissions', 'forms_v2_answers', 'forms_v2_shares'];
$counts = [];
foreach ($tables as $table) {
    if (!$db->tableExists($table)) {
        echo "fehlt\n";
        exit(0);
    }
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from($table);
    $counts[] = (int)$qb->executeQuery()->fetchOne();
}
echo implode(' ', $counts), "\n";
"""
)


def forms_state(container: str) -> str:
    """The Forms app as ``occ app:list`` sees it: a version, ``aus-<version>`` or ``fehlt``."""
    data = spike._json_or_text(spike.occ(container, "app:list", "--output=json", check=False))
    if not isinstance(data, dict):
        raise spike.RunFailed("occ app:list --output=json returned no JSON object")
    enabled = data.get("enabled") or {}
    disabled = data.get("disabled") or {}
    if FORMS_APP in enabled:
        return str(enabled[FORMS_APP])
    if FORMS_APP in disabled:
        return f"aus-{disabled[FORMS_APP]}"
    return "fehlt"


def forms_setting(container: str, key: str) -> str:
    """One admin setting of Forms as ``occ`` prints it; an empty answer is ``standard``."""
    value = spike.occ(container, "config:app:get", FORMS_APP, key, check=False)
    return spike._one_line(value) or "standard"


def set_forms_setting(container: str, key: str, value: str) -> None:
    """One admin setting of Forms, or its removal when the value is ``standard`` again."""
    if value == "standard":
        spike.occ(container, "config:app:delete", FORMS_APP, key, check=False)
    else:
        spike.occ(container, "config:app:set", FORMS_APP, key, "--value", value, check=False)
    spike.note(f"FORMSEINSTELLUNG key={key} gesetzt={value}")


def existing_accounts(container: str) -> frozenset[str]:
    """The user ids the instance knows, from ``occ user:list``."""
    data = spike._json_or_text(spike.occ(container, "user:list", "--output=json", check=False))
    return frozenset(data) if isinstance(data, dict) else frozenset()


def existing_groups(container: str) -> frozenset[str]:
    """The group ids the instance knows, from ``occ group:list``."""
    data = spike._json_or_text(spike.occ(container, "group:list", "--output=json", check=False))
    return frozenset(data) if isinstance(data, dict) else frozenset()


def baseline(run: "Run", phase: str) -> dict[str, str]:
    """One ``BASELINE`` line: the Forms rows of the whole instance, our accounts, our group.

    Read inside the container through PHP, because a count over the tables is the only
    number that also sees what no API of ours would list. An instance without Forms counts
    nothing and says ``forms=fehlt``.
    """
    target = run.target
    raw = spike.php(target.container, PHP_BASELINE).split()
    if raw[:1] == ["fehlt"]:
        values = dict.fromkeys(BASELINE_KEYS, "fehlt")
    elif len(raw) == len(BASELINE_KEYS) and all(part.isdigit() for part in raw):
        values = dict(zip(BASELINE_KEYS, raw, strict=True))
    else:
        raise spike.RunFailed(f"the baseline could not be read: {raw[:8]}")
    known = existing_accounts(target.container)
    accounts = sum(1 for account in TEST_ACCOUNTS if account in known)
    group = GROUP in existing_groups(target.container)
    app = forms_state(target.container)
    fields = " ".join(f"{key}={values[key]}" for key in BASELINE_KEYS)
    spike.note(
        f"BASELINE {target.name} phase={phase} {fields} konten={accounts} "
        f"gruppe={spike.yes_no(group)} app={app}"
    )
    return {**values, "konten": str(accounts), "gruppe": spike.yes_no(group), "app": app}


# --- credentials: Basic per account, and the impersonation of the connector ----------------------


def basic_creds(base: str, account: str, token: str) -> Credentials:
    """Basic auth with the app password of one account, the way the account itself speaks."""
    return Credentials(base_url=base, user=account, secret=token, mode=MODE_BASIC)


def appapi_creds(env: Mapping[str, str], base: str, user: str) -> Credentials:
    """Impersonation of ``user``, the way the connector speaks; ``APP_SECRET`` is the secret."""
    secret = env.get("APP_SECRET", "")
    if not secret:
        raise spike.RunFailed("the environment file names no APP_SECRET")
    spike.remember_secret(
        f"APPAPI_TOKEN_{user}", base64.b64encode(f"{user}:{secret}".encode()).decode()
    )
    return Credentials(
        base_url=base,
        user=user,
        secret=secret,
        mode=MODE_APPAPI,
        app_id=env.get("APP_ID", ""),
        app_version=env.get("APP_VERSION", ""),
        aa_version=env.get("AA_VERSION", ""),
    )


def owner_creds(run: "Run") -> Credentials:
    """The owner of the five forms, in Basic mode. Every build step runs as this account."""
    account = ROLE_ACCOUNTS[ROLE_OWNER]
    token = run.tokens.get(account, "")
    if not token:
        raise spike.RunFailed(f"no app password for {account}; one is minted per invocation")
    return basic_creds(run.target.base_url, account, token)


def creds_for(run: "Run", role: str, mode: str) -> Credentials | None:
    """The credentials of one role in one mode, or ``None`` when this run cannot speak as it."""
    account = ROLE_ACCOUNTS[role]
    if mode == MODE_APPAPI_NAME:
        return appapi_creds(run.env, run.target.base_url, account)
    token = run.tokens.get(account, "")
    return basic_creds(run.target.base_url, account, token) if token else None


async def app_password(run: "Run", client: httpx.AsyncClient, account: str, password: str) -> str:
    """An app password of ``account``; the login password never becomes a command argument.

    ``occ user:auth-tokens:add --name`` is broken on some versions (measured in phase 25), so
    the fallback asks Nextcloud itself, with the login password in the Basic header of one
    loopback request. Both ways register the token with the secret scan.
    """
    try:
        return spike.new_app_password(run.target.container, account, password, f"APP_{account}")
    except spike.RunFailed:
        spike.note(f"BEFUND occ user:auth-tokens:add konto={account} ergebnis=fehlgeschlagen")
    response = await client.get(
        f"{run.target.base_url}/ocs/v2.php/core/getapppassword",
        headers=dict(OCS_HEADERS),
        auth=(account, password),
    )
    _, data = parse_envelope(response.content)
    token = str(data.get("apppassword", "")) if isinstance(data, Mapping) else ""
    if len(token) < 20:
        raise spike.RunFailed(f"no app password for {account}: HTTP {response.status_code}")
    spike.remember_secret(f"APP_{account}", token)
    spike.note(f"APPKENNWORT konto={account} weg=ocs status={response.status_code}")
    return token


async def ensure_credentials(run: "Run", client: httpx.AsyncClient) -> None:
    """The accounts of the matrix, the group, and a fresh app password for every one of them.

    Idempotent on purpose, and that is what makes the steps runnable one at a time: a later
    invocation cannot know the password an earlier one made up, so every invocation sets a
    new one. Every password and every token is registered with the secret scan; the clear
    values live in memory and, for the browser of plans 37-03 and 37-04, in one file under
    ``--scratch`` that the executing plan deletes at its end.
    """
    if run.tokens:
        return
    target = run.target
    known = existing_accounts(target.container)
    for role, account in ROLE_ACCOUNTS.items():
        if role == ROLE_ADMIN:
            continue
        password = f"{PREFIX}-{secrets.token_urlsafe(18)}"
        spike.remember_secret(f"PW_{account}", password)
        if account in known:
            spike.occ_pw(
                target.container, password, "user:resetpassword", account, "--password-from-env"
            )
            state = "passwort-neu"
        else:
            spike.occ_pw(target.container, password, "user:add", "--password-from-env", account)
            state = "neu"
        run.passwords[account] = password
        run.tokens[account] = await app_password(run, client, account, password)
        spike.note(f"KONTO {account} rolle={role} zustand={state} appkennwort=ja")
    if GROUP not in existing_groups(target.container):
        spike.occ(target.container, "group:add", GROUP, check=False)
    member = ROLE_ACCOUNTS["grp"]
    spike.occ(target.container, "group:adduser", GROUP, member, check=False)
    spike.note(f"GRUPPE {GROUP} mitglied={member}")
    admin = ROLE_ACCOUNTS[ROLE_ADMIN]
    given = next((run.env[key] for key in ADMIN_PASSWORD_KEYS if run.env.get(key)), "")
    if given:
        spike.remember_secret("PW_admin", given)
        run.tokens[admin] = await app_password(run, client, admin, given)
        spike.note(f"KONTO {admin} rolle={ROLE_ADMIN} zustand=vorhanden appkennwort=ja")
    else:
        spike.note(f"KONTO {admin} rolle={ROLE_ADMIN} zustand=vorhanden appkennwort=nein")


# --- one request, one answer ---------------------------------------------------------------------

MODE_BASIC_NAME = "basic"
MODE_APPAPI_NAME = "appapi"
THROTTLE_HEADER = "X-Nextcloud-Bruteforce-Throttled"


@dataclass(frozen=True, slots=True)
class Answer:
    """One measured answer: HTTP status, OCS statuscode, payload, throttle header."""

    status: int
    code: int | None
    data: Any
    throttled: str


def read_url(target: Target, route: str, **fields: object) -> str:
    """One read route of ``READ_ROUTES``, as a full URL of this instance."""
    return f"{target.base_url}{FORMS_BASE}{READ_ROUTES[route].format(**fields)}"


def setup_url(target: Target, route: str, **fields: object) -> str:
    """One route of the data build; every caller is the owner or the answering account."""
    return f"{target.base_url}{FORMS_BASE}{SETUP_ROUTES[route].format(**fields)}"


def teardown_url(target: Target, route: str, **fields: object) -> str:
    """One route of the teardown, which removes what the build made."""
    return f"{target.base_url}{FORMS_BASE}{TEARDOWN_ROUTES[route].format(**fields)}"


async def ask(
    client: httpx.AsyncClient,
    creds: Credentials,
    method: str,
    url: str,
    *,
    body: Any = None,
) -> Answer:
    """One Forms request, built here: own headers, own body, own envelope reader (R9).

    An answer that is not JSON is not counted as an empty result: it keeps its HTTP status
    and says so, because a login page with status 200 would otherwise pose as "no data".
    """
    headers = dict(JSON_HEADERS if body is not None else OCS_HEADERS)
    response = await client.request(method, url, headers=headers, json=body, auth=creds.auth())
    code: int | None = None
    data: Any = None
    if response.text.lstrip().startswith("{"):
        code, data = parse_envelope(response.content)
    else:
        spike.note(
            f"ANTWORT inhalt=kein-json status={response.status_code} bytes={len(response.content)}"
        )
    return Answer(response.status_code, code, data, response.headers.get(THROTTLE_HEADER, ""))


# --- the throttle of the instance ----------------------------------------------------------------


def reset_throttle(run: "Run") -> None:
    """The brute force counter of every source address this run could have raised.

    Every refused form access is counted per source address (pitfall 5), and behind Caddy
    that address is the gateway of the container network, not the host. A measurement never
    leaves a throttled instance behind (37-RULES section 5).
    """
    target = run.target
    guard = spike.occ(
        target.container, "config:system:get", "auth.bruteforce.protection.enabled", check=False
    )
    state = spike._one_line(guard) or "standard"
    spike.note(f"BRUTEFORCE schutz={state}")
    if state in ("false", "0", "no"):
        spike.note("BRUTEFORCE reset=nicht-noetig")
        return
    inspect = spike.docker(
        "inspect",
        "--format",
        "{{range .NetworkSettings.Networks}}{{.Gateway}} {{.IPAddress}} {{end}}",
        target.container,
        check=False,
    )
    for address in candidate_ips(inspect):
        spike.occ(target.container, "security:bruteforce:reset", address, check=False)
        spike.note(f"BRUTEFORCE reset ip={address}")


# --- the data build ------------------------------------------------------------------------------

#: The option texts of a choice question. They are markers, like every text this run plants.
CHOICE_OPTIONS = (f"{PREFIX}-a", f"{PREFIX}-b")
#: F1 carries all eight question types of the Forms family, built out of that very list so
#: the fixture cannot silently fall behind it. Only ``short`` is required, so one answer is
#: enough to submit; ``file`` is never answered, that would need an upload.
F1_QUESTIONS = tuple(
    QuestionSpec(
        kind=kind,
        required=kind == "short",
        options=CHOICE_OPTIONS if kind in CHOICE_TYPES else (),
    )
    for kind in QUESTION_TYPES
)
#: F2 to F5 only need something that can be answered.
PLAIN_QUESTIONS = (QuestionSpec(kind="short", required=True),)
#: Which form gets which questions.
FORM_QUESTIONS = {
    "F1": F1_QUESTIONS,
    "F2": PLAIN_QUESTIONS,
    "F3": PLAIN_QUESTIONS,
    "F4": PLAIN_QUESTIONS,
    "F5": PLAIN_QUESTIONS,
}
#: The shares of the build: form, share type (0 user, 1 group), who, which rights.
BUILD_SHARES = (
    ("F1", 0, ROLE_ACCOUNTS["res"], ("submit", "results")),
    ("F1", 0, ROLE_ACCOUNTS["sub"], ("submit",)),
    ("F1", 0, ROLE_ACCOUNTS["subself"], ("submit",)),
    ("F1", 1, GROUP, ("submit", "results")),
    ("F4", 0, ROLE_ACCOUNTS["res"], ("submit", "results")),
    ("F4", 0, ROLE_ACCOUNTS["sub"], ("submit",)),
    ("F5", 0, ROLE_ACCOUNTS["subself"], ("submit",)),
)
#: Who answers which form: F1 three times, F2 once by its owner, F5 once anonymously.
BUILD_ANSWERS = (
    ("F1", ROLE_OWNER),
    ("F1", "subself"),
    ("F1", "res"),
    ("F2", ROLE_OWNER),
    ("F5", "subself"),
)


def setup_pairs(label: str) -> dict[str, Any]:
    """The state keys only the data build needs: publication, expiry, anonymity.

    These are exactly the keys the connector may never send. Here they are the fixture of
    the measurement, they run as the owner of a form this program created seconds earlier,
    and ``form_pairs`` stays closed, so no measuring step can reach them by accident.
    """
    if label == "F2":
        return {"access": {"permitAllUsers": True, "showToAllUsers": False}}  # test setup as owner
    if label == "F3":
        return {"access": {"permitAllUsers": True, "showToAllUsers": True}}  # test setup as owner
    if label == "F4":
        return {"expires": int(time.time()) - 86400}
    if label == "F5":
        return {"isAnonymous": True}
    return {}


def expect(answer: Answer, what: str, allowed: Sequence[int] = (200, 201)) -> None:
    """Every build step is checked: a half built fixture would falsify every later cell."""
    if answer.status not in allowed:
        raise spike.RunFailed(f"{what} answered HTTP {answer.status} (ocs {answer.code})")


async def build_form(
    run: "Run", client: httpx.AsyncClient, owner: Credentials, label: str
) -> FormRef:
    """One form of the build, as its owner: empty form, title, questions, options.

    The label travels in the title, so a later invocation finds F1 to F5 again without any
    state on disk. The number of requests is held against ``create_request_count``: that is
    the positive control of pitfall 8, measured instead of assumed.
    """
    questions = FORM_QUESTIONS[label]
    target = run.target
    made = await ask(client, owner, "POST", setup_url(target, "new_form"))
    expect(made, f"POST forms for {label}")
    requests = 1
    payload = made.data if isinstance(made.data, Mapping) else {}
    ref = FormRef(label, int(payload.get("id", 0)), str(payload.get("hash", "")))
    if not ref.form_id:
        raise spike.RunFailed(f"the new form {label} came back without an id")
    title = f"{PREFIX}-{label}-{secrets.token_hex(3)}"
    named = await ask(
        client,
        owner,
        "PATCH",
        setup_url(target, "patch_form", form_id=ref.form_id),
        body=patch_body(form_pairs(title=title, description=f"{PREFIX} {label}")),
    )
    expect(named, f"PATCH forms/{label}")
    requests += 1
    for number, question in enumerate(questions, start=1):
        created = await ask(
            client,
            owner,
            "POST",
            setup_url(target, "new_question", form_id=ref.form_id),
            body={"type": question.kind, "text": f"{PREFIX}-{label}-q{number}"},
        )
        expect(created, f"POST questions {question.kind} on {label}")
        requests += 1
        made_question = created.data if isinstance(created.data, Mapping) else {}
        question_id = int(made_question.get("id", 0))
        ref.questions.setdefault(question.kind, question_id)
        if question.required:
            required = await ask(
                client,
                owner,
                "PATCH",
                setup_url(target, "patch_question", form_id=ref.form_id, question_id=question_id),
                body=patch_body(question_pairs(is_required=True)),
            )
            expect(required, f"PATCH question {question.kind} on {label}")
            requests += 1
        if question.options:
            options = await ask(
                client,
                owner,
                "POST",
                setup_url(target, "new_options", form_id=ref.form_id, question_id=question_id),
                body={"optionTexts": list(question.options)},
            )
            expect(options, f"POST options {question.kind} on {label}")
            requests += 1
    wanted = create_request_count(questions)
    spike.note(
        f"ANLEGEN form={label} id={ref.form_id} fragen={len(questions)} "
        f"anfragen={requests} erwartet={wanted} gleich={spike.yes_no(requests == wanted)}"
    )
    if requests != wanted:
        raise spike.RunFailed(f"the chain of {label} took {requests} requests, not {wanted}")
    return ref


async def share_form(
    run: "Run",
    client: httpx.AsyncClient,
    owner: Credentials,
    ref: FormRef,
    share_type: int,
    share_with: str,
    rights: Sequence[str],
) -> None:
    """One share of the data build, sent as the owner of that form.  # test setup as owner"""
    answer = await ask(
        client,
        owner,
        "POST",
        setup_url(run.target, "new_share", form_id=ref.form_id),
        body={"shareType": share_type, "shareWith": share_with, "permissions": list(rights)},
    )
    expect(answer, f"share of {ref.label} with {share_with}")
    spike.note(
        f"FREIGABE form={ref.label} typ={share_type} wer={share_with} "
        f"rechte={'+'.join(rights)} status={answer.status}"
    )


async def answer_form(run: "Run", client: httpx.AsyncClient, ref: FormRef, role: str) -> None:
    """One submission of ``role``, whose only answer is a random marker.

    The marker is registered with the secret scan, so even an accidental print is redacted.
    A counter-check later reads "does this account see that answer: yes/no" and never the
    text itself.
    """
    creds = creds_for(run, role, MODE_BASIC_NAME)
    question = ref.questions.get("short", 0)
    if creds is None or not question:
        raise spike.RunFailed(f"no way to answer {ref.label} as {role}")
    marker = f"{PREFIX}-{secrets.token_hex(4)}"
    spike.remember_secret(f"MARKER_{ref.label}_{role}", marker)
    answer = await ask(
        client,
        creds,
        "POST",
        setup_url(run.target, "new_submission", form_id=ref.form_id),
        body={"answers": {str(question): [marker]}},
    )
    expect(answer, f"submission of {role} on {ref.label}")
    ref.markers[role] = marker
    spike.note(f"EINREICHUNG form={ref.label} rolle={role} status={answer.status} marker=gesetzt")


async def read_questions(
    run: "Run", client: httpx.AsyncClient, owner: Credentials, ref: FormRef
) -> None:
    """The question ids of a form of an earlier invocation, read as its owner."""
    answer = await ask(client, owner, "GET", read_url(run.target, "questions", form_id=ref.form_id))
    for entry in answer.data if isinstance(answer.data, list) else []:
        if isinstance(entry, Mapping):
            ref.questions.setdefault(str(entry.get("type", "")), int(entry.get("id", 0)))
    spike.note(f"FRAGEN form={ref.label} gelesen={len(ref.questions)} status={answer.status}")


async def read_submission_ids(
    run: "Run", client: httpx.AsyncClient, owner: Credentials, ref: FormRef
) -> None:
    """The submission id per role, read as the owner. Ids only, never a text."""
    answer = await ask(
        client,
        owner,
        "GET",
        read_url(run.target, "submissions", form_id=ref.form_id, limit=MATRIX_LIMIT, offset=0),
    )
    rows = answer.data.get("submissions") if isinstance(answer.data, Mapping) else []
    for row in rows if isinstance(rows, list) else []:
        if not isinstance(row, Mapping):
            continue
        account = str(row.get("userId", ""))
        role = next((name for name, uid in ROLE_ACCOUNTS.items() if uid == account), "")
        if role:
            ref.submissions[role] = int(row.get("id", 0))
    spike.note(
        f"EINREICHUNGEN form={ref.label} zeilen={len(rows) if isinstance(rows, list) else 0} "
        f"zugeordnet={len(ref.submissions)}"
    )


async def owned_labels(
    run: "Run", client: httpx.AsyncClient, owner: Credentials
) -> dict[str, FormRef]:
    """The forms of this plan the owner still has, by label. Foreign forms are ignored."""
    answer = await ask(client, owner, "GET", read_url(run.target, "forms_owned"))
    refs: dict[str, FormRef] = {}
    for entry in answer.data if isinstance(answer.data, list) else []:
        if not isinstance(entry, Mapping):
            continue
        label = label_of_title(str(entry.get("title", "")))
        if label:
            refs[label] = FormRef(label, int(entry.get("id", 0)), str(entry.get("hash", "")))
    return refs


async def drop_forms(run: "Run", client: httpx.AsyncClient, owner: Credentials) -> int:
    """Every form of this plan, deleted as its owner.

    The harness may delete, the tools of the connector may not: this file lives under
    scripts/ (R6), outside src/, and touches no destructive gate.
    """
    removed = 0
    for ref in (await owned_labels(run, client, owner)).values():
        answer = await ask(
            client, owner, "DELETE", teardown_url(run.target, "drop_form", form_id=ref.form_id)
        )
        removed += 1 if answer.status in (200, 204) else 0
        spike.note(f"RUECKBAU form={ref.label} id={ref.form_id} status={answer.status}")
    return removed


def write_accounts(run: "Run") -> None:
    """The login passwords of the ``f-*`` accounts, for the browser of plans 37-03 and 37-04.

    Scratch only, and the executing plan deletes the file at its end (``TOKENDATEIEN
    geloescht=ja``). The protocol gets the count and nothing else.
    """
    if run.scratch is None:
        spike.note("KONTEN datei=keine grund=ohne-scratch")
        return
    run.scratch.mkdir(parents=True, exist_ok=True)
    path = run.scratch / f"{PREFIX}-konten-{run.target.name}.txt"
    lines = [f"konto={name} passwort={run.passwords[name]}" for name in sorted(run.passwords)]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    spike.note(f"KONTEN datei=scratch anzahl={len(lines)} admin=env")


async def setup(run: "Run", client: httpx.AsyncClient) -> None:
    """The accounts, the group and the five forms of 37-RESEARCH.md, built as their owner.

    The step refuses to run next to its own leftovers: a second F1 would make every count of
    the matrix ambiguous. If it breaks halfway it removes what it already made and puts the
    two admin settings back, so the next attempt starts clean.
    """
    await ensure_credentials(run, client)
    owner = owner_creds(run)
    left = await owned_labels(run, client, owner)
    spike.note(f"SETUP vorhandene={len(left)}")
    if left:
        raise spike.RunFailed(
            f"{len(left)} form(s) with the prefix {PREFIX} are still there; run teardown first"
        )
    settings_before = {key: forms_setting(run.target.container, key) for key in FORMS_SETTINGS}
    for key, value in settings_before.items():
        spike.note(f"FORMSEINSTELLUNG key={key} wert={value} phase=vorher")
    try:
        for key, value in settings_before.items():
            if value != "yes":
                set_forms_setting(run.target.container, key, "yes")
        for label in FORMS:
            run.refs[label] = await build_form(run, client, owner, label)
        for label, share_type, share_with, rights in BUILD_SHARES:
            await share_form(run, client, owner, run.refs[label], share_type, share_with, rights)
        for label in FORMS:
            pairs = setup_pairs(label)
            if not pairs:
                continue
            answer = await ask(
                client,
                owner,
                "PATCH",
                setup_url(run.target, "patch_form", form_id=run.refs[label].form_id),
                body=patch_body(pairs),
            )
            expect(answer, f"state keys of {label}")
            spike.note(
                f"ZUSTAND form={label} schluessel={'+'.join(sorted(pairs))} status={answer.status}"
            )
        for label, role in BUILD_ANSWERS:
            await answer_form(run, client, run.refs[label], role)
        for label in FORMS:
            await read_submission_ids(run, client, owner, run.refs[label])
    except BaseException:
        spike.note("AUFGERAEUMT schritt=setup teilabbruch=ja")
        await drop_forms(run, client, owner)
        for key, value in settings_before.items():
            set_forms_setting(run.target.container, key, value)
        raise
    write_accounts(run)
    spike.note(
        f"SETUP formulare={len(run.refs)} freigaben={len(BUILD_SHARES)} "
        f"einreichungen={len(BUILD_ANSWERS)}"
    )
    spike.note("AUFGERAEUMT schritt=setup offen=teardown")


async def ensure_refs(run: "Run", client: httpx.AsyncClient) -> None:
    """The five forms of an earlier invocation, found again by the label in their title."""
    if run.refs:
        return
    await ensure_credentials(run, client)
    owner = owner_creds(run)
    run.refs = await owned_labels(run, client, owner)
    missing = [label for label in FORMS if label not in run.refs]
    if missing:
        raise spike.RunFailed(f"the forms {missing} are missing; run the step setup first")
    await read_questions(run, client, owner, run.refs["F1"])
    await read_submission_ids(run, client, owner, run.refs["F1"])


# --- the matrix ----------------------------------------------------------------------------------


def cell_url(run: "Run", route: str, form: str) -> str | None:
    """The URL of one cell, or ``None`` when this run has no id for it."""
    target = run.target
    if route in ("forms_owned", "forms_shared"):
        return read_url(target, route)
    ref = run.refs.get(form)
    if ref is None:
        return None
    if route == "form":
        return read_url(target, route, form_id=ref.form_id)
    if route == "submissions":
        return read_url(target, route, form_id=ref.form_id, limit=MATRIX_LIMIT, offset=0)
    probe = run.refs["F1"].submissions.get(ROLE_OWNER)
    if probe is None:
        return None
    return read_url(target, "submission", form_id=ref.form_id, submission_id=probe)


def cell_forms(route: str) -> tuple[str, ...]:
    """Which forms one route is measured on."""
    if route in ("forms_owned", "forms_shared"):
        return (FORM_ANY,)
    if route == "submission":
        return ("F1",)
    return FORMS


def check_list_fields(role: str, data: Any) -> None:
    """The two list fields of F1 against the hypothesis of pitfall 2.

    ``getPartialFormArray`` hangs ``results`` on the rights of an account that submitted
    itself, and ``submissionCount`` then counts only its own answers. A reader who takes
    that list as "may see all answers" is told something false, so both fields are measured
    here and never passed on anywhere.
    """
    wanted = EXPECTED_LIST_FIELDS.get(("F1", role))
    if wanted is None:
        return
    for entry in data if isinstance(data, list) else []:
        if not isinstance(entry, Mapping):
            continue
        if label_of_title(str(entry.get("title", ""))) != "F1":
            continue
        rights = frozenset(
            str(name) for name in entry.get("permissions", []) or [] if isinstance(name, str)
        )
        raw = entry.get("submissionCount")
        count = raw if isinstance(raw, int) else None
        same = rights == wanted.permissions and count == wanted.submission_count
        hoped = wanted.submission_count
        spike.note(
            f"LISTENFELDER rolle={role} rechte={'+'.join(sorted(rights)) or '-'} "
            f"rechte_erwartet={'+'.join(sorted(wanted.permissions))} "
            f"zahl={'fehlt' if count is None else count} "
            f"zahl_erwartet={'fehlt' if hoped is None else hoped} "
            f"gleich={spike.yes_no(same)}"
        )


async def measure_cell(
    run: "Run", client: httpx.AsyncClient, route: str, form: str, role: str, mode: str
) -> Observation | None:
    """One cell: read it, count it, hold it against the hypothesis, write one line."""
    expected = EXPECTED_MATRIX[(route, form, role)]
    creds = creds_for(run, role, mode)
    url = cell_url(run, route, form)
    if creds is None or url is None:
        spike.note(
            f"MATRIX {run.target.name} forms={run.forms_version} modus={mode} route={route} "
            f"form={form} rolle={role} status=-1 grund=kein-zugang"
        )
        return None
    answer = await ask(client, creds, "GET", url)
    if route in ("forms_owned", "forms_shared"):
        labels, foreign = forms_of(answer.data)
        observed = Observation(answer.status, len(labels), labels)
        if foreign:
            spike.note(f"LISTE route={route} rolle={role} fremde={foreign}")
        if route == "forms_shared" or role == ROLE_OWNER:
            check_list_fields(role, answer.data)
    elif route == "submissions":
        rows, total = submissions_of(answer.data)
        observed = Observation(answer.status, rows, (), total)
        # Every read of this measurement sends a limit, as the connector does; the rows one
        # page may hold follow from that limit, not from the total of the hypothesis.
        expected = Expectation(
            expected.status,
            submissions_page_expectation(expected.count, MATRIX_LIMIT),
            expected.forms,
        )
    else:
        observed = Observation(answer.status, 1 if answer.status == 200 else 0)
    verdict = compare_cell(expected, observed)
    spike.note(
        cell_line(
            run.target.name,
            run.forms_version,
            mode,
            route,
            form,
            role,
            answer.status,
            observed.count,
            verdict,
        )
    )
    if answer.throttled:
        spike.note(f"DROSSEL route={route} form={form} rolle={role} header=gesetzt")
    if observed.total is not None and observed.total != expected.count:
        spike.note(
            f"GESAMTZAHL route={route} form={form} rolle={role} gemeldet={observed.total} "
            f"erwartet={expected.count}"
        )
    foreign_marker = run.refs[form].markers.get(ROLE_OWNER) if form in run.refs else None
    if route == "submissions" and role != ROLE_OWNER and foreign_marker:
        spike.note(
            f"MARKER route={route} form={form} rolle={role} "
            f"fremder_marker={marker_hit(answer.data, foreign_marker)}"
        )
    if verdict == VERDICT_MORE:
        finding = (
            f"SICHERHEITSBEFUND matrix modus={mode} route={route} form={form} rolle={role} "
            f"status={answer.status} anzahl={observed.count} "
            f"erwartet={expected.status}/{expected.count}"
        )
        spike.note(finding)
        run.findings.append(finding)
    return observed


def compare_parity(run: "Run", route: str, form: str, role: str, observed: Observation) -> None:
    """One cell under impersonation against the same cell as the account itself."""
    basic = run.basic.get((route, form, role))
    if basic is None:
        spike.note(
            f"PARITAET route={route} form={form} rolle={role} basic=fehlt "
            f"appapi={observed.status}/{observed.count}"
        )
        return
    same = basic.status == observed.status and basic.count == observed.count
    spike.note(
        f"PARITAET route={route} form={form} rolle={role} basic={basic.status}/{basic.count} "
        f"appapi={observed.status}/{observed.count} gleich={spike.yes_no(same)}"
    )


async def measure_matrix(run: "Run", client: httpx.AsyncClient, mode: str) -> None:
    """Every cell of the hypothesis in one mode, the owner first as the positive control.

    A refusal of another role proves nothing while the owner does not get data on the same
    route, so a failing positive control stops the step instead of filling the protocol with
    worthless 403s. The step resets the throttle counter afterwards, in every case.
    """
    step = "matrix" if mode == MODE_BASIC_NAME else "impersonation"
    try:
        for route in MEASURED_ROUTES:
            for form in cell_forms(route):
                for role in ROLES:
                    if mode == MODE_APPAPI_NAME and (route, form, role) not in run.basic:
                        first = await measure_cell(run, client, route, form, role, MODE_BASIC_NAME)
                        if first is not None:
                            run.basic[(route, form, role)] = first
                    observed = await measure_cell(run, client, route, form, role, mode)
                    if observed is None:
                        continue
                    if mode == MODE_BASIC_NAME:
                        run.basic[(route, form, role)] = observed
                    else:
                        compare_parity(run, route, form, role, observed)
                    if role == ROLE_OWNER and observed.status != 200:
                        raise spike.RunFailed(
                            f"the positive control failed: the owner got {observed.status} on "
                            f"{route}/{form}; a refusal of another role proves nothing then"
                        )
    finally:
        reset_throttle(run)
        spike.note(f"AUFGERAEUMT schritt={step} ja")


# --- the results page of the surface -------------------------------------------------------------


def results_ui(run: "Run") -> None:
    """The comparison file: one row per form and role, with the number the API handed over.

    Plans 37-03 and 37-04 open every URL as that account and replace ``seite=?`` with what
    the page shows; ``compare`` then turns the filled file into ``OBERFLAECHE`` lines. The
    URL carries the form hash, so the file stays in the scratch directory and the protocol
    only counts the rows. The step reads nothing itself: it needs the step ``matrix`` of the
    same call, which is where the API numbers come from.
    """
    if run.scratch is None:
        raise spike.RunFailed("the step results-ui needs --scratch")
    if not run.basic:
        raise spike.RunFailed("the step results-ui needs the step matrix in the same call")
    run.scratch.mkdir(parents=True, exist_ok=True)
    path = run.scratch / f"{PREFIX}-vergleich-{run.target.name}.txt"
    lines = [
        f"KOPF instanz={run.target.name} forms={run.forms_version}",
        "# Per row: replace seite=? with the number of answers the results page of that",
        "# account shows, or with seite=keine when it shows no results page at all.",
    ]
    for label in FORMS:
        ref = run.refs.get(label)
        if ref is None:
            continue
        page = f"{run.target.base_url}/index.php/apps/{FORMS_APP}/{ref.form_hash}/results"
        for role in ROLES:
            api = run.basic.get(("submissions", label, role))
            if api is None:
                continue
            lines.append(
                f"{COMPARE_MARKER} form={label} rolle={role} api={api.status}/{api.count} "
                f"seite=? url={page}"
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    rows = sum(1 for line in lines if line.startswith(COMPARE_MARKER))
    spike.note(f"RESULTS-UI zeilen={rows} formulare={len(run.refs)} datei=scratch")


def compare(path: Path) -> int:
    """The filled comparison file against the API numbers and against the hypothesis.

    Exit code 2 when the API handed an account more than its results page shows: that is the
    finding of 37-RULES section 11, and it stops the phase instead of ending up in a table.
    """
    text = path.read_text(encoding="utf-8")
    head = last_fields(text, "KOPF")
    instance = head.get("instanz", "-")
    version = head.get("forms", "-")
    rows = 0
    open_rows = 0
    findings = 0
    for line in text.splitlines():
        if not line.startswith(COMPARE_MARKER):
            continue
        row = parse_compare_line(line)
        if row is None:
            open_rows += 1
            continue
        rows += 1
        verdict = compare_ui(row.api, row.page)
        spike.note(ui_cell_line(instance, version, row.form, row.role, row.api, row.page, verdict))
        wanted = ui_expectation(row.form, row.role)
        spike.note(
            f"HYPOTHESE form={row.form} rolle={row.role} "
            f"seite_erwartet={'keine' if wanted is None else wanted} "
            f"seite={'keine' if row.page is None else row.page} "
            f"gleich={spike.yes_no(wanted == row.page)}"
        )
        if verdict == VERDICT_MORE:
            findings += 1
            spike.note(
                f"SICHERHEITSBEFUND oberflaeche form={row.form} rolle={row.role} "
                f"api={row.api.status}/{row.api.count} "
                f"seite={'keine' if row.page is None else row.page}"
            )
    spike.note(f"OBERFLAECHE zeilen={rows} offen={open_rows} befunde={findings}")
    return 2 if findings else 0


# --- the two runs: live and teardown -------------------------------------------------------------


async def live(
    target: Target, env: Mapping[str, str], steps: Sequence[str], out: Path, scratch: Path | None
) -> int:
    """The steps of one measurement, in the order the call names them."""
    unknown = [step for step in steps if step not in STEPS]
    if unknown:
        raise spike.RunFailed(f"unknown steps {unknown}; known are {list(STEPS)}")
    gates(target)
    state = forms_state(target.container)
    spike.note(f"FORMS vorher={state} instanz={target.name}")
    if state == "fehlt" or state.startswith("aus-"):
        raise spike.RunFailed(
            f"Forms is not enabled on {target.name} ({state}); the executing plan installs it"
        )
    run = Run(target=target, env=env, out=out, scratch=scratch, forms_version=state)
    changing = [step for step in steps if step in STATE_STEPS]
    spike.note(f"FORMS version={state}")
    spike.note(f"SCHRITTE anzahl={len(steps)} zustandsaendernd={len(changing)}")
    async with spike.new_client() as client:
        for step in steps:
            spike.section(f"{step} {target.name}")
            spike.note(f"SCHRITT {step} rueckbau={STEP_CLEANUP[step]}")
            if step == "baseline":
                baseline(run, "vorher")
            elif step == "setup":
                await setup(run, client)
            elif step == "matrix":
                await ensure_refs(run, client)
                await measure_matrix(run, client, MODE_BASIC_NAME)
            elif step == "impersonation":
                await ensure_refs(run, client)
                await measure_matrix(run, client, MODE_APPAPI_NAME)
            else:
                results_ui(run)
    if run.findings:
        spike.note(f"SICHERHEITSBEFUNDE anzahl={len(run.findings)}")
        return 2
    return 0


async def teardown(target: Target, env: Mapping[str, str], out: Path, scratch: Path | None) -> int:
    """Forms, accounts and group back to the state the baseline of the run recorded.

    The admin settings of Forms are read back out of the protocol file of the run, which is
    the only memory a later invocation has. The Forms app itself stays installed: the owner
    approved that on 2026-12-07, and the ``FORMS`` lines say so.
    """
    gates(target)
    state = forms_state(target.container)
    run = Run(target=target, env=env, out=out, scratch=scratch, forms_version=state)
    text = run.out.read_text(encoding="utf-8") if run.out.is_file() else ""
    before = baseline_before(text)
    spike.note(f"FORMS nachher={state} vorher={before.get('app', 'unbekannt')}")
    if ROLE_ACCOUNTS[ROLE_OWNER] in existing_accounts(target.container):
        async with spike.new_client() as client:
            await ensure_credentials(run, client)
            removed = await drop_forms(run, client, owner_creds(run))
            spike.note(f"RUECKBAU formulare_entfernt={removed}")
    for key in FORMS_SETTINGS:
        wanted = last_fields(text, "FORMSEINSTELLUNG", key=key, phase="vorher").get("wert", "")
        if wanted:
            set_forms_setting(target.container, key, wanted)
        else:
            spike.note(f"FORMSEINSTELLUNG key={key} rueckbau=offen grund=keine-vorher-zeile")
    for account in TEST_ACCOUNTS:
        spike.occ(target.container, "user:delete", account, check=False)
        spike.note(f"RUECKBAU konto_entfernt={account}")
    spike.occ(target.container, "group:delete", GROUP, check=False)
    spike.note(f"RUECKBAU gruppe_entfernt={GROUP}")
    reset_throttle(run)
    after = baseline(run, "nachher")
    spike.note("AUFGERAEUMT schritt=teardown ja")
    if not before:
        spike.note("BASELINE gleich=unbekannt grund=keine-vorher-zeile")
        return 0
    differs = [
        key
        for key in after
        if key != "app" and before.get(key) is not None and before[key] != after[key]
    ]
    spike.note(f"BASELINE gleich={spike.yes_no(not differs)} abweichend={','.join(differs) or '-'}")
    return 1 if differs else 0


# --- the secret scan -----------------------------------------------------------------------------


def scan(env_files: Sequence[Path], files: Sequence[Path]) -> int:
    """Every value of the environment files, and its first 12 chars, against every line.

    Only the name of the variable and the place are printed, never a value. A hit is an
    error: the file must not be committed the way it is.
    """
    wanted: dict[str, str] = {}
    for env_file in env_files:
        for name, value in spike.read_env_file(env_file).items():
            if not value.strip():
                continue
            wanted[f"{env_file.name}:{name}"] = value
            if len(value) > 12:
                wanted[f"{env_file.name}:{name}[:12]"] = value[:12]
    texts = {path.name: path.read_text(encoding="utf-8") for path in files}
    findings = spike.scan_for_secrets(texts, wanted)
    for finding in findings:
        print(f"TREFFER {finding}")
    print(f"scan: {len(findings)} hit(s) in {len(files)} file(s)")
    return 1 if findings else 0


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


# --- main ----------------------------------------------------------------------------------------


def _env(path: Path) -> dict[str, str]:
    """The environment file, loaded and registered with the secret scan. Never printed."""
    env = spike.read_env_file(path)
    spike.remember_env_secrets(env)
    return env


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "scan":
        return scan(args.env_file, args.files)
    header = f"# forms_measure.py {args.command} {spike.now_stamp()}"
    code = 0
    try:
        if args.command == "compare":
            code = compare(args.file)
        else:
            target = TARGETS[args.instance]
            env = _env(args.env_file)
            if args.command == "teardown":
                code = asyncio.run(teardown(target, env, args.out, args.scratch))
            else:
                steps = [step.strip() for step in args.steps.split(",") if step.strip()]
                code = asyncio.run(live(target, env, steps, args.out, args.scratch))
    except spike.RunFailed as failure:
        spike.note(f"ABBRUCH {failure}")
        code = 1
    finally:
        spike.write_protocol(args.out, header)
    return code


if __name__ == "__main__":
    sys.exit(main())

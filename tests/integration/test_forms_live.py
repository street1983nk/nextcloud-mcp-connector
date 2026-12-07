"""Live proof of ``forms_create`` and ``forms_browse`` against a real Nextcloud Forms app.

The unit tests pin the shapes of both tools against the recorded answers of Forms 5.4.5;
only a running instance answers what a recording cannot: does the app really store the
eight question types of issue 61 in the order they were sent, does a dropdown of 196
options really survive as one request with its order intact, does Arabic text with quotes,
a comma and a line break really come back identical, does the direct GET of a created form
really show ``shares == []`` and ``access`` with both values false, does the edit link
really answer 200 for its owner, does the question name really travel with each answer row
(``questionName``), are the submissions really paged newest first, does an account without
the results right really get one clean permission error, does a respondent really see only
their own submission, and do the several rows of one checkbox question really arrive as
one list of texts.

Everything the PR adds is exercised through the tool layer, :mod:`mcp_connector.tools.forms`
— the same functions the ``NC_MCP_FORMS`` registration exposes. The facts the tool
projection drops on purpose (``shares``, ``access``, ``questionName``) are read through the
connector's own Forms client, the direct GET the plan speaks of. Three things are done with
plain ``httpx`` and are marked as test scaffolding, because only the test does them and this
server deliberately holds no route for any of them: opening a form to every account (the
connector never touches ``access``), sending answers as ``bob`` (it holds no submission
route at all), and fetching the edit page (it builds the link and stops there).

``alice`` creates every form and ``bob`` answers them. A scaffolding call the app refuses
for missing rights (HTTP 403) is a skip and not a failure: an account that may not open its
own form says nothing about the connector, and a red test there would blame the wrong side
(the convention of ``test_tables_roundtrip.py``). Every other refusal of a scaffolding call
— a 5xx, a route 404, a deformed answer — is a broken app and raises, so the proof fails
instead of quietly skipping it. The connector's own answers are asserted strictly.

One measured quirk shapes the paging test: the app stamps submissions with a
whole-second timestamp and orders them ``DESC`` without a tiebreaker, so the three
submissions of that test are spaced one second apart and its order is a measurement and
not a coin flip.

Run it with::

    docker compose -f compose.test.yml up -d --wait
    bash scripts/bootstrap_test_nc.sh
    set -a && . ./.env.test && set +a
    uv run pytest tests/integration/test_forms_live.py -m integration -q
"""

import asyncio
import os
import secrets
import subprocess
import uuid
from collections.abc import AsyncIterator, Sequence
from typing import Any, NoReturn

import httpx
import pytest
import topology

from mcp_connector.config import normalize_base_url
from mcp_connector.errors import REASON_PERMISSION_DENIED, ToolError
from mcp_connector.nextcloud import NcClients, capabilities
from mcp_connector.nextcloud.clients import forms as forms_client
from mcp_connector.nextcloud.clients import ocs
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import forms as forms_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

RUN = uuid.uuid4().hex[:8]

#: The title of the recorded round trip (``tests/fixtures/forms_form.json``) with the
#: punctuation of review focus 2 on top: Arabic right-to-left text, a comma and quotes.
TITLE = f'استبيان التعاونيات، "MCP" ({RUN})'
DESCRIPTION = f"Live proof of forms_create, run {RUN}"

#: The dropdown list of the issue (TAGHYIR needs 196 entries) and the answer texts the
#: recorded submissions carry. The umlaut is where the family always puts one: a broken
#: encoding shows up in the read back instead of never.
DROPDOWN_OPTIONS = [f"Coop {number}" for number in range(1, 197)]
MULTIPLE_OPTIONS = ["Training, visits", "Credit", "Grüße"]

#: One question per type Forms stores (issue 61), in the order the tool documents them.
#: Texts carry Arabic, quotes, a comma and a line break on purpose: review focus 2 asks
#: that they come back identical, and the round trip below asserts exactly that.
EIGHT_QUESTIONS: list[dict[str, Any]] = [
    {"type": "short", "text": 'Indicator value, "I.1.2"', "required": True, "name": "I.1.2"},
    {
        "type": "long",
        "text": """أجب بالتفصيل
هذا سؤال مفتوح""",
    },
    {"type": "multiple", "text": "Activities", "options": MULTIPLE_OPTIONS},
    {"type": "multiple_unique", "text": "Q multiple_unique, „zwei“", "options": ["Eins", "Zwei"]},
    {"type": "dropdown", "text": "Cooperative", "name": "I.1.3", "options": DROPDOWN_OPTIONS},
    {"type": "date", "text": "Q date"},
    {"type": "linearscale", "text": "Q linearscale"},
    {"type": "file", "text": "Q file"},
]

TWO_MARKED_QUESTIONS: list[dict[str, Any]] = [
    {"type": "short", "text": "Indicator value", "name": "I.1.2"},
    {"type": "short", "text": "Indicator value two", "name": "I.1.3"},
    {"type": "short", "text": "A question without a name"},
]


def _clients(base_url: str, user: str, secret: str) -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False, timeout=30.0),
        creds=Credentials(
            base_url=normalize_base_url(base_url),
            user=user,
            secret=secret,
        ),
    )


@pytest.fixture
async def alice(live_env: dict[str, str | None]) -> AsyncIterator[NcClients]:
    """The creating account, from the shared connection file of the test Nextcloud."""
    missing = [name for name, value in live_env.items() if not value]
    if missing:
        pytest.skip(f"no test Nextcloud configured (missing: {', '.join(sorted(missing))})")
    assert live_env["user"] != "admin", "integration tests run as a normal user, never as admin"

    capabilities.clear_cache()
    clients = _clients(str(live_env["base_url"]), str(live_env["user"]), str(live_env["secret"]))
    async with clients.client:
        yield clients


@pytest.fixture
async def bob(live_env: dict[str, str | None]) -> AsyncIterator[NcClients]:
    """The answering account. He owns nothing of alice's and starts with no right on her forms."""
    base_url = live_env["base_url"]
    user = os.environ.get("NC_MCP_TEST_USER2")
    secret = os.environ.get("NC_MCP_TEST_APP_PASSWORD2")
    if not base_url or not user or not secret:
        pytest.skip("no second test user configured (NC_MCP_TEST_USER2)")

    capabilities.clear_cache()
    clients = _clients(str(base_url), user, secret)
    async with clients.client:
        yield clients


async def _open_to_all_accounts(clients: NcClients, form_id: int, *, submit_multiple: bool) -> None:
    """Test scaffolding only: open one form to every account, and maybe to several answers.

    The connector never touches ``access`` or ``submitMultiple`` and holds no route that
    could: this is the "shared with him from the interface or the API, only in the test" of
    the plan's probe. The pairs go through the one PATCH route of the app directly.
    """
    pairs: dict[str, Any] = {
        "access": {"permitAllUsers": True, "showToAllUsers": True},
    }
    if submit_multiple:
        pairs["submitMultiple"] = True
    response = await clients.client.patch(
        ocs.ocs_url(clients.creds, f"{forms_client.FORMS_PREFIX}/{form_id}"),
        json={"keyValuePairs": pairs},
        headers={**ocs.OCS_HEADERS, "Content-Type": "application/json"},
        auth=httpx.BasicAuth(clients.creds.user, clients.creds.secret),
    )
    try:
        ocs.parse_ocs(response, what=f"the test-only opening of the form {form_id}")
    except ToolError as exc:
        if exc.reason != REASON_PERMISSION_DENIED:
            raise
        pytest.skip(f"this account may not open its own form to all accounts ({exc})")


async def _submit(clients: NcClients, form_id: int, answers: dict[str, list[str]]) -> None:
    """Test scaffolding only: send one submission, the way a respondent's browser would.

    ``answers`` maps question id to its list of answer values: the option ids for the
    types with options, the text itself for the rest (``storeAnswersForQuestion`` of the
    app). This server sends no submission on purpose (issue 61), so this POST is the only
    writer of answers in the whole repository and it lives here, outside ``src/``.
    """
    response = await clients.client.post(
        ocs.ocs_url(clients.creds, f"{forms_client.FORMS_PREFIX}/{form_id}/submissions"),
        json={"answers": answers},
        headers={**ocs.OCS_HEADERS, "Content-Type": "application/json"},
        auth=httpx.BasicAuth(clients.creds.user, clients.creds.secret),
    )
    try:
        ocs.parse_ocs(response, what=f"the test-only submission to the form {form_id}")
    except ToolError as exc:
        if exc.reason != REASON_PERMISSION_DENIED:
            raise
        pytest.skip(f"this account may not answer the form {form_id} ({exc})")


async def _share_with(
    clients: NcClients, form_id: int, uid: str, *, permissions: Sequence[str]
) -> int:
    """Test scaffolding only: share one form with one account, and return the share id.

    The connector holds no share route at all (D-37-01) and never will, so this POST lives
    here, outside ``src/``, like the opening and the submission above. ``shareType`` 0 is
    ``IShare::TYPE_USER``, the only type that takes extra permissions
    (``ShareApiController::validatePermissions``); ``["submit"]`` is the default of the app
    and ``["submit", "results"]`` adds the right to see the results of the form.

    A 403 is a skip with its reason, as for every other scaffolding call: an account that
    may not share its own form says nothing about the connector. The share id is read and
    asserted, because without it the case below was never built. ``uid`` reaches no log line.
    """
    response = await clients.client.post(
        ocs.ocs_url(clients.creds, f"{forms_client.FORMS_PREFIX}/{form_id}/shares"),
        json={"shareType": 0, "shareWith": uid, "permissions": list(permissions)},
        headers={**ocs.OCS_HEADERS, "Content-Type": "application/json"},
        auth=httpx.BasicAuth(clients.creds.user, clients.creds.secret),
    )
    try:
        data = ocs.parse_ocs(response, what=f"the test-only share of the form {form_id}")
    except ToolError as exc:
        if exc.reason != REASON_PERMISSION_DENIED:
            raise
        pytest.skip(f"this account may not share its own form ({exc})")
    share_id = data.get("id") if isinstance(data, dict) else None
    assert isinstance(share_id, int), f"the share of form {form_id} carries no id"
    return share_id


def _skip_or_fail(reason: str) -> NoReturn:
    """Skip without a live setup; fail when the run demands one (``NC_MCP_REQUIRE_LIVE``)."""
    if (os.environ.get("NC_MCP_REQUIRE_LIVE") or "").strip() == "1":
        pytest.fail(f"NC_MCP_REQUIRE_LIVE=1 but {reason}", pytrace=False)
    pytest.skip(reason)


def _occ(*argv: str, check: bool = True, password: str | None = None) -> str:
    """One ``occ`` call in the Nextcloud container of this topology (test harness only).

    A password is handed over through the environment of ``docker exec`` and never through
    an argv, so it cannot show up in a process list or in a protocol line.
    """
    environment = {**os.environ}
    extra: list[str] = []
    if password is not None:
        environment["OC_PASS"] = password
        extra = ["-e", "OC_PASS"]
    finished = subprocess.run(  # noqa: S603 - fixed argv, test harness
        [  # noqa: S607
            "docker",
            "exec",
            *extra,
            "-u",
            "www-data",
            topology.NC_CONTAINER,
            "php",
            "occ",
            *argv,
        ],
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    output = ((finished.stdout or "") + (finished.stderr or "")).replace("\r", "").strip()
    if check and finished.returncode != 0:
        raise AssertionError(f"occ {argv[0]} failed: {output[:300]}")
    return output


@pytest.fixture
async def admin_account(live_env: dict[str, str | None]) -> AsyncIterator[NcClients]:
    """An administrator of this run only, for the role case "admin without a share".

    The account is created and deleted through ``occ`` in the container of this topology
    (the pattern of ``test_exclusion_check_live.py``): a random password that only ever
    travels in the environment of ``docker exec``, the group ``admin``, and a delete in the
    ``finally`` that is read back. A docker or a container that cannot be reached is a skip
    with its reason, and a failure under ``NC_MCP_REQUIRE_LIVE``, so the CI step says that
    the case did not run instead of going green over it.
    """
    base_url = live_env["base_url"]
    if not base_url:
        pytest.skip("no test Nextcloud configured")
    uid = f"fadm{uuid.uuid4().hex[:8]}"
    password = f"Fadm-{secrets.token_urlsafe(24)}-7z"
    try:
        _occ("user:add", "--password-from-env", uid, password=password)
    except (OSError, subprocess.SubprocessError) as exc:
        _skip_or_fail(f"docker or the container {topology.NC_CONTAINER} is not reachable ({exc})")
    try:
        _occ("group:adduser", "admin", uid)
        capabilities.clear_cache()
        clients = _clients(str(base_url), uid, password)
        async with clients.client:
            yield clients
    finally:
        _occ("user:delete", uid, check=False)
        assert uid not in _occ("user:list", check=False), "the throw-away administrator is gone"


def _option_id(form: dict[str, Any], question_id: int, option_text: str) -> int:
    """The id behind one option text, from the direct GET of the form.

    Answers to the types with options are option ids and not texts, and the tool projects
    the options down to their texts on purpose. The test reads the raw form for the ids.
    """
    for question in form.get("questions") or []:
        if question.get("id") != question_id:
            continue
        for option in question.get("options") or []:
            if option.get("text") == option_text:
                value = option.get("id")
                assert isinstance(value, int), f"option {option_text!r} carries no id: {option!r}"
                return value
    raise AssertionError(f"question {question_id} has no option {option_text!r}")


async def _question_ids(clients: NcClients, form_id: int) -> dict[str, int]:
    """The question ids of a created form, keyed by their text, from the tool's read back."""
    read = await forms_tools.browse(clients, form_id=form_id, submissions=False, limit=50, offset=0)
    form = read["form"]
    return {str(question["text"]): int(question["id"]) for question in form["questions"]}


async def test_create_then_browse_roundtrip_with_all_eight_types(alice: NcClients) -> None:
    """Eight question types, a 196-option dropdown and Arabic text, stored and read back.

    The read back must carry the questions in the very order they were sent with the very
    texts (review focus 2 and 3), the direct GET must show the form as it is born —
    ``shares == []`` and ``access`` with both values false — and the edit link of the
    answer must answer 200 for its owner (the route the plan measured with and without
    ``index.php``).
    """
    created = await forms_tools.create(
        alice, title=TITLE, description=DESCRIPTION, questions=EIGHT_QUESTIONS
    )
    assert created["created"] is True
    assert created["shared"] is False
    form_id = int(created["form"]["id"])
    assert created["form"]["title"] == TITLE
    assert created["form"]["question_count"] == 8

    read = (
        await forms_tools.browse(alice, form_id=form_id, submissions=False, limit=50, offset=0)
    )["form"]
    assert read["title"] == TITLE
    assert read["description"] == DESCRIPTION
    assert read["state"] == "open"
    questions = read["questions"]
    assert [question["type"] for question in questions] == [
        spec["type"] for spec in EIGHT_QUESTIONS
    ]
    for question, spec in zip(questions, EIGHT_QUESTIONS, strict=True):
        assert question["text"] == spec["text"], f"text did not survive: {question!r}"
        assert question["name"] == spec.get("name", "")
        assert question["required"] is spec.get("required", False)
        assert question["options"] == spec.get("options", [])
    assert questions[4]["options"] == DROPDOWN_OPTIONS
    assert len(questions[4]["options"]) == 196

    raw = await forms_client.get_form(alice.client, alice.creds, form_id)
    assert raw["shares"] == []
    assert raw["access"] == {"permitAllUsers": False, "showToAllUsers": False}

    edit_url = str(created["edit_url"])
    page = await alice.client.get(
        edit_url, auth=httpx.BasicAuth(alice.creds.user, alice.creds.secret)
    )
    assert page.status_code == 200, f"{edit_url} answered {page.status_code} for its owner"


async def test_the_question_name_comes_back_with_each_answer(
    alice: NcClients, bob: NcClients
) -> None:
    """The technical name of a question travels with every answer, as ``questionName``.

    The plan measured it for issue 61: "vuelve en cada respuesta como questionName; sin
    nombre, la clave no viene". Both halves are asserted here: the raw answer rows of the
    app carry the name of their question, and a row of a question without a name carries no
    such key at all. The tool window keeps the names with its questions, so every answer of
    it joins to the name it was created with.
    """
    created = await forms_tools.create(
        alice, title=f"Question names {RUN}", description="", questions=TWO_MARKED_QUESTIONS
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    expected_names = {
        ids["Indicator value"]: "I.1.2",
        ids["Indicator value two"]: "I.1.3",
        ids["A question without a name"]: "",
    }

    await _open_to_all_accounts(alice, form_id, submit_multiple=False)
    await _submit(
        bob,
        form_id,
        {
            str(ids["Indicator value"]): ["42"],
            str(ids["Indicator value two"]): ["7"],
            str(ids["A question without a name"]): ["an answer"],
        },
    )

    raw = await forms_client.list_submissions(
        alice.client, alice.creds, form_id, limit=10, offset=0
    )
    submissions = raw["submissions"]
    assert len(submissions) == 1
    rows = submissions[0]["answers"]
    assert len(rows) == 3
    for row in rows:
        expected = expected_names[int(row["questionId"])]
        if expected:
            assert row.get("questionName") == expected, f"the name is missing on {row!r}"
        else:
            assert "questionName" not in row, f"an unnamed question brought a name: {row!r}"

    window = await forms_tools.browse(alice, form_id=form_id, submissions=True, limit=10, offset=0)
    names = {int(question["id"]): question["name"] for question in window["questions"]}
    assert names == expected_names
    assert len(window["submissions"]) == 1
    for submission in window["submissions"]:
        # Every answer read together with the name of its question, as a model needs it.
        assert {names[int(key)]: value for key, value in submission["answers"].items()} == {
            "I.1.2": ["42"],
            "I.1.3": ["7"],
            "": ["an answer"],
        }


async def test_submissions_are_paged_newest_first(alice: NcClients, bob: NcClients) -> None:
    """Three answers, ``limit=2``: the two newest in the first page, the oldest in the second.

    The app orders its submissions newest first (``SubmissionMapper::findByForm``), and the
    window of the tool passes ``limit`` and ``offset`` through and counts what is there.
    """
    created = await forms_tools.create(
        alice,
        title=f"Paged submissions {RUN}",
        description="",
        questions=[{"type": "short", "text": "Marker"}],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    marker_id = str(ids["Marker"])
    first, second, third = f"first-{RUN}", f"second-{RUN}", f"third-{RUN}"

    await _open_to_all_accounts(alice, form_id, submit_multiple=True)
    await _submit(bob, form_id, {marker_id: [first]})
    # Whole-second timestamps and a sort without tiebreaker: same second, undefined order.
    await asyncio.sleep(1.1)
    await _submit(bob, form_id, {marker_id: [second]})
    await asyncio.sleep(1.1)
    await _submit(bob, form_id, {marker_id: [third]})

    page = await forms_tools.browse(alice, form_id=form_id, submissions=True, limit=2, offset=0)
    assert page["form_id"] == form_id
    assert page["total"] == 3
    assert page["offset"] == 0
    assert page["next_offset"] == 2
    assert [submission["answers"][marker_id] for submission in page["submissions"]] == [
        [third],
        [second],
    ]

    tail = await forms_tools.browse(alice, form_id=form_id, submissions=True, limit=2, offset=2)
    assert tail["total"] == 3
    assert tail["offset"] == 2
    assert tail["next_offset"] is None
    assert [submission["answers"][marker_id] for submission in tail["submissions"]] == [[first]]


async def test_bob_without_the_results_right_gets_a_permission_error(
    alice: NcClients, bob: NcClients
) -> None:
    """One clean permission error, and the owner reading the same window as positive control.

    The form is alice's alone: no share and no opening, so bob may neither answer nor see
    results (``canSeeResults`` of the app is a submission of one's own or the ``results``
    permission, and bob has neither). The answer is the 403 of the recorded
    ``tests/fixtures/forms_error_403.json``, which the client maps to one ToolError with
    the permission reason. The owner reads the same window first: without that, an error
    from a broken form would pass this test all the same.
    """
    created = await forms_tools.create(
        alice,
        title=f"Only for alice {RUN}",
        description="",
        questions=[{"type": "short", "text": "Secret value"}],
    )
    form_id = int(created["form"]["id"])

    owner_window = await forms_tools.browse(
        alice, form_id=form_id, submissions=True, limit=10, offset=0
    )
    assert owner_window["total"] == 0
    assert owner_window["submissions"] == []

    with pytest.raises(ToolError) as caught:
        await forms_tools.browse(bob, form_id=form_id, submissions=True, limit=10, offset=0)
    assert caught.value.reason == REASON_PERMISSION_DENIED


async def test_a_respondent_sees_only_their_own_submission(
    alice: NcClients, bob: NcClients
) -> None:
    """In a form open to every account, bob reads one submission: his own, and ``total`` 1.

    The opening is done only in the test. Both accounts answer, so "only their own" has
    something to hide: the app filters the window to the respondent's own rows and counts
    only those (``getSubmissions`` without the ``results`` permission), and the connector
    neither adds nor removes anything on the way out.
    """
    created = await forms_tools.create(
        alice,
        title=f"Open to all {RUN}",
        description="",
        questions=[{"type": "short", "text": "Who answers"}],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    marker_id = str(ids["Who answers"])
    alice_marker, bob_marker = f"from-alice-{RUN}", f"from-bob-{RUN}"

    await _open_to_all_accounts(alice, form_id, submit_multiple=False)
    await _submit(alice, form_id, {marker_id: [alice_marker]})
    await _submit(bob, form_id, {marker_id: [bob_marker]})

    window = await forms_tools.browse(bob, form_id=form_id, submissions=True, limit=10, offset=0)
    assert window["total"] == 1
    assert len(window["submissions"]) == 1
    submission = window["submissions"][0]
    assert submission["user"] == bob.creds.user
    assert submission["answers"] == {marker_id: [bob_marker]}


async def test_checkbox_answers_arrive_as_a_list(alice: NcClients, bob: NcClients) -> None:
    """The several rows one checkbox question produces become one list of texts.

    The app stores one answer row per checked option; the tool groups the rows of one
    question into one list in the order received, so a model reads one answer and not two.
    """
    created = await forms_tools.create(
        alice,
        title=f"Checkboxes {RUN}",
        description="",
        questions=[
            {
                "type": "multiple",
                "text": "Activities",
                "options": ["Training, visits", "Credit", "Other"],
            }
        ],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    question_id = ids["Activities"]

    raw = await forms_client.get_form(alice.client, alice.creds, form_id)
    checked = [
        _option_id(raw, question_id, "Training, visits"),
        _option_id(raw, question_id, "Credit"),
    ]

    await _open_to_all_accounts(alice, form_id, submit_multiple=False)
    await _submit(bob, form_id, {str(question_id): [str(value) for value in checked]})

    window = await forms_tools.browse(alice, form_id=form_id, submissions=True, limit=10, offset=0)
    answers = window["submissions"][0]["answers"]
    assert answers == {str(question_id): ["Training, visits", "Credit"]}


async def test_a_share_with_the_results_right_reads_the_window_of_the_owner(
    alice: NcClients, bob: NcClients
) -> None:
    """Share plus the results right: bob's window is field for field the owner's window.

    The parity statement of T-37-33 as an equality of two answers. Only alice submits, so a
    window bob could explain through a submission of his own does not exist here: without
    the ``results`` permission ``canSeeResults`` of the app would be false for him.
    The owner's window is read first and carries the answer, which is the positive control:
    without it two empty windows would be equal as well and prove nothing.
    """
    created = await forms_tools.create(
        alice,
        title=f"Shared with results {RUN}",
        description="",
        questions=[{"type": "short", "text": "Value with results"}],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    marker_id = str(ids["Value with results"])
    marker = f"from-alice-results-{RUN}"

    share_id = await _share_with(alice, form_id, bob.creds.user, permissions=("submit", "results"))
    assert share_id > 0
    await _submit(alice, form_id, {marker_id: [marker]})

    owner_window = await forms_tools.browse(
        alice, form_id=form_id, submissions=True, limit=10, offset=0
    )
    assert owner_window["total"] == 1
    assert owner_window["submissions"][0]["answers"] == {marker_id: [marker]}
    submitter = owner_window["submissions"][0]["user"]
    assert isinstance(submitter, str), "the window names who submitted"
    assert submitter, "the name of the submitter is not empty"

    bob_window = await forms_tools.browse(
        bob, form_id=form_id, submissions=True, limit=10, offset=0
    )
    assert bob_window == owner_window
    assert bob_window["submissions"][0]["answers"] == {marker_id: [marker]}


async def test_a_share_without_the_results_right_reads_the_form_and_not_the_answers(
    alice: NcClients, bob: NcClients
) -> None:
    """Share with ``submit`` only: the form level answers bob, the submissions refuse him.

    bob deliberately does not submit: one submission of his own makes ``canSeeResults`` true
    (``FormsService::canSeeResults``) and the case would measure the wrong thing. Two
    positive controls carry it: the owner's window holds the answer, and bob really reads
    the form level, so the share works and the refusal is about the answers alone.
    """
    created = await forms_tools.create(
        alice,
        title=f"Shared without results {RUN}",
        description="",
        questions=[{"type": "short", "text": "Value without results"}],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    marker_id = str(ids["Value without results"])
    marker = f"from-alice-submit-{RUN}"

    share_id = await _share_with(alice, form_id, bob.creds.user, permissions=("submit",))
    assert share_id > 0
    await _submit(alice, form_id, {marker_id: [marker]})

    owner_window = await forms_tools.browse(
        alice, form_id=form_id, submissions=True, limit=10, offset=0
    )
    assert owner_window["total"] == 1
    assert owner_window["submissions"][0]["answers"] == {marker_id: [marker]}

    shared_form = await forms_tools.browse(
        bob, form_id=form_id, submissions=False, limit=10, offset=0
    )
    assert int(shared_form["form"]["id"]) == form_id

    with pytest.raises(ToolError) as caught:
        await forms_tools.browse(bob, form_id=form_id, submissions=True, limit=10, offset=0)
    assert caught.value.reason == REASON_PERMISSION_DENIED


async def test_an_administrator_without_a_share_reads_neither_the_answers_nor_the_form_in_its_list(
    alice: NcClients, admin_account: NcClients
) -> None:
    """An administrator of the instance is not a reader of a form nobody shared with them.

    The form is alice's alone: no share, not opened to anyone. The administrator asks for
    the submissions and gets the permission refusal, and their own form list does not carry
    the id of that form. Two positive controls: the owner's window holds the answer, and the
    administrator's list answers at all, so the refusal is a decision of Forms and not a
    broken account.
    """
    created = await forms_tools.create(
        alice,
        title=f"Only for alice, admin case {RUN}",
        description="",
        questions=[{"type": "short", "text": "Value for the admin case"}],
    )
    form_id = int(created["form"]["id"])
    ids = await _question_ids(alice, form_id)
    marker_id = str(ids["Value for the admin case"])
    marker = f"from-alice-admin-{RUN}"

    await _submit(alice, form_id, {marker_id: [marker]})
    owner_window = await forms_tools.browse(
        alice, form_id=form_id, submissions=True, limit=10, offset=0
    )
    assert owner_window["total"] == 1
    assert owner_window["submissions"][0]["answers"] == {marker_id: [marker]}

    listed = await forms_tools.browse(
        admin_account, form_id=None, submissions=False, limit=10, offset=0
    )
    assert isinstance(listed["forms"], list)
    assert listed["count"] == len(listed["forms"])
    assert form_id not in [entry["id"] for entry in listed["forms"]]

    with pytest.raises(ToolError) as caught:
        await forms_tools.browse(
            admin_account, form_id=form_id, submissions=True, limit=10, offset=0
        )
    assert caught.value.reason == REASON_PERMISSION_DENIED

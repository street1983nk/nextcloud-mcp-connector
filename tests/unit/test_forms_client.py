"""Unit tests for the Forms client (its reads and its one create), on the requests that were built.

Facts measured against Forms 5.4.5 on Nextcloud 34 that these tests nail down, because none
of them is visible in a parsed answer:

*   the owned list is the route with no ``type`` parameter, the shared list is ``type=shared``;
*   the submissions read sends ``limit`` and ``offset`` and nothing else (no ``query``, no
    ``fileFormat``: the export formats are a different route family);
*   a missing right answers 403 with an OCS envelope and an empty message, and is a permission
    error after exactly one request;
*   an unknown form id answers 404 with an EMPTY body and ``Content-Type: text/html``. There
    is no envelope to parse, and it must be reported as an unknown id, not as the login page.

Four more decide the create, each one a trap in the Forms app itself:

*   ``POST /forms`` creates an EMPTY form and answers its id; the title is set by a PATCH on
    the new form, so two requests happen before the first question exists;
*   ``newOption`` inserts its options one by one and silently skips an insert that fails, so
    fewer options in the answer than were sent is a half-done question and not a success;
*   a PATCH with empty ``keyValuePairs`` answers 403 on the form and 400 on a question, so no
    PATCH of this sequence may carry an empty pair set;
*   ``optionType`` goes out with every options request: without it Forms 5.3.x stored the
    options untyped and did not show them.
"""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from mcp_connector.errors import REASON_PERMISSION_DENIED, REASON_UNKNOWN_ID, ToolError
from mcp_connector.nextcloud.clients import forms as forms_client
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
USER = "alice"
SECRET = "app-password-test"

# The frozen endpoint literal: the Forms API generation is part of the route.
FORMS_URL = f"{BASE}/ocs/v2.php/apps/forms/api/v3/forms"
FORM_ID = 1
FORM_URL = f"{FORMS_URL}/{FORM_ID}"
SUBMISSIONS_URL = f"{FORM_URL}/submissions"

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"

#: The access of a form nobody opened: what a fresh form reads back with (measured, and the
#: value ``tests/fixtures/forms_form.json`` carries).
CLOSED_ACCESS = {"permitAllUsers": False, "showToAllUsers": False}


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def with_data(name: str, data: Any) -> dict[str, Any]:
    """A recorded envelope whose ``ocs.data`` is replaced by a wrong-typed value."""
    payload = fixture(name)
    payload["ocs"]["data"] = data
    return payload


def envelope(data: object, statuscode: int = 200, message: str = "OK") -> dict[str, Any]:
    """An OCS v2 envelope around any payload, as every Forms answer is wrapped."""
    return {
        "ocs": {
            "meta": {
                "status": "ok" if statuscode < 400 else "failure",
                "statuscode": statuscode,
                "message": message,
            },
            "data": data,
        }
    }


@pytest.fixture
def creds() -> Credentials:
    return Credentials(BASE, USER, SECRET)


@pytest.fixture
def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(follow_redirects=False)


def test_the_route_prefix_is_the_v3_forms_collection() -> None:
    assert forms_client.FORMS_PREFIX == "/apps/forms/api/v3/forms"


@pytest.mark.anyio
async def test_list_forms_asks_for_owned_and_for_shared(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    owned = fixture("forms_list_owned.json")
    shared = fixture("forms_list_shared.json")
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(FORMS_URL)
        route.side_effect = [
            httpx.Response(200, json=owned),
            httpx.Response(200, json=shared),
        ]
        owned_forms = await forms_client.list_forms(client, creds, shared=False)
        shared_forms = await forms_client.list_forms(client, creds, shared=True)

    owned_request, shared_request = (call.request for call in route.calls)
    assert "type" not in owned_request.url.params
    assert shared_request.url.params.get("type") == "shared"
    assert owned_request.headers["OCS-APIRequest"] == "true"
    assert owned_forms == owned["ocs"]["data"]
    assert shared_forms == shared["ocs"]["data"]


@pytest.mark.anyio
async def test_get_form_returns_the_form_with_its_questions(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    payload = fixture("forms_form.json")
    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=payload))
        form = await forms_client.get_form(client, creds, FORM_ID)

    assert form == payload["ocs"]["data"]
    assert "questions" in form


@pytest.mark.anyio
async def test_list_submissions_sends_limit_and_offset_and_nothing_else(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    payload = fixture("forms_submissions.json")
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))
        result = await forms_client.list_submissions(client, creds, FORM_ID, limit=25, offset=50)

    params = dict(route.calls.last.request.url.params)
    assert params == {"limit": "25", "offset": "50"}
    assert result == payload["ocs"]["data"]
    assert set(result) >= {"submissions", "questions"}


@pytest.mark.anyio
async def test_a_403_on_submissions_is_a_permission_error_and_makes_one_request(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(SUBMISSIONS_URL).mock(
            return_value=httpx.Response(403, json=fixture("forms_error_403.json"))
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.list_submissions(client, creds, FORM_ID, limit=25, offset=0)

    assert excinfo.value.reason == REASON_PERMISSION_DENIED
    assert route.call_count == 1


@pytest.mark.anyio
async def test_an_unknown_form_id_is_reported_as_unknown(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """404, empty body, ``text/html``: measured. No JSON to read, and not the login page."""
    with respx.mock(assert_all_called=True) as mock:
        mock.get(f"{FORMS_URL}/999999").mock(
            return_value=httpx.Response(404, content=b"", headers={"Content-Type": "text/html"})
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.get_form(client, creds, 999999)

    assert excinfo.value.reason == REASON_UNKNOWN_ID
    assert "login page" not in excinfo.value.message.lower()


@pytest.mark.anyio
async def test_a_list_of_forms_with_a_wrong_shape_is_an_error_not_an_empty_list(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORMS_URL).mock(
            return_value=httpx.Response(200, json=with_data("forms_list_owned.json", {"forms": []}))
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.list_forms(client, creds, shared=False)

    assert "not a list of owned forms" in excinfo.value.message


@pytest.mark.anyio
async def test_a_form_with_a_wrong_shape_is_an_error_not_an_empty_form(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(FORM_URL).mock(
            return_value=httpx.Response(
                200, json=with_data("forms_form.json", ["not", "a", "form"])
            )
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.get_form(client, creds, FORM_ID)

    assert "not a form" in excinfo.value.message


@pytest.mark.anyio
async def test_submissions_with_a_wrong_shape_are_an_error_not_an_empty_window(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.get(SUBMISSIONS_URL).mock(
            return_value=httpx.Response(
                200, json=with_data("forms_submissions.json", ["not", "a", "window"])
            )
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.list_submissions(client, creds, FORM_ID, limit=25, offset=0)

    assert "not a window of submissions" in excinfo.value.message


@pytest.mark.anyio
async def test_create_form_sends_the_documented_sequence(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """One short question with a name and one dropdown of three options, in the fixed order.

    The body of every request is asserted next to the route: the sequence is not only which
    URL is called, but what each call carries (``{type, text}`` on a question, the pairs that
    apply on a PATCH, ``optionType`` on the options).
    """
    short = forms_client.QuestionSpec(
        type="short", text="How old are you?", required=True, options=(), name="Age"
    )
    dropdown = forms_client.QuestionSpec(
        type="dropdown", text="Pick one", required=False, options=("Yes", "No", "Maybe"), name=""
    )
    final = fixture("forms_form.json")
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            side_effect=[
                httpx.Response(
                    201,
                    json=envelope(
                        {"id": 11, "type": "short", "text": "How old are you?", "options": []},
                        statuscode=201,
                    ),
                ),
                httpx.Response(
                    201,
                    json=envelope(
                        {"id": 12, "type": "dropdown", "text": "Pick one", "options": []},
                        statuscode=201,
                    ),
                ),
            ]
        )
        mock.patch(f"{FORM_URL}/questions/11").mock(
            return_value=httpx.Response(200, json=envelope(11))
        )
        mock.post(f"{FORM_URL}/questions/12/options").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    [
                        {"id": 21, "text": "Yes", "optionType": "choice"},
                        {"id": 22, "text": "No", "optionType": "choice"},
                        {"id": 23, "text": "Maybe", "optionType": "choice"},
                    ],
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))
        result = await forms_client.create_form(
            client,
            creds,
            title="Team survey",
            description="For the team",
            questions=[short, dropdown],
        )
        # Collected inside the block: the router rolls its call list back on exit.
        sent = [(call.request.method, str(call.request.url)) for call in mock.calls]
        bodies = [
            json.loads(call.request.content) for call in mock.calls if call.request.method != "GET"
        ]

    assert sent == [
        ("POST", FORMS_URL),
        ("PATCH", FORM_URL),
        ("POST", f"{FORM_URL}/questions"),
        ("PATCH", f"{FORM_URL}/questions/11"),
        ("POST", f"{FORM_URL}/questions"),
        ("POST", f"{FORM_URL}/questions/12/options"),
        ("GET", FORM_URL),
    ]
    assert bodies == [
        {},
        {"keyValuePairs": {"title": "Team survey", "description": "For the team"}},
        {"type": "short", "text": "How old are you?"},
        {"keyValuePairs": {"isRequired": True, "name": "Age"}},
        {"type": "dropdown", "text": "Pick one"},
        {"optionTexts": ["Yes", "No", "Maybe"], "optionType": "choice"},
    ]
    assert result == final["ocs"]["data"]


@pytest.mark.anyio
async def test_every_patch_targets_an_id_this_call_created(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Every PATCH path carries an id that appeared in a POST answer of this same call.

    The three ids below stand in no constant of this file, so an implementation that built a
    path from its own numbers, from a position or from an older call cannot answer with these
    URLs. The question PATCH bodies carry only the keys that apply: both questions are
    required and neither has a name, so no name pair goes out.
    """
    form_id, first_id, second_id = 41, 73, 79
    question = forms_client.QuestionSpec(
        type="short", text="Anything to add?", required=True, options=(), name=""
    )

    def new_question(question_id: int) -> httpx.Response:
        return httpx.Response(
            201,
            json=envelope(
                {"id": question_id, "type": "short", "text": "Anything to add?", "options": []},
                statuscode=201,
            ),
        )

    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201,
                json=envelope({"id": form_id, "title": "", "questions": []}, statuscode=201),
            )
        )
        mock.patch(f"{FORMS_URL}/{form_id}").mock(
            return_value=httpx.Response(200, json=envelope(form_id))
        )
        mock.post(f"{FORMS_URL}/{form_id}/questions").mock(
            side_effect=[new_question(first_id), new_question(second_id)]
        )
        mock.patch(f"{FORMS_URL}/{form_id}/questions/{first_id}").mock(
            return_value=httpx.Response(200, json=envelope(first_id))
        )
        mock.patch(f"{FORMS_URL}/{form_id}/questions/{second_id}").mock(
            return_value=httpx.Response(200, json=envelope(second_id))
        )
        mock.get(f"{FORMS_URL}/{form_id}").mock(
            return_value=httpx.Response(
                200,
                json=envelope(
                    {
                        "id": form_id,
                        "title": "Inventory",
                        "questions": [],
                        "shares": [],
                        "access": CLOSED_ACCESS,
                    }
                ),
            )
        )
        await forms_client.create_form(
            client,
            creds,
            title="Inventory",
            description="What is missing?",
            questions=[question, question],
        )
        # Collected inside the block: the router rolls its call list back on exit.
        patched = [str(call.request.url) for call in mock.calls if call.request.method == "PATCH"]
        question_patches = [
            json.loads(call.request.content)
            for call in mock.calls
            if call.request.method == "PATCH" and "/questions/" in str(call.request.url)
        ]

    assert patched == [
        f"{FORMS_URL}/{form_id}",
        f"{FORMS_URL}/{form_id}/questions/{first_id}",
        f"{FORMS_URL}/{form_id}/questions/{second_id}",
    ]
    assert question_patches == [{"keyValuePairs": {"isRequired": True}}] * 2


@pytest.mark.anyio
async def test_a_dropdown_of_196_options_is_one_options_request_in_order(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """196 options work in ONE request (measured), and they keep the order the caller gave."""
    texts = tuple(f"Option {number}" for number in range(1, 197))
    dropdown = forms_client.QuestionSpec(
        type="dropdown", text="Pick your favourites", required=False, options=texts, name=""
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 12, "type": "dropdown", "text": "Pick your favourites", "options": []},
                    statuscode=201,
                ),
            )
        )
        options_route = mock.post(f"{FORM_URL}/questions/12/options").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    [
                        {"id": number, "text": text, "optionType": "choice"}
                        for number, text in enumerate(texts, start=1)
                    ],
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(
            return_value=httpx.Response(
                200,
                json=envelope(
                    {
                        "id": FORM_ID,
                        "title": "Favourites",
                        "questions": [],
                        "shares": [],
                        "access": CLOSED_ACCESS,
                    }
                ),
            )
        )
        await forms_client.create_form(
            client, creds, title="Favourites", description="", questions=[dropdown]
        )

    assert options_route.call_count == 1
    body = json.loads(options_route.calls.last.request.content)
    assert body == {"optionTexts": list(texts), "optionType": "choice"}


@pytest.mark.anyio
async def test_a_failure_at_question_k_names_the_form_and_stops(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A 500 on the second of three questions: one error naming the form, and then silence."""
    form_id = 41
    questions = [
        forms_client.QuestionSpec(
            type="short", text=f"Question {number}", required=False, options=(), name=""
        )
        for number in (1, 2, 3)
    ]
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": form_id, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(f"{FORMS_URL}/{form_id}").mock(
            return_value=httpx.Response(200, json=envelope(form_id))
        )
        asked = mock.post(f"{FORMS_URL}/{form_id}/questions").mock(
            side_effect=[
                httpx.Response(
                    201,
                    json=envelope(
                        {"id": 71, "type": "short", "text": "Question 1", "options": []},
                        statuscode=201,
                    ),
                ),
                httpx.Response(500, json=envelope([], statuscode=500, message="Internal Error")),
            ]
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=questions
            )
        # Collected inside the block: the router rolls its call list back on exit.
        methods = [call.request.method for call in mock.calls]

    message, hint = excinfo.value.message, excinfo.value.hint
    assert str(form_id) in message
    assert "Team survey" in message
    assert "1 of 3 questions" in message
    assert "Forms app" in hint
    assert "forms_browse" in hint
    assert methods == ["POST", "PATCH", "POST", "POST"]
    assert asked.call_count == 2


@pytest.mark.anyio
async def test_fewer_options_stored_than_sent_is_a_failure(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """newOption skips a failing insert and answers the rest: two of three is a failure.

    The error is the one of a call that stopped half way, not a success and not a summary of
    what happened to be stored.
    """
    form_id = 41
    dropdown = forms_client.QuestionSpec(
        type="dropdown", text="Pick one", required=False, options=("Yes", "No", "Maybe"), name=""
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": form_id, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(f"{FORMS_URL}/{form_id}").mock(
            return_value=httpx.Response(200, json=envelope(form_id))
        )
        mock.post(f"{FORMS_URL}/{form_id}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 71, "type": "dropdown", "text": "Pick one", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.post(f"{FORMS_URL}/{form_id}/questions/71/options").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    [
                        {"id": 21, "text": "Yes", "optionType": "choice"},
                        {"id": 22, "text": "No", "optionType": "choice"},
                    ],
                    statuscode=201,
                ),
            )
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[dropdown]
            )
        # Collected inside the block: the router rolls its call list back on exit.
        methods = [call.request.method for call in mock.calls]

    message, hint = excinfo.value.message, excinfo.value.hint
    assert str(form_id) in message
    assert "Team survey" in message
    assert "0 of 1 questions" in message
    assert "Forms app" in hint
    assert "forms_browse" in hint
    assert methods == ["POST", "PATCH", "POST", "POST"]


@pytest.mark.anyio
async def test_no_patch_is_sent_with_empty_pairs(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """An empty description is not a pair, and a plain question gets no PATCH at all.

    Both PATCHes with empty ``keyValuePairs`` fail in the app itself: 403 on the form, 400 on
    a question. The form PATCH therefore carries the title alone here, and the question with
    neither ``required`` nor ``name`` produces no PATCH.
    """
    plain = forms_client.QuestionSpec(
        type="short", text="Say something", required=False, options=(), name=""
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        patched = mock.patch(FORM_URL).mock(
            return_value=httpx.Response(200, json=envelope(FORM_ID))
        )
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 11, "type": "short", "text": "Say something", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(
            return_value=httpx.Response(
                200,
                json=envelope(
                    {
                        "id": FORM_ID,
                        "title": "Team survey",
                        "questions": [],
                        "shares": [],
                        "access": CLOSED_ACCESS,
                    }
                ),
            )
        )
        await forms_client.create_form(
            client, creds, title="Team survey", description="", questions=[plain]
        )
        # Collected inside the block: the router rolls its call list back on exit.
        methods = [call.request.method for call in mock.calls]
        form_patch_body = json.loads(patched.calls.last.request.content)

    assert methods == ["POST", "PATCH", "POST", "GET"]
    assert form_patch_body == {"keyValuePairs": {"title": "Team survey"}}


@pytest.mark.anyio
async def test_a_timeout_on_the_first_post_says_the_outcome_is_unknown(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A timeout on the first POST is the unknown-outcome error after exactly one attempt.

    The form may or may not exist now, and a second attempt could place a second empty form
    in the account, so the error says the outcome is unknown and points at ``forms_browse``
    before a retry (issue 61). The transport timeout stays reachable as the cause.
    """
    with respx.mock(assert_all_called=True) as mock:
        asked = mock.post(FORMS_URL).mock(side_effect=httpx.ReadTimeout("injected by the test"))
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[]
            )

    assert asked.call_count == 1
    assert "unknown" in excinfo.value.message
    assert "forms_browse" in excinfo.value.hint
    assert isinstance(excinfo.value.__cause__, httpx.ReadTimeout)


@pytest.mark.anyio
async def test_a_403_on_the_first_post_says_the_account_may_not_create_forms(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """The administrator can restrict form creation to groups, and a 403 here is that switch."""
    with respx.mock(assert_all_called=True) as mock:
        asked = mock.post(FORMS_URL).mock(
            return_value=httpx.Response(403, json=fixture("forms_error_403.json"))
        )
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[]
            )

    assert excinfo.value.reason == REASON_PERMISSION_DENIED
    assert "may not create forms" in excinfo.value.message
    assert "administrator" in excinfo.value.hint.lower()
    assert "group" in excinfo.value.hint.lower()
    assert asked.call_count == 1


@pytest.mark.anyio
async def test_a_timeout_at_a_question_names_the_form_and_keeps_its_cause(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A timeout after the first POST is the named midway error, with the timeout as its cause.

    The message contract stays (form id, intended title, stored/total); what the caller's
    traceback gains is the original exception instead of a cut-off chain (issue 61).
    """
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(side_effect=httpx.TimeoutException("timed out"))

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client,
                creds,
                title="Team survey",
                description="",
                questions=[
                    forms_client.QuestionSpec(
                        type="short", text="How old are you?", required=False, options=(), name=""
                    )
                ],
            )

    assert f'form {FORM_ID} ("Team survey")' in excinfo.value.message
    assert "0 of 1" in excinfo.value.message
    assert isinstance(excinfo.value.__cause__, httpx.TimeoutException)


@pytest.mark.anyio
async def test_a_deformed_first_answer_says_the_outcome_is_unknown(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A 201 whose data carries no id is not "nothing left behind": the form may exist.

    The refusal names no form (the answer carried no id to name it by), so it says the
    outcome is unknown and points at ``forms_browse``, because a blind retry could place a
    second empty form in the account (issue 61).
    """
    with respx.mock(assert_all_called=True) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(201, json=envelope({"title": ""}, statuscode=201))
        )

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[]
            )

    assert "unknown" in excinfo.value.message
    assert "forms_browse" in excinfo.value.hint


@pytest.mark.anyio
async def test_a_non_object_member_of_the_added_options_names_the_form_left_behind(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """The created-options list is checked member by member; a junk member names the form."""
    dropdown = forms_client.QuestionSpec(
        type="dropdown", text="Pick one", required=False, options=("Yes", "No"), name=""
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 11, "type": "dropdown", "text": "Pick one", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.post(f"{FORM_URL}/questions/11/options").mock(
            return_value=httpx.Response(
                201, json=envelope([{"id": 21, "text": "Yes"}, "junk"], statuscode=201)
            )
        )

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[dropdown]
            )

    assert f'form {FORM_ID} ("Team survey")' in excinfo.value.message
    assert "0 of 1" in excinfo.value.message
    assert "member that is not an object" in str(excinfo.value.__cause__)


@pytest.mark.anyio
async def test_a_read_back_without_its_id_names_the_form_left_behind(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """The read back is validated field by field before the call answers created (issue 61)."""
    final = fixture("forms_form.json")
    del final["ocs"]["data"]["id"]
    short = forms_client.QuestionSpec(
        type="short", text="How old are you?", required=False, options=(), name=""
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 11, "type": "short", "text": "How old are you?", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[short]
            )

    assert f'form {FORM_ID} ("Team survey")' in excinfo.value.message
    assert "1 of 1" in excinfo.value.message


@pytest.mark.anyio
async def test_a_read_back_with_shares_names_the_form_left_behind(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A read back that already carries shares is not the form this call just made."""
    final = fixture("forms_form.json")
    final["ocs"]["data"]["shares"] = [{"shareType": 7, "shareWith": "bob"}]
    short = forms_client.QuestionSpec(
        type="short", text="How old are you?", required=False, options=(), name=""
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 11, "type": "short", "text": "How old are you?", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[short]
            )

    assert f'form {FORM_ID} ("Team survey")' in excinfo.value.message


async def _first_post_error(
    client: httpx.AsyncClient, creds: Credentials, answer: httpx.Response
) -> tuple[ToolError, list[str]]:
    """Run a create whose first POST gets ``answer``; return the error and the methods sent."""
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(return_value=answer)
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[]
            )
        # Collected inside the block: the router rolls its call list back on exit.
        methods = [call.request.method for call in mock.calls]
    return excinfo.value, methods


def _is_outcome_unknown(error: ToolError) -> bool:
    return "outcome is unknown" in error.message and "forms_browse" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize("status", [500, 502, 503, 504, 507])
async def test_a_server_error_on_the_first_post_says_the_outcome_is_unknown(
    client: httpx.AsyncClient, creds: Credentials, status: int
) -> None:
    """A 5xx on the first POST does not prove the empty form was not inserted (issue 61).

    The shared mapping answers "Retry later" for a 5xx and "then try again" for a 507, and
    that retry is exactly what can place a second empty form in the account. 507 is part of
    the set: Forms documents no 507 for ``POST /forms``, so one there comes from a layer
    around the app and says nothing about the row.
    """
    answer = httpx.Response(
        status, json=envelope([], statuscode=status, message="Internal Server Error")
    )
    error, methods = await _first_post_error(client, creds, answer)

    assert _is_outcome_unknown(error), error.message
    for text in (error.message, error.hint):
        assert "Retry later" not in text
        assert "try again" not in text
    assert methods == ["POST"]


@pytest.mark.anyio
async def test_a_server_error_with_an_empty_html_body_on_the_first_post_is_unknown(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """A proxy's 502 with an empty HTML body is the same unknown outcome, not a login page."""
    answer = httpx.Response(502, content=b"", headers={"Content-Type": "text/html"})
    error, methods = await _first_post_error(client, creds, answer)

    assert _is_outcome_unknown(error), error.message
    assert methods == ["POST"]


@pytest.mark.anyio
async def test_a_200_carrying_an_ocs_status_500_on_the_first_post_is_unknown(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """An OCS envelope can carry the server error behind HTTP 200 (OCS v1 style)."""
    answer = httpx.Response(200, json=envelope([], statuscode=500, message="Internal Error"))
    error, methods = await _first_post_error(client, creds, answer)

    assert _is_outcome_unknown(error), error.message
    assert "Retry later" not in error.hint
    assert methods == ["POST"]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "expected"),
    [(400, "invalid"), (401, "app password"), (429, "rate limiting")],
)
async def test_a_client_error_on_the_first_post_keeps_its_own_answer(
    client: httpx.AsyncClient, creds: Credentials, status: int, expected: str
) -> None:
    """Regression guard: only the server side is an unknown outcome, 4xx keep their wording."""
    answer = httpx.Response(status, json=envelope([], statuscode=status, message=""))
    error, methods = await _first_post_error(client, creds, answer)

    assert not _is_outcome_unknown(error)
    assert expected in error.message
    assert methods == ["POST"]


@pytest.mark.anyio
@pytest.mark.parametrize("created_id", [True, 0, -1])
async def test_a_first_post_with_a_bool_or_non_positive_id_says_the_outcome_is_unknown(
    client: httpx.AsyncClient, creds: Credentials, created_id: object
) -> None:
    """``True`` is an int in Python and Forms ids start at 1: neither names a new form.

    No PATCH may go out to ``/forms/True`` or ``/forms/0``: those paths do not come from an
    id this call created.
    """
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": created_id, "title": ""}, statuscode=201)
            )
        )
        mock.route().mock(return_value=httpx.Response(500, json=envelope([], statuscode=500)))
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[]
            )
        methods = [call.request.method for call in mock.calls]

    assert _is_outcome_unknown(excinfo.value), excinfo.value.message
    assert methods == ["POST"]


@pytest.mark.anyio
@pytest.mark.parametrize("question_id", [False, 0])
async def test_a_question_post_with_a_bool_or_zero_id_names_the_form_left_behind(
    client: httpx.AsyncClient, creds: Credentials, question_id: object
) -> None:
    """A question answered with id ``False`` or ``0`` is not a question this call created."""
    question = forms_client.QuestionSpec(
        type="short", text="How old are you?", required=True, options=(), name="Age"
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": question_id, "type": "short", "text": "How old are you?"},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        mock.route().mock(return_value=httpx.Response(200, json=envelope(0)))
        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[question]
            )
        sent = [(call.request.method, str(call.request.url)) for call in mock.calls]

    assert f'form {FORM_ID} ("Team survey") stopped with 0 of 1 questions' in excinfo.value.message
    assert sent == [
        ("POST", FORMS_URL),
        ("PATCH", FORM_URL),
        ("POST", f"{FORM_URL}/questions"),
    ]


#: Keys the one PATCH must never carry, with the path kind they would be sent on. Forms lets
#: a form PATCH change ``access`` and hand the form over by ``ownerId`` (API v3 doc); the
#: agreed contract is that this server only names, describes and marks what it just made.
_FOREIGN_PATCHES = {
    "form ownerId": ("form", {"ownerId": "bob"}),
    "form access": ("form", {"access": {"permitAllUsers": True, "showToAllUsers": True}}),
    "form title beside ownerId": ("form", {"title": "x", "ownerId": "bob"}),
    "question text": ("question", {"text": "x"}),
    "question isRequired beside order": ("question", {"isRequired": True, "order": 1}),
    "form empty pairs": ("form", {}),
    "question empty pairs": ("question", {}),
}


@pytest.mark.anyio
@pytest.mark.parametrize("case", sorted(_FOREIGN_PATCHES))
async def test_the_patch_helper_refuses_keys_outside_its_allow_list(
    client: httpx.AsyncClient, creds: Credentials, case: str
) -> None:
    """The helper itself refuses, before any request: not only its one caller is careful."""
    kind, pairs = _FOREIGN_PATCHES[case]
    if kind == "form":
        path, allowed = f"/apps/forms/api/v3/forms/{FORM_ID}", "FORM_PATCH_KEYS"
    else:
        path, allowed = f"/apps/forms/api/v3/forms/{FORM_ID}/questions/11", "QUESTION_PATCH_KEYS"
    keys = getattr(forms_client, allowed, None)
    assert isinstance(keys, frozenset), f"forms_client.{allowed} is missing"
    with respx.mock(assert_all_called=False) as mock:
        mock.route().mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        with pytest.raises(ToolError):
            await forms_client._patch_created(  # pyright: ignore[reportPrivateUsage]
                client, creds, path, pairs, allowed=keys
            )
        sent = len(mock.calls)

    assert sent == 0


#: Read-back variants of the measured fixture whose access is not the closed one.
_OPEN_OR_BROKEN_ACCESS: dict[str, object] = {
    "access missing": ...,
    "access None": None,
    "access a list": [False, False],
    "permitAllUsers True": {"permitAllUsers": True, "showToAllUsers": False},
    "showToAllUsers True": {"permitAllUsers": False, "showToAllUsers": True},
    "permitAllUsers missing": {"showToAllUsers": False},
    "permitAllUsers 0": {"permitAllUsers": 0, "showToAllUsers": False},
}


@pytest.mark.anyio
@pytest.mark.parametrize("case", sorted(_OPEN_OR_BROKEN_ACCESS))
async def test_a_read_back_without_closed_access_names_the_form_left_behind(
    client: httpx.AsyncClient, creds: Credentials, case: str
) -> None:
    """A fresh form is open to nobody; a read back saying otherwise is not success (issue 61)."""
    final = fixture("forms_form.json")
    value = _OPEN_OR_BROKEN_ACCESS[case]
    if value is ...:
        del final["ocs"]["data"]["access"]
    else:
        final["ocs"]["data"]["access"] = value
    short = forms_client.QuestionSpec(
        type="short", text="How old are you?", required=False, options=(), name=""
    )
    with respx.mock(assert_all_called=False) as mock:
        mock.post(FORMS_URL).mock(
            return_value=httpx.Response(
                201, json=envelope({"id": FORM_ID, "title": "", "questions": []}, statuscode=201)
            )
        )
        mock.patch(FORM_URL).mock(return_value=httpx.Response(200, json=envelope(FORM_ID)))
        mock.post(f"{FORM_URL}/questions").mock(
            return_value=httpx.Response(
                201,
                json=envelope(
                    {"id": 11, "type": "short", "text": "How old are you?", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_client.create_form(
                client, creds, title="Team survey", description="", questions=[short]
            )

    assert f'form {FORM_ID} ("Team survey") stopped with 1 of 1' in excinfo.value.message
    assert "access" in str(excinfo.value.__cause__)

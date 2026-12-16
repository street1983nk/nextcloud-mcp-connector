"""Unit tests for the two Forms tools: the three browse levels and the one create.

The content traps of this phase are pinned here, because none of them is visible in a
happy path of the client alone:

*   the owned and the shared list are merged by id without duplicates (an id in both lists
    counts as owned), and the merged list is sorted by ``lastUpdated`` descending;
*   several answer rows of one question (checkboxes) become one list under that question id,
    an answer to a deleted question stays under its own id, and neither of them raises;
*   a submission keeps the display name Forms sent it with, even an anonymous one; the user
    id is only the fallback when that name is missing;
*   ``total`` is ``filteredSubmissionsCount`` and ``next_offset`` is null on the last page;
*   every create refusal happens before the first request of the creation (the capabilities
    check is not a request of the creation), and every question refusal names its position;
*   the texts of a create reach the client unchanged: Arabic, commas, quotes and line breaks
    arrive exactly as given.

The answer keys of the plan are pinned by full equality where the plan lists them.
"""

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
import respx

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients, capabilities
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import forms as forms_tools

BASE = "http://nc.test"
USER = "alice"
SECRET = "app-password-test"

CAPABILITIES_URL = f"{BASE}/ocs/v2.php/cloud/capabilities"

# The frozen endpoint literal: the Forms API generation is part of the route.
FORMS_URL = f"{BASE}/ocs/v2.php/apps/forms/api/v3/forms"
FORM_ID = 1
FORM_URL = f"{FORMS_URL}/{FORM_ID}"
SUBMISSIONS_URL = f"{FORM_URL}/submissions"

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"

#: The ``forms`` section as Forms 5.4.5 answers it. The presence of a non-empty section is
#: the detection, exactly as for Notes and Deck.
FORMS_INSTALLED = {"version": "5.4.5", "apiVersions": ["v3"]}

#: One valid question, for the refusals that are about the title or the number of questions.
ONE_QUESTION: list[dict[str, Any]] = [{"type": "short", "text": "Indicator value"}]


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def envelope(data: Any, statuscode: int = 200, message: str = "OK") -> dict[str, Any]:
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


@pytest.fixture(autouse=True)
def _empty_cache() -> None:
    capabilities.clear_cache()


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, USER, SECRET),
    )


def mock_capabilities(mock: respx.MockRouter) -> respx.Route:
    return mock.get(CAPABILITIES_URL).mock(
        return_value=httpx.Response(
            200, json=envelope({"capabilities": {"forms": FORMS_INSTALLED}})
        )
    )


def forms_route(mock: respx.MockRouter) -> respx.Route:
    """A catch-all over the whole Forms API, to assert that nothing was requested."""
    return mock.route(url__startswith=FORMS_URL)


@pytest.mark.anyio
async def test_browse_without_arguments_merges_owned_and_shared_once(clients: NcClients) -> None:
    """One list, one entry per id, the owned record of a tie, newest change first.

    Both recorded answers carry form 1 (the shared one with a later ``lastUpdated``), so a
    merge that keeps the wrong record or answers the id twice turns this test red on the
    ``permissions``: the owned record carries five of them, the shared one two. The full
    equality pins the exact keys of one entry and of the list answer, the word for state 0
    and the ``null`` of ``expires`` 0.
    """
    owned = fixture("forms_list_owned.json")
    shared = fixture("forms_list_shared.json")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        listing = mock.get(FORMS_URL)
        listing.side_effect = [
            httpx.Response(200, json=owned),
            httpx.Response(200, json=shared),
        ]
        answer = await forms_tools.browse(
            clients, form_id=None, submissions=False, limit=25, offset=0
        )

    assert answer == {
        "forms": [
            {
                "id": 1,
                "title": "استبيان التعاونيات",
                "owned": True,
                "permissions": ["edit", "embed", "results", "results_delete", "submit"],
                "state": "open",
                "expires": None,
            }
        ],
        "count": 1,
    }
    assert len(listing.calls) == 2, "both lists are read; the merge is done here"


@pytest.mark.anyio
async def test_the_form_list_is_sorted_by_the_newest_change_first(clients: NcClients) -> None:
    """``lastUpdated`` descending over the merged list, whatever list each form came from."""
    owned = envelope(
        [
            {"id": 2, "title": "Old", "lastUpdated": 100, "state": 0, "expires": 0},
            {"id": 3, "title": "New", "lastUpdated": 300, "state": 1, "expires": 1893456000},
        ]
    )
    shared = envelope([{"id": 4, "title": "Shared", "lastUpdated": 200, "state": 2, "expires": 0}])
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORMS_URL).side_effect = [
            httpx.Response(200, json=owned),
            httpx.Response(200, json=shared),
        ]
        answer = await forms_tools.browse(
            clients, form_id=None, submissions=False, limit=25, offset=0
        )

    assert [entry["id"] for entry in answer["forms"]] == [3, 4, 2]
    assert [entry["owned"] for entry in answer["forms"]] == [True, False, True]
    assert [entry["state"] for entry in answer["forms"]] == ["closed", "archived", "open"]
    assert answer["forms"][0]["expires"] == "2030-01-01T00:00:00+00:00"


@pytest.mark.anyio
async def test_an_unknown_state_is_its_own_string_and_a_missing_one_is_null(
    clients: NcClients,
) -> None:
    """State 7 answers as "7" (the unknown-integer rule) and a missing state as ``null``.

    A missing state used to answer the string "None", which is outside the
    ``open|closed|archived`` contract of the answer keys.
    """
    owned = envelope(
        [
            {"id": 5, "title": "Odd", "lastUpdated": 10, "state": 7, "expires": 0},
            {"id": 6, "title": "Bare", "lastUpdated": 5, "expires": 0},
        ]
    )
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORMS_URL).side_effect = [
            httpx.Response(200, json=owned),
            httpx.Response(200, json=envelope([])),
        ]
        answer = await forms_tools.browse(
            clients, form_id=None, submissions=False, limit=25, offset=0
        )

    assert [entry["state"] for entry in answer["forms"]] == ["7", None]


@pytest.mark.anyio
async def test_the_form_projects_its_questions_with_their_options(clients: NcClients) -> None:
    """The form level: the exact keys of the plan, questions and options in their order.

    The payload is shuffled on purpose: the projection sorts both levels by ``order``, and a
    fixture already in order would pass under an implementation that keeps the array
    sequence. ``name`` answers "" when the app carries none.
    """
    payload = fixture("forms_form.json")
    data = payload["ocs"]["data"]
    data["questions"] = list(reversed(data["questions"]))
    for question in data["questions"]:
        question["options"] = list(reversed(question["options"]))
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=payload))
        answer = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=False, limit=25, offset=0
        )

    form = answer["form"]
    assert set(answer) == {"form"}
    assert set(form) == {
        "id",
        "title",
        "description",
        "state",
        "permissions",
        "submission_count",
        "anonymous",
        "questions",
    }
    assert form["id"] == 1
    assert form["title"] == "استبيان التعاونيات"
    assert form["description"] == 'Probe, "quoted", line\nbreak'
    assert form["state"] == "open"
    assert form["permissions"] == ["edit", "embed", "results", "results_delete", "submit"]
    assert form["submission_count"] == 0
    assert form["anonymous"] is False

    questions = form["questions"]
    assert [question["id"] for question in questions] == [1, 2, 3, 4, 5, 6, 7, 8]
    first, dropdown, multiple = questions[0], questions[1], questions[2]
    assert set(first) == {"id", "type", "text", "name", "required", "options"}
    assert first == {
        "id": 1,
        "type": "short",
        "text": "Indicator value",
        "name": "I.1.2",
        "required": True,
        "options": [],
    }
    assert dropdown["options"] == [f"Coop {n}" for n in range(1, 197)]
    assert multiple["options"] == ["Training, visits", "Credit", "Other"]
    assert questions[3]["name"] == ""
    assert questions[3]["required"] is False


@pytest.mark.anyio
async def test_a_form_without_its_questions_list_is_an_error(clients: NcClients) -> None:
    """The form level raises when the questions list is missing, instead of answering []."""
    payload = fixture("forms_form.json")
    del payload["ocs"]["data"]["questions"]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(
                clients, form_id=FORM_ID, submissions=False, limit=25, offset=0
            )

    assert "list of questions" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_submissions_without_a_form_id_is_refused_before_any_request(
    clients: NcClients,
) -> None:
    """The one refusal that stands before the capabilities check: no request at all."""
    with respx.mock(assert_all_called=False) as mock:
        caps = mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=None, submissions=True, limit=25, offset=0)

    assert caps.call_count == 0, "the refusal happens before any request at all"
    assert calls.call_count == 0
    assert "form" in excinfo.value.message.lower()
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_submissions_group_several_answers_of_one_question(clients: NcClients) -> None:
    """Two rows of one checkbox question are one list of two texts, in the order received.

    The full equality of the first submission pins the exact keys of a submission row and
    the string form of the question id keys; the literal pins the ISO 8601 UTC format of
    ``submitted`` (timestamp 1795968725 of the recorded answer).
    """
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(
            return_value=httpx.Response(200, json=fixture("forms_submissions.json"))
        )
        answer = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=0
        )

    assert set(answer) == {
        "form_id",
        "total",
        "offset",
        "next_offset",
        "questions",
        "submissions",
    }
    assert set(answer["questions"][0]) == {"id", "text", "name"}
    first = answer["submissions"][0]
    assert first == {
        "id": 1,
        "submitted": "2026-11-29T16:12:05+00:00",
        "user": "bob",
        "answers": {"1": ["42"], "2": ["Coop 196"], "3": ["Training, visits", "Credit"]},
    }
    assert answer["submissions"][1]["answers"] == {"1": ["7"], "2": ["Coop 196"]}


@pytest.mark.anyio
async def test_an_anonymous_submission_keeps_the_name_forms_gives_it(clients: NcClients) -> None:
    """The display name is Forms' answer and is kept as it is; the user id is the fallback.

    The anonymous row carries a display name of its own next to a user id that says something
    else, so an implementation that prefers the user id answers the wrong name here. The
    second row drops the display name and is where the fallback is pinned.
    """
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["submissions"][0]["userDisplayName"] = "Anonymous user"
    payload["ocs"]["data"]["submissions"][0]["userId"] = "user123"
    del payload["ocs"]["data"]["submissions"][1]["userDisplayName"]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))
        answer = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=0
        )

    assert answer["submissions"][0]["user"] == "Anonymous user"
    assert answer["submissions"][1]["user"] == "alice"


@pytest.mark.anyio
async def test_an_answer_to_a_deleted_question_does_not_break_the_page(
    clients: NcClients,
) -> None:
    """An answer whose question is gone stays under its own id; the page is answered anyway."""
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["submissions"][0]["answers"].append(
        {"id": 99, "submissionId": 1, "fileId": None, "questionId": 99, "text": "Ghost answer"}
    )
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))
        answer = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=0
        )

    first = answer["submissions"][0]
    assert first["answers"]["99"] == ["Ghost answer"]
    assert [question["id"] for question in answer["questions"]] == [1, 2, 3, 4, 5, 6, 7, 8]
    assert len(answer["submissions"]) == 2


@pytest.mark.anyio
async def test_next_offset_is_null_on_the_last_page(clients: NcClients) -> None:
    """``total`` is ``filteredSubmissionsCount``, and the cursor is null at the last page.

    The same recorded answer twice, with the counted total raised the second time: the first
    page reaches the total and answers ``null``, the second one is below it and hands the
    offset after the page out.
    """
    full = fixture("forms_submissions.json")
    more = fixture("forms_submissions.json")
    more["ocs"]["data"]["filteredSubmissionsCount"] = 5
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).side_effect = [
            httpx.Response(200, json=full),
            httpx.Response(200, json=more),
        ]
        last = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=0
        )
        continued = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=2
        )

    assert last["total"] == 2
    assert last["offset"] == 0
    assert last["next_offset"] is None
    assert continued["total"] == 5
    assert continued["offset"] == 2
    assert continued["next_offset"] == 4


@pytest.mark.anyio
async def test_an_empty_page_answers_null_instead_of_the_same_offset(clients: NcClients) -> None:
    """An empty page hands out no cursor: ``next_offset`` would repeat the same window.

    The answer is inconsistent (no rows while the counted total is above the offset), and
    the safe reading of it is "no next window" rather than "ask for this one again".
    """
    empty = fixture("forms_submissions.json")
    empty["ocs"]["data"]["submissions"] = []
    empty["ocs"]["data"]["filteredSubmissionsCount"] = 5
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=empty))
        answer = await forms_tools.browse(
            clients, form_id=FORM_ID, submissions=True, limit=25, offset=2
        )

    assert answer["total"] == 5
    assert answer["next_offset"] is None


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        ("filteredSubmissionsCount", "filteredSubmissionsCount"),
        ("submissions", "list of submissions"),
        ("questions", "list of questions"),
    ],
)
@pytest.mark.anyio
async def test_a_submissions_window_with_a_missing_field_is_an_error(
    clients: NcClients, key: str, expected: str
) -> None:
    """A window without one of its three keys is a shape error, not a zero and two empty lists.

    Answering ``total`` 0 from a missing key would tell the model "no more pages" while the
    submissions of the page are still listed: the silent-empty pattern this family refuses,
    the same rule the client applies to the envelope around it.
    """
    payload = fixture("forms_submissions.json")
    del payload["ocs"]["data"][key]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=FORM_ID, submissions=True, limit=25, offset=0)

    assert expected in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.parametrize(
    ("title", "questions", "expected"),
    [
        ("", ONE_QUESTION, "title"),
        ("x" * 257, ONE_QUESTION, "title"),
        ("T", [], "questions"),
        ("T", [{"type": "short", "text": f"Q {n}"} for n in range(51)], "questions"),
        ("T", [{"type": "rating", "text": "Q"}], "Question 1"),
        ("T", [{"type": "dropdown", "text": "Q"}], "Question 1"),
        ("T", [{"type": "short", "text": "Q", "options": ["a"]}], "Question 1"),
        ("T", [{"type": "multiple", "text": "Q", "options": [""]}], "Question 1"),
        ("T", [{"type": "multiple", "text": "Q", "options": ["x" * 1025]}], "Question 1"),
        ("T", [{"type": "multiple", "text": "Q", "options": ["x"] * 501}], "Question 1"),
        (
            "T",
            [
                {"type": "short", "text": "Q1", "name": "dup"},
                {"type": "short", "text": "Q2", "name": "dup"},
            ],
            "Question 2",
        ),
    ],
    ids=[
        "empty title",
        "257 character title",
        "no questions",
        "51 questions",
        "type outside the eight",
        "dropdown without options",
        "short with options",
        "empty option",
        "1025 character option",
        "501 options",
        "two questions with the same name",
    ],
)
@pytest.mark.anyio
async def test_create_validates_before_the_first_request(
    clients: NcClients, title: str, questions: list[dict[str, Any]], expected: str
) -> None:
    """Every refusal of the create is raised before the first request of the creation.

    The capabilities check is not a request of the creation: it stands first and may answer.
    What is held at zero here is everything below the Forms API, and each refusal carries a
    message that names its place (the offending question with its 1-based position) and a
    hint that says what is allowed.
    """
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(clients, title=title, description="", questions=questions)

    assert calls.call_count == 0, "nothing may reach the Forms API before the input is valid"
    assert expected in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_arabic_and_punctuation_reach_the_client_unchanged(clients: NcClients) -> None:
    """Arabic, a comma, quotes and a line break arrive at the client exactly as given.

    Nothing is normalised, escaped or trimmed on the way, and that is only visible in the
    bodies of the requests, so the bodies are asserted instead of the answer.
    """
    title = "استبيان التعاونيات"
    text = "أنشطة التعاون"
    option = 'Training, visits "quoted"\nsecond line'
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "multiple", "text": text, "options": []}, statuscode=201
                ),
            )
        )
        mock.post(f"{FORM_URL}/questions/11/options").mock(
            return_value=httpx.Response(
                201,
                json=envelope([{"id": 21, "text": option, "optionType": "choice"}], statuscode=201),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        await forms_tools.create(
            clients,
            title=title,
            description='Probe, "quoted", line\nbreak',
            questions=[{"type": "multiple", "text": text, "options": [option]}],
        )
        # Collected inside the block: the router rolls its call list back on exit.
        bodies = [
            json.loads(call.request.content) for call in mock.calls if call.request.method != "GET"
        ]

    assert bodies == [
        {},
        {"keyValuePairs": {"title": title, "description": 'Probe, "quoted", line\nbreak'}},
        {"type": "multiple", "text": text},
        {"optionTexts": [option], "optionType": "choice"},
    ]


@pytest.mark.anyio
async def test_a_long_technical_name_reaches_the_client_unchanged(clients: NcClients) -> None:
    """A question name of 300 characters is accepted and goes out exactly as given.

    Measured on Forms 5.4.5 (Task 6, .local/mediciones_t6.txt): a technical name PATCHed
    with 255, 256, 512, 1024, 65,536 and 131,072 characters answered 200 at every size and
    read back stored whole, so the column has no practical length limit; this tool caps the
    name at 1024 characters (issue 61), well above this one.
    """
    name = "n" * 300
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.patch(f"{FORM_URL}/questions/11").mock(
            return_value=httpx.Response(200, json=envelope(11))
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        await forms_tools.create(
            clients,
            title="Team survey",
            description="",
            questions=[{"type": "short", "text": "Indicator value", "name": name}],
        )
        # Collected inside the block: the router rolls its call list back on exit.
        bodies = [
            json.loads(call.request.content) for call in mock.calls if call.request.method != "GET"
        ]

    assert bodies == [
        {},
        {"keyValuePairs": {"title": "Team survey"}},
        {"type": "short", "text": "Indicator value"},
        {"keyValuePairs": {"name": name}},
    ]


@pytest.mark.anyio
async def test_an_out_of_range_timestamp_is_answered_as_null(clients: NcClients) -> None:
    """One absurd timestamp does not take the list with it: the field answers ``null``.

    ``datetime.fromtimestamp`` raises OverflowError, OSError or ValueError outside the
    platform range (10**30 reproduces it), and a list projection has to survive it.
    """
    owned = envelope(
        [{"id": 7, "title": "Absurd", "lastUpdated": 10**30, "expires": 10**30, "state": 0}]
    )
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORMS_URL).side_effect = [
            httpx.Response(200, json=owned),
            httpx.Response(200, json=envelope([])),
        ]
        answer = await forms_tools.browse(
            clients, form_id=None, submissions=False, limit=25, offset=0
        )

    assert answer["count"] == 1
    assert answer["forms"][0]["expires"] is None


@pytest.mark.anyio
async def test_a_form_list_with_a_non_object_row_is_an_error(clients: NcClients) -> None:
    """A row that is not an object is a deformed member and raises; nothing is dropped."""
    owned = envelope([{"id": 1, "title": "A", "lastUpdated": 1, "state": 0, "expires": 0}, "junk"])
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORMS_URL).mock(return_value=httpx.Response(200, json=owned))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=None, submissions=False, limit=25, offset=0)

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_form_list_with_a_row_without_an_id_is_an_error(clients: NcClients) -> None:
    """An id-less row is a deformed member: two of them may not collapse onto one entry."""
    owned = envelope([{"title": "No id", "lastUpdated": 1, "state": 0, "expires": 0}])
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORMS_URL).mock(return_value=httpx.Response(200, json=owned))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=None, submissions=False, limit=25, offset=0)

    assert "without a usable id" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_form_with_a_non_object_question_is_an_error(clients: NcClients) -> None:
    """The question list of a form is checked member by member."""
    payload = fixture("forms_form.json")
    payload["ocs"]["data"]["questions"].append("junk")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(
                clients, form_id=FORM_ID, submissions=False, limit=25, offset=0
            )

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_question_with_a_non_object_option_is_an_error(clients: NcClients) -> None:
    """The option list of a question is checked member by member."""
    payload = fixture("forms_form.json")
    payload["ocs"]["data"]["questions"][2]["options"].append("junk")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(
                clients, form_id=FORM_ID, submissions=False, limit=25, offset=0
            )

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_submissions_window_with_a_non_object_row_is_an_error(clients: NcClients) -> None:
    """A submission row that is not an object is a deformed member."""
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["submissions"].append("junk")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=FORM_ID, submissions=True, limit=25, offset=0)

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_submissions_window_with_a_non_object_question_is_an_error(
    clients: NcClients,
) -> None:
    """The question list of a submissions window is checked member by member."""
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["questions"].append("junk")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=FORM_ID, submissions=True, limit=25, offset=0)

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_the_title_upper_bound_counts_the_raw_string(clients: NcClients) -> None:
    """256 characters plus a trailing space is too long; 256 clean characters pass.

    The title reaches Forms unchanged, so the upper bound counts the raw string: the strip
    only decides whether the title is blank (the plan amendment of the final review).
    """
    clean = "t" * 256
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(
                clients, title=clean + " ", description="", questions=ONE_QUESTION
            )

    assert calls.call_count == 0
    assert "maximum" in excinfo.value.message

    # The first block warmed the capabilities cache; the second one may not skip its request.
    capabilities.clear_cache()
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        answer = await forms_tools.create(
            clients, title=clean, description="", questions=ONE_QUESTION
        )

    assert answer["created"] is True


@pytest.mark.anyio
async def test_a_submission_with_a_non_object_answer_row_is_an_error(clients: NcClients) -> None:
    """The answer rows of a submission are checked member by member; a junk row raises.

    The exact pattern :func:`_members` declares forbidden: one deformed row is named
    instead of disappearing from the answer (issue 61).
    """
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["submissions"][0]["answers"].append("junk")
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=FORM_ID, submissions=True, limit=25, offset=0)

    assert "member that is not an object" in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_the_question_text_upper_bound_counts_the_raw_string(clients: NcClients) -> None:
    """2048 characters plus a trailing space is too long; 2048 clean characters pass.

    The same rule as the title: the question text reaches Forms unchanged, so the upper
    bound counts the raw string and the strip only decides whether it is blank.
    """
    clean = "q" * 2048
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(
                clients,
                title="Team survey",
                description="",
                questions=[{"type": "short", "text": clean + " "}],
            )

    assert calls.call_count == 0
    assert "maximum" in excinfo.value.message

    # The first block warmed the capabilities cache; the second one may not skip its request.
    capabilities.clear_cache()
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": clean, "options": []}, statuscode=201
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        answer = await forms_tools.create(
            clients,
            title="Team survey",
            description="",
            questions=[{"type": "short", "text": clean}],
        )

    assert answer["created"] is True


@pytest.mark.anyio
async def test_create_reports_the_form_as_unshared_with_its_edit_url(clients: NcClients) -> None:
    """The exact answer keys of the create, with the edit link built from the base URL.

    ``question_count`` is the number of questions in the form the final GET read back, and
    the ``next`` sentence is the plan's, word for word.
    """
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        answer = await forms_tools.create(
            clients,
            title="استبيان التعاونيات",
            description="",
            questions=[{"type": "short", "text": "Indicator value"}],
        )

    assert answer == {
        "created": True,
        "form": {"id": 1, "title": "استبيان التعاونيات", "question_count": 8},
        "edit_url": f"{BASE}/index.php/apps/forms/cWPRZkqNBMHjEN7q/edit",
        "shared": False,
        "next": "The user reviews and publishes the form in Nextcloud Forms.",
    }


@pytest.mark.anyio
async def test_a_deformed_read_back_of_a_create_names_the_form_left_behind(
    clients: NcClients,
) -> None:
    """A final GET without the questions list raises the midway error, not a nameless shape one.

    The form exists by then (POST, PATCH and the questions all landed), so an error that
    names no form invites a retry and a second form. The error is the one the create's
    guarded block raises for every failure after the first POST: the form id, the intended
    title, how many questions are stored completely, and the way out (the Forms app to
    finish or remove the form, forms_browse to look at it).
    """
    title = "Team survey"
    final = fixture("forms_form.json")
    del final["ocs"]["data"]["questions"]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(clients, title=title, description="", questions=ONE_QUESTION)

    assert f'form {FORM_ID} ("{title}")' in excinfo.value.message
    assert "1 of 1" in excinfo.value.message
    assert "Forms app" in excinfo.value.hint
    assert "forms_browse" in excinfo.value.hint


@pytest.mark.anyio
async def test_a_created_form_without_a_hash_is_named_by_id_and_title(clients: NcClients) -> None:
    """The no-hash refusal names the form it leaves behind: its id and its intended title.

    The form exists by then (POST, PATCH and the questions all landed), so the message
    follows the midway rule of the client and names what was created.
    """
    title = "Team survey"
    final = fixture("forms_form.json")
    del final["ocs"]["data"]["hash"]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(clients, title=title, description="", questions=ONE_QUESTION)

    assert f'The form {FORM_ID} ("{title}")' in excinfo.value.message
    assert excinfo.value.hint


@pytest.mark.anyio
async def test_a_title_that_names_a_share_is_not_quoted_back(clients: NcClients) -> None:
    """The echo rule over a free text, not only over an addressing value (T-37-F-01).

    A title is the caller's own text, so a caller can write the share marker into it and read
    its own value back. That alone is no leak, but the rule of this server is that no message
    repeats a value carrying the marker, and three messages of this family did until the
    security audit of phase 37 measured them. The form is still named by its id, which is
    what a reader needs in order to find it.
    """
    title = "Umfrage personal_shared_by_victimaccount"
    final = fixture("forms_form.json")
    del final["ocs"]["data"]["hash"]
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=final))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(clients, title=title, description="", questions=ONE_QUESTION)

    assert "victimaccount" not in excinfo.value.message
    assert "_shared_by_" not in excinfo.value.message
    assert f"The form {FORM_ID} is created" in excinfo.value.message


@pytest.mark.anyio
async def test_a_question_name_that_names_a_share_is_not_quoted_back(clients: NcClients) -> None:
    """The same rule on the duplicate name refusal, which quoted the name with repr."""
    marked = "personal_shared_by_victimaccount"
    questions = [
        {"type": "short", "text": "First", "name": marked},
        {"type": "short", "text": "Second", "name": marked},
    ]
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(
                clients, title="Team survey", description="", questions=questions
            )

    assert "victimaccount" not in excinfo.value.message
    assert "_shared_by_" not in excinfo.value.message
    assert "repeats the name of question 1" in excinfo.value.message


#: Control characters a model can put into a text, and the one place each field is named by.
#: ``\r`` is refused on purpose: a line break is ``\n``, and a lone CR is a control character
#: that renders differently in every client. U+0085 is a C1 control (NEL).
_CONTROL_CHARACTERS = ["\x00", "\x1b", "\r", "\x7f", "\x85"]


def _with_control(field: str, character: str) -> tuple[str, str, list[dict[str, Any]], str]:
    """A create input with ``character`` in ``field``; returns title, description, questions
    and the place the refusal must name."""
    bad = f"before{character}after"
    title, description = "Team survey", ""
    question: dict[str, Any] = {"type": "multiple", "text": "Pick one", "options": ["Yes"]}
    if field == "title":
        title, place = bad, "title"
    elif field == "description":
        description, place = bad, "description"
    elif field == "text":
        question["text"], place = bad, "Question 1 text"
    elif field == "option":
        question["options"], place = [bad], "Question 1 option 1"
    else:
        question["name"], place = bad, "Question 1 name"
    return title, description, [question], place


@pytest.mark.parametrize("character", _CONTROL_CHARACTERS, ids=lambda c: f"U+{ord(c):04X}")
@pytest.mark.parametrize("field", ["title", "description", "text", "option", "name"])
@pytest.mark.anyio
async def test_a_control_character_is_refused_before_the_create(
    clients: NcClients, field: str, character: str
) -> None:
    """Control characters other than line break and tab never reach Forms (issue 61).

    The refusal names the place and the code point, never the raw character, and it comes
    before the first request of the creation: only the capabilities check may have answered.
    """
    title, description, questions, place = _with_control(field, character)
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(
                clients, title=title, description=description, questions=questions
            )

    message = excinfo.value.message
    assert calls.call_count == 0, "nothing may reach the Forms API before the input is valid"
    assert place.lower() in message.lower(), message
    assert f"U+{ord(character):04X}" in message
    assert character not in message
    assert character not in excinfo.value.hint


@pytest.mark.anyio
async def test_line_breaks_and_tabs_still_reach_the_client_unchanged(clients: NcClients) -> None:
    """``\\n`` and ``\\t`` are the two control characters a text may carry, unchanged."""
    description = "First line\n\tindented second line"
    text = "Column A\tColumn B\nnext row"
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "long", "text": text, "options": []}, statuscode=201
                ),
            )
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        await forms_tools.create(
            clients,
            title="Team survey",
            description=description,
            questions=[{"type": "long", "text": text}],
        )
        # Collected inside the block: the router rolls its call list back on exit.
        bodies = [
            json.loads(call.request.content) for call in mock.calls if call.request.method != "GET"
        ]

    assert bodies == [
        {},
        {"keyValuePairs": {"title": "Team survey", "description": description}},
        {"type": "long", "text": text},
    ]


@pytest.mark.anyio
async def test_a_name_of_1024_characters_is_accepted(clients: NcClients) -> None:
    """The cap of a question name is 1024 characters, the bound of an option text."""
    name = "n" * 1024
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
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
                    {"id": 11, "type": "short", "text": "Indicator value", "options": []},
                    statuscode=201,
                ),
            )
        )
        name_patch = mock.patch(f"{FORM_URL}/questions/11").mock(
            return_value=httpx.Response(200, json=envelope(11))
        )
        mock.get(FORM_URL).mock(return_value=httpx.Response(200, json=fixture("forms_form.json")))
        await forms_tools.create(
            clients,
            title="Team survey",
            description="",
            questions=[{"type": "short", "text": "Indicator value", "name": name}],
        )
        body = json.loads(name_patch.calls.last.request.content)

    assert body == {"keyValuePairs": {"name": name}}


@pytest.mark.anyio
async def test_a_name_of_1025_characters_is_refused_before_the_create(clients: NcClients) -> None:
    """One character over the cap is refused with the length and the maximum, no request."""
    with respx.mock(assert_all_called=False) as mock:
        mock_capabilities(mock)
        calls = forms_route(mock)

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.create(
                clients,
                title="Team survey",
                description="",
                questions=[{"type": "short", "text": "Indicator value", "name": "n" * 1025}],
            )

    assert calls.call_count == 0
    assert "Question 1" in excinfo.value.message
    assert "1025" in excinfo.value.message
    assert "1024" in excinfo.value.message


@pytest.mark.parametrize(
    "row",
    [
        {"id": 98, "submissionId": 1, "fileId": None, "text": "Nameless answer"},
        {"id": 98, "submissionId": 1, "fileId": None, "questionId": None, "text": "Null answer"},
        {"id": 98, "submissionId": 1, "fileId": None, "questionId": True, "text": "Bool answer"},
    ],
    ids=["questionId missing", "questionId None", "questionId bool"],
)
@pytest.mark.anyio
async def test_an_answer_row_without_its_question_id_is_an_error(
    clients: NcClients, row: dict[str, Any]
) -> None:
    """A row that names no question is a deformed answer, never the key "None" (issue 61)."""
    payload = fixture("forms_submissions.json")
    payload["ocs"]["data"]["submissions"][0]["answers"].append(row)
    with respx.mock(assert_all_called=True) as mock:
        mock_capabilities(mock)
        mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))

        with pytest.raises(ToolError) as excinfo:
            await forms_tools.browse(clients, form_id=FORM_ID, submissions=True, limit=25, offset=0)

    assert "names no question" in excinfo.value.message
    assert excinfo.value.hint == forms_tools._SHAPE_HINT  # pyright: ignore[reportPrivateUsage]

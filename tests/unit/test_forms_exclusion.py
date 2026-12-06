"""The submissions window of Forms behind the ``kein-ki`` guard (T-37-F-02).

A ``file`` question stores the name of the uploaded file as the answer text and the id of
that file beside it. The file content never flows through this server, the name does, and
``kein-ki`` decides about the name through the file behind that id, exactly as a Tables link
cell is decided (D-28-14).

No ``patch_untagged`` here: every test mocks the real guard requests through
``guard_routes`` and counts them, because the cheap path (a window without a ``file``
question costs no guard request at all) is part of the contract and not an optimisation.

The two counter proofs of this module are the ``active`` case of a tagged file id
(:func:`test_a_tagged_file_answer_is_withheld_and_nothing_else_changes`) and the
``unverifiable`` case (:func:`test_an_unverifiable_check_withholds_every_file_answer`): both
are red as long as the family never asks ``clients.exclusion.scope``.
"""

import json
from typing import Any

import guard_routes
import httpx
import pytest
import respx

from mcp_connector.nextcloud import NcClients, capabilities
from mcp_connector.nextcloud.clients import xml as davxml
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import forms as forms_tools
from mcp_connector.tools import withhold

BASE = guard_routes.BASE
USER = guard_routes.USER
CAPABILITIES_URL = f"{BASE}/ocs/v2.php/cloud/capabilities"
FORMS_URL = f"{BASE}/ocs/v2.php/apps/forms/api/v3/forms"
FORM_ID = 1
SUBMISSIONS_URL = f"{FORMS_URL}/{FORM_ID}/submissions"
DAV_SEARCH = f"{BASE}/remote.php/dav/"
DEGRADED = [withhold.degraded_entry("source")]

FORMS_INSTALLED = {"version": "5.4.5", "apiVersions": ["v3"]}

SECRET_NAME = "geheim-mk2122.pdf"
SECRET_ID = "901"
OPEN_NAME = "offen.pdf"
OPEN_ID = "902"
FOLDER_ID = "800"

#: The timestamp of every recorded submission below, and its ISO form in the answer.
STAMP = 1795968725
STAMP_ISO = "2026-11-29T16:12:05+00:00"

TEXT_QUESTION = {
    "id": 1,
    "formId": FORM_ID,
    "order": 1,
    "type": "short",
    "text": "Value",
    "name": "I.1",
}
FILE_QUESTION = {
    "id": 2,
    "formId": FORM_ID,
    "order": 2,
    "type": "file",
    "text": "Upload",
    "name": "",
}


@pytest.fixture(autouse=True)
def _fresh_caches() -> None:
    guard_routes.reset()
    capabilities.clear_cache()


def fresh() -> NcClients:
    """One bundle per tool call, as ``deps.resolve_clients`` builds it: one guard each."""
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, USER, "app-password-test"),
    )


def envelope(data: Any) -> dict[str, Any]:
    return {"ocs": {"meta": {"status": "ok", "statuscode": 200, "message": "OK"}, "data": data}}


def answer_row(row_id: int, question_id: int, text: Any, *, file_id: Any = None) -> dict[str, Any]:
    """One answer row as Forms API v3 sends it, ``fileId`` included."""
    return {
        "id": row_id,
        "submissionId": 1,
        "fileId": file_id,
        "questionId": question_id,
        "text": text,
        "questionName": "",
    }


def window(
    rows: list[dict[str, Any]], questions: list[dict[str, Any]], *, user: str = "bob"
) -> dict[str, Any]:
    """One submissions window with exactly one submission carrying ``rows``."""
    return envelope(
        {
            "submissions": [
                {
                    "id": 1,
                    "formId": FORM_ID,
                    "userId": user,
                    "userDisplayName": user,
                    "timestamp": STAMP,
                    "answers": rows,
                }
            ],
            "questions": questions,
            "filteredSubmissionsCount": 1,
        }
    )


def mock_forms(mock: respx.MockRouter, payload: dict[str, Any]) -> respx.Route:
    mock.get(CAPABILITIES_URL).mock(
        return_value=httpx.Response(
            200, json=envelope({"capabilities": {"core": {}, "forms": FORMS_INSTALLED}})
        )
    )
    return mock.get(SUBMISSIONS_URL).mock(return_value=httpx.Response(200, json=payload))


def dav_answer(*entries: tuple[str, str]) -> httpx.Response:
    """A 207 SEARCH answer of ``paths_of_fileids``; each entry is (suffix, fileid)."""
    responses = "".join(
        f"<d:response><d:href>/remote.php/dav/files/{USER}/{suffix}</d:href><d:propstat>"
        f"<d:prop><oc:fileid>{fileid}</oc:fileid><d:resourcetype/></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        for suffix, fileid in entries
    )
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<d:multistatus xmlns:d="DAV:" xmlns:oc="{davxml.OC}">{responses}</d:multistatus>'
    ).encode()
    return guard_routes.listed(body)


async def read_window(payload: dict[str, Any], setup: Any = None) -> tuple[dict[str, Any], Any]:
    with respx.mock(assert_all_called=False) as mock:
        mock_forms(mock, payload)
        routes = setup(mock) if setup else None
        answer = await forms_tools.browse(
            fresh(), form_id=FORM_ID, submissions=True, limit=25, offset=0
        )
    return answer, routes


def dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def texts(answer: dict[str, Any], question_id: int) -> list[Any]:
    return answer["submissions"][0]["answers"][str(question_id)]


# --- Test 1: a window without a file question costs no extra request -------------------


@pytest.mark.anyio
async def test_a_window_without_a_file_question_asks_no_tag_and_no_path() -> None:
    """No ``file`` question, no guard request, and the answer is the one of today.

    The full equality is the point: a screen that touches a window it has no business
    touching shows up here, and the two unused routes show that the cheap path stays cheap.
    """

    def unused(mock: respx.MockRouter) -> tuple[respx.Route, respx.Route]:
        tags = mock.route(method="PROPFIND", url=guard_routes.TAGS)
        search = mock.route(method="SEARCH", url=DAV_SEARCH)
        return tags, search

    payload = window([answer_row(1, 1, "42")], [TEXT_QUESTION])
    answer, (tags, search) = await read_window(payload, unused)

    assert answer == {
        "form_id": FORM_ID,
        "total": 1,
        "offset": 0,
        "next_offset": None,
        "questions": [{"id": 1, "text": "Value", "name": "I.1"}],
        "submissions": [{"id": 1, "submitted": STAMP_ISO, "user": "bob", "answers": {"1": ["42"]}}],
    }
    assert not tags.called
    assert not search.called


# --- Test 2: untagged ------------------------------------------------------------------


@pytest.mark.anyio
async def test_without_the_tag_the_file_answer_stays() -> None:
    """``untagged``: the file name stays and nothing is degraded."""
    payload = window(
        [answer_row(1, 1, "42"), answer_row(2, 2, SECRET_NAME, file_id=int(SECRET_ID))],
        [TEXT_QUESTION, FILE_QUESTION],
    )
    answer, listing = await read_window(payload, guard_routes.untagged)

    assert texts(answer, 2) == [SECRET_NAME]
    assert texts(answer, 1) == ["42"]
    assert "degraded" not in answer
    assert listing.called


# --- Test 3: active, the file id carries the tag (counter proof) ------------------------


@pytest.mark.anyio
async def test_a_tagged_file_answer_is_withheld_and_nothing_else_changes() -> None:
    """``active`` on the file id: that answer text is ``None``, everything else stands.

    Counter proof of this task: without the screen the file name is answered and this test
    is red on the first assertion.
    """
    payload = window(
        [
            answer_row(1, 1, "42"),
            answer_row(2, 2, SECRET_NAME, file_id=int(SECRET_ID)),
            answer_row(3, 2, OPEN_NAME, file_id=int(OPEN_ID)),
        ],
        [TEXT_QUESTION, FILE_QUESTION],
    )

    def tagged(mock: respx.MockRouter) -> Any:
        return guard_routes.active(mock, (SECRET_NAME, SECRET_ID, False))

    answer, _ = await read_window(payload, tagged)

    assert texts(answer, 2) == [None, OPEN_NAME]
    assert texts(answer, 1) == ["42"]
    assert "degraded" not in answer
    text = dump(answer)
    assert SECRET_NAME not in text
    assert SECRET_ID not in text


# --- Test 4: active with a tagged folder, one path lookup ------------------------------


@pytest.mark.anyio
async def test_a_tagged_folder_resolves_the_file_ids_once() -> None:
    """``has_folders``: one ``paths_of_fileids`` call, and only the file below it is withheld."""
    payload = window(
        [
            answer_row(1, 2, SECRET_NAME, file_id=int(SECRET_ID)),
            answer_row(2, 2, OPEN_NAME, file_id=int(OPEN_ID)),
        ],
        [FILE_QUESTION],
    )

    def tagged_folder(mock: respx.MockRouter) -> respx.Route:
        guard_routes.active(mock, ("Geheim", FOLDER_ID, True))
        return mock.route(method="SEARCH", url=DAV_SEARCH).mock(
            return_value=dav_answer((f"Geheim/{SECRET_NAME}", SECRET_ID), (OPEN_NAME, OPEN_ID))
        )

    answer, search = await read_window(payload, tagged_folder)

    assert search.call_count == 1
    assert texts(answer, 2) == [None, OPEN_NAME]
    assert "degraded" not in answer
    assert SECRET_NAME not in dump(answer)


# --- Test 5: active with a tagged folder, the lookup fails -----------------------------


@pytest.mark.anyio
async def test_a_failing_path_lookup_withholds_every_file_answer() -> None:
    """A path lookup that cannot be answered withholds every file answer, once degraded."""
    payload = window(
        [
            answer_row(1, 1, "42"),
            answer_row(2, 2, SECRET_NAME, file_id=int(SECRET_ID)),
            answer_row(3, 2, OPEN_NAME, file_id=int(OPEN_ID)),
        ],
        [TEXT_QUESTION, FILE_QUESTION],
    )

    def failing_lookup(mock: respx.MockRouter) -> respx.Route:
        guard_routes.active(mock, ("Geheim", FOLDER_ID, True))
        return mock.route(method="SEARCH", url=DAV_SEARCH).mock(return_value=httpx.Response(500))

    answer, _ = await read_window(payload, failing_lookup)

    assert texts(answer, 2) == [None, None]
    assert texts(answer, 1) == ["42"]
    assert answer["degraded"] == DEGRADED


# --- Test 6: unverifiable (counter proof) ----------------------------------------------


@pytest.mark.anyio
async def test_an_unverifiable_check_withholds_every_file_answer() -> None:
    """``unverifiable``: every file answer is withheld, the rest stands, one degraded entry.

    Counter proof of this task: without the screen both file names are answered and no
    ``degraded`` entry exists, so this test is red twice over.
    """
    payload = window(
        [
            answer_row(1, 1, "42"),
            answer_row(2, 2, SECRET_NAME, file_id=int(SECRET_ID)),
            answer_row(3, 2, OPEN_NAME, file_id=int(OPEN_ID)),
        ],
        [TEXT_QUESTION, FILE_QUESTION],
    )

    answer, _ = await read_window(payload, guard_routes.unverifiable)

    assert texts(answer, 2) == [None, None]
    assert texts(answer, 1) == ["42"]
    assert answer["degraded"] == DEGRADED
    assert SECRET_NAME not in dump(answer)


# --- Test 7: fail-closed on an id that cannot be read ----------------------------------


@pytest.mark.parametrize("unreadable", [None, 0, "nineohone", True, -5])
@pytest.mark.anyio
async def test_a_file_answer_without_a_readable_id_is_withheld(unreadable: Any) -> None:
    """While a tag is active, a file answer whose id cannot be read is withheld, not passed."""
    payload = window(
        [answer_row(1, 2, SECRET_NAME, file_id=unreadable)],
        [FILE_QUESTION],
    )

    def tagged(mock: respx.MockRouter) -> Any:
        return guard_routes.active(mock, ("irgendwas.pdf", "999", False))

    answer, _ = await read_window(payload, tagged)

    assert texts(answer, 2) == [None]
    assert SECRET_NAME not in dump(answer)


# --- Test 8: the projection is unchanged -----------------------------------------------


@pytest.mark.anyio
async def test_the_file_id_reaches_no_answer() -> None:
    """A planted file id stays out of the answer, with or without the screen (P2 of the audit)."""
    planted = 9988776655
    payload = window(
        [answer_row(1, 2, OPEN_NAME, file_id=planted)],
        [FILE_QUESTION],
    )

    answer, _ = await read_window(payload, guard_routes.untagged)

    assert texts(answer, 2) == [OPEN_NAME]
    assert str(planted) not in dump(answer)

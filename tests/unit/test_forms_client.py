"""Unit tests for the Forms client (read side), asserted on the request that was built.

Facts measured against Forms 5.4.5 on Nextcloud 34 that these tests nail down, because none
of them is visible in a parsed answer:

*   the owned list is the route with no ``type`` parameter, the shared list is ``type=shared``;
*   the submissions read sends ``limit`` and ``offset`` and nothing else (no ``query``, no
    ``fileFormat``: the export formats are a different route family);
*   a missing right answers 403 with an OCS envelope and an empty message, and is a permission
    error after exactly one request;
*   an unknown form id answers 404 with an EMPTY body and ``Content-Type: text/html``. There
    is no envelope to parse, and it must be reported as an unknown id, not as the login page.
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


def fixture(name: str) -> Any:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def with_data(name: str, data: Any) -> dict[str, Any]:
    """A recorded envelope whose ``ocs.data`` is replaced by a wrong-typed value."""
    payload = fixture(name)
    payload["ocs"]["data"] = data
    return payload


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

"""Unit tests for the one create-only writer of the CardDAV client and its read back (36-04).

``carddav.put_new_card`` sends exactly one request per call, with ``If-None-Match: *`` and
the card as it was handed in, below the account id of the connection (issue 60). Every
status of the measurement in 36-02 has a named test here: 201 created, 412 for a second PUT
on the same name, 409 with ``card:no-uid-conflict`` for a UID that is taken (34.0.3 and 35),
404 for a read only share, the system directory and a path of another account, 403 for the
interaction book, 401 for a rejected password. The 400 with the sentence of 34.0.0 comes from
the research (CardDavBackend v34.0.0), not from the measurement.

The sentences below are written out by hand on purpose: a test that formats the wording of
the module would only prove that the module agrees with itself (R9). The refusals run against
a shared book, whose URI carries the account id of its owner; no message and no hint may
carry that URI (36-RULES.md section 9).
"""

import httpx
import pytest
import respx

from mcp_connector.errors import (
    REASON_PERMISSION_DENIED,
    REASON_UNKNOWN_ID,
    ConflictError,
    ToolError,
)
from mcp_connector.nextcloud.clients import carddav
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
LOGIN = "alice-login"
ACCOUNT = "acc-7f3e"
SECRET = "app-password-test"

HOME = f"{BASE}/remote.php/dav/addressbooks/users/{ACCOUNT}/"
OWN_URI = "contacts"
NAME = "5f0c9a52-3d1e-4c8b-9a77-2b9f1e0d4c61.vcf"
OWN_CARD = f"{HOME}{OWN_URI}/{NAME}"

SHARED_URI = "team_shared_by_x9"
SHARED_LABEL = "Team (Owner)"
SHARED_CARD = f"{HOME}{SHARED_URI}/{NAME}"

CARD = b"BEGIN:VCARD\r\nVERSION:4.0\r\nUID:5f0c\r\nFN:Ada\r\nEND:VCARD\r\n"

SABRE_NS = "http://sabredav.org/ns"
CARD_NS = "urn:ietf:params:xml:ns:carddav"

#: The body Nextcloud 34.0.3 and 35 send for a UID that is taken (UidConflict::forAddressBook).
#: The href names the card that holds the UID; it stays out of every sentence.
UID_CONFLICT_409 = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    f'<d:error xmlns:d="DAV:" xmlns:s="{SABRE_NS}" xmlns:card="{CARD_NS}">'
    "<card:no-uid-conflict><d:href>/remote.php/dav/addressbooks/users/x9/team/old.vcf</d:href>"
    "</card:no-uid-conflict>"
    "<s:message>An object with the same UID already exists in this address book</s:message>"
    "</d:error>"
)

#: The body of 34.0.0 for the same case (BadRequest from CardDavBackend).
UID_CONFLICT_400 = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    f'<d:error xmlns:d="DAV:" xmlns:s="{SABRE_NS}">'
    "<s:exception>Sabre\\DAV\\Exception\\BadRequest</s:exception>"
    "<s:message>VCard object with uid already exists in this addressbook collection.</s:message>"
    "</d:error>"
)

#: A 409 whose body only mentions the element as text: sabre's other 409, a missing parent.
TEXT_ONLY_409 = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    f'<d:error xmlns:d="DAV:" xmlns:s="{SABRE_NS}">'
    "<s:message>card:no-uid-conflict is not what this is; the parent is missing</s:message>"
    "</d:error>"
)

#: The element in the DAV namespace instead of the CardDAV one.
WRONG_NAMESPACE_409 = (
    '<?xml version="1.0" encoding="utf-8"?>\n<d:error xmlns:d="DAV:"><d:no-uid-conflict/></d:error>'
)

#: The element behind a document type declaration: the hardened parser refuses the body.
DTD_409 = (
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<!DOCTYPE d:error [<!ENTITY x "y">]>\n'
    f'<d:error xmlns:d="DAV:" xmlns:card="{CARD_NS}"><card:no-uid-conflict/></d:error>'
)

#: 64 KiB, the most the status check reads of an error body.
LIMIT = 64 * 1024


@pytest.fixture
def creds() -> Credentials:
    return Credentials(BASE, LOGIN, SECRET, account_id=ACCOUNT)


@pytest.fixture
def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(follow_redirects=False)


async def _refusal(
    client: httpx.AsyncClient, creds: Credentials, response: httpx.Response
) -> ToolError:
    """One PUT into the shared book that fails; exactly one request, no URI in the text."""
    with respx.mock(assert_all_called=True) as mock:
        route = mock.put(SHARED_CARD).mock(return_value=response)
        with pytest.raises(ToolError) as excinfo:
            await carddav.put_new_card(client, creds, SHARED_URI, NAME, CARD, SHARED_LABEL)
    assert route.call_count == 1, "a refused write is never repeated"
    error = excinfo.value
    text = f"{error.message} {error.hint}"
    assert SHARED_URI not in text, "the URI of a shared book never reaches a sentence"
    assert "_shared_by_" not in text
    assert "x9" not in text, "the account id of the owner never reaches a sentence"
    assert "old.vcf" not in text, "the href of the conflicting card stays out as well"
    return error


# --------------------------------------------------------------------------------------
# The request
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_201_is_a_creation_with_its_etag(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.put(OWN_CARD).mock(return_value=httpx.Response(201, headers={"ETag": '"e1"'}))
        result = await carddav.put_new_card(client, creds, OWN_URI, NAME, CARD, "Contacts")

    assert route.call_count == 1
    request = route.calls[0].request
    assert str(request.url) == OWN_CARD
    assert request.method == "PUT"
    assert request.headers["If-None-Match"] == "*"
    assert request.headers["Content-Type"] == "text/vcard; charset=utf-8"
    assert "If-Match" not in request.headers
    assert request.content == CARD
    assert result == {"object_name": NAME, "etag": '"e1"', "created": True}


@pytest.mark.anyio
async def test_a_201_without_an_etag_is_a_creation_with_an_empty_etag(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """sabre leaves the ETag out when it had to repair the card; the card exists anyway."""
    with respx.mock(assert_all_called=True) as mock:
        mock.put(OWN_CARD).mock(return_value=httpx.Response(201))
        result = await carddav.put_new_card(client, creds, OWN_URI, NAME, CARD, "Contacts")

    assert result == {"object_name": NAME, "etag": "", "created": True}


@pytest.mark.anyio
async def test_the_card_goes_below_the_account_id_and_not_below_the_login(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.put(OWN_CARD).mock(return_value=httpx.Response(201))
        await carddav.put_new_card(client, creds, OWN_URI, NAME, CARD, "Contacts")

    url = str(route.calls[0].request.url)
    assert f"/addressbooks/users/{ACCOUNT}/" in url
    assert LOGIN not in url


@pytest.mark.anyio
async def test_the_result_does_not_carry_the_uri_of_a_shared_book(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.put(SHARED_CARD).mock(return_value=httpx.Response(201, headers={"ETag": '"e2"'}))
        result = await carddav.put_new_card(client, creds, SHARED_URI, NAME, CARD, SHARED_LABEL)

    assert SHARED_URI not in repr(result)
    assert "x9" not in repr(result)


# --------------------------------------------------------------------------------------
# The status translation
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("status", [200, 204])
async def test_a_replacing_answer_is_an_error_with_the_replaced_sentence(
    client: httpx.AsyncClient, creds: Credentials, status: int
) -> None:
    error = await _refusal(client, creds, httpx.Response(status))
    assert not isinstance(error, ConflictError)
    assert error.message == (
        f"Nextcloud reports that the write replaced an existing contact {NAME} (status {status})."
    )
    assert error.hint == (
        "This server sends If-None-Match: * and expects a refusal instead. Report "
        "this instance: it does not honour the precondition."
    )


@pytest.mark.anyio
async def test_a_412_is_a_conflict_with_the_exists_sentence(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Measured in 36-02: the second PUT on one name answers 412, the first card stays."""
    error = await _refusal(client, creds, httpx.Response(412, text="precondition failed"))
    assert isinstance(error, ConflictError)
    assert error.message == f"A contact named {NAME} already exists in Team (Owner)."
    assert error.hint == "Create the contact again; it gets a new name."


@pytest.mark.anyio
async def test_a_409_with_the_uid_conflict_element_is_a_conflict(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Measured in 36-02 on 34.0.3 and 35: a taken UID answers 409 with this element."""
    error = await _refusal(client, creds, httpx.Response(409, text=UID_CONFLICT_409))
    assert isinstance(error, ConflictError)
    assert error.message == (
        "A contact with this UID already exists in Team (Owner); nothing was written."
    )
    assert error.hint == "Create the contact again; it gets a new UID."


@pytest.mark.anyio
async def test_a_400_with_the_uid_sentence_of_34_0_0_is_a_conflict(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    error = await _refusal(client, creds, httpx.Response(400, text=UID_CONFLICT_400))
    assert isinstance(error, ConflictError)
    assert error.message == (
        "A contact with this UID already exists in Team (Owner); nothing was written."
    )


@pytest.mark.anyio
async def test_a_400_with_another_body_goes_through_the_general_checker(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    error = await _refusal(client, creds, httpx.Response(400, text="bad request"))
    assert not isinstance(error, ConflictError)
    assert "400" in error.message
    assert "the address book Team (Owner)" in error.message


@pytest.mark.anyio
@pytest.mark.parametrize(
    "body",
    [TEXT_ONLY_409, WRONG_NAMESPACE_409, DTD_409, "not xml at all", ""],
    ids=["text-only", "dav-namespace", "dtd", "not-xml", "empty"],
)
async def test_a_409_without_the_uid_conflict_element_is_not_found_or_not_writable(
    client: httpx.AsyncClient, creds: Credentials, body: str
) -> None:
    """sabre's other 409 is a missing parent collection; the element decides, not the text."""
    error = await _refusal(client, creds, httpx.Response(409, text=body))
    assert not isinstance(error, ConflictError)
    assert error.reason == REASON_UNKNOWN_ID
    assert error.message == "The address book Team (Owner) was not found or does not allow writing."


@pytest.mark.anyio
async def test_a_404_says_not_found_or_not_writable(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Measured in 36-02: read only share, system directory and foreign path all answer 404."""
    error = await _refusal(client, creds, httpx.Response(404, text="not found"))
    assert error.reason == REASON_UNKNOWN_ID
    assert error.message == "The address book Team (Owner) was not found or does not allow writing."
    assert "not found or does not allow writing" in error.message
    assert "does not exist" not in error.message
    assert error.hint


@pytest.mark.anyio
async def test_a_403_is_permission_denied_with_the_label(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Measured in 36-02: the interaction book answers 403."""
    error = await _refusal(client, creds, httpx.Response(403, text="forbidden"))
    assert error.reason == REASON_PERMISSION_DENIED
    assert error.message == "No permission to write to the address book Team (Owner)."
    assert error.hint


@pytest.mark.anyio
async def test_a_415_says_it_is_a_bug_in_this_connector(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    error = await _refusal(client, creds, httpx.Response(415))
    assert error.message == "Nextcloud rejected the contact card as an unsupported media type."
    assert "This is a bug in this connector; please report it" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize("status", [500, 503])
async def test_a_server_error_goes_through_the_general_checker_with_the_label(
    client: httpx.AsyncClient, creds: Credentials, status: int
) -> None:
    error = await _refusal(client, creds, httpx.Response(status, text="down"))
    assert f"server error ({status})" in error.message
    assert "the address book Team (Owner)" in error.message


@pytest.mark.anyio
async def test_a_rejected_password_goes_through_the_general_checker(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Measured in 36-02: 401 for a rejected access."""
    error = await _refusal(client, creds, httpx.Response(401))
    assert "app password" in error.message.lower()


@pytest.mark.anyio
async def test_a_redirect_goes_through_the_general_checker_with_the_label(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    error = await _refusal(
        client, creds, httpx.Response(302, headers={"Location": "http://evil.test/"})
    )
    assert "redirect" in error.message.lower()
    assert "the address book Team (Owner)" in error.message


@pytest.mark.anyio
async def test_any_other_status_uses_the_unexpected_sentence(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    error = await _refusal(client, creds, httpx.Response(207))
    assert error.message == "Nextcloud answered the new contact with an unexpected status 207."
    assert error.hint == (
        "Check the Nextcloud log for that request; the contact was probably not created."
    )


# --------------------------------------------------------------------------------------
# The body cap of the status check (T-36-04-06)
# --------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_uid_conflict_element_behind_the_first_64_kib_is_not_read(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    padding = "x" * (LIMIT + 10)
    body = (
        f'<d:error xmlns:d="DAV:" xmlns:card="{CARD_NS}"><d:p>{padding}</d:p>'
        "<card:no-uid-conflict/></d:error>"
    )
    assert len(body.encode()) > LIMIT
    error = await _refusal(client, creds, httpx.Response(409, text=body))
    assert not isinstance(error, ConflictError)
    assert error.reason == REASON_UNKNOWN_ID


@pytest.mark.anyio
async def test_a_uid_conflict_element_inside_the_first_64_kib_is_read(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """The positive control of the cap: a padded body that still fits is recognised."""
    padding = "x" * (LIMIT - 400)
    body = (
        f'<d:error xmlns:d="DAV:" xmlns:card="{CARD_NS}"><d:p>{padding}</d:p>'
        "<card:no-uid-conflict/></d:error>"
    )
    assert len(body.encode()) <= LIMIT
    error = await _refusal(client, creds, httpx.Response(409, text=body))
    assert isinstance(error, ConflictError)


@pytest.mark.anyio
async def test_the_uid_sentence_of_34_0_0_behind_the_first_64_kib_is_not_read(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    body = "x" * (LIMIT + 10) + "VCard object with uid already exists"
    error = await _refusal(client, creds, httpx.Response(400, text=body))
    assert not isinstance(error, ConflictError)
    assert "400" in error.message


# --------------------------------------------------------------------------------------
# Names that could leave the collection (T-01-59, T-36-04-05)
# --------------------------------------------------------------------------------------


BAD_SEGMENTS = [
    "a/b.vcf",
    "..",
    ".",
    "a\\b.vcf",
    "",
    "   ",
    "x" + chr(0x0A) + ".vcf",
    "x" + chr(0x00) + ".vcf",
    "x" + chr(0x7F) + ".vcf",
]


@pytest.mark.anyio
@pytest.mark.parametrize("name", BAD_SEGMENTS)
async def test_an_object_name_that_is_no_single_segment_is_refused_before_any_request(
    client: httpx.AsyncClient, creds: Credentials, name: str
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route().mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError):
            await carddav.put_new_card(client, creds, OWN_URI, name, CARD, "Contacts")
    assert route.call_count == 0


@pytest.mark.anyio
@pytest.mark.parametrize("uri", BAD_SEGMENTS)
async def test_an_addressbook_uri_that_is_no_single_segment_is_refused_before_any_request(
    client: httpx.AsyncClient, creds: Credentials, uri: str
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route().mock(return_value=httpx.Response(201))
        with pytest.raises(ToolError):
            await carddav.put_new_card(client, creds, uri, NAME, CARD, "Contacts")
    assert route.call_count == 0


def test_card_url_quotes_both_segments(creds: Credentials) -> None:
    url = carddav.card_url(creds, "my book", "a b.vcf")
    assert url == f"{HOME}my%20book/a%20b.vcf"


def test_card_url_names_the_card_below_its_book(creds: Credentials) -> None:
    assert carddav.card_url(creds, OWN_URI, NAME) == OWN_CARD


# --------------------------------------------------------------------------------------
# The read back
# --------------------------------------------------------------------------------------


READ_BACK = "BEGIN:VCARD\r\nVERSION:3.0\r\nUID:5f0c\r\nFN:Ada\r\nEND:VCARD\r\n"


@pytest.mark.anyio
async def test_get_card_reads_the_card_without_asking_for_a_version(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    """Same form as contacts_search reads: sabre answers 3.0 without a version in Accept."""
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(OWN_CARD).mock(
            return_value=httpx.Response(
                200, text=READ_BACK, headers={"Content-Type": "text/vcard; charset=utf-8"}
            )
        )
        text = await carddav.get_card(client, creds, OWN_URI, NAME)

    assert route.call_count == 1
    request = route.calls[0].request
    assert request.method == "GET"
    assert "version" not in request.headers.get("Accept", "").lower()
    assert text == READ_BACK


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "reason", "fragment"),
    [
        (404, REASON_UNKNOWN_ID, "does not know"),
        (500, None, "server error (500)"),
        (503, None, "server error (503)"),
        (401, None, "app password"),
        (204, None, "unexpected status 204"),
        (207, None, "unexpected status 207"),
    ],
)
async def test_get_card_reports_a_failed_read_and_never_names_a_shared_uri(
    client: httpx.AsyncClient,
    creds: Credentials,
    status: int,
    reason: str | None,
    fragment: str,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.get(SHARED_CARD).mock(return_value=httpx.Response(status, text="x"))
        with pytest.raises(ToolError) as excinfo:
            await carddav.get_card(client, creds, SHARED_URI, NAME)

    assert route.call_count == 1
    error = excinfo.value
    text = f"{error.message} {error.hint}"
    assert fragment in text
    if reason is not None:
        assert error.reason == reason
    assert SHARED_URI not in text
    assert "x9" not in text


@pytest.mark.anyio
@pytest.mark.parametrize("name", BAD_SEGMENTS)
async def test_get_card_refuses_a_name_that_is_no_single_segment(
    client: httpx.AsyncClient, creds: Credentials, name: str
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route().mock(return_value=httpx.Response(200, text=READ_BACK))
        with pytest.raises(ToolError):
            await carddav.get_card(client, creds, OWN_URI, name)
    assert route.call_count == 0

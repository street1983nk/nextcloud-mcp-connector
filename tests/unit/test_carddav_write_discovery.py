"""Unit tests for the discovery of the address books a new contact may go to (CONT-02).

The fixture below carries one response per kind of book that plan 36-02 measured on
Nextcloud 34.0.3 and 35 (``raw/36-02-messung-nc34.txt`` lines 37 to 51,
``raw/36-02-messung-nc35.txt`` lines 27 to 35), with placeholder ids instead of the
random accounts of the measurement:

* own ``contacts``: no ``oc:owner-principal``, no ``oc:read-only``, privileges with
  ``bind`` and ``write``, no ``oc:invite`` entry (``fall=buch-eigen``)
* own book the account shares itself: the same plus one ``oc:invite`` entry
  (``fall=buch-selbst-geteilt``)
* shared read only: foreign owner, ``oc:read-only`` 1, no write privilege
  (``fall=buch-geteilt-lesend``)
* shared writable: foreign owner, ``oc:read-only`` empty, write privileges
  (``fall=buch-geteilt-schreibend``)
* the system directory: foreign owner, read only (``fall=buch-system``)
* the contacts interaction book: no owner, read only, ``unbind`` only
  (``fall=buch-interaktion``)

Besides, the home collection itself and a plain folder, both of which are no address book.

The second half pins the two request bodies of ``contacts_search`` by hash: the create
path has a discovery body of its own, and the read path does not move by a byte.
"""

import hashlib

import httpx
import pytest
import respx
from lxml import etree

from mcp_connector.errors import REASON_PERMISSION_DENIED, REASON_UNKNOWN_ID, ToolError
from mcp_connector.nextcloud.clients import carddav
from mcp_connector.nextcloud.clients import xml as davxml
from mcp_connector.nextcloud.credentials import Credentials

BASE = "http://nc.test"
LOGIN = "alice@example.org"
ACCOUNT = "u-alice-0001"
SECRET = "app-password-test"
HOME_PATH = f"/remote.php/dav/addressbooks/users/{ACCOUNT}/"
HOME = f"{BASE}{HOME_PATH}"

#: sha256 of ``carddav.build_discovery_body()`` since plan 36.1-02: the body of 133ef319
#: plus the namespace ``nc`` (http://nextcloud.com/ns) and ``nc:owner-displayname`` as the
#: last property. Old value, taken at 133ef319 (stand B, "docs(36): create phase plan"):
#: 7b22f3b14ed806b07eb7ab46dca8febbd3c0434b823edbc52b8f429e9cc009fc. Moved for
#: ENTSCHEID t-36-f-07: owner-displayname requested.
DISCOVERY_BODY_SHA256 = "2ded02d13978c8bd258b95faa56f80dfa19618e03fa33deac271a04f2b648d0c"

#: sha256 of ``carddav.build_addressbook_query("meier", 25)`` taken at 133ef319 (stand B).
QUERY_BODY_SHA256 = "33d2c89cb6b21049269343b6cce1fa5e0bcecb7d197b32eb06c5e4cb8cd1bc73"

_WRITE_PRIVILEGES = (
    "bind",
    "read",
    "read-acl",
    "read-current-user-privilege-set",
    "unbind",
    "unlock",
    "write",
    "write-acl",
    "write-content",
    "write-properties",
)
_READ_SHARE_PRIVILEGES = ("read", "read-acl", "read-current-user-privilege-set", "write-properties")
_INTERACTION_PRIVILEGES = ("read", "read-acl", "read-current-user-privilege-set", "unbind")


@pytest.fixture
def creds() -> Credentials:
    return Credentials(BASE, LOGIN, SECRET, account_id=ACCOUNT)


@pytest.fixture
def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(follow_redirects=False)


def _privileges(names: tuple[str, ...]) -> str:
    inner = "".join(f"<d:privilege><d:{name}/></d:privilege>" for name in names)
    return f"<d:current-user-privilege-set>{inner}</d:current-user-privilege-set>"


def _invite(count: int) -> str:
    users = "".join(
        f"<oc:user><d:href>principal:principals/users/u-sharee-000{n}</d:href>"
        "<oc:common-name>Sharee</oc:common-name><oc:invite-accepted/>"
        "<oc:access><oc:read/></oc:access></oc:user>"
        for n in range(count)
    )
    return f"<oc:invite>{users}</oc:invite>"


def _book(
    uri: str,
    *,
    name: str,
    privileges: tuple[str, ...],
    owner: str | None = None,
    read_only: str | None = None,
    invites: int = 0,
) -> str:
    found = [
        f"<d:displayname>{name}</d:displayname>",
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>",
        _privileges(privileges),
        _invite(invites),
    ]
    missing: list[str] = []
    if owner is None:
        missing.append("<oc:owner-principal/>")
    else:
        found.append(f"<oc:owner-principal>principals/users/{owner}</oc:owner-principal>")
    if read_only is None:
        missing.append("<oc:read-only/>")
    else:
        found.append(f"<oc:read-only>{read_only}</oc:read-only>")
    body = (
        f"<d:response><d:href>{HOME_PATH}{uri}/</d:href>"
        f"<d:propstat><d:prop>{''.join(found)}</d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat>"
    )
    if missing:
        body += (
            f"<d:propstat><d:prop>{''.join(missing)}</d:prop>"
            "<d:status>HTTP/1.1 404 Not Found</d:status></d:propstat>"
        )
    return body + "</d:response>"


def _multistatus(*responses: str) -> str:
    return (
        '<?xml version="1.0"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav">' + "".join(responses) + "</d:multistatus>"
    )


HOME_RESPONSE = (
    f"<d:response><d:href>{HOME_PATH}</d:href>"
    "<d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop>"
    "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
)
FOLDER_RESPONSE = (
    f"<d:response><d:href>{HOME_PATH}folder/</d:href>"
    "<d:propstat><d:prop><d:displayname>Folder</d:displayname>"
    "<d:resourcetype><d:collection/></d:resourcetype>"
    f"{_privileges(_WRITE_PRIVILEGES)}</d:prop>"
    "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
)

OWN = _book("contacts", name="Kontakte", privileges=_WRITE_PRIVILEGES)
OWN_SHARED_OUT = _book("team", name="Team", privileges=_WRITE_PRIVILEGES, invites=1)
SHARED_READ = _book(
    "lesen_shared_by_u-bob-0002",
    name="Lesen",
    privileges=_READ_SHARE_PRIVILEGES,
    owner="u-bob-0002",
    read_only="1",
)
SHARED_WRITE = _book(
    "schreiben_shared_by_u-bob-0002",
    name="Schreiben",
    privileges=_WRITE_PRIVILEGES,
    owner="u-bob-0002",
    read_only="",
)
SYSTEM = _book(
    "z-server-generated--system",
    name="Accounts",
    privileges=_READ_SHARE_PRIVILEGES,
    owner="system",
    read_only="1",
)
INTERACTION = _book(
    "z-app-generated--contactsinteraction--recent",
    name="Recently contacted",
    privileges=_INTERACTION_PRIVILEGES,
    read_only="1",
)

MEASURED_HOME = _multistatus(
    HOME_RESPONSE,
    OWN,
    OWN_SHARED_OUT,
    SHARED_READ,
    SHARED_WRITE,
    SYSTEM,
    INTERACTION,
    FOLDER_RESPONSE,
)


def _targets(body: str) -> "dict[str, carddav.WriteTarget]":
    found = carddav.parse_write_targets(body, home_path=HOME_PATH, own_account=ACCOUNT)
    return {target.uri: target for target in found}


# --------------------------------------------------------------------------------------
# Classification per kind of book, as measured in 36-02
# --------------------------------------------------------------------------------------


def test_only_address_books_are_listed() -> None:
    targets = _targets(MEASURED_HOME)
    assert set(targets) == {
        "contacts",
        "team",
        "lesen_shared_by_u-bob-0002",
        "schreiben_shared_by_u-bob-0002",
        "z-server-generated--system",
        "z-app-generated--contactsinteraction--recent",
    }


def test_the_own_book_is_own_writable_and_not_shared_out() -> None:
    target = _targets(MEASURED_HOME)["contacts"]
    assert (target.own, target.writable, target.shared_out, target.generated) == (
        True,
        True,
        False,
        False,
    )
    assert target.display_name == "Kontakte"


def test_an_own_book_with_an_invite_is_shared_out() -> None:
    target = _targets(MEASURED_HOME)["team"]
    assert (target.own, target.writable, target.shared_out, target.generated) == (
        True,
        True,
        True,
        False,
    )


def test_a_read_only_share_is_foreign_and_not_writable() -> None:
    target = _targets(MEASURED_HOME)["lesen_shared_by_u-bob-0002"]
    assert (target.own, target.writable, target.generated) == (False, False, False)
    assert target.display_name == "Lesen"


def test_a_writable_share_is_foreign_and_writable() -> None:
    target = _targets(MEASURED_HOME)["schreiben_shared_by_u-bob-0002"]
    assert (target.own, target.writable, target.generated) == (False, True, False)


@pytest.mark.parametrize(
    "uri", ["z-server-generated--system", "z-app-generated--contactsinteraction--recent"]
)
def test_generated_books_are_marked_and_not_writable(uri: str) -> None:
    target = _targets(MEASURED_HOME)[uri]
    assert target.generated is True
    assert target.writable is False


def test_the_system_book_has_a_foreign_owner() -> None:
    assert _targets(MEASURED_HOME)["z-server-generated--system"].own is False


def test_an_owner_principal_of_the_own_account_is_own() -> None:
    body = _multistatus(
        _book("contacts", name="Kontakte", privileges=_WRITE_PRIVILEGES, owner=ACCOUNT)
    )
    assert _targets(body)["contacts"].own is True


def test_an_owner_principal_of_the_login_name_is_not_own() -> None:
    """The account id decides (issue 60): a principal of the login name is someone else."""
    body = _multistatus(
        _book("contacts", name="Kontakte", privileges=_WRITE_PRIVILEGES, owner="alice")
    )
    assert _targets(body)["contacts"].own is False


def test_the_share_marker_in_the_uri_is_never_own() -> None:
    """The stricter reading wins: a share marker without an owner principal stays foreign."""
    body = _multistatus(
        _book("x_shared_by_u-bob-0002", name="X", privileges=_WRITE_PRIVILEGES, read_only="")
    )
    assert _targets(body)["x_shared_by_u-bob-0002"].own is False


def test_a_missing_display_name_falls_back_to_the_uri() -> None:
    body = _multistatus(_book("contacts", name="", privileges=_WRITE_PRIVILEGES))
    assert _targets(body)["contacts"].display_name == "contacts"


# --------------------------------------------------------------------------------------
# The read-only text and the privileges
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["", "0", "false", "FALSE", " "])
def test_a_not_read_only_text_leaves_the_privileges_to_decide(text: str) -> None:
    """Measured: missing on own books, empty on a writable share (A2 of 36-02)."""
    writable = _book("w", name="W", privileges=_WRITE_PRIVILEGES, read_only=text)
    reading = _book("r", name="R", privileges=_READ_SHARE_PRIVILEGES, read_only=text)
    targets = _targets(_multistatus(writable, reading))
    assert targets["w"].writable is True
    assert targets["r"].writable is False


@pytest.mark.parametrize("text", ["true", "1", "TRUE", "yes"])
def test_a_read_only_text_beats_the_privileges(text: str) -> None:
    body = _multistatus(_book("w", name="W", privileges=_WRITE_PRIVILEGES, read_only=text))
    assert _targets(body)["w"].writable is False


@pytest.mark.parametrize("privilege", ["bind", "write", "all"])
def test_each_write_privilege_alone_is_enough(privilege: str) -> None:
    body = _multistatus(_book("w", name="W", privileges=("read", privilege)))
    assert _targets(body)["w"].writable is True


@pytest.mark.parametrize("privilege", ["write-properties", "unbind", "read", "write-acl"])
def test_other_privileges_alone_are_not_enough(privilege: str) -> None:
    body = _multistatus(_book("w", name="W", privileges=("read", privilege)))
    assert _targets(body)["w"].writable is False


def test_a_body_that_is_no_multistatus_is_refused() -> None:
    with pytest.raises(ToolError):
        carddav.parse_write_targets(
            '<?xml version="1.0"?><html/>', home_path=HOME_PATH, own_account=ACCOUNT
        )


# --------------------------------------------------------------------------------------
# The request
# --------------------------------------------------------------------------------------


def test_the_write_discovery_body_asks_for_rights_owner_read_only_and_invite() -> None:
    root = etree.fromstring(carddav.build_write_discovery_body())
    assert root.tag == f"{{{davxml.DAV}}}propfind"
    prop = root.find(f"{{{davxml.DAV}}}prop")
    assert prop is not None
    asked = {str(child.tag) for child in prop}
    assert asked == {
        f"{{{davxml.DAV}}}displayname",
        f"{{{davxml.DAV}}}resourcetype",
        f"{{{davxml.DAV}}}current-user-privilege-set",
        f"{{{davxml.OC}}}owner-principal",
        f"{{{davxml.OC}}}read-only",
        f"{{{davxml.OC}}}invite",
        # ENTSCHEID t-36-f-07: owner-displayname requested.
        "{http://nextcloud.com/ns}owner-displayname",
    }


def test_the_write_discovery_body_is_not_the_search_discovery_body() -> None:
    assert carddav.build_write_discovery_body() != carddav.build_discovery_body()


@pytest.mark.anyio
async def test_one_propfind_depth_1_goes_to_the_home_of_the_account_id(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        route = mock.route(method="PROPFIND", url=HOME).mock(
            return_value=httpx.Response(207, text=MEASURED_HOME)
        )
        targets = await carddav.discover_write_targets(client, creds)

    assert route.call_count == 1
    request = route.calls[0].request
    assert request.headers["Depth"] == "1"
    assert request.content == carddav.build_write_discovery_body()
    assert ACCOUNT in str(request.url)
    assert "alice%40example.org" not in str(request.url)
    assert {target.uri for target in targets} >= {"contacts", "team"}


@pytest.mark.anyio
async def test_an_empty_home_is_the_error_with_the_way_out(
    client: httpx.AsyncClient, creds: Credentials
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=httpx.Response(207, text=_multistatus(HOME_RESPONSE, FOLDER_RESPONSE))
        )
        with pytest.raises(ToolError) as excinfo:
            await carddav.discover_write_targets(client, creds)

    message, hint = carddav._NO_ADDRESSBOOK  # pyright: ignore[reportPrivateUsage]
    assert excinfo.value.message == message
    assert excinfo.value.hint == hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "reason"),
    [(401, None), (403, REASON_PERMISSION_DENIED), (404, REASON_UNKNOWN_ID)],
)
async def test_a_refused_discovery_is_translated(
    client: httpx.AsyncClient, creds: Credentials, status: int, reason: str | None
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(return_value=httpx.Response(status, text="no"))
        with pytest.raises(ToolError) as excinfo:
            await carddav.discover_write_targets(client, creds)

    assert excinfo.value.hint
    if reason is not None:
        assert excinfo.value.reason == reason


def test_the_write_target_is_frozen() -> None:
    target = carddav.WriteTarget(
        uri="contacts",
        display_name="Kontakte",
        own=True,
        writable=True,
        shared_out=False,
        generated=False,
    )
    with pytest.raises(AttributeError):
        target.own = False  # type: ignore[misc]


# --------------------------------------------------------------------------------------
# contacts_search does not move: byte pin of its two bodies
# --------------------------------------------------------------------------------------


def test_the_search_discovery_body_is_byte_for_byte_unchanged() -> None:
    body = carddav.build_discovery_body()
    assert hashlib.sha256(body).hexdigest() == DISCOVERY_BODY_SHA256


def test_the_search_query_body_is_byte_for_byte_unchanged() -> None:
    body = carddav.build_addressbook_query("meier", 25)
    assert hashlib.sha256(body).hexdigest() == QUERY_BODY_SHA256


def test_the_pinned_query_carries_the_fixed_inputs() -> None:
    """A guard on the pin itself: the inputs above are the ones the hash was taken from."""
    body = carddav.build_addressbook_query("meier", 25)
    assert b">meier<" in body
    assert b">25<" in body

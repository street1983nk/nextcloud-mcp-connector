"""Unit tests for ``contacts_create`` in the tool layer (CONT-01, CONT-02, CONT-04, CONT-05).

Three promises are pinned here:

* every input is checked before the first request, and a value that does not fit is
  refused, not changed (36-RULES.md section 10); a refusal costs no request at all;
* the target follows the decision of the owner (``ENTSCHEID q-36-01 antwort=b
  selbst_geteilt=nur-nennung``): ``contacts`` when it is an own writable book nobody else
  sees, else exactly one own writable book, else an error with the names; a shared book
  only when it is named, never by position, never a generated book;
* a successful write is never reported as a failure: a read back that fails turns into
  ``confirmed: false`` with the values that were sent.

The cards are checked with a small line reader of this file, not with vobject, which
builds them (R9). The read back answers a 3.0 card the way sabre does without ``Accept``
(36-02): the stored card with ``VERSION:3.0`` and the PRODID of sabre.
"""

import re
from typing import Any

import httpx
import pytest
import respx

from mcp_connector.errors import (
    REASON_GUARD_TRIPPED,
    REASON_PERMISSION_DENIED,
    REASON_UNKNOWN_ID,
    ConflictError,
    ToolError,
)
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import contacts as contacts_tools

BASE = "http://nc.test"
LOGIN = "alice@example.org"
ACCOUNT = "u-alice-0001"
SECRET = "app-password-test"
HOME_PATH = f"/remote.php/dav/addressbooks/users/{ACCOUNT}/"
HOME = f"{BASE}{HOME_PATH}"

#: The account id of the owner of the shared books. It must not show up anywhere.
FOREIGN = "u-bob-0002"
SHARED_URI = f"team_shared_by_{FOREIGN}"
SHARED_NAME = "Team (Bob)"
READ_SHARE_URI = f"board_shared_by_{FOREIGN}"
READ_SHARE_NAME = "Board (Bob)"
#: Nextcloud names a shared book "<name> (<owner display name>)"; the answers show the
#: name without the owner (36-08, first live run on nc34).
OWNER_NAME = "Bob"
SHARED_PUBLIC = "Team"
READ_SHARE_PUBLIC = "Board"

SABRE_PRODID = "PRODID:-//Sabre//Sabre VObject 4.5.6//EN"

_WRITE = ("bind", "read", "unbind", "write", "write-properties")
_READ = ("read", "read-acl", "read-current-user-privilege-set", "write-properties")
_INTERACTION = ("read", "read-acl", "read-current-user-privilege-set", "unbind")

UUID_VCF = re.compile(
    r"/([0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})\.vcf$"
)


# --- fixtures of the discovery ------------------------------------------------------------


def _book(
    uri: str,
    *,
    name: str,
    privileges: tuple[str, ...] = _WRITE,
    owner: str | None = None,
    read_only: str | None = None,
    invites: int = 0,
    owner_display: str | None = None,
) -> str:
    privilege_xml = "".join(f"<d:privilege><d:{p}/></d:privilege>" for p in privileges)
    users = "".join(
        f"<oc:user><d:href>principal:principals/users/u-sharee-{n}</d:href>"
        "<oc:access><oc:read/></oc:access></oc:user>"
        for n in range(invites)
    )
    found = [
        f"<d:displayname>{name}</d:displayname>",
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>",
        f"<d:current-user-privilege-set>{privilege_xml}</d:current-user-privilege-set>",
        f"<oc:invite>{users}</oc:invite>",
    ]
    if owner is not None:
        found.append(f"<oc:owner-principal>principals/users/{owner}</oc:owner-principal>")
    if read_only is not None:
        found.append(f"<oc:read-only>{read_only}</oc:read-only>")
    # ENTSCHEID t-36-f-07: the discovery delivers the owner display name of a shared book.
    if owner_display is not None:
        found.append(f"<nx:owner-displayname>{owner_display}</nx:owner-displayname>")
    return (
        f"<d:response><d:href>{HOME_PATH}{uri}/</d:href>"
        f"<d:propstat><d:prop>{''.join(found)}</d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def own(uri: str, name: str, *, shared_out: bool = False) -> str:
    return _book(uri, name=name, invites=1 if shared_out else 0)


def shared_writable(uri: str = SHARED_URI, name: str = SHARED_NAME) -> str:
    return _book(uri, name=name, owner=FOREIGN, read_only="", owner_display=OWNER_NAME)


def shared_read_only(uri: str = READ_SHARE_URI, name: str = READ_SHARE_NAME) -> str:
    return _book(
        uri, name=name, privileges=_READ, owner=FOREIGN, read_only="1", owner_display=OWNER_NAME
    )


SYSTEM = _book(
    "z-server-generated--system",
    name="Accounts",
    privileges=_READ,
    owner="system",
    read_only="1",
)
INTERACTION = _book(
    "z-app-generated--contactsinteraction--recent",
    name="Recently contacted",
    privileges=_INTERACTION,
    read_only="1",
)
#: Not measured; a generated book that looked writable must still never be a target.
GENERATED_WRITABLE = _book("z-app-generated--other", name="Generated")

HOME_ONLY = (
    f"<d:response><d:href>{HOME_PATH}</d:href>"
    "<d:propstat><d:prop><d:resourcetype><d:collection/></d:resourcetype></d:prop>"
    "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
)


def multistatus(*responses: str) -> httpx.Response:
    body = (
        '<?xml version="1.0"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav" xmlns:nx="http://nextcloud.com/ns">'
        + HOME_ONLY
        + "".join(responses)
        + "</d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, LOGIN, SECRET, account_id=ACCOUNT),
    )


# --- an own line reader for the cards (R9: not vobject) ------------------------------------


def unfolded_lines(card: str) -> list[str]:
    """RFC 6350 3.2: a CRLF followed by a space or a TAB continues the previous line."""
    return [line for line in re.sub(r"\r\n[ \t]", "", card).split("\r\n") if line]


def card_value(card: str, name: str) -> str:
    values = [line.split(":", 1)[1] for line in unfolded_lines(card) if line.startswith(name + ":")]
    assert len(values) == 1, f"{name} must appear exactly once"
    return values[0]


def as_sabre_3(card: str) -> str:
    """The stored 4.0 card in the form sabre answers a GET without ``Accept`` (36-02)."""
    lines = []
    for line in unfolded_lines(card):
        if line == "VERSION:4.0":
            lines.append("VERSION:3.0")
        elif line.startswith("PRODID:"):
            lines.append(SABRE_PRODID)
        else:
            lines.append(line)
    return "\r\n".join(lines) + "\r\n"


class Store:
    """The PUT and the GET of one card under the home, with the bodies kept."""

    def __init__(self, get_status: int = 200, get_body: str | None = None) -> None:
        self.cards: dict[str, str] = {}
        self.put_requests: list[httpx.Request] = []
        self.get_status = get_status
        self.get_body = get_body

    def put(self, request: httpx.Request) -> httpx.Response:
        self.put_requests.append(request)
        self.cards[request.url.path] = request.content.decode("utf-8")
        return httpx.Response(201, headers={"ETag": '"e1"'})

    def get(self, request: httpx.Request) -> httpx.Response:
        if self.get_status != 200:
            return httpx.Response(self.get_status, text="")
        if self.get_body is not None:
            return httpx.Response(200, text=self.get_body)
        stored = self.cards.get(request.url.path)
        if stored is None:
            return httpx.Response(404, text="")
        return httpx.Response(
            200, text=as_sabre_3(stored), headers={"Content-Type": "text/vcard; charset=utf-8"}
        )


def routes(mock: respx.MockRouter, books: httpx.Response, store: Store) -> dict[str, Any]:
    return {
        "propfind": mock.route(method="PROPFIND", url=HOME).mock(return_value=books),
        "put": mock.route(method="PUT", url__startswith=HOME).mock(side_effect=store.put),
        "get": mock.route(method="GET", url__startswith=HOME).mock(side_effect=store.get),
        "other": mock.route().mock(return_value=httpx.Response(500)),
    }


async def create_in(
    clients: NcClients, books: httpx.Response, **kwargs: Any
) -> tuple[dict[str, Any], Store, dict[str, Any]]:
    store = Store()
    with respx.mock(assert_all_called=False) as mock:
        found = routes(mock, books, store)
        result = await contacts_tools.create(clients, **kwargs)
    return result, store, found


def written_book(store: Store) -> str:
    assert len(store.put_requests) == 1
    path = store.put_requests[0].url.path
    assert path.startswith(HOME_PATH)
    return path[len(HOME_PATH) :].split("/", 1)[0]


async def refused_without_request(clients: NcClients, **kwargs: Any) -> ToolError:
    with respx.mock(assert_all_called=False) as mock:
        catch_all = mock.route().mock(return_value=httpx.Response(500))
        with pytest.raises(ToolError) as caught:
            await contacts_tools.create(clients, **kwargs)
    assert catch_all.call_count == 0, "a refusal must cost no request"
    assert len(mock.calls) == 0
    assert caught.value.reason == REASON_GUARD_TRIPPED
    return caught.value


async def failed_without_put(clients: NcClients, books: httpx.Response, **kwargs: Any) -> ToolError:
    store = Store()
    with respx.mock(assert_all_called=False) as mock:
        found = routes(mock, books, store)
        with pytest.raises(ToolError) as caught:
            await contacts_tools.create(clients, **kwargs)
    assert found["put"].call_count == 0, "no write before the target is clear"
    assert found["other"].call_count == 0
    assert_no_foreign_id(caught.value)
    return caught.value


def assert_no_foreign_id(error: ToolError) -> None:
    text = f"{error.message} {error.hint}"
    assert "_shared_by_" not in text
    assert FOREIGN not in text
    assert OWNER_NAME not in text


# --- input checks: refused before any request ---------------------------------------------

_BAD_CHARS = [0x0A, 0x09, 0x00, 0x7F, 0x85, 0x2028, 0x2029, 0x0D, 0x1B]


@pytest.mark.anyio
@pytest.mark.parametrize(
    "full_name",
    ["", "   ", "x" * 121, chr(0x20AC) * 85],
    ids=["empty", "blank", "121-chars", "255-bytes"],
)
async def test_a_bad_full_name_is_refused_without_a_request(
    clients: NcClients, full_name: str
) -> None:
    await refused_without_request(clients, full_name=full_name)


@pytest.mark.anyio
@pytest.mark.parametrize("code", _BAD_CHARS, ids=[f"U+{c:04X}" for c in _BAD_CHARS])
async def test_a_control_character_in_any_text_is_refused_without_a_request(
    clients: NcClients, code: int
) -> None:
    bad = f"Ada{chr(code)}Lovelace"
    await refused_without_request(clients, full_name=bad)
    await refused_without_request(clients, full_name="Ada", organization=bad)
    await refused_without_request(clients, full_name="Ada", phones=[f"+49{chr(code)}40"])
    await refused_without_request(clients, full_name="Ada", emails=[f"a{chr(code)}@b.de"])
    await refused_without_request(clients, full_name="Ada", addressbook=bad)


@pytest.mark.anyio
async def test_a_lone_surrogate_is_refused_without_a_request(clients: NcClients) -> None:
    await refused_without_request(clients, full_name=f"Ada{chr(0xD800)}")
    await refused_without_request(clients, full_name="Ada", organization=chr(0xDC00))


@pytest.mark.anyio
async def test_the_limits_themselves_are_accepted(clients: NcClients) -> None:
    """Positive control for the caps: 120 characters and 254 bytes pass."""
    result, store, _ = await create_in(
        clients,
        multistatus(own("contacts", "Contacts")),
        full_name="x" * 120,
        organization=chr(0x20AC) * 84 + "ab",
        emails=[f"user{n}@example.org" for n in range(9)] + ["x" * 250 + "@b.c"],
        phones=[str(n) for n in range(10)],
    )
    assert result["created"] is True
    assert len(store.put_requests) == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "emails",
    [
        [f"u{n}@example.org" for n in range(11)],
        [""],
        ["   "],
        ["a b@c.d"],
        ["ab"],
        ["a@@b"],
        ["@b.c"],
        ["a@"],
        ["a@b.c", "x" * 251 + "@b.c"],
        ["A@b.c", "a@B.c"],
    ],
    ids=[
        "eleven",
        "empty",
        "blank",
        "space",
        "too-short",
        "two-at",
        "no-local-part",
        "no-domain",
        "too-long",
        "duplicate-casefolded",
    ],
)
async def test_bad_emails_are_refused_without_a_request(
    clients: NcClients, emails: list[str]
) -> None:
    await refused_without_request(clients, full_name="Ada", emails=emails)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "phones",
    [
        [str(n) for n in range(11)],
        [""],
        ["  "],
        ["abc"],
        ["1" * 65],
        ["+49 40 1234", "+49 40 1234"],
    ],
    ids=["eleven", "empty", "blank", "no-digit", "65-chars", "duplicate"],
)
async def test_bad_phones_are_refused_without_a_request(
    clients: NcClients, phones: list[str]
) -> None:
    await refused_without_request(clients, full_name="Ada", phones=phones)


@pytest.mark.anyio
@pytest.mark.parametrize("organization", ["", "  ", "x" * 121], ids=["empty", "blank", "121"])
async def test_a_bad_organization_is_refused_without_a_request(
    clients: NcClients, organization: str
) -> None:
    await refused_without_request(clients, full_name="Ada", organization=organization)


@pytest.mark.anyio
@pytest.mark.parametrize("addressbook", ["", "  ", "x" * 256], ids=["empty", "blank", "256"])
async def test_a_bad_addressbook_is_refused_without_a_request(
    clients: NcClients, addressbook: str
) -> None:
    await refused_without_request(clients, full_name="Ada", addressbook=addressbook)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "addressbook",
    [
        "z-server-generated--system",
        "z-app-generated--contactsinteraction--recent",
        "Z-Server-Generated--system",
        " z-app-generated--other",
    ],
)
async def test_a_generated_addressbook_is_refused_without_a_request(
    clients: NcClients, addressbook: str
) -> None:
    """Not even the discovery is asked (T-36-05-06)."""
    await refused_without_request(clients, full_name="Ada", addressbook=addressbook)


# --- the target without a name (ENTSCHEID q-36-01 antwort=b selbst_geteilt=nur-nennung) ----


def both_orders(*books: str) -> list[httpx.Response]:
    return [multistatus(*books), multistatus(*reversed(books))]


@pytest.mark.anyio
async def test_target_only_contacts_is_contacts(clients: NcClients) -> None:
    _, store, _ = await create_in(
        clients, multistatus(own("contacts", "Contacts")), full_name="Ada"
    )
    assert written_book(store) == "contacts"


@pytest.mark.anyio
@pytest.mark.parametrize("order", [0, 1])
async def test_target_contacts_wins_over_a_second_own_book_in_any_order(
    clients: NcClients, order: int
) -> None:
    books = both_orders(own("work", "Work"), own("contacts", "Contacts"), shared_writable())
    result, store, _ = await create_in(clients, books[order], full_name="Ada")
    assert written_book(store) == "contacts"
    assert result["addressbook"] == "Contacts"


@pytest.mark.anyio
@pytest.mark.parametrize("order", [0, 1])
async def test_target_without_contacts_is_the_one_own_writable_book(
    clients: NcClients, order: int
) -> None:
    books = both_orders(
        own("family", "Family"), shared_writable(), shared_read_only(), SYSTEM, INTERACTION
    )
    result, store, _ = await create_in(clients, books[order], full_name="Ada")
    assert written_book(store) == "family"
    assert result["addressbook"] == "Family"


@pytest.mark.anyio
@pytest.mark.parametrize("order", [0, 1])
async def test_target_two_own_books_without_contacts_is_an_error_with_both_names(
    clients: NcClients, order: int
) -> None:
    books = both_orders(own("family", "Family"), own("work", "Work"), SYSTEM)
    error = await failed_without_put(clients, books[order], full_name="Ada")
    assert "Family" in error.hint
    assert "Work" in error.hint
    assert "addressbook=" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize("order", [0, 1])
async def test_target_only_shared_writable_books_is_an_error_with_their_names(
    clients: NcClients, order: int
) -> None:
    books = both_orders(
        shared_writable(),
        shared_writable(f"crew_shared_by_{FOREIGN}", "Crew (Bob)"),
        SYSTEM,
        INTERACTION,
    )
    error = await failed_without_put(clients, books[order], full_name="Ada")
    assert f"{SHARED_PUBLIC} (shared)" in error.hint
    assert "Crew (shared)" in error.hint
    assert "addressbook=" in error.hint


@pytest.mark.anyio
async def test_target_contacts_shared_by_this_account_is_not_the_default(
    clients: NcClients,
) -> None:
    error = await failed_without_put(
        clients, multistatus(own("contacts", "Contacts", shared_out=True)), full_name="Ada"
    )
    assert error.reason == REASON_GUARD_TRIPPED
    assert "Contacts" in error.message
    assert "addressbook=" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize("order", [0, 1])
async def test_target_contacts_shared_by_this_account_next_to_another_own_book_is_an_error(
    clients: NcClients, order: int
) -> None:
    """Two own books stay "more than one", whatever the share state of the other one."""
    books = both_orders(own("contacts", "Contacts", shared_out=True), own("work", "Work"))
    error = await failed_without_put(clients, books[order], full_name="Ada")
    assert "Contacts" in error.hint
    assert "Work" in error.hint


@pytest.mark.anyio
async def test_target_contacts_read_only_falls_to_the_one_own_writable_book(
    clients: NcClients,
) -> None:
    books = multistatus(
        _book("contacts", name="Contacts", privileges=_READ, read_only="1"), own("work", "Work")
    )
    _, store, _ = await create_in(clients, books, full_name="Ada")
    assert written_book(store) == "work"


@pytest.mark.anyio
async def test_target_a_generated_book_is_never_the_default(clients: NcClients) -> None:
    error = await failed_without_put(
        clients, multistatus(GENERATED_WRITABLE, SYSTEM, INTERACTION), full_name="Ada"
    )
    assert "Generated" not in error.hint


@pytest.mark.anyio
async def test_without_addressbook_a_fresh_account_gets_the_way_out(clients: NcClients) -> None:
    """36-02: a fresh account has only the system and the interaction book."""
    error = await failed_without_put(clients, multistatus(SYSTEM, INTERACTION), full_name="Ada")
    assert "no own address book" in error.message
    assert "Contacts app" in error.hint
    assert "occ dav:create-addressbook" in error.hint


@pytest.mark.anyio
async def test_without_addressbook_an_account_without_any_book_gets_the_way_out(
    clients: NcClients,
) -> None:
    error = await failed_without_put(clients, multistatus(), full_name="Ada")
    assert error.message == "No address book found for this account."
    assert "Contacts app" in error.hint


# --- the target with a name ---------------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize("name", ["work", "Work Book", "work book", " Work Book "])
async def test_named_by_uri_or_display_name_reaches_the_same_book(
    clients: NcClients, name: str
) -> None:
    books = multistatus(own("contacts", "Contacts"), own("work", "Work Book"))
    result, store, _ = await create_in(clients, books, full_name="Ada", addressbook=name)
    assert written_book(store) == "work"
    assert result["addressbook"] == "Work Book"


@pytest.mark.anyio
async def test_named_shared_writable_book_is_the_target_and_answers_with_its_name(
    clients: NcClients,
) -> None:
    books = multistatus(own("contacts", "Contacts"), shared_writable())
    result, store, _ = await create_in(clients, books, full_name="Ada", addressbook=SHARED_NAME)
    assert written_book(store) == SHARED_URI
    assert result["addressbook"] == SHARED_PUBLIC
    assert FOREIGN not in repr(result)
    assert OWNER_NAME not in repr(result)
    assert "_shared_by_" not in repr(result)


@pytest.mark.anyio
async def test_named_shared_book_does_not_resolve_by_its_uri(clients: NcClients) -> None:
    """The URI carries the account id of the owner; only the name selects a shared book."""
    books = multistatus(own("contacts", "Contacts"), shared_writable())
    error = await failed_without_put(clients, books, full_name="Ada", addressbook=SHARED_URI)
    assert SHARED_PUBLIC in error.hint


@pytest.mark.anyio
async def test_named_shared_read_only_book_is_refused_before_the_put(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Contacts"), shared_read_only())
    error = await failed_without_put(clients, books, full_name="Ada", addressbook=READ_SHARE_NAME)
    assert error.reason == REASON_GUARD_TRIPPED
    assert "does not allow writing" in error.message
    assert READ_SHARE_PUBLIC in error.message


@pytest.mark.anyio
async def test_named_generated_book_by_display_name_is_refused_before_the_put(
    clients: NcClients,
) -> None:
    books = multistatus(own("contacts", "Contacts"), INTERACTION, GENERATED_WRITABLE)
    for name in ("Recently contacted", "Generated"):
        error = await failed_without_put(clients, books, full_name="Ada", addressbook=name)
        assert error.reason == REASON_GUARD_TRIPPED


@pytest.mark.anyio
async def test_named_unknown_book_is_an_error_with_the_writable_names(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Contacts"), shared_writable(), shared_read_only(), SYSTEM)
    error = await failed_without_put(clients, books, full_name="Ada", addressbook="Holiday")
    assert "Contacts" in error.hint
    assert SHARED_PUBLIC in error.hint
    assert READ_SHARE_PUBLIC not in error.hint
    assert "Accounts" not in error.hint


@pytest.mark.anyio
async def test_named_unknown_book_with_a_share_marker_is_not_echoed(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Contacts"))
    await failed_without_put(clients, books, full_name="Ada", addressbook=f"x_shared_by_{FOREIGN}")


@pytest.mark.anyio
async def test_named_two_books_with_the_same_display_name_is_an_error(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Team"), shared_writable(name="Team"))
    error = await failed_without_put(clients, books, full_name="Ada", addressbook="Team")
    assert "more than one" in error.message


@pytest.mark.anyio
async def test_named_own_book_shared_by_this_account_is_allowed(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Contacts", shared_out=True))
    result, store, _ = await create_in(clients, books, full_name="Ada", addressbook="contacts")
    assert written_book(store) == "contacts"
    assert result["created"] is True


# --- shared books under the name their owner gave them (36-08, first live run on nc34) -----

#: As measured on nc34: a test account has its account id as display name, and Nextcloud
#: shows a book shared into the account as "<name> (<owner display name>)".
LIVE_OWNER = "owneracct"
LIVE_RO = "p36live-x-ro"
LIVE_RW = "p36live-x-rw"
LIVE_RO_URI = f"{LIVE_RO}_shared_by_{LIVE_OWNER}"
LIVE_RW_URI = f"{LIVE_RW}_shared_by_{LIVE_OWNER}"


def live_shared_rw(
    name: str = f"{LIVE_RW} ({LIVE_OWNER})",
    uri: str = LIVE_RW_URI,
    owner_display: str = LIVE_OWNER,
) -> str:
    return _book(uri, name=name, owner=LIVE_OWNER, read_only="", owner_display=owner_display)


def live_shared_ro() -> str:
    return _book(
        LIVE_RO_URI,
        name=f"{LIVE_RO} ({LIVE_OWNER})",
        privileges=_READ,
        owner=LIVE_OWNER,
        read_only="1",
        owner_display=LIVE_OWNER,
    )


def live_home() -> httpx.Response:
    return multistatus(own("contacts", "Contacts"), live_shared_ro(), live_shared_rw(), SYSTEM)


def assert_no_live_owner(text: str) -> None:
    assert LIVE_OWNER not in text.casefold()
    assert "_shared_by_" not in text


async def live_refusal(clients: NcClients, books: httpx.Response, **kwargs: Any) -> ToolError:
    error = await failed_without_put(clients, books, **kwargs)
    assert_no_live_owner(f"{error.message} {error.hint}")
    return error


@pytest.mark.anyio
@pytest.mark.parametrize(
    "name", [LIVE_RW, LIVE_RW.upper(), f" {LIVE_RW} ", f"{LIVE_RW} ({LIVE_OWNER})"]
)
async def test_a_shared_book_resolves_by_the_name_its_owner_gave_it_or_as_search_shows_it(
    clients: NcClients, name: str
) -> None:
    """Case geteilt-schreibend-genannt: the plain name and the contacts_search name both work."""
    result, store, _ = await create_in(clients, live_home(), full_name="Ada", addressbook=name)
    assert written_book(store) == LIVE_RW_URI
    assert result["addressbook"] == LIVE_RW
    assert result["confirmed"] is True
    assert_no_live_owner(repr(result))


@pytest.mark.anyio
async def test_a_named_read_only_shared_book_is_refused_by_the_check_with_a_way_out(
    clients: NcClients,
) -> None:
    """Case geteilt-lesend-genannt: refused by this server before the PUT, not "not found"."""
    error = await live_refusal(clients, live_home(), full_name="Ada", addressbook=LIVE_RO)
    assert error.reason == REASON_GUARD_TRIPPED
    assert repr(LIVE_RO) in error.message
    assert "read only" in error.hint
    assert "owner" in error.hint
    assert f"{LIVE_RW} (shared)" in error.hint


@pytest.mark.anyio
@pytest.mark.parametrize(
    "kwargs",
    [
        {},
        {"addressbook": "Holiday"},
        {"addressbook": LIVE_RO},
        {"addressbook": f"{LIVE_RO} ({LIVE_OWNER})"},
        {"addressbook": LIVE_RW_URI},
    ],
    ids=["no-name", "unknown", "read-only", "read-only-as-search-shows-it", "shared-uri"],
)
async def test_no_message_or_hint_names_the_owner_of_a_shared_book(
    clients: NcClients, kwargs: dict[str, Any]
) -> None:
    """Case fremdname: the owner, its account id and the shared URI stay out of every text."""
    books = multistatus(live_shared_ro(), live_shared_rw(), SYSTEM, INTERACTION)
    error = await live_refusal(clients, books, full_name="Ada", **kwargs)
    assert LIVE_RW in error.hint


@pytest.mark.anyio
async def test_a_shared_book_and_an_own_book_of_the_same_name_list_no_owner(
    clients: NcClients,
) -> None:
    books = multistatus(own("contacts", LIVE_RW), live_shared_rw())
    error = await live_refusal(clients, books, full_name="Ada", addressbook=LIVE_RW)
    assert "more than one" in error.message
    assert f"{LIVE_RW} (shared)" in error.hint
    assert f"{LIVE_RW} (uri contacts)" in error.hint


@pytest.mark.anyio
async def test_a_refused_put_into_a_shared_book_names_it_without_its_owner(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(return_value=live_home())
        mock.route(method="PUT", url__startswith=HOME).mock(return_value=httpx.Response(403))
        with pytest.raises(ToolError) as caught:
            await contacts_tools.create(clients, full_name="Ada", addressbook=LIVE_RW)
    assert f"address book {LIVE_RW}." in caught.value.message
    assert_no_live_owner(f"{caught.value.message} {caught.value.hint}")


@pytest.mark.anyio
async def test_an_owner_name_with_parentheses_is_removed_as_one_group(clients: NcClients) -> None:
    books = multistatus(live_shared_rw(name=f"{LIVE_RW} (Bob (IT))", owner_display="Bob (IT)"))
    result, store, _ = await create_in(clients, books, full_name="Ada", addressbook=LIVE_RW)
    assert written_book(store) == LIVE_RW_URI
    assert result["addressbook"] == LIVE_RW
    assert "Bob" not in repr(result)
    assert_no_live_owner(repr(result))


@pytest.mark.anyio
@pytest.mark.parametrize("name", [f"({LIVE_OWNER})", LIVE_RW_URI], ids=["only-owner", "uri"])
async def test_a_shared_book_without_a_name_of_its_own_is_shown_generically(
    clients: NcClients, name: str
) -> None:
    """A display name that is only the owner, or the URI fallback, leaves the neutral text."""
    books = multistatus(own("contacts", "Contacts"), live_shared_rw(name=name))
    error = await live_refusal(clients, books, full_name="Ada", addressbook="Holiday")
    assert "a shared address book (shared)" in error.hint


@pytest.mark.anyio
async def test_an_own_book_keeps_its_parentheses(clients: NcClients) -> None:
    """Only shared books lose the trailing group; an own book is shown as it is named."""
    books = multistatus(own("contacts", "Family (old)"))
    result, store, _ = await create_in(clients, books, full_name="Ada", addressbook="Family (old)")
    assert written_book(store) == "contacts"
    assert result["addressbook"] == "Family (old)"
    error = await failed_without_put(clients, books, full_name="Ada", addressbook="Family")
    assert "Family (old)" in error.hint


# --- writing, reading back, the answer ----------------------------------------------------


@pytest.mark.anyio
async def test_a_contact_is_created_with_one_propfind_one_put_and_one_get(
    clients: NcClients,
) -> None:
    result, store, found = await create_in(
        clients,
        multistatus(own("contacts", "Contacts")),
        full_name="Ada Lovelace",
        emails=["ada@example.org", "ada@work.example"],
        phones=["+49 40 123456"],
        organization="Analytical Engines",
    )
    assert found["propfind"].call_count == 1
    assert found["put"].call_count == 1
    assert found["get"].call_count == 1
    assert found["other"].call_count == 0

    request = store.put_requests[0]
    assert request.headers["If-None-Match"] == "*"
    assert "If-Match" not in request.headers
    match = UUID_VCF.search(request.url.path)
    assert match is not None, "the object name is a fresh UUID plus .vcf"
    uid = match.group(1)
    card = request.content.decode("utf-8")
    assert card_value(card, "UID") == uid
    assert card_value(card, "FN") == "Ada Lovelace"

    assert result == {
        "full_name": "Ada Lovelace",
        "addressbook": "Contacts",
        "emails": ["ada@example.org", "ada@work.example"],
        "phones": ["+49 40 123456"],
        "organization": "Analytical Engines",
        "uid": uid,
        "created": True,
        "confirmed": True,
    }


@pytest.mark.anyio
async def test_empty_optional_fields_are_left_out_of_the_answer(clients: NcClients) -> None:
    result, _, _ = await create_in(
        clients, multistatus(own("contacts", "Contacts")), full_name="Ada"
    )
    assert set(result) == {"full_name", "addressbook", "uid", "created", "confirmed"}
    assert result["confirmed"] is True


@pytest.mark.anyio
async def test_special_characters_come_back_unchanged(clients: NcClients) -> None:
    name = "Jürgen Müller; Söhne, \\ Groß"
    organization = "Ölwerk; Nord, Süd \\ GmbH"
    result, store, _ = await create_in(
        clients,
        multistatus(own("contacts", "Contacts")),
        full_name=name,
        organization=organization,
        emails=["jürgen@straße.example"],
    )
    assert result["confirmed"] is True
    assert result["full_name"] == name
    assert result["organization"] == organization
    assert result["emails"] == ["jürgen@straße.example"]
    card = store.put_requests[0].content.decode("utf-8")
    assert card_value(card, "FN") == "Jürgen Müller\\; Söhne\\, \\\\ Groß"


@pytest.mark.anyio
@pytest.mark.parametrize(
    "store",
    [
        Store(get_status=500),
        Store(get_status=404),
        Store(get_body="this is no card at all"),
        Store(get_body="BEGIN:VCARD\r\nVERSION:3.0\r\nUID:someone-else\r\nFN:Ada\r\nEND:VCARD\r\n"),
        Store(get_body="BEGIN:VCARD\r\nVERSION:3.0\r\nFN:Ada\r\nEND:VCARD\r\n"),
        Store(get_body=""),
    ],
    ids=["get-500", "get-404", "unreadable", "other-uid", "no-uid", "empty"],
)
async def test_a_failing_read_back_is_confirmed_false_and_never_an_error(
    clients: NcClients, store: Store
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        found = routes(mock, multistatus(own("contacts", "Contacts")), store)
        result = await contacts_tools.create(
            clients, full_name="Ada", emails=["ada@example.org"], organization="AE"
        )
    assert found["put"].call_count == 1
    assert result["created"] is True
    assert result["confirmed"] is False
    assert result["full_name"] == "Ada"
    assert result["emails"] == ["ada@example.org"]
    assert result["organization"] == "AE"
    assert result["addressbook"] == "Contacts"
    match = UUID_VCF.search(store.put_requests[0].url.path)
    assert match is not None
    assert result["uid"] == match.group(1)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "error", [httpx.ReadTimeout("slow"), httpx.ConnectError("gone")], ids=["timeout", "network"]
)
async def test_a_read_back_without_an_answer_is_confirmed_false(
    clients: NcClients, error: Exception
) -> None:
    store = Store()
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(own("contacts", "Contacts"))
        )
        put = mock.route(method="PUT", url__startswith=HOME).mock(side_effect=store.put)
        mock.route(method="GET", url__startswith=HOME).mock(side_effect=error)
        result = await contacts_tools.create(clients, full_name="Ada")
    assert put.call_count == 1
    assert result["created"] is True
    assert result["confirmed"] is False


_UID_CONFLICT = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<d:error xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">'
    "<card:no-uid-conflict><d:href>/x.vcf</d:href></card:no-uid-conflict></d:error>"
)


@pytest.mark.anyio
@pytest.mark.parametrize(
    "response",
    [httpx.Response(412, text=""), httpx.Response(409, text=_UID_CONFLICT)],
    ids=["412", "uid-conflict"],
)
async def test_a_conflict_is_reported_after_exactly_one_put(
    clients: NcClients, response: httpx.Response
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(own("contacts", "Contacts"))
        )
        put = mock.route(method="PUT", url__startswith=HOME).mock(return_value=response)
        get = mock.route(method="GET", url__startswith=HOME).mock(return_value=httpx.Response(500))
        with pytest.raises(ConflictError):
            await contacts_tools.create(clients, full_name="Ada")
    assert put.call_count == 1, "no second attempt with a new UID"
    assert get.call_count == 0


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("status", "reason", "words"),
    [
        (404, REASON_UNKNOWN_ID, "was not found or does not allow writing"),
        (403, REASON_PERMISSION_DENIED, "No permission to write"),
    ],
)
async def test_a_server_refusal_of_the_put_names_the_book_and_not_its_uri(
    clients: NcClients, status: int, reason: str, words: str
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(own("contacts", "Contacts"), shared_writable())
        )
        put = mock.route(method="PUT", url__startswith=HOME).mock(
            return_value=httpx.Response(status, text="")
        )
        with pytest.raises(ToolError) as caught:
            await contacts_tools.create(clients, full_name="Ada", addressbook=SHARED_NAME)
    assert put.call_count == 1
    assert caught.value.reason == reason
    assert words in caught.value.message
    assert f"address book {SHARED_PUBLIC}" in caught.value.message
    assert_no_foreign_id(caught.value)


@pytest.mark.anyio
async def test_two_calls_with_the_same_input_create_two_uids(clients: NcClients) -> None:
    books = multistatus(own("contacts", "Contacts"))
    first, _, _ = await create_in(clients, books, full_name="Ada")
    second, _, _ = await create_in(clients, books, full_name="Ada")
    assert first["uid"] != second["uid"]


@pytest.mark.anyio
async def test_contacts_search_finds_the_created_card(clients: NcClients) -> None:
    """CONT-05 round trip: the REPORT answers the stored card as sabre does (3.0)."""
    books = multistatus(own("contacts", "Contacts"))
    created, store, _ = await create_in(
        clients,
        books,
        full_name="Grace Hopper",
        emails=["grace@navy.example"],
        phones=["+1 555 0100"],
        organization="Navy",
    )
    ((path, stored),) = store.cards.items()
    address_data = as_sabre_3(stored).replace("&", "&amp;").replace("<", "&lt;")
    report = (
        '<?xml version="1.0"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">'
        f"<d:response><d:href>{path}</d:href><d:propstat><d:prop>"
        f'<d:getetag>"e1"</d:getetag><card:address-data>{address_data}</card:address-data>'
        "</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        "</d:multistatus>"
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(return_value=books)
        mock.route(method="REPORT", url=f"{HOME}contacts/").mock(
            return_value=httpx.Response(
                207, text=report, headers={"Content-Type": "application/xml"}
            )
        )
        found = await contacts_tools.search(clients, "grace")

    assert found["count"] == 1
    hit = found["contacts"][0]
    for field in ("full_name", "emails", "phones", "organization", "addressbook", "uid"):
        assert hit[field] == created[field], field

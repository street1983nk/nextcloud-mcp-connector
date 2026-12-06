"""contacts_search and contacts_create name shared books by the owner display name.

ENTSCHEID t-36-f-07=b (D-36.1-01, D-36.1-02): both discoveries of the contacts family ask
for ``{http://nextcloud.com/ns}owner-displayname``, and a book shared into the account is
shown without exactly " (<that name>)" at its end, or with the neutral word "a shared
address book". The owner forms below are the ones of 36.1-RULES.md section 9a, among them
the samples of T-36-F-05 and the two of T-36-F-07 ("x) (y", "Bob) Team2 (Al") that the old
parenthesis rule could not handle.

Every answer, ``degraded`` entry, message and hint goes through the scanner of this file,
not through a helper of the code base (R9). Each test names the line of the inventory
``raw/36.1-01-inventur.txt`` it covers in a comment ``ort=``.
"""

import base64
import json
import re
from typing import Any
from urllib.parse import unquote

import httpx
import pytest
import respx
from lxml import etree

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import contacts as contacts_tools

BASE = "http://nc.test"
LOGIN = "alice@example.org"
ACCOUNT = "u-alice-0001"
SECRET = "app-password-test"
HOME_PATH = f"/remote.php/dav/addressbooks/users/{ACCOUNT}/"
HOME = f"{BASE}{HOME_PATH}"

DAV = "DAV:"
NX = "http://nextcloud.com/ns"

#: The account id of the owner of every shared book; it must not show up anywhere.
OWNER_ID = "aliceSECRETID"
TEAM_URI = f"team_shared_by_{OWNER_ID}"
BOARD_URI = f"board_shared_by_{OWNER_ID}"
DESK_URI = f"desk_shared_by_{OWNER_ID}"
CREW_HREF = f"a%5Cb_shared_by_{OWNER_ID}"
NEUTRAL = "a shared address book"

OWNER_FORMS = [
    "Bob :)",
    "Bob)",
    "(Bob",
    "Bob ((x)",
    "x) (y",
    "Bob) Team2 (Al",
    "B" + chr(0xE4) + "rbel) (Probe :)",
    OWNER_ID,
]

UID_CONFLICT = (
    '<?xml version="1.0"?><d:error xmlns:d="DAV:" '
    'xmlns:card="urn:ietf:params:xml:ns:carddav"><card:no-uid-conflict/></d:error>'
)

_WRITE = ("bind", "read", "unbind", "write", "write-properties")
_READ = ("read", "read-acl", "read-current-user-privilege-set", "write-properties")


# --------------------------------------------------------------------------------------
# The scanner of this file
# --------------------------------------------------------------------------------------

_SPLIT = re.compile(r"[()\s]+")
_SEGMENT = re.compile(r"[A-Za-z0-9+/=_%-]{8,}")


def _decoded_views(text: str) -> list[str]:
    views = [text, unquote(text)]
    for candidate in _SEGMENT.findall(text) + _SEGMENT.findall(unquote(text)):
        for piece in candidate.split("/"):
            if len(piece) < 8:
                continue
            padded = piece + "=" * (-len(piece) % 4)
            for decoder in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    views.append(decoder(padded).decode("utf-8", errors="ignore"))
                except ValueError:
                    continue
    return views


def leaks(output: str, *, owner: str, collection: str = "Team") -> list[str]:
    """The owner, each part of it from three characters, the account id or the marker."""
    needles = {owner.strip(), OWNER_ID, "_shared_by_"}
    for part in _SPLIT.split(owner):
        if len(part) >= 3 and part.casefold() not in collection.casefold():
            needles.add(part)
    found: list[str] = []
    for view in _decoded_views(output):
        folded = view.casefold()
        for needle in needles:
            if needle and needle.casefold() in folded and needle not in found:
                found.append(needle)
    return found


def dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def error_text(error: ToolError) -> str:
    return f"{error.message} {error.hint}"


def test_the_scanner_finds_the_owner_raw_and_in_a_base64_link() -> None:
    assert leaks("Team (Bob :))", owner="Bob :)")
    path = f"/remote.php/dav/addressbooks/users/alice/{TEAM_URI}/"
    link = "http://nc.test/x/" + base64.urlsafe_b64encode(path.encode()).decode()
    assert "_shared_by_" not in link
    assert leaks(link, owner="Bob")


# --------------------------------------------------------------------------------------
# Discovery fixtures, one helper for both bodies
# --------------------------------------------------------------------------------------


def _book(
    href_name: str,
    *,
    name: str | None,
    owner_display: str | None = None,
    owner: str | None = OWNER_ID,
    privileges: tuple[str, ...] = _WRITE,
    read_only: str | None = None,
) -> str:
    privilege_xml = "".join(f"<d:privilege><d:{p}/></d:privilege>" for p in privileges)
    found = [
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>",
        f"<d:current-user-privilege-set>{privilege_xml}</d:current-user-privilege-set>",
        "<oc:invite/>",
    ]
    if name is not None:
        found.append(f"<d:displayname>{name}</d:displayname>")
    if owner is not None:
        found.append(f"<oc:owner-principal>principals/users/{owner}</oc:owner-principal>")
    if read_only is not None:
        found.append(f"<oc:read-only>{read_only}</oc:read-only>")
    if owner_display is not None:
        found.append(f"<nx:owner-displayname>{owner_display}</nx:owner-displayname>")
    return (
        f"<d:response><d:href>{HOME_PATH}{href_name}/</d:href>"
        f"<d:propstat><d:prop>{''.join(found)}</d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def own(uri: str, name: str, *, owner_display: str | None = None) -> str:
    return _book(uri, name=name, owner=None, owner_display=owner_display)


def multistatus(*responses: str) -> httpx.Response:
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav" xmlns:nx="http://nextcloud.com/ns">'
        f"<d:response><d:href>{HOME_PATH}</d:href><d:propstat><d:prop>"
        "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        + "".join(responses)
        + "</d:multistatus>"
    )
    return httpx.Response(
        207, content=body.encode("utf-8"), headers={"Content-Type": "application/xml"}
    )


def hits(name: str) -> httpx.Response:
    card = (
        f"BEGIN:VCARD&#13;\nVERSION:3.0&#13;\nUID:u-{name}&#13;\nFN:{name}&#13;\nEND:VCARD&#13;\n"
    )
    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav"><d:response>'
        f"<d:href>/x/{name}.vcf</d:href><d:propstat><d:prop>"
        f"<card:address-data>{card}</card:address-data></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, LOGIN, SECRET, account_id=ACCOUNT),
    )


def asked_properties(body: bytes) -> set[str]:
    """The tags below ``d:prop`` of a PROPFIND body, read here and not from the builder."""
    root = etree.fromstring(body)
    assert root.tag == f"{{{DAV}}}propfind"
    prop = root.find(f"{{{DAV}}}prop")
    assert prop is not None
    return {str(child.tag) for child in prop}


# --------------------------------------------------------------------------------------
# contacts_search
# --------------------------------------------------------------------------------------


def search_home(owner: str) -> httpx.Response:
    return multistatus(
        own("contacts", "Kontakte"),
        _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner),
        _book(BOARD_URI, name=f"Board ({owner})"),
        _book(DESK_URI, name=None, owner_display=owner),
    )


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_search_hits_name_shared_books_by_the_owner_display(
    clients: NcClients, owner: str
) -> None:
    # ort=carddav.py:172 (label), carddav.py:331 (no display name), contacts.py:138
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(return_value=search_home(owner))
        mock.route(method="REPORT", url=f"{HOME}contacts/").mock(return_value=hits("Meier Own"))
        mock.route(method="REPORT", url=f"{HOME}{TEAM_URI}/").mock(return_value=hits("Meier T"))
        mock.route(method="REPORT", url=f"{HOME}{BOARD_URI}/").mock(return_value=hits("Meier B"))
        mock.route(method="REPORT", url=f"{HOME}{DESK_URI}/").mock(return_value=hits("Meier D"))

        result = await contacts_tools.search(clients, "meier")

    books = {contact["full_name"]: contact["addressbook"] for contact in result["contacts"]}
    assert books == {
        "Meier Own": "Kontakte",
        "Meier T": "Team",
        "Meier B": NEUTRAL,
        "Meier D": NEUTRAL,
    }
    assert leaks(dump(result), owner=owner) == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_search_degraded_books_name_no_owner(clients: NcClients, owner: str) -> None:
    # ort=contacts.py:97 (degraded), carddav.py:816 (label in the check)
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(
                own("contacts", "Kontakte"),
                _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner),
                _book(BOARD_URI, name=f"Board ({owner})"),
                _book(CREW_HREF, name=f"Crew ({owner})", owner_display=owner),
            )
        )
        mock.route(method="REPORT", url=f"{HOME}contacts/").mock(return_value=hits("Meier Own"))
        mock.route(method="REPORT", url=f"{HOME}{TEAM_URI}/").mock(return_value=httpx.Response(403))
        mock.route(method="REPORT", url=f"{HOME}{BOARD_URI}/").mock(
            return_value=httpx.Response(500)
        )
        other = mock.route().mock(return_value=httpx.Response(500))

        result = await contacts_tools.search(clients, "meier")

    assert other.call_count == 0
    assert sorted(item["addressbook"] for item in result["degraded"]) == [
        "Crew",
        "Team",
        NEUTRAL,
    ]
    assert leaks(dump(result), owner=owner, collection="Team Crew") == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_search_with_every_book_failing_names_no_owner(
    clients: NcClients, owner: str
) -> None:
    # ort=contacts.py:106 (hint from the reasons)
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(
                _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner),
                _book(BOARD_URI, name=f"Board ({owner})"),
                _book(CREW_HREF, name=f"Crew ({owner})", owner_display=owner),
            )
        )
        mock.route(method="REPORT").mock(return_value=httpx.Response(403))
        with pytest.raises(ToolError) as caught:
            await contacts_tools.search(clients, "meier")

    assert caught.value.message == "None of the address books could be read."
    assert "Team" in caught.value.hint
    assert leaks(error_text(caught.value), owner=owner, collection="Team Crew") == []


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("name", "owner_display", "expected"),
    [
        ("Team (Bob)", "Carol", NEUTRAL),
        ("Team (Bob)", "", NEUTRAL),
        ("Team(Bob)", "Bob", NEUTRAL),
        ("Team (x) (y)", "y", "Team (x)"),
    ],
)
async def test_search_cuts_only_the_exact_owner_display(
    clients: NcClients, name: str, owner_display: str, expected: str
) -> None:
    # ort=carddav.py:172, NAMENSREGEL carddav.py:172
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(_book(TEAM_URI, name=name, owner_display=owner_display))
        )
        mock.route(method="REPORT", url=f"{HOME}{TEAM_URI}/").mock(return_value=hits("Meier T"))
        result = await contacts_tools.search(clients, "meier")

    assert [contact["addressbook"] for contact in result["contacts"]] == [expected]
    assert OWNER_ID not in dump(result)
    assert "_shared_by_" not in dump(result)


@pytest.mark.anyio
async def test_search_keeps_an_own_book_as_it_is_named(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(own("contacts", "Family (Alice)", owner_display="Alice"))
        )
        mock.route(method="REPORT", url=f"{HOME}contacts/").mock(return_value=hits("Meier F"))
        result = await contacts_tools.search(clients, "meier")

    assert [contact["addressbook"] for contact in result["contacts"]] == ["Family (Alice)"]


@pytest.mark.anyio
async def test_the_search_discovery_asks_for_the_owner_display_name(clients: NcClients) -> None:
    # DISCOVERY rumpf=carddav.py:build_discovery_body
    with respx.mock(assert_all_called=True) as mock:
        route = mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(own("contacts", "Kontakte"))
        )
        mock.route(method="REPORT", url=f"{HOME}contacts/").mock(return_value=hits("Meier Own"))
        await contacts_tools.search(clients, "meier")

    asked = asked_properties(route.calls[0].request.content)
    assert asked == {
        f"{{{DAV}}}displayname",
        f"{{{DAV}}}resourcetype",
        f"{{{NX}}}owner-displayname",
    }


# --------------------------------------------------------------------------------------
# contacts_create
# --------------------------------------------------------------------------------------


def create_home(owner: str, *extra: str) -> httpx.Response:
    return multistatus(
        own("contacts", "Kontakte"),
        _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner, read_only=""),
        _book(
            BOARD_URI,
            name=f"Board ({owner})",
            owner_display=owner,
            privileges=_READ,
            read_only="1",
        ),
        _book(DESK_URI, name=f"Desk ({owner})", read_only=""),
        *extra,
    )


class Store:
    """PUT keeps the card, GET answers it, or a fixed status for the PUT."""

    def __init__(self, put_status: int = 201, put_body: str = "") -> None:
        self.cards: dict[str, str] = {}
        self.put_paths: list[str] = []
        self.put_status = put_status
        self.put_body = put_body

    def put(self, request: httpx.Request) -> httpx.Response:
        self.put_paths.append(request.url.path)
        if self.put_status != 201:
            return httpx.Response(self.put_status, text=self.put_body)
        self.cards[request.url.path] = request.content.decode("utf-8")
        return httpx.Response(201, headers={"ETag": '"e1"'})

    def get(self, request: httpx.Request) -> httpx.Response:
        stored = self.cards.get(request.url.path)
        if stored is None:
            return httpx.Response(404, text="")
        return httpx.Response(200, text=stored)


async def run_create(
    clients: NcClients, books: httpx.Response, store: Store, **kwargs: Any
) -> dict[str, Any]:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(return_value=books)
        mock.route(method="PUT", url__startswith=HOME).mock(side_effect=store.put)
        mock.route(method="GET", url__startswith=HOME).mock(side_effect=store.get)
        other = mock.route().mock(return_value=httpx.Response(500))
        try:
            return await contacts_tools.create(clients, full_name="Ada", **kwargs)
        finally:
            assert other.call_count == 0


async def create_error(
    clients: NcClients, books: httpx.Response, store: Store, **kwargs: Any
) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await run_create(clients, books, store, **kwargs)
    return caught.value


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
@pytest.mark.parametrize("named", ["public", "full"])
async def test_create_in_a_named_shared_book_answers_with_its_public_name(
    clients: NcClients, owner: str, named: str
) -> None:
    # ort=contacts.py:222 (answer), contacts.py:508 (read back), NAMENSREGEL contacts.py:488
    store = Store()
    wanted = "Team" if named == "public" else f"Team ({owner})"
    result = await run_create(clients, create_home(owner), store, addressbook=wanted)

    assert len(store.put_paths) == 1
    assert store.put_paths[0].startswith(f"{HOME_PATH}{TEAM_URI}/")
    assert result["addressbook"] == "Team"
    assert result["confirmed"] is True
    assert leaks(dump(result), owner=owner) == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_create_candidates_of_an_ambiguous_name_name_no_owner(
    clients: NcClients, owner: str
) -> None:
    # ort=contacts.py:469 (candidates)
    books = multistatus(
        own("contacts", "Team"),
        _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner, read_only=""),
    )
    error = await create_error(clients, books, Store(), addressbook="Team")
    assert "more than one" in error.message
    assert "Team (shared)" in error.hint
    assert "Team (uri contacts)" in error.hint
    assert leaks(error_text(error), owner=owner) == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_create_without_an_own_book_lists_shared_books_without_owner(
    clients: NcClients, owner: str
) -> None:
    # ort=contacts.py:455 (writable hint)
    books = multistatus(
        _book(TEAM_URI, name=f"Team ({owner})", owner_display=owner, read_only=""),
        _book(DESK_URI, name=f"Desk ({owner})", read_only=""),
    )
    error = await create_error(clients, books, Store())
    assert "Team (shared)" in error.hint
    assert f"{NEUTRAL} (shared)" in error.hint
    assert leaks(error_text(error), owner=owner) == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_create_refuses_a_read_only_shared_book_without_owner(
    clients: NcClients, owner: str
) -> None:
    # ort=contacts.py:384 (quoted label)
    store = Store()
    error = await create_error(clients, create_home(owner), store, addressbook="Board")
    assert store.put_paths == []
    assert "'Board'" in error.message
    assert leaks(error_text(error), owner=owner, collection="Board Team") == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_create_with_an_unknown_name_lists_no_owner(clients: NcClients, owner: str) -> None:
    # ort=contacts.py:419 (echo), contacts.py:455
    error = await create_error(clients, create_home(owner), Store(), addressbook="Holiday")
    assert "Team (shared)" in error.hint
    assert f"{NEUTRAL} (shared)" in error.hint
    assert leaks(error_text(error), owner=owner) == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
async def test_create_into_a_backslash_uri_names_no_owner(clients: NcClients, owner: str) -> None:
    # ort=carddav.py:197 (safe_segment) on a book named by its public name
    store = Store()
    books = create_home(
        owner, _book(CREW_HREF, name=f"Crew ({owner})", owner_display=owner, read_only="")
    )
    error = await create_error(clients, books, store, addressbook="Crew")
    assert store.put_paths == []
    assert leaks(error_text(error), owner=owner, collection="Crew") == []


@pytest.mark.anyio
@pytest.mark.parametrize("owner", OWNER_FORMS)
@pytest.mark.parametrize(
    ("status", "body"),
    [
        (403, ""),
        (404, ""),
        (412, ""),
        (409, UID_CONFLICT),
    ],
    ids=["403", "404", "412", "409-uid"],
)
async def test_a_refused_put_into_a_shared_book_names_no_owner(
    clients: NcClients, owner: str, status: int, body: str
) -> None:
    # ort=carddav.py:632 (CARD_WORDING), carddav.py:748 (taken UID)
    store = Store(put_status=status, put_body=body)
    error = await create_error(clients, create_home(owner), store, addressbook="Team")
    assert len(store.put_paths) == 1
    assert "Team" in error.message
    assert leaks(error_text(error), owner=owner) == []


@pytest.mark.anyio
async def test_the_write_discovery_asks_for_the_owner_display_name(clients: NcClients) -> None:
    # DISCOVERY rumpf=carddav.py:build_write_discovery_body
    with respx.mock(assert_all_called=False) as mock:
        route = mock.route(method="PROPFIND", url=HOME).mock(
            return_value=multistatus(_book(TEAM_URI, name="Team (Bob)", read_only="1"))
        )
        with pytest.raises(ToolError):
            await contacts_tools.create(clients, full_name="Ada")

    asked = asked_properties(route.calls[0].request.content)
    assert asked == {
        f"{{{DAV}}}displayname",
        f"{{{DAV}}}resourcetype",
        f"{{{DAV}}}current-user-privilege-set",
        "{http://owncloud.org/ns}owner-principal",
        "{http://owncloud.org/ns}read-only",
        "{http://owncloud.org/ns}invite",
        f"{{{NX}}}owner-displayname",
    }

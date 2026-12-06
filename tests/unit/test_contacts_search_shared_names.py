"""contacts_search names a book shared into the account without its owner (T-36-F-02).

Nextcloud shows a shared book as "<name> (<owner display name>)" and its URI carries the
account id of the owner after ``_shared_by_``. Since the owner decision of 2026-11-27
(ENTSCHEID threat-T-36-F-02 antwort=gap) contacts_search answers like contacts_create:
the name the owner gave the book, a neutral label when there is none, never the owner and
never the URI, in the hits, in ``degraded`` and in the reason of a failed book.
"""

import httpx
import pytest
import respx

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import carddav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import contacts as contacts_tools

BASE = "http://nc.test"
OWNER = "owneracct"
HOME = f"{BASE}/remote.php/dav/addressbooks/users/alice/"
OWN = f"{HOME}contacts/"
SHARED = f"{HOME}team_shared_by_{OWNER}/"
NAMELESS = f"{HOME}board_shared_by_{OWNER}/"


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, "alice", "app-password-test"),
    )


def _book(href: str, name: str | None, owner_display: str | None = None) -> str:
    display = f"<d:displayname>{name}</d:displayname>" if name is not None else ""
    # ENTSCHEID t-36-f-07: the discovery delivers the owner display name of a shared book.
    if owner_display is not None:
        display += f"<nx:owner-displayname>{owner_display}</nx:owner-displayname>"
    return (
        f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>"
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>"
        f"{display}</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def _home(*books: str) -> httpx.Response:
    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav" xmlns:nx="http://nextcloud.com/ns">'
        + _book("/remote.php/dav/addressbooks/users/alice/", None)
        + "".join(books)
        + "</d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


def _hits(name: str) -> httpx.Response:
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


def _texts(value: object) -> str:
    return repr(value)


@pytest.mark.anyio
async def test_a_hit_in_a_shared_book_names_the_book_without_its_owner(
    clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=_home(
                _book("/remote.php/dav/addressbooks/users/alice/contacts/", "Contacts"),
                _book(
                    f"/remote.php/dav/addressbooks/users/alice/team_shared_by_{OWNER}/",
                    f"Team Alpha ({OWNER})",
                    OWNER,
                ),
            )
        )
        mock.route(method="REPORT", url=OWN).mock(return_value=_hits("Meier Own"))
        mock.route(method="REPORT", url=SHARED).mock(return_value=_hits("Meier Team"))

        result = await contacts_tools.search(clients, "meier")

    books = sorted(contact["addressbook"] for contact in result["contacts"])
    assert books == ["Contacts", "Team Alpha"]
    assert OWNER not in _texts(result)
    assert "_shared_by_" not in _texts(result)


@pytest.mark.anyio
async def test_a_shared_book_without_a_name_is_shown_neutrally(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=_home(
                _book(f"/remote.php/dav/addressbooks/users/alice/board_shared_by_{OWNER}/", None),
            )
        )
        mock.route(method="REPORT", url=NAMELESS).mock(return_value=_hits("Meier Board"))

        result = await contacts_tools.search(clients, "meier")

    assert [contact["addressbook"] for contact in result["contacts"]] == ["a shared address book"]
    assert OWNER not in _texts(result)


@pytest.mark.anyio
async def test_a_failing_shared_book_is_degraded_without_its_owner(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=_home(
                _book("/remote.php/dav/addressbooks/users/alice/contacts/", "Contacts"),
                _book(
                    f"/remote.php/dav/addressbooks/users/alice/team_shared_by_{OWNER}/",
                    f"Team Alpha ({OWNER})",
                    OWNER,
                ),
            )
        )
        mock.route(method="REPORT", url=OWN).mock(return_value=_hits("Meier Own"))
        mock.route(method="REPORT", url=SHARED).mock(return_value=httpx.Response(403))

        result = await contacts_tools.search(clients, "meier")

    assert [item["addressbook"] for item in result["degraded"]] == ["Team Alpha"]
    assert OWNER not in _texts(result)
    assert "_shared_by_" not in _texts(result)


@pytest.mark.anyio
async def test_all_books_failing_raise_without_the_owner(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=_home(
                _book(
                    f"/remote.php/dav/addressbooks/users/alice/team_shared_by_{OWNER}/",
                    f"Team Alpha ({OWNER})",
                    OWNER,
                ),
            )
        )
        mock.route(method="REPORT", url=SHARED).mock(return_value=httpx.Response(403))

        with pytest.raises(ToolError) as caught:
            await contacts_tools.search(clients, "meier")

    text = f"{caught.value.message} {caught.value.hint}"
    assert OWNER not in text
    assert "_shared_by_" not in text


@pytest.mark.parametrize(
    ("display_name", "shared", "expected"),
    [
        ("Team Alpha (owneracct)", True, "Team Alpha"),
        ("Team (Berlin) (owneracct)", True, "Team (Berlin)"),
        ("Team (Berlin)", False, "Team (Berlin)"),
        ("Plain", True, "a shared address book"),
        ("(owneracct)", True, "a shared address book"),
        ("team_shared_by_owneracct", True, "a shared address book"),
        ("contacts", False, "contacts"),
    ],
)
def test_the_public_name_is_one_helper_for_both_tools(
    display_name: str, shared: bool, expected: str
) -> None:
    # ENTSCHEID t-36-f-07: the owner display name of the discovery decides what is cut.
    result = carddav.public_name(display_name, shared=shared, owner_display=OWNER)
    assert result == expected
    if shared:
        assert OWNER not in result
        assert "_shared_by_" not in result

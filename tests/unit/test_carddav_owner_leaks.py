"""No account id of a book owner in names or messages (T-36-F-04, T-36-F-05).

Samples of the independent audit of phase 36 (secure-phase 36, 416a3303): a shared name
that is not exactly "<name> (<owner>)" with balanced parentheses kept the owner, and a
discovered URI with a backslash came back verbatim in the message of ``safe_segment``.
Owner decision 2026-11-27 (500e8212): both are closed as gaps.
"""

import httpx
import pytest
import respx

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import carddav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import contacts as contacts_tools

OWNER_ID = "aliceSECRETID"
LABEL = carddav.SHARED_LABEL
BASE = "http://nc.test"
HOME = f"{BASE}/remote.php/dav/addressbooks/users/alice/"
OWN = f"{HOME}contacts/"


@pytest.mark.parametrize(
    ("display_name", "expected"),
    [
        ("Team (Alice)", "Team"),
        ("Team (Alice (IT))", "Team"),
        (f"Team ({OWNER_ID})", "Team"),
        ("Team (Berlin) (Alice)", "Team (Berlin)"),
        ("Team (Bob :))", LABEL),
        ("Team (Bob))", LABEL),
        ("Team ((Bob)", LABEL),
        ("Team (Bob ((x))", LABEL),
        ("Te(am (Alice)", LABEL),
        ("Team(Alice)", LABEL),
        ("(Alice)", LABEL),
        ("Plain", LABEL),
        ("", LABEL),
    ],
)
def test_a_shared_name_keeps_only_the_exact_nextcloud_form(
    display_name: str, expected: str
) -> None:
    assert carddav.public_name(display_name, shared=True) == expected


@pytest.mark.parametrize("display_name", ["Team (Bob))", "Plain", "Team ((Bob)", "Kontakte"])
def test_an_own_name_is_shown_as_it_is(display_name: str) -> None:
    assert carddav.public_name(display_name, shared=False) == display_name


@pytest.mark.parametrize(
    "value",
    [f"a\\b_shared_by_{OWNER_ID}", f"a/b_shared_by_{OWNER_ID}", ".", ".."],
)
def test_safe_segment_never_echoes_the_value(value: str) -> None:
    with pytest.raises(ToolError) as caught:
        carddav.safe_segment(value, "address book")
    text = f"{caught.value.message} {caught.value.hint}"
    assert OWNER_ID not in text
    assert "_shared_by_" not in text
    if value in (".", ".."):
        assert repr(value) not in text


def _book(href: str, name: str | None) -> str:
    display = f"<d:displayname>{name}</d:displayname>" if name is not None else ""
    return (
        f"<d:response><d:href>{href}</d:href><d:propstat><d:prop>"
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>"
        f"{display}</d:prop><d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def _home(*books: str) -> httpx.Response:
    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav">'
        + _book("/remote.php/dav/addressbooks/users/alice/", None)
        + "".join(books)
        + "</d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


def _empty() -> httpx.Response:
    body = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"/>'
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


@pytest.mark.anyio
async def test_a_backslash_uri_of_a_shared_book_stays_out_of_the_search_answer() -> None:
    clients = NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, "alice", "app-password-test"),
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=_home(
                _book("/remote.php/dav/addressbooks/users/alice/contacts/", "Kontakte"),
                _book(
                    f"/remote.php/dav/addressbooks/users/alice/a%5Cb_shared_by_{OWNER_ID}/",
                    "Team (Alice)",
                ),
            )
        )
        mock.route(method="REPORT", url=OWN).mock(return_value=_empty())

        result = await contacts_tools.search(clients, "meier")

    assert [item["addressbook"] for item in result["degraded"]] == ["Team"]
    assert OWNER_ID not in repr(result)
    assert "_shared_by_" not in repr(result)

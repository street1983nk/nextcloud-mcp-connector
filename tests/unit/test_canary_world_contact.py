"""The ledger kind ``contact`` of the canary world, without a live setup (plan 36-07).

``contacts_create`` leaves a CardDAV card behind, and the canary books it as kind ``contact``
with the UID the tool answered (``card`` stays the Deck card). The cleanup of the world looks
for ``<uid>.vcf`` in the own address books of the account, deletes the one card it finds and
reads its 404 back. These cases pin that path with a scripted harness: the kind is accepted,
an unknown kind still raises, a card found exactly once is deleted and read back, a card found
in no book, in two books or behind a network error is a residue line and deletes nothing, and
the parser of the harness keeps shares and generated books out of "own".

They live here and not in ``tests/integration/test_canary_world.py``, because the shared
conftest skips every test below ``tests/integration`` when ``NC_MCP_URL`` is unset, and these
have to run in every unit run.
"""

from typing import Any

import canary_world as cw
import httpx
import pytest

UID = "0b6a2f4e-1c5d-4e8f-9a7b-3c2d1e0f9a8b"
HOME = "https://cloud.example/remote.php/dav/addressbooks/users/alice/"
ENV = cw.LiveEnv("https://cloud.example", "alice", "app-password")


class FakeHarness(cw.Harness):
    """A harness whose answers are scripted: no network, every request noted."""

    def __init__(self, urls: list[str] | Exception) -> None:
        super().__init__(ENV)
        self.urls = urls
        self.sent: list[tuple[str, str]] = []
        self.gone: set[str] = set()

    def contact_urls(self, uid: str) -> list[str]:
        if isinstance(self.urls, Exception):
            raise self.urls
        return list(self.urls)

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        self.sent.append((method, url))
        if method == "DELETE":
            self.gone.add(url)
            return httpx.Response(204)
        return httpx.Response(404 if url in self.gone else 207)


def a_world(harness: cw.Harness) -> cw.World:
    return cw.World(
        h="h1",
        stamm="kanarie28xtest",
        marker="mk-test",
        control_marker="mk-kontrolle",
        env=ENV,
        harness=harness,
    )


def deletes(harness: FakeHarness) -> list[str]:
    return [url for method, url in harness.sent if method == "DELETE"]


def test_contact_is_a_ledger_kind_and_card_stays_the_deck_card() -> None:
    assert "contact" in cw.WRITE_KINDS
    assert "card" in cw.WRITE_KINDS
    world = a_world(FakeHarness([]))
    world.register_tool_write("contact", UID)
    assert world.writes_ledger == [f"contact {UID}"]


def test_an_unknown_kind_still_raises() -> None:
    world = a_world(FakeHarness([]))
    with pytest.raises(ValueError, match="unknown write kind"):
        world.register_tool_write("vcard", UID)
    with pytest.raises(ValueError, match="not a usable id"):
        world.register_tool_write("contact", f"{UID} x")
    assert world.writes_ledger == []


def test_the_cleanup_of_a_contact_deletes_its_one_card_and_reads_404() -> None:
    url = f"{HOME}contacts/{UID}.vcf"
    harness = FakeHarness([url])
    cleanup = cw.Cleanup()
    cw._add_tool_write(cleanup, harness, f"contact {UID}")

    lines = cleanup.run()

    assert lines == [f"CLEANUP tool contact {UID}: 404"]
    assert cw.cleanup_ok(lines[0])
    assert deletes(harness) == [url]


@pytest.mark.parametrize(
    "found",
    [
        [],
        [f"{HOME}contacts/{UID}.vcf", f"{HOME}zweites/{UID}.vcf"],
        httpx.ConnectError("refused"),
    ],
    ids=["in-keinem-buch", "in-zwei-buechern", "netzfehler"],
)
def test_a_contact_not_found_exactly_once_is_a_residue_and_deletes_nothing(
    found: list[str] | Exception,
) -> None:
    harness = FakeHarness(found)
    cleanup = cw.Cleanup()
    cw._add_tool_write(cleanup, harness, f"contact {UID}")

    lines = cleanup.run()

    assert len(lines) == 1
    assert "nicht aufgeloest" in lines[0]
    assert not cw.cleanup_ok(lines[0])
    assert deletes(harness) == []


def test_own_addressbooks_leave_out_shared_and_generated_books() -> None:
    """The parser of the harness on the shape of a real home: own books only."""

    def entry(uri: str, *, book: bool = True) -> str:
        kind = "<d:collection/><card:addressbook/>" if book else "<d:collection/>"
        return (
            f"<d:response><d:href>/remote.php/dav/addressbooks/users/alice/{uri}</d:href>"
            f"<d:propstat><d:prop><d:resourcetype>{kind}</d:resourcetype></d:prop>"
            "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        )

    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav">'
        + entry("", book=False)
        + entry("contacts/")
        + entry("team%20buch/")
        + entry("geteilt_shared_by_bob/")
        + entry("z-server-generated--system/")
        + entry("z-app-generated--contactsinteraction--recent/")
        + "</d:multistatus>"
    ).encode()
    seen: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append(f"{request.method} {request.headers.get('Depth')} {request.url.path}")
        return httpx.Response(207, content=body)

    harness = cw.Harness(ENV)
    harness.http.close()
    harness.http = httpx.Client(transport=httpx.MockTransport(answer))
    try:
        assert harness.own_addressbooks() == ["contacts", "team buch"]
    finally:
        harness.close()
    assert seen == ["PROPFIND 1 /remote.php/dav/addressbooks/users/alice/"]


def test_contact_urls_keeps_only_the_card_that_answers_200() -> None:
    """One GET per own book; a book without the card answers 404 and drops out."""
    present = f"/remote.php/dav/addressbooks/users/alice/team%20buch/{UID}.vcf"

    class Books(cw.Harness):
        def own_addressbooks(self) -> list[str]:
            return ["contacts", "team buch"]

    gets: list[str] = []

    def answer(request: httpx.Request) -> httpx.Response:
        gets.append(request.url.raw_path.decode())
        return httpx.Response(200 if request.url.raw_path.decode() == present else 404)

    harness = Books(ENV)
    harness.http.close()
    harness.http = httpx.Client(transport=httpx.MockTransport(answer))
    try:
        assert harness.contact_urls(UID) == [f"https://cloud.example{present}"]
    finally:
        harness.close()
    assert len(gets) == 2

"""Unit tests for the pure helpers of ``scripts/contacts_measure.py`` (plan 36-01).

The script is not a package module, so it is loaded from its file path, the same way
``tests/unit/test_tasks_measure.py`` loads the measuring program of phase 32. Nothing here
talks to a network or to Docker. Pinned down are the helpers whose mistakes would silently
falsify the measurement of plan 36-02 or leak into its protocol: the kind of an address
book read from its propstats, the privilege set, the meaning of a status plus error body,
the owner mark that stands in for an account id, and the one protocol line.

The fixtures are written by hand in the form sabre answers (36-RESEARCH.md, table of the
book kinds), not produced by the program under test.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "contacts_measure.py"

OWN = "mcp36c0ffee1a"
FOREIGN = "mcp36c0ffee1b"
HOME = f"/remote.php/dav/addressbooks/users/{OWN}/"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("contacts_measure", _SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["contacts_measure"] = module
    spec.loader.exec_module(module)
    return module


measure = _load()


def _privilege_set(*names: str) -> str:
    inner = "".join(f"<d:privilege><d:{name}/></d:privilege>" for name in names)
    return f"<d:current-user-privilege-set>{inner}</d:current-user-privilege-set>"


def _response(uri: str, ok_props: str, missing_props: str = "") -> str:
    missing = (
        f"<d:propstat><d:prop>{missing_props}</d:prop>"
        "<d:status>HTTP/1.1 404 Not Found</d:status></d:propstat>"
        if missing_props
        else ""
    )
    return (
        '<d:response xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns"'
        ' xmlns:card="urn:ietf:params:xml:ns:carddav">'
        f"<d:href>{HOME}{uri}/</d:href>"
        f"<d:propstat><d:prop>{ok_props}</d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat>"
        f"{missing}</d:response>"
    )


_BOOK_TYPE = "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>"

OWN_BOOK = _response(
    "contacts",
    "<d:displayname>Contacts</d:displayname>"
    + _BOOK_TYPE
    + _privilege_set("write", "write-acl", "write-properties", "read"),
    "<oc:owner-principal/><oc:read-only/><oc:invite/>",
)

SHARED_READ = _response(
    f"lesen_shared_by_{FOREIGN}",
    f"<d:displayname>lesen ({FOREIGN})</d:displayname>"
    + _BOOK_TYPE
    + _privilege_set("read")
    + f"<oc:owner-principal>principals/users/{FOREIGN}</oc:owner-principal>"
    + "<oc:read-only>1</oc:read-only>",
)

SHARED_WRITE = _response(
    f"schreiben_shared_by_{FOREIGN}",
    "<d:displayname>schreiben</d:displayname>"
    + _BOOK_TYPE
    + _privilege_set("read", "write")
    + f"<oc:owner-principal>principals/users/{FOREIGN}/</oc:owner-principal>"
    + "<oc:read-only></oc:read-only>",
)

SELF_SHARED = _response(
    "contacts",
    "<d:displayname>Contacts</d:displayname>"
    + _BOOK_TYPE
    + _privilege_set("all")
    + "<oc:invite><oc:user><d:href>principal:principals/users/"
    + FOREIGN
    + "</d:href><oc:access><oc:read/></oc:access></oc:user></oc:invite>",
    "<oc:owner-principal/>",
)

SYSTEM = _response(
    "z-server-generated--system",
    "<d:displayname>System</d:displayname>"
    + _BOOK_TYPE
    + _privilege_set("read", "write-properties")
    + "<oc:owner-principal>principals/system/system</oc:owner-principal>",
)

INTERACTION = _response(
    "z-app-generated--contactsinteraction--recent",
    "<d:displayname>Recently contacted</d:displayname>" + _BOOK_TYPE + _privilege_set("read"),
)


# --- classify_book ------------------------------------------------------------------------------


def test_classify_book_reads_the_own_default_book() -> None:
    book = measure.classify_book(OWN_BOOK, OWN)
    assert book.uri_kind == "eigen"
    assert book.owner_mark == "fehlt", "an owner-principal in a 404 propstat is not there"
    assert book.read_only_text is None
    assert book.privileges == frozenset({"write", "write-acl", "write-properties", "read"})
    assert book.invite_entries == 0


def test_classify_book_reads_a_book_shared_for_reading() -> None:
    book = measure.classify_book(SHARED_READ, OWN)
    assert book.uri_kind == "geteilt"
    assert book.owner_mark == "fremd"
    assert book.read_only_text == "1"
    assert book.privileges == frozenset({"read"})


def test_classify_book_keeps_the_empty_read_only_text_of_a_writable_share() -> None:
    book = measure.classify_book(SHARED_WRITE, OWN)
    assert book.uri_kind == "geteilt"
    assert book.owner_mark == "fremd", "a trailing slash on the principal changes nothing"
    assert book.read_only_text == "", "empty is a value of its own, not a missing property"
    assert book.privileges == frozenset({"read", "write"})


def test_classify_book_counts_the_invite_of_a_book_the_account_shares_itself() -> None:
    book = measure.classify_book(SELF_SHARED, OWN)
    assert book.uri_kind == "eigen"
    assert book.invite_entries == 1
    assert book.privileges == frozenset({"all"})


@pytest.mark.parametrize("fixture", [SYSTEM, INTERACTION])
def test_classify_book_marks_the_generated_books(fixture: str) -> None:
    book = measure.classify_book(fixture, OWN)
    assert book.uri_kind == "generiert"


def test_classify_book_marks_the_system_principal_as_foreign() -> None:
    assert measure.classify_book(SYSTEM, OWN).owner_mark == "fremd"


def test_classify_book_line_fields_never_carry_the_foreign_account_id() -> None:
    """Planted id: the shared fixtures carry FOREIGN in href, name, principal and invite."""
    for fixture in (SHARED_READ, SHARED_WRITE, SELF_SHARED):
        fields = measure.classify_book(fixture, OWN).line_fields()
        line = measure.format_line("nc34", "apppw", "buch-geteilt-lesend", 207, fields)
        assert FOREIGN not in line
        assert "shared_by_fremd" in line or "eigen" in line


def test_classify_home_skips_the_home_and_keeps_every_book() -> None:
    body = (
        '<d:multistatus xmlns:d="DAV:">'
        + _response("", "<d:resourcetype><d:collection/></d:resourcetype>").replace(
            f"{HOME}/", HOME
        )
        + OWN_BOOK
        + SHARED_READ
        + SYSTEM
        + "</d:multistatus>"
    )
    books = measure.classify_home(body.encode("utf-8"), OWN)
    assert [book.uri_kind for book in books] == ["eigen", "geteilt", "generiert"]


# --- privileges ---------------------------------------------------------------------------------


def test_privileges_reads_nested_privilege_elements_as_short_names() -> None:
    names = ("read", "write", "bind", "all", "write-content", "write-properties", "write-acl")
    book = measure.classify_book(_response("x", _privilege_set(*names)), OWN)
    assert book.privileges == frozenset(names)


def test_privileges_keeps_unknown_names() -> None:
    props = (
        '<d:current-user-privilege-set><d:privilege><oc:share xmlns:oc="http://owncloud.org/ns"/>'
        "</d:privilege><d:privilege><d:unbind/></d:privilege></d:current-user-privilege-set>"
    )
    book = measure.classify_book(_response("x", props), OWN)
    assert book.privileges == frozenset({"share", "unbind"})


def test_privileges_is_empty_without_the_property() -> None:
    book = measure.classify_book(_response("x", "<d:displayname>x</d:displayname>"), OWN)
    assert book.privileges == frozenset()


# --- classify_put ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body", "expected"),
    [
        (201, b"", "angelegt"),
        (200, b"", "ersetzt"),
        (204, b"", "ersetzt"),
        (412, b"", "adresse-belegt"),
        (
            409,
            (
                b'<d:error xmlns:d="DAV:" xmlns:card="urn:ietf:params:xml:ns:carddav">'
                b"<card:no-uid-conflict><d:href>/x.vcf</d:href></card:no-uid-conflict></d:error>"
            ),
            "uid-belegt",
        ),
        (
            400,
            (
                b"<s:message>VCard object with uid already exists in this addressbook collection."
                b"</s:message>"
            ),
            "uid-belegt",
        ),
        (409, b"<s:message>Parent node does not exist</s:message>", "sammlung-fehlt"),
        (404, b"", "nicht-gefunden"),
        (403, b"", "verboten"),
        (415, b"", "abgelehnt-format"),
        (400, b"<s:message>something else</s:message>", "anders"),
        (500, b"", "anders"),
    ],
)
def test_classify_put_reads_status_and_error_body(status: int, body: bytes, expected: str) -> None:
    assert measure.classify_put(status, body) == expected


# --- owner_mark ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("principal", "expected"),
    [
        (f"principals/users/{OWN}", "eigen"),
        (f"/remote.php/dav/principals/users/{OWN}/", "eigen"),
        (f"principals/users/{FOREIGN}", "fremd"),
        ("principals/system/system", "fremd"),
        ("", "fehlt"),
        (None, "fehlt"),
    ],
)
def test_owner_mark_compares_against_the_own_account(principal: str | None, expected: str) -> None:
    assert measure.owner_mark(principal, OWN) == expected


def test_owner_mark_never_returns_the_id_itself() -> None:
    for principal in (f"principals/users/{FOREIGN}", f"principals/users/{OWN}"):
        mark = measure.owner_mark(principal, OWN)
        assert FOREIGN not in mark
        assert OWN not in mark


def test_uri_form_replaces_the_owner_id_of_a_shared_uri_by_its_mark() -> None:
    assert measure.uri_form(f"lesen_shared_by_{FOREIGN}", OWN) == "lesen_shared_by_fremd"
    assert measure.uri_form("contacts", OWN) == "contacts"


# --- format_line --------------------------------------------------------------------------------


def test_format_line_is_one_measurement_line() -> None:
    line = measure.format_line(
        "nc35", "appapi", "anlegen", 201, {"etag": "ja", "ergebnis": "angelegt"}
    )
    assert line == (
        "MESSUNG instanz=nc35 art=appapi fall=anlegen status=201 etag=ja ergebnis=angelegt"
    )


def test_format_line_quotes_values_with_white_space_and_stays_one_line() -> None:
    line = measure.format_line("nc34", "apppw", "gleichheit", 200, {"name": "J\u00f6rg A\r\nB"})
    assert "\n" not in line
    assert "\r" not in line
    assert line.endswith('name="J\u00f6rg A\\r\\nB"')


def test_format_line_refuses_a_line_with_a_secret_value() -> None:
    """Counter probe with a planted value: the scan of tasks_spike.py must stop the line."""
    planted = "p36-planted-secret-value-0123456789"
    measure.spike.remember_secret("P36_TEST_SECRET", planted)
    try:
        with pytest.raises(measure.spike.RunFailed):
            measure.format_line("nc34", "apppw", "anlegen", 201, {"x": planted})
        assert measure.format_line("nc34", "apppw", "anlegen", 201, {"x": "harmlos"})
    finally:
        measure.spike._secrets.pop("P36_TEST_SECRET", None)


def test_format_line_refuses_the_appapi_header_name() -> None:
    with pytest.raises(measure.spike.RunFailed):
        measure.format_line("nc34", "appapi", "anlegen", 0, {"kopf": "AUTHORIZATION-APP-API"})


# --- gates and names of the run -----------------------------------------------------------------


def test_foreign_containers_names_every_container_outside_the_own_stacks() -> None:
    names = ["nc35-nc", "nc-mcp-exapp-caddy", "nc_app_mcp_connector", "findling-db", "avs-nc"]
    assert measure.foreign_containers(names) == ["findling-db", "avs-nc"]


def test_other_stack_is_running_for_the_other_instance_only() -> None:
    assert measure.other_stack_running("nc34", ["nc35-nc"]) is True
    assert measure.other_stack_running("nc34", ["nc-mcp-exapp-nc"]) is False
    assert measure.other_stack_running("nc35", ["nc-mcp-exapp-caddy"]) is True


@pytest.mark.parametrize(("kib", "gate"), [(4194304, "ok"), (4194303, "rot"), (0, "rot")])
def test_ram_line_holds_the_threshold_of_the_rules(kib: int, gate: str) -> None:
    assert measure.ram_line(kib) == f"RAM frei_kib={kib} gate={gate}"


def test_run_accounts_are_only_the_names_of_this_program() -> None:
    stamm = measure.new_stamm()
    assert measure.is_run_account(f"{stamm}a")
    assert measure.is_run_account(f"{stamm}b")
    for name in ("admin", "alice", "mcp36", f"{stamm}c", f"x{stamm}a", "mcp36ZZZZZZZZa"):
        assert not measure.is_run_account(name)


# --- the card of the measurement ----------------------------------------------------------------


def _unfolded_names(card: bytes) -> list[str]:
    """Own small parser (R9): unfold per RFC 6350 3.2, name is the part before ``:``/``;``."""
    text = card.decode("utf-8").replace("\r\n ", "").replace("\r\n\t", "")
    return [line.split(":", 1)[0].split(";", 1)[0].upper() for line in text.split("\r\n") if line]


def test_the_measurement_card_is_one_vcard_4_with_the_expected_properties_only() -> None:
    card = measure.build_card(measure.card_values("mcp36wort"))
    names = _unfolded_names(card)
    assert names.count("BEGIN") == 1
    assert names.count("END") == 1
    assert set(names) == {"BEGIN", "VERSION", "PRODID", "UID", "FN", "EMAIL", "TEL", "ORG", "END"}
    assert measure.card_version(card.decode("utf-8")) == "4.0"


def test_card_version_reads_a_folded_card_and_a_card_without_version() -> None:
    assert measure.card_version("BEGIN:VCARD\r\nVERSION:3.\r\n 0\r\nEND:VCARD\r\n") == "3.0"
    assert measure.card_version("BEGIN:VCARD\r\nEND:VCARD\r\n") == "fehlt"

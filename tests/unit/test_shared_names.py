"""One rule for the names of shared collections (D-36.1-01, D-36.1-02, ENTSCHEID t-36-f-07).

Nextcloud names an address book, a calendar or a task list shared into the account
"<name> (<owner display name>)". Phase 36 cut a trailing group in balanced parentheses
(T-36-F-05), and the second audit of phase 36 (34679fc9, T-36-F-07) showed that no rule
over parentheses can tell an owner called "x) (y" from a book called "Team (x)". The owner
decided (t-36-f-07=b): the discovery delivers ``{http://nextcloud.com/ns}owner-displayname``,
and exactly " (<that name>)" is cut off; anything else is shown with the neutral word of
the family.

The expectations below are literal strings, never computed with the module under test, and
the leak check is a scanner of this file (36.1-RULES.md section 9a), not a helper of the
code base.
"""

import ast
import base64
import re
from pathlib import Path
from urllib.parse import unquote

import pytest
from lxml import etree

import mcp_connector
from mcp_connector.nextcloud.clients import shared_names

N = "a neutral word"
ACCOUNT_ID = "aliceSECRETID"

#: The owner names every test of the phase carries (36.1-RULES.md section 9a).
OWNER_FORMS = [
    "Bob :)",
    "Bob)",
    "(Bob",
    "Bob ((x)",
    "x) (y",
    "Bob) Team2 (Al",
    "B" + chr(0xE4) + "rbel) (Probe :)",
    ACCOUNT_ID,
]


# --------------------------------------------------------------------------------------
# The scanner of this file (not shared_names, not the label of a ref)
# --------------------------------------------------------------------------------------

_SPLIT = re.compile(r"[()\s]+")
_SEGMENT = re.compile(r"[A-Za-z0-9+/=_%-]{8,}")


def _decoded_views(text: str) -> list[str]:
    """The text, the text percent decoded and every base64 segment in it decoded."""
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


def leaks(output: str, *, owner: str, account_id: str, collection: str) -> list[str]:
    """Every forbidden fragment of the owner that shows up in ``output``.

    Forbidden: the full owner name, every part of it with at least three characters after
    splitting at ``(``, ``)`` and white space that is not part of the collection name
    itself, the account id and the share marker. Compared case insensitively.
    """
    needles = {owner.strip(), account_id, "_shared_by_"}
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


def test_the_scanner_finds_the_owner_in_a_raw_text() -> None:
    text = "Team (Bob) Team2 (Al)"
    assert leaks(text, owner="Bob) Team2 (Al", account_id=ACCOUNT_ID, collection="Team")


def test_the_scanner_finds_the_marker_in_a_base64_link() -> None:
    path = f"/remote.php/dav/calendars/alice/team_shared_by_{ACCOUNT_ID}/x.ics"
    link = "http://nc.test/apps/calendar/edit/" + base64.b64encode(path.encode()).decode()
    assert "_shared_by_" not in link
    assert leaks(link, owner="Bob", account_id=ACCOUNT_ID, collection="Team")


def test_the_scanner_finds_a_percent_encoded_marker() -> None:
    link = f"http://nc.test/apps/tasks/#/calendars/team_shared%5Fby_{ACCOUNT_ID}"
    assert leaks(link, owner="Bob", account_id=ACCOUNT_ID, collection="Team")


def test_the_scanner_stays_quiet_on_a_clean_name() -> None:
    assert leaks("Team", owner="Bob) Team2 (Al", account_id=ACCOUNT_ID, collection="Team") == []


# --------------------------------------------------------------------------------------
# The module surface
# --------------------------------------------------------------------------------------


def test_the_neutral_words_and_names_of_the_module() -> None:
    assert shared_names.SHARED_ADDRESS_BOOK == "a shared address book"
    assert shared_names.SHARED_CALENDAR == "a shared calendar"
    assert shared_names.SHARED_TASK_LIST == "a shared task list"
    assert shared_names.SHARED_MARKER == "_shared_by_"
    assert shared_names.OWNER_DISPLAY_PROP == "{http://nextcloud.com/ns}owner-displayname"


def _prop(text: str | None) -> etree._Element:
    element = etree.Element("{http://nextcloud.com/ns}owner-displayname")
    element.text = text
    return element


@pytest.mark.parametrize(
    ("element", "expected"),
    [(None, ""), (_prop(None), ""), (_prop(""), ""), (_prop("  Bob :)  "), "Bob :)")],
    ids=["missing", "no-text", "empty", "padded"],
)
def test_owner_display_of_reads_the_property_text(
    element: etree._Element | None, expected: str
) -> None:
    assert shared_names.owner_display_of(element) == expected


# --------------------------------------------------------------------------------------
# The rule of t-36-f-07=b
# --------------------------------------------------------------------------------------

SHARED_CASES = [
    # The plain Nextcloud form and an owner with parentheses of its own.
    ("Team (Alice)", "Alice", "Team"),
    ("Team (Alice (IT))", "Alice (IT)", "Team"),
    ("Team (Berlin) (Alice)", "Alice", "Team (Berlin)"),
    # The samples of 36-SECURITY.md P1 (T-36-F-05).
    ("Team (Bob :))", "Bob :)", "Team"),
    ("Team (Bob))", "Bob)", "Team"),
    ("Team ((Bob)", "(Bob", "Team"),
    ("Team (Bob ((x))", "Bob ((x)", "Team"),
    # T-36-F-07: an owner whose name holds ") (" leaves no rest.
    ("Team (x) (y)", "x) (y", "Team"),
    ("Team (Bob) Team2 (Al)", "Bob) Team2 (Al", "Team"),
    # The live form and an account id as display name.
    ("Team (B" + chr(0xE4) + "rbel) (Probe :))", "B" + chr(0xE4) + "rbel) (Probe :)", "Team"),
    (f"Team ({ACCOUNT_ID})", ACCOUNT_ID, "Team"),
]


@pytest.mark.parametrize(("display_name", "owner", "expected"), SHARED_CASES)
def test_exactly_the_owner_suffix_is_cut(display_name: str, owner: str, expected: str) -> None:
    result = shared_names.public_name(display_name, shared=True, neutral=N, owner_display=owner)
    assert result == expected
    assert leaks(result, owner=owner, account_id=ACCOUNT_ID, collection=expected) == []


def test_a_book_team_x_of_an_owner_y_keeps_its_own_parentheses() -> None:
    """The case no parenthesis rule could tell from "x) (y" (T-36-F-07)."""
    result = shared_names.public_name("Team (x) (y)", shared=True, neutral=N, owner_display="y")
    assert result == "Team (x)"


@pytest.mark.parametrize(
    ("display_name", "owner"),
    [
        ("Team (Alice)", None),
        ("Team (Alice)", ""),
        ("Team (Alice)", "   "),
        ("Team (Alice)", "Bob"),
        (" (Alice)", "Alice"),
        ("(Alice)", "Alice"),
        ("Team(Alice)", "Alice"),
        ("", "Alice"),
        ("Plain", "Alice"),
        ("Team (Alice) ", "Alice"),
        (f"x_shared_by_{ACCOUNT_ID}", "Alice"),
        (f"x_shared_by_{ACCOUNT_ID}", None),
        ("Team (x) (y)", "x"),
        ("Team (Bob) Team2 (Al)", "Bob"),
    ],
)
def test_everything_else_is_the_neutral_word(display_name: str, owner: str | None) -> None:
    result = shared_names.public_name(display_name, shared=True, neutral=N, owner_display=owner)
    assert result == N
    if owner and owner.strip():
        assert leaks(result, owner=owner, account_id=ACCOUNT_ID, collection="") == []


def test_the_owner_display_defaults_to_none_and_then_is_neutral() -> None:
    assert shared_names.public_name("Team (Alice)", shared=True, neutral=N) == N


@pytest.mark.parametrize(
    "neutral",
    ["a shared address book", "a shared calendar", "a shared task list", "anything"],
)
def test_the_neutral_word_is_the_one_passed_in(neutral: str) -> None:
    assert shared_names.public_name("Team (Alice)", shared=True, neutral=neutral) == neutral
    assert shared_names.public_name("a_shared_by_b", shared=False, neutral=neutral) == neutral


@pytest.mark.parametrize("owner", OWNER_FORMS)
def test_every_required_owner_form_is_cut_or_neutral(owner: str) -> None:
    for display_name in (f"Team ({owner})", f"Team Alpha ({owner})", f"({owner})", owner):
        result = shared_names.public_name(display_name, shared=True, neutral=N, owner_display=owner)
        assert result in ("Team", "Team Alpha", N)
        assert leaks(result, owner=owner, account_id=ACCOUNT_ID, collection=result) == []


@pytest.mark.parametrize(
    ("display_name", "owner"),
    [
        ("Team (Bob))", None),
        ("Team (Alice)", "Alice"),
        ("Family (old)", None),
        ("Kontakte", "Alice"),
        ("", None),
    ],
)
def test_an_own_name_stays_as_it_is(display_name: str, owner: str | None) -> None:
    result = shared_names.public_name(display_name, shared=False, neutral=N, owner_display=owner)
    assert result == display_name


def test_an_own_name_with_the_marker_is_neutral() -> None:
    assert shared_names.public_name("a_shared_by_b", shared=False, neutral=N) == N


# --------------------------------------------------------------------------------------
# The parenthesis rule is gone from the code base (T-36-F-07)
# --------------------------------------------------------------------------------------


def _sources() -> list[Path]:
    files = sorted(Path(mcp_connector.__file__).parent.rglob("*.py"))
    assert files
    return files


def test_no_parenthesis_rule_is_left_in_the_code_base() -> None:
    found = []
    for path in _sources():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef) and node.name in (
                "_balanced",
                "_group_start",
            ):
                found.append(f"{path.name}:{node.lineno} {node.name}")
    assert found == []


def test_the_contacts_client_calls_the_one_rule() -> None:
    path = Path(mcp_connector.__file__).parent / "nextcloud" / "clients" / "carddav.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    calls = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "public_name"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "shared_names"
    ]
    assert calls

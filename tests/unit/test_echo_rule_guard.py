"""One echo rule for caller values and a guard that keeps it in one place (36.1-10, 36.1-11).

A refusal may quote the value the caller passed, unless that value names the owner of a
share: the URI of a shared calendar, task list or address book reads
``<uri>_shared_by_<account id>``. The rule is :func:`mcp_connector.ids.shown_value`; the
task and contact tools call it instead of a copy of their own (T-36.1-F-04), and it sees the
marker also when the caller sends it percent encoded or inside a base64 or base64url token
(T-36.1-F-05).

The scanner of this file decodes outputs with its own code and never through the helpers of
the code under test (``ids``, ``provider_map``, ``shared_names``), see 36.1-RULES.md
section 2 (R9) and 9a. The guard reads ``src/mcp_connector`` as syntax trees: no function
but ``ids.shown_value`` both tests the marker with ``in`` and returns ``repr(...)``.
"""

import ast
import base64
import binascii
import hashlib
import re
import time
from collections.abc import Sequence
from pathlib import Path
from urllib.parse import quote, unquote
from xml.sax.saxutils import escape

import guard_routes
import httpx
import pytest
import respx
import task_store

from mcp_connector import ids
from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import contacts as contacts_tools
from mcp_connector.tools import tasks as tasks_tools

SRC = Path(__file__).resolve().parents[2] / "src" / "mcp_connector"

#: The account id planted behind the marker; it must not come back in any form.
PLANTED = "zoePLANTED7"
MARKER = "_shared_by_"
RAW = f"team{MARKER}{PLANTED}"
PATH = f"/remote.php/dav/calendars/alice/{RAW}/x.ics"


def b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def b64url(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode("utf-8")).decode("ascii")


# --------------------------------------------------------------------------------------
# The scanner of this file
# --------------------------------------------------------------------------------------

_RUN = re.compile(r"[A-Za-z0-9+/_=-]{8,}")


def _unquoted(text: str) -> list[str]:
    views = [text]
    for _ in range(12):
        nxt = unquote(views[-1])
        if nxt == views[-1]:
            break
        views.append(nxt)
    return views


def _base64_decoded(text: str) -> list[str]:
    """Every run of base64 characters decoded from every start position, both alphabets."""
    found: list[str] = []
    for run in _RUN.findall(text):
        for piece in {run, *run.split("/")}:
            core = piece.strip("=")
            for start in range(len(core)):
                chunk = core[start:]
                if len(chunk) < 8:
                    break
                rest = len(chunk) % 4
                if rest == 1:
                    chunk = chunk[:-1]
                elif rest:
                    chunk += "=" * (4 - rest)
                for alphabet in (b"+/", b"-_"):
                    try:
                        blob = base64.b64decode(chunk, altchars=alphabet, validate=True)
                    except (binascii.Error, ValueError):
                        continue
                    found.append(blob.decode("latin-1"))
    return found


def views_of(text: str) -> list[str]:
    """The text raw, percent decoded, and base64 decoded up to two layers deep."""
    views = _unquoted(text)
    layer = list(views)
    for _ in range(2):
        decoded = [
            view for item in layer for raw in _base64_decoded(item) for view in _unquoted(raw)
        ]
        views.extend(decoded)
        layer = decoded
    return views


def echoes(output: str) -> list[str]:
    """The planted account id or the marker, in any case, in any view of ``output``."""
    found: list[str] = []
    for view in views_of(output):
        folded = view.casefold()
        for needle in (PLANTED, MARKER):
            if needle.casefold() in folded and needle not in found:
                found.append(needle)
    return found


def error_text(error: ToolError) -> str:
    return f"{error.message} {error.hint}"


def test_the_scanner_finds_the_planted_id_raw_encoded_and_in_a_base64_link() -> None:
    assert echoes(RAW) == [PLANTED, MARKER]
    assert echoes(RAW.replace("_", "%5F"))
    assert echoes(RAW.replace("_", "%255F"))
    assert echoes(f"https://nc.test/apps/calendar/edit/{b64(PATH)}")
    assert echoes(f"https://nc.test/apps/calendar/edit/{b64url(PATH).rstrip('=')}")
    assert echoes(f"'{b64(RAW)}' is not a task id.")
    assert echoes(b64(b64(RAW)))
    assert not echoes("This account has no task list called that name.")
    assert not echoes("'Arbeit' and 'QXJiZWl0'")


# --------------------------------------------------------------------------------------
# ids.shown_value: one rule, every form of the marker
# --------------------------------------------------------------------------------------

#: Values that carry the marker; the rule quotes none of them.
MARKED: dict[str, str] = {
    "raw": RAW,
    "raw-path": PATH,
    "raw-upper": f"team_SHARED_BY_{PLANTED}",
    "raw-mixed-case": f"team_Shared_By_{PLANTED}",
    "percent-upper-hex": RAW.replace("_", "%5F"),
    "percent-lower-hex": RAW.replace("_", "%5f"),
    "percent-partial": f"team_shared%5Fby_{PLANTED}",
    "percent-every-byte": "".join(f"%{byte:02X}" for byte in RAW.encode("ascii")),
    "percent-twice": RAW.replace("_", "%255F"),
    "percent-twice-lower": RAW.replace("_", "%255f"),
    "percent-three-times": RAW.replace("_", "%25255F"),
    "percent-path": quote(PATH, safe=""),
    "base64-one-pad": b64(RAW),
    "base64-one-pad-stripped": b64(RAW).rstrip("="),
    "base64-no-pad": b64(RAW + "!"),
    "base64-two-pad": b64(RAW + "!?"),
    "base64-two-pad-stripped": b64(RAW + "!?").rstrip("="),
    "base64-path": b64(PATH),
    "base64-path-stripped": b64(PATH).rstrip("="),
    "base64url-path": b64url(PATH),
    "base64url-path-stripped": b64url(PATH).rstrip("="),
    "base64url-raw-stripped": b64url(RAW).rstrip("="),
    "base64-in-a-sentence": f"Liste {b64(RAW)} bitte",
    "base64-glued-1": f"a{b64(RAW)}",
    "base64-glued-2": f"ab{b64(PATH)}",
    "base64-glued-3": f"abc{b64url(PATH).rstrip('=')}",
    "base64url-in-a-link": f"https://nc.test/apps/calendar/edit/{b64url(PATH).rstrip('=')}",
    "base64-in-a-link": f"https://nc.test/apps/calendar/edit/{b64(PATH)}",
    "base64-percent-encoded": quote(b64(PATH), safe=""),
    "percent-inside-base64": b64(RAW.replace("_", "%5F")),
    "base64-of-base64": b64(b64(RAW)),
    "base64-upper-marker": b64(f"team_SHARED_BY_{PLANTED}"),
    "with-blanks": f"  {RAW}  ",
    "long-but-in-bounds": "x" * 3000 + " " + b64(PATH),
}


@pytest.mark.parametrize("value", list(MARKED.values()), ids=list(MARKED))
def test_a_value_with_the_marker_in_any_form_is_not_quoted(value: str) -> None:
    assert echoes(value), "the case itself must carry the marker for the scanner"
    assert ids.shown_value(value) is None


def _random_tokens() -> list[str]:
    tokens: list[str] = []
    for size in (6, 9, 12, 16, 24, 33, 48, 64):
        for round_ in range(25):
            seed = hashlib.sha256(f"36.1-10 {size} {round_}".encode("ascii")).digest()
            blob = (seed * 3)[:size]
            tokens.append(base64.b64encode(blob).decode("ascii"))
            tokens.append(base64.urlsafe_b64encode(blob).decode("ascii").rstrip("="))
    return [token for token in tokens if not echoes(token)]


#: Values without the marker; the rule quotes each of them exactly as ``repr`` does.
UNMARKED: dict[str, str] = {
    "word": "Arbeit",
    "empty": "",
    "blank": " ",
    "padded-word": "  Arbeit  ",
    "umlaut": "B" + chr(0xE4) + "rbel",
    "owner-like": "Bob :)",
    "base64-of-a-word": "QXJiZWl0",
    "base64-of-a-sentence": b64("Einkauf am Montag"),
    "base64url-of-a-path": b64url("/remote.php/dav/calendars/alice/einkauf/x.ics"),
    "percent-of-a-word": "%41rbeit",
    "percent-underscore-alone": "%5Fshared",
    "half-marker-1": "Team_shared",
    "half-marker-2": "shared_by",
    "half-marker-3": "_shared_by",
    "half-marker-4": "shared_by_",
    "task-id": "task:einkauf:x.ics",
    "uuid": "0f8fad5b-d9cb-469f-a165-70867728950e",
    "thousand-chars": "a" * 1000,
}


@pytest.mark.parametrize("value", list(UNMARKED.values()), ids=list(UNMARKED))
def test_a_value_without_the_marker_is_quoted_as_before(value: str) -> None:
    assert not echoes(value)
    assert ids.shown_value(value) == repr(value)


def test_random_base64_tokens_without_the_marker_are_quoted_as_before() -> None:
    tokens = _random_tokens()
    assert len(tokens) == 400
    assert [token for token in tokens if ids.shown_value(token) != repr(token)] == []


def test_none_is_quoted_as_before() -> None:
    assert ids.shown_value(None) == repr(None)


def test_a_marker_encoded_more_often_than_the_rule_decodes_is_not_quoted() -> None:
    # Percent decoding runs to a fixed point under a cap; a value that is still encoded
    # after the cap cannot be checked and is therefore not quoted.
    deep = RAW.replace("_", "%" + "25" * 20 + "5F")
    assert ids.shown_value(deep) is None


def test_a_value_longer_than_the_rule_reads_is_not_quoted() -> None:
    # The bound of the work (T-36.1-10-03): a value over the cap is not decoded and not
    # quoted, whatever it holds.
    assert ids.shown_value("a" * 5000) is None
    assert ids.shown_value("a" * 4000 + b64(PATH)) is None


@pytest.mark.parametrize(
    "value",
    [
        "A" * 4096,
        "%25" * 1365,
        ("%2525" + "QUJD") * 400,
        (b64("x" * 40) + "/") * 70,
        "-_" * 2048,
    ],
    ids=["one-run", "percent-chain", "percent-and-base64", "base64-segments", "url-alphabet"],
)
def test_the_rule_stays_fast_on_long_hostile_input(value: str) -> None:
    started = time.perf_counter()
    ids.shown_value(value)
    assert time.perf_counter() - started < 2.0


# --------------------------------------------------------------------------------------
# The tools: tasks (list_name) and contacts (addressbook)
# --------------------------------------------------------------------------------------

#: Encoded forms a caller may send for a parameter that selects a collection.
TOOL_FORMS: dict[str, str] = {
    "percent": RAW.replace("_", "%5F"),
    "percent-lower": RAW.replace("_", "%5f"),
    "percent-twice": RAW.replace("_", "%255F"),
    "upper": f"team_SHARED_BY_{PLANTED}",
    "base64": b64(RAW),
    "base64url-stripped": b64url(PATH).rstrip("="),
    "base64-link": f"https://nc.test/apps/calendar/edit/{b64(PATH)}",
}

NX = "http://nextcloud.com/ns"
TASK_HOME = task_store.CALENDAR_HOME
TASK_HOME_PATH = task_store.HOME_PATH
OWNER_ID = "aliceSECRETID"
SHARED_LIST = f"team_shared_by_{OWNER_ID}"


def _task_list(uri: str, name: str, owner: str | None) -> str:
    owner_xml = f"<nx:owner-displayname>{escape(owner)}</nx:owner-displayname>" if owner else ""
    share = "<oc:read-only>0</oc:read-only>" if owner else "<oc:invite/>"
    found = (
        f"<d:displayname>{escape(name)}</d:displayname>"
        "<d:resourcetype><d:collection/><cal:calendar/></d:resourcetype>"
        '<cal:supported-calendar-component-set><cal:comp name="VTODO"/>'
        "</cal:supported-calendar-component-set>"
        "<d:current-user-privilege-set><d:privilege><d:read/></d:privilege>"
        f"<d:privilege><d:write/></d:privilege></d:current-user-privilege-set>{share}{owner_xml}"
    )
    return (
        f"<d:response><d:href>{TASK_HOME_PATH}{quote(uri, safe='')}/</d:href>"
        f"<d:propstat><d:prop>{found}</d:prop><d:status>HTTP/1.1 200 OK</d:status>"
        "</d:propstat></d:response>"
    )


def task_discovery() -> httpx.Response:
    body = (
        '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:" '
        'xmlns:cal="urn:ietf:params:xml:ns:caldav" xmlns:oc="http://owncloud.org/ns" '
        f'xmlns:nx="{NX}"><d:response><d:href>{TASK_HOME_PATH}</d:href><d:propstat><d:prop>'
        "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        + _task_list("einkauf", "Einkauf", None)
        + _task_list(SHARED_LIST, "Team (Bob :))", "Bob :)")
        + "</d:multistatus>"
    )
    return httpx.Response(207, text=body, headers={"Content-Type": "application/xml"})


@pytest.fixture(autouse=True)
def _no_kein_ki_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture
def task_clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(task_store.BASE, task_store.USER, "app-password-test"),
    )


async def task_refusal(clients: NcClients, tool: str, list_name: str) -> ToolError:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=TASK_HOME).mock(return_value=task_discovery())
        other = mock.route().mock(return_value=httpx.Response(500))
        call = (
            tasks_tools.search_tasks(clients, list_name=list_name)
            if tool == "search"
            else tasks_tools.create_task(clients, summary="Neu", list_name=list_name)
        )
        with pytest.raises(ToolError) as caught:
            await call
        assert other.call_count == 0
    return caught.value


@pytest.mark.anyio
@pytest.mark.parametrize("tool", ["search", "create"])
@pytest.mark.parametrize("value", list(TOOL_FORMS.values()), ids=list(TOOL_FORMS))
async def test_tasks_do_not_repeat_an_encoded_marker(
    task_clients: NcClients, tool: str, value: str
) -> None:
    # ort=src/mcp_connector/tools/tasks.py:404 (_quoted, via _resolve_list)
    error = await task_refusal(task_clients, tool, value)
    assert error.message == "This account has no task list with the given name."
    assert echoes(error_text(error)) == []


@pytest.mark.anyio
@pytest.mark.parametrize("tool", ["search", "create"])
async def test_tasks_still_quote_a_name_without_the_marker(
    task_clients: NcClients, tool: str
) -> None:
    error = await task_refusal(task_clients, tool, " Nirgends ")
    assert error.message == "This account has no task list called 'Nirgends'."


BOOK_BASE = "http://nc.test"
BOOK_ACCOUNT = "u-alice-0001"
BOOK_HOME_PATH = f"/remote.php/dav/addressbooks/users/{BOOK_ACCOUNT}/"
BOOK_HOME = f"{BOOK_BASE}{BOOK_HOME_PATH}"
_WRITE = "".join(
    f"<d:privilege><d:{name}/></d:privilege>"
    for name in ("bind", "read", "unbind", "write", "write-properties")
)


def _book(uri: str, name: str, owner: str | None) -> str:
    found = [
        "<d:resourcetype><d:collection/><card:addressbook/></d:resourcetype>",
        f"<d:current-user-privilege-set>{_WRITE}</d:current-user-privilege-set>",
        "<oc:invite/>",
        f"<d:displayname>{escape(name)}</d:displayname>",
    ]
    if owner is not None:
        found.append(f"<oc:owner-principal>principals/users/{OWNER_ID}</oc:owner-principal>")
        found.append("<oc:read-only></oc:read-only>")
        found.append(f"<nx:owner-displayname>{escape(owner)}</nx:owner-displayname>")
    return (
        f"<d:response><d:href>{BOOK_HOME_PATH}{uri}/</d:href>"
        f"<d:propstat><d:prop>{''.join(found)}</d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
    )


def book_discovery() -> httpx.Response:
    body = (
        '<?xml version="1.0" encoding="utf-8"?>'
        '<d:multistatus xmlns:d="DAV:" xmlns:oc="http://owncloud.org/ns" '
        'xmlns:card="urn:ietf:params:xml:ns:carddav" xmlns:nx="http://nextcloud.com/ns">'
        f"<d:response><d:href>{BOOK_HOME_PATH}</d:href><d:propstat><d:prop>"
        "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
        "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response>"
        + _book("contacts", "Kontakte", None)
        + _book(f"team_shared_by_{OWNER_ID}", "Team (Bob :))", "Bob :)")
        + "</d:multistatus>"
    )
    return httpx.Response(
        207, content=body.encode("utf-8"), headers={"Content-Type": "application/xml"}
    )


@pytest.fixture
def book_clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(
            BOOK_BASE, "alice@example.org", "app-password-test", account_id=BOOK_ACCOUNT
        ),
    )


async def book_refusal(clients: NcClients, addressbook: str) -> ToolError:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=BOOK_HOME).mock(return_value=book_discovery())
        other = mock.route().mock(return_value=httpx.Response(500))
        with pytest.raises(ToolError) as caught:
            await contacts_tools.create(clients, full_name="Ada", addressbook=addressbook)
        assert other.call_count == 0
    return caught.value


@pytest.mark.anyio
@pytest.mark.parametrize("value", list(TOOL_FORMS.values()), ids=list(TOOL_FORMS))
async def test_contacts_do_not_repeat_an_encoded_marker(
    book_clients: NcClients, value: str
) -> None:
    # ort=src/mcp_connector/tools/contacts.py:497 (_quoted, via _resolve)
    error = await book_refusal(book_clients, value)
    assert error.message == "This account has no address book with the given name."
    assert echoes(error_text(error)) == []


@pytest.mark.anyio
async def test_contacts_still_quote_a_name_without_the_marker(book_clients: NcClients) -> None:
    error = await book_refusal(book_clients, " Holiday ")
    assert error.message == "This account has no address book called 'Holiday'."


# --------------------------------------------------------------------------------------
# The guard: the echo rule exists once
# --------------------------------------------------------------------------------------

#: The names under which the marker is known in ``src/mcp_connector``.
MARKER_NAMES = frozenset({"SHARED_BY_MARKER", "SHARED_MARKER", "_SHARED_MARKER"})

#: The one function allowed to decide whether a value carrying the marker is quoted.
THE_RULE = ("ids.py", "shown_value")


def _is_marker(node: ast.AST) -> bool:
    if isinstance(node, ast.Name):
        return node.id in MARKER_NAMES
    if isinstance(node, ast.Attribute):
        return node.attr in MARKER_NAMES
    return isinstance(node, ast.Constant) and isinstance(node.value, str) and MARKER in node.value


def _tests_the_marker(function: ast.AST) -> bool:
    return any(
        isinstance(node, ast.Compare)
        and any(isinstance(op, (ast.In, ast.NotIn)) for op in node.ops)
        and any(_is_marker(side) for side in (node.left, *node.comparators))
        for node in ast.walk(function)
    )


def _returns_repr(function: ast.AST) -> bool:
    for node in ast.walk(function):
        if not isinstance(node, ast.Return) or node.value is None:
            continue
        for inner in ast.walk(node.value):
            if (
                isinstance(inner, ast.Call)
                and isinstance(inner.func, ast.Name)
                and inner.func.id == "repr"
            ):
                return True
            if isinstance(inner, ast.FormattedValue) and inner.conversion == ord("r"):
                return True
    return False


def marker_functions(source: str) -> list[tuple[str, bool]]:
    """Every function of ``source`` that tests the marker with ``in``, and whether it echoes."""
    found: list[tuple[str, bool]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and _tests_the_marker(node):
            found.append((node.name, _returns_repr(node)))
    return found


def echo_rules(source: str) -> list[str]:
    return [name for name, echoes_value in marker_functions(source) if echoes_value]


def _sources() -> dict[str, str]:
    return {
        path.relative_to(SRC).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(SRC.rglob("*.py"))
    }


PLANTED_COPIES = {
    "name": (
        "def _quoted(value):\n"
        "    if SHARED_MARKER in value:\n"
        "        return 'that name'\n"
        "    return repr(value.strip())\n"
    ),
    "attribute": (
        "def _quoted(value):\n"
        "    if tasks_client.SHARED_MARKER not in value:\n"
        "        return repr(value)\n"
        "    return 'that name'\n"
    ),
    "private-name": (
        "async def quote_it(value):\n    return 'x' if _SHARED_MARKER in value else repr(value)\n"
    ),
    "literal": (
        "def echo(value):\n"
        "    if '_shared_by_' in value.casefold():\n"
        "        return None\n"
        "    return f'{value!r}'\n"
    ),
    "method": (
        "class Refusal:\n"
        "    def shown(self, value):\n"
        "        if ids.SHARED_BY_MARKER in value:\n"
        "            return 'the given name'\n"
        "        return repr(value)\n"
    ),
}


@pytest.mark.parametrize("source", list(PLANTED_COPIES.values()), ids=list(PLANTED_COPIES))
def test_the_guard_reports_a_planted_copy_of_the_rule(source: str) -> None:
    assert echo_rules(source) != []


def test_the_guard_leaves_a_marker_test_without_an_echo_alone() -> None:
    source = (
        "def key(uri):\n"
        "    if SHARED_BY_MARKER not in uri:\n"
        "        return uri\n"
        "    return 's' + digest(uri)\n"
    )
    assert marker_functions(source) == [("key", False)]
    assert echo_rules(source) == []


def test_the_echo_rule_exists_only_in_ids_shown_value() -> None:
    copies = [
        (path, name)
        for path, source in _sources().items()
        for name in echo_rules(source)
        if (path, name) != THE_RULE
    ]
    assert copies == []


def test_the_guard_sees_the_marker_tests_of_the_clients() -> None:
    # Positive control that the guard walks the real tree: the legitimate tests of the
    # marker (URI detection in the clients, the provider map, fetch) are seen and do not
    # echo.
    seen = {
        (path, name): echoes_value
        for path, source in _sources().items()
        for name, echoes_value in marker_functions(source)
    }
    for site in [
        ("ids.py", "task_list_key"),
        ("nextcloud/clients/caldav.py", "shared"),
        ("nextcloud/clients/tasks.py", "parse_task_home"),
        ("provider_map.py", "_carries_shared_marker"),
        ("tools/chatgpt.py", "_fetch_event"),
    ]:
        assert seen.get(site) is False, site


def _calls_shown_value(function: ast.AST) -> bool:
    return any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "shown_value"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "ids"
        for node in ast.walk(function)
    )


@pytest.mark.parametrize("module", ["tools/tasks.py", "tools/contacts.py"])
def test_the_tools_quote_through_the_one_rule(module: str) -> None:
    tree = ast.parse((SRC / module).read_text(encoding="utf-8"))
    quoted = [
        node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "_quoted"
    ]
    assert len(quoted) == 1
    assert _calls_shown_value(quoted[0])


# ======================================================================================
# 36.1-11: every echo of a caller value goes through the one rule
# ======================================================================================
#
# The echo inventory (raw/36.1-11-echo-inventur.txt) found 18 messages that quoted a value
# from an id, a URI, a name of a collection or a url without ids.shown_value. Each one is
# reached here through its tool where the tool reaches it, else through the client
# function; a value with the marker gets a whole sentence without the value, a value
# without it the very message of before.

CAPABILITIES_URL = "http://nc.test/ocs/v2.php/cloud/capabilities"
NAVIGATION_URL = "http://nc.test/ocs/v2.php/core/navigation/apps"
DECK_BOARDS_URL = "http://nc.test/index.php/apps/deck/api/v1.0/boards"
NOTES_INSTALLED = {"api_version": ["0.2", "1.3"], "version": "6.0.1"}
DECK_INSTALLED = {"version": "1.18.3", "canCreateBoards": True, "apiVersions": ["1.0", "1.1"]}
DECK_RESTRICTED = {**DECK_INSTALLED, "canCreateBoards": False}
TABLES_INSTALLED = {"enabled": True, "version": "2.2.2", "apiVersions": ["1.0", "2.0"]}
SPREED_INSTALLED = {
    "features": ["chat-v2", "conversation-v4", "chat-permission", "mention-permissions"],
    "config": {"chat": {"max-length": 32000}},
}

#: An old event id of a shared calendar (q-361-01 still accepts it): it carries the URI
#: and with it the account id of the person who shared the calendar.
OLD_EVENT_ID = f"event:{RAW}:o.ics"

#: Forms of the marker for the values that reach a refusal unchanged.
ECHO_FORMS: dict[str, str] = {
    "raw": RAW,
    "percent": RAW.replace("_", "%5F"),
    "upper": f"team_SHARED_BY_{PLANTED}",
    "base64": b64(RAW),
}


def _ocs(data: object) -> dict[str, object]:
    return {"ocs": {"meta": {"status": "ok", "statuscode": 200, "message": "OK"}, "data": data}}


@pytest.fixture
def app_clients() -> NcClients:
    from mcp_connector.nextcloud import capabilities

    capabilities.clear_cache()
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials("http://nc.test", "alice", "app-password-test"),
    )


def mount_apps(mock: respx.MockRouter, *, deck: dict[str, object] = DECK_INSTALLED) -> None:
    """Every app installed, Mail in the navigation, and every other request a 404."""
    section = {
        "core": {},
        "notes": NOTES_INSTALLED,
        "deck": deck,
        "tables": TABLES_INSTALLED,
        "spreed": SPREED_INSTALLED,
    }
    mock.get(CAPABILITIES_URL).mock(
        return_value=httpx.Response(200, json=_ocs({"capabilities": section}))
    )
    entries = [{"id": "mail", "app": "mail", "type": "link"}]
    mock.get(NAVIGATION_URL).mock(return_value=httpx.Response(200, json=_ocs(entries)))


async def refusal_of(call: object) -> ToolError:
    with pytest.raises(ToolError) as caught:
        await call  # type: ignore[misc]
    return caught.value


def assert_without_value(error: ToolError, expected: str) -> None:
    assert echoes(error_text(error)) == []
    assert error.message == expected


# --- ids.py:290, unknown kind ----------------------------------------------------------


@pytest.mark.parametrize("value", list(ECHO_FORMS.values()), ids=list(ECHO_FORMS))
def test_an_unknown_kind_with_the_marker_is_not_repeated(value: str) -> None:
    with pytest.raises(ToolError) as caught:
        ids.parse(f"{value}:o")
    assert_without_value(caught.value, "The given id has an unknown type.")


@pytest.mark.anyio
async def test_fetch_does_not_repeat_an_unknown_kind_with_the_marker(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        other = mock.route().mock(return_value=httpx.Response(500))
        error = await refusal_of(chatgpt.fetch(app_clients, f"{RAW}:o"))
    assert other.call_count == 0
    assert_without_value(error, "The given id has an unknown type.")


def test_an_unknown_kind_without_the_marker_is_quoted_as_before() -> None:
    with pytest.raises(ToolError) as caught:
        ids.parse("folder:o")
    assert caught.value.message == "Unknown id type 'folder'."


def test_a_separator_in_an_id_segment_is_named_without_a_marked_value() -> None:
    with pytest.raises(ToolError) as caught:
        ids.encode_task(f"{RAW}:x", "o.ics")
    assert_without_value(caught.value, "A task id segment must not contain ':'.")
    with pytest.raises(ToolError) as plain:
        ids.encode_task("a:b", "o.ics")
    assert plain.value.message == "A task id segment must not contain ':' (got 'a:b')."


# --- tools/notes.py:389 and :394, clients/notes.py:133 -------------------------------


@pytest.mark.anyio
async def test_notes_read_does_not_repeat_an_old_event_id_of_a_shared_calendar(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import notes as notes_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(notes_tools.read(app_clients, OLD_EVENT_ID))
    assert_without_value(error, "The given id is not a note id (it is a event id).")


@pytest.mark.anyio
@pytest.mark.parametrize("value", list(ECHO_FORMS.values()), ids=list(ECHO_FORMS))
async def test_notes_read_does_not_repeat_a_note_id_with_the_marker(
    app_clients: NcClients, value: str
) -> None:
    from mcp_connector.tools import notes as notes_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(notes_tools.read(app_clients, f"note:{value}"))
    assert_without_value(error, "The given id has no numeric note id.")


@pytest.mark.anyio
async def test_notes_read_still_quotes_an_id_without_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import notes as notes_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        kind = await refusal_of(notes_tools.read(app_clients, "file:12"))
        number = await refusal_of(notes_tools.read(app_clients, "note:abc"))
    assert kind.message == "'file:12' is not a note id (it is a file id)."
    assert number.message == "'note:abc' has no numeric note id."


@pytest.mark.anyio
async def test_fetch_of_a_note_id_with_the_marker_is_not_repeated(app_clients: NcClients) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(chatgpt.fetch(app_clients, f"note:{RAW}"))
    assert echoes(error_text(error)) == []


@pytest.mark.anyio
async def test_the_notes_client_does_not_repeat_a_note_id_with_the_marker() -> None:
    from mcp_connector.nextcloud.clients import notes as notes_client

    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(500)))
    creds = Credentials("http://nc.test", "alice", "app-password-test")
    error = await refusal_of(notes_client.get_note(client, creds, RAW))
    assert_without_value(error, "The given note id is not numeric.")
    plain = await refusal_of(notes_client.get_note(client, creds, "abc"))
    assert plain.message == "'abc' is not a numeric note id."


# --- fetch: card, file, event; clients/deck.py:215, tools/chatgpt.py:500, dav.py:479,
# --- clients/caldav.py:404 ------------------------------------------------------------


@pytest.mark.anyio
async def test_fetch_does_not_repeat_a_card_id_with_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        mock.get(DECK_BOARDS_URL).mock(return_value=httpx.Response(200, json=[]))
        full = await refusal_of(chatgpt.fetch(app_clients, f"card:1:2:{RAW}"))
        short = await refusal_of(chatgpt.fetch(app_clients, f"card:{RAW}"))
    assert_without_value(full, "The given card id is not numeric.")
    assert_without_value(short, "No card with the given id is on any board of this account.")


@pytest.mark.anyio
async def test_fetch_still_quotes_a_card_id_without_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        mock.get(DECK_BOARDS_URL).mock(return_value=httpx.Response(200, json=[]))
        full = await refusal_of(chatgpt.fetch(app_clients, "card:1:2:x"))
        short = await refusal_of(chatgpt.fetch(app_clients, "card:x"))
    assert full.message == "'x' is not a numeric card id."
    assert short.message == "No card with the id x is on any board of this account."


@pytest.mark.anyio
async def test_fetch_does_not_repeat_a_file_id_with_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(chatgpt.fetch(app_clients, f"file:{RAW}"))
        plain = await refusal_of(chatgpt.fetch(app_clients, "file:abc"))
    assert_without_value(error, "The given id is not a numeric Nextcloud file id.")
    assert plain.message == "'abc' is not a numeric Nextcloud file id."


_CALENDAR_HOME = (
    '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"><d:response>'
    "<d:href>/remote.php/dav/calendars/alice/</d:href><d:propstat><d:prop>"
    "<d:resourcetype><d:collection/></d:resourcetype></d:prop>"
    "<d:status>HTTP/1.1 200 OK</d:status></d:propstat></d:response></d:multistatus>"
)


@pytest.mark.anyio
async def test_fetch_does_not_repeat_an_event_name_with_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import chatgpt

    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND").mock(
            return_value=httpx.Response(
                207, text=_CALENDAR_HOME, headers={"Content-Type": "application/xml"}
            )
        )
        mock.route(method="GET").mock(return_value=httpx.Response(404))
        error = await refusal_of(chatgpt.fetch(app_clients, f"event:personal:{RAW}.ics"))
        plain = await refusal_of(chatgpt.fetch(app_clients, "event:personal:x.ics"))
    assert_without_value(error, "Nextcloud does not know the given event.")
    assert plain.message == "Nextcloud does not know the event x.ics."


# --- clients/tasks.py:505 and tools/tasks.py:1824 -------------------------------------


@pytest.mark.anyio
async def test_tasks_read_does_not_repeat_a_task_name_with_the_marker(
    task_clients: NcClients,
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=TASK_HOME).mock(return_value=task_discovery())
        mock.route(method="GET").mock(return_value=httpx.Response(403))
        error = await refusal_of(
            tasks_tools.read_task(task_clients, task_id=f"task:einkauf:{RAW}.ics")
        )
        plain = await refusal_of(tasks_tools.read_task(task_clients, task_id="task:einkauf:x.ics"))
    assert_without_value(error, "No permission to read the given task in the list Einkauf.")
    assert plain.message == "No permission to read the task x.ics in the list Einkauf."


@pytest.mark.anyio
async def test_tasks_update_does_not_repeat_a_parent_with_the_marker(
    task_clients: NcClients,
) -> None:
    from test_tasks_complete import OWN, mount, tid, vtodo

    store = task_store.TaskStore(OWN)
    store.add("root.ics", vtodo("root"))
    # The key of the parent has to be the one of the list (another list is refused first), so
    # the marker can only stand in the name of an object of that list.
    store.add("k.ics", vtodo("k", "RELATED-TO:root"))
    store.add(f"{RAW}.ics", vtodo("m", "RELATED-TO:root"))
    root = tid(OWN, "root.ics")
    marked = tid(OWN, f"{RAW}.ics")
    plain_parent = tid(OWN, "k.ics")
    with respx.mock(assert_all_called=False) as mock:
        mount(mock, store)
        error = await refusal_of(
            tasks_tools.update_task(
                task_clients, task_id=root, etag=store.etag("root.ics"), parent=marked
            )
        )
        plain = await refusal_of(
            tasks_tools.update_task(
                task_clients, task_id=root, etag=store.etag("root.ics"), parent=plain_parent
            )
        )
    assert_without_value(
        error, f"The given parent task is a subtask of {root}, so it cannot become its parent."
    )
    assert plain.message == (
        f"The task {plain_parent} is a subtask of {root}, so it cannot become its parent."
    )


# --- the smoothed sentences of 36.1-10 ------------------------------------------------


@pytest.mark.anyio
async def test_the_task_refusals_read_as_whole_sentences_without_the_value(
    task_clients: NcClients,
) -> None:
    marked = f"task:einkauf:{RAW}"
    with respx.mock(assert_all_called=False) as mock:
        mock.route(method="PROPFIND", url=TASK_HOME).mock(return_value=task_discovery())
        mock.route(method="GET").mock(return_value=httpx.Response(404))
        unknown = await refusal_of(tasks_tools.read_task(task_clients, task_id=f"{marked}.ics"))
        not_task = await refusal_of(tasks_tools.read_task(task_clients, task_id=f"note:{RAW}"))
        zone = await refusal_of(
            tasks_tools.create_task(
                task_clients, summary="Neu", timezone=RAW, due="2026-12-01T10:00"
            )
        )
        parent = await refusal_of(
            tasks_tools.create_task(task_clients, summary="Neu", parent=f"note:{RAW}")
        )
        target = await refusal_of(
            tasks_tools.move_task(
                task_clients,
                task_id="task:einkauf:x.ics",
                etag='"e"',
                list_name=f"app-generated--{RAW}",
            )
        )
    assert_without_value(unknown, "Nextcloud does not know the given task.")
    assert_without_value(not_task, "The given id is not a task id.")
    assert_without_value(zone, "The given name is not a known timezone.")
    assert_without_value(parent, "The given parent is not a task id.")
    assert_without_value(target, "This account has no task list with the given name.")


# --- tables, mail, talk: clients/tables.py:215, mail.py:231, talk.py:296, :316, and
# --- tools/talk.py:881 -----------------------------------------------------------------


@pytest.mark.anyio
async def test_tables_browse_does_not_repeat_a_table_id_with_the_marker(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import tables as tables_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(tables_tools.browse(app_clients, level="columns", table_id=RAW))
        plain = await refusal_of(tables_tools.browse(app_clients, level="columns", table_id="x"))
    assert_without_value(error, "The given table id is not numeric.")
    assert plain.message == "'x' is not a numeric table id."


@pytest.mark.anyio
async def test_mail_browse_does_not_repeat_an_account_id_with_the_marker(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import mail as mail_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        error = await refusal_of(mail_tools.browse(app_clients, level="mailboxes", account_id=RAW))
        plain = await refusal_of(mail_tools.browse(app_clients, level="mailboxes", account_id="x"))
    assert_without_value(error, "The given mail account id is not numeric.")
    assert plain.message == "'x' is not a numeric mail account id."


@pytest.mark.anyio
async def test_talk_browse_does_not_repeat_a_token_with_the_marker(app_clients: NcClients) -> None:
    from mcp_connector.tools import talk as talk_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        mock.get("http://nc.test/ocs/v2.php/apps/spreed/api/v4/room").mock(
            return_value=httpx.Response(200, json=_ocs([]))
        )
        error = await refusal_of(talk_tools.browse(app_clients, level="messages", token=RAW))
        plain = await refusal_of(talk_tools.browse(app_clients, level="messages", token="x_y"))
    assert echoes(error_text(error)) == []
    assert "the given" in error.message.lower()
    assert "'x_y'" in plain.message


@pytest.mark.anyio
async def test_the_talk_client_does_not_repeat_a_token_or_message_id_with_the_marker() -> None:
    from mcp_connector.nextcloud.clients import talk as talk_client

    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(500)))
    creds = Credentials("http://nc.test", "alice", "app-password-test")
    token = await refusal_of(talk_client.get_messages(client, creds, RAW, limit=10))
    message = await refusal_of(
        talk_client.get_message_context(client, creds, "abcd1234", RAW, limit=10)
    )
    assert_without_value(token, "The given value is not a Talk conversation token.")
    assert_without_value(message, "The given value is not a Talk message id.")
    plain = await refusal_of(talk_client.get_messages(client, creds, "x_y", limit=10))
    assert plain.message == "'x_y' is not a Talk conversation token."


def test_the_talk_refusal_of_an_unknown_token_names_no_marked_token() -> None:
    from mcp_connector.tools import talk as talk_tools

    assert_without_value(
        talk_tools._unknown_token(RAW),  # pyright: ignore[reportPrivateUsage]
        "The given token is not in the conversation list of this account.",
    )
    plain = talk_tools._unknown_token("abcd1234")  # pyright: ignore[reportPrivateUsage]
    assert plain.message == "The token 'abcd1234' is not in the conversation list of this account."


# --- deck: tools/deck.py:164, :210, :214 ----------------------------------------------


@pytest.mark.anyio
async def test_deck_browse_does_not_repeat_a_stack_id_with_the_marker(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import deck as deck_tools

    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock)
        mock.get(f"{DECK_BOARDS_URL}/2/stacks").mock(
            return_value=httpx.Response(200, json=[{"id": 11, "title": "Offen", "cards": []}])
        )
        error = await refusal_of(
            deck_tools.browse(app_clients, level="cards", board_id="2", stack_id=RAW)
        )
        plain = await refusal_of(
            deck_tools.browse(app_clients, level="cards", board_id="2", stack_id="99")
        )
    assert_without_value(error, "Board 2 has no stack with the given id.")
    assert plain.message == "Board 2 has no stack 99."


@pytest.mark.anyio
async def test_deck_create_card_does_not_repeat_a_board_id_with_the_marker(
    app_clients: NcClients,
) -> None:
    from mcp_connector.tools import deck as deck_tools

    boards = [{"id": RAW, "title": "Team", "permissions": {"PERMISSION_EDIT": False}}]
    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock, deck=DECK_RESTRICTED)
        mock.get(DECK_BOARDS_URL).mock(return_value=httpx.Response(200, json=[]))
        unknown = await refusal_of(
            deck_tools.create_card(app_clients, board_id=RAW, stack_id="11", title="Neu")
        )
        plain = await refusal_of(
            deck_tools.create_card(app_clients, board_id="9", stack_id="11", title="Neu")
        )
    with respx.mock(assert_all_called=False) as mock:
        mount_apps(mock, deck=DECK_RESTRICTED)
        mock.get(DECK_BOARDS_URL).mock(return_value=httpx.Response(200, json=boards))
        read_only = await refusal_of(
            deck_tools.create_card(app_clients, board_id=RAW, stack_id="11", title="Neu")
        )
    assert_without_value(unknown, "The given board is not among the boards this account may use.")
    assert plain.message == "Board 9 is not among the boards this account may use."
    assert_without_value(read_only, "No permission to add a card to the given board (Team).")


@pytest.mark.anyio
async def test_the_deck_client_does_not_repeat_a_card_id_with_the_marker() -> None:
    from mcp_connector.nextcloud.clients import deck as deck_client

    client = httpx.AsyncClient(transport=httpx.MockTransport(lambda _r: httpx.Response(500)))
    creds = Credentials("http://nc.test", "alice", "app-password-test")
    error = await refusal_of(deck_client.get_card(client, creds, "1", "2", RAW))
    assert_without_value(error, "The given card id is not numeric.")


# --------------------------------------------------------------------------------------
# The guard, widened: no message quotes a caller value of an id parameter unchecked
# --------------------------------------------------------------------------------------

#: Names that hold a value of an id, URI, collection or url parameter in this code base,
#: or a part of one, before any check (raw/36.1-11-echo-inventur.txt, kann_geteilt=ja).
TAINTED = frozenset(
    {
        "value",
        "raw",
        "kind",
        "fileid",
        "card_id",
        "token",
        "board",
        "stack_filter",
        "parent",
        "object_name",
        "task_id",
        "wanted",
        "target",
        "identifier",
        "resource_id",
    }
)

#: Sites the guard sees that quote such a name on purpose, each with its reason; a stale
#: entry fails the test as well, so the list cannot grow quietly.
SANCTIONED: dict[tuple[str, str, str], str] = {
    # The settings pages of the ExApp: no tool parameter, no collection.
    ("exapp/ui/layout.py", "callout", "kind"): "kind of a callout, set by the page code",
    ("exapp/ui/layout.py", "_refresh_tag", "target"): "an anchor of the settings page",
    ("exapp/ui/layout.py", "_local", "target"): "a link of the settings page",
    # Values that are checked or come from the code before the message quotes them.
    ("ids.py", "_join", "kind"): "the id kind, a literal of the code (file, note, event, ...)",
    ("nextcloud/clients/forms.py", "list_forms", "kind"): (
        "two literals of the code, 'shared' or 'owned', chosen by a bool parameter"
    ),
    ("tools/forms.py", "_options", "kind"): (
        "_spec refuses a type outside TYPES before it calls this, so the value is one of "
        "the eight literals of the code"
    ),
    ("nextcloud/clients/dav.py", "build_fileids_body", "fileid"): "caller checks _FILEID first",
    ("nextcloud/clients/dav.py", "find_by_fileid", "fileid"): "build_fileid_body: digits only",
    ("nextcloud/clients/dav.py", "paths_of_fileids", "fileid"): "caller checks _FILEID first",
    ("nextcloud/clients/dav.py", "entries_of_fileids", "fileid"): "caller checks _FILEID first",
    ("nextcloud/clients/deck.py", "get_board", "board"): "the result of _path_id: digits",
    ("nextcloud/clients/deck.py", "get_stacks", "board"): "the result of _path_id: digits",
    ("nextcloud/clients/deck.py", "get_card", "board"): "the result of _path_id: digits",
    ("nextcloud/clients/deck.py", "create_card", "board"): "the result of _path_id: digits",
    ("nextcloud/clients/systemtags.py", "tagged_nodes", "fileid"): "a file id of the server",
    ("tools/chatgpt.py", "_no_file", "fileid"): "digits, build_fileid_body refused others",
    ("tools/chatgpt.py", "_fetch_message", "token"): "ids.parse allows [a-z0-9] only",
    ("tools/deck.py", "_cards", "board"): "get_stacks ran _path_id on it before: digits",
    ("tools/notes.py", "_plain_note_id", "kind"): "ids.parse lets known kinds through only",
    ("tools/talk.py", "_refusal", "token"): "the token of a conversation the server listed",
    # File paths of WebDAV: no calendar, task list or address book carries them.
    ("nextcloud/clients/dav.py", "parent_missing", "parent"): "a folder path",
    ("nextcloud/clients/dav.py", "safe_path", "raw"): "a file path",
    ("nextcloud/clients/dav.py", "stat", "target"): "a file path",
    ("nextcloud/clients/dav.py", "probe_folder", "target"): "a folder path",
    ("nextcloud/clients/dav.py", "propfind_children", "target"): "a folder path",
    ("tools/files.py", "list_dir", "target"): "a folder path",
    ("tools/files.py", "read", "target"): "a file path",
    ("tools/files.py", "_source_too_large", "target"): "a file path",
    ("tools/files.py", "read_as_markdown", "target"): "a file path",
    ("tools/files.py", "download", "target"): "a file path",
    ("tools/files.py", "create_folder", "target"): "a folder path",
    ("tools/files.py", "_update_conflict", "target"): "a file path",
    ("tools/files.py", "update", "target"): "a file path",
    ("tools/files.py", "_update_preconditions", "target"): "a file path",
    ("tools/files.py", "_expected_attachment_type", "target"): "a file path",
    ("tools/files.py", "_attachment_check", "target"): "a file path",
    ("tools/files.py", "check", "target"): "a file path",
    # Parameters that take no id, URI, collection name or url.
    ("oauth/store.py", "_checked_state", "value"): "the OAuth state of a client",
    ("tools/calendar.py", "parse_instant", "value"): "a date and time",
    ("tools/calendar.py", "_parse_day", "value"): "a date",
    ("tools/mail.py", "_checked_filter", "token"): "a word of the mail filter syntax",
    ("tools/mail.py", "_checked_filter", "kind"): "a key of the mail filter syntax",
    ("tools/mail.py", "_checked_filter", "value"): "a value of the mail filter syntax",
    ("tools/notes.py", "create", "wanted"): "a category of a new note",
    ("tools/tasks.py", "_parse_task_time", "raw"): "a date and time",
    ("tools/tasks.py", "_check_merged_times", "kind"): "a literal of the code",
}

#: The functions that are the rule itself.
RULE_FUNCTIONS = {("ids.py", "shown_value"), ("ids.py", "shown_plain")}

GUARD_ERRORS = {
    "ToolError",
    "ConflictError",
    "AppMissingError",
    "IssuerRefused",
    "EditRefused",
    "MCPError",
    "ValueError",
    "RuntimeError",
}


def _callee(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def _all_functions(tree: ast.AST) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def message_helpers(trees: Sequence[ast.AST]) -> set[str]:
    """Error constructors plus every function whose parameter reaches one, to a fixed point."""
    helpers = set(GUARD_ERRORS)
    grown = True
    while grown:
        grown = False
        for tree in trees:
            for function in _all_functions(tree):
                if function.name in helpers:
                    continue
                params = {arg.arg for arg in function.args.args + function.args.kwonlyargs}
                for node in ast.walk(function):
                    if isinstance(node, ast.Call) and _callee(node.func) in helpers:
                        used = {
                            name.id
                            for part in [*node.args, *(kw.value for kw in node.keywords)]
                            for name in ast.walk(part)
                            if isinstance(name, ast.Name)
                        }
                        if used & params:
                            helpers.add(function.name)
                            grown = True
                            break
    return helpers


def _message_regions(function: ast.AST, helpers: set[str]) -> list[ast.AST]:
    """Arguments of message calls, plus the values of local names that flow into them."""
    regions: list[ast.AST] = []
    for node in ast.walk(function):
        if isinstance(node, ast.Call) and _callee(node.func) in helpers:
            regions.extend([*node.args, *(kw.value for kw in node.keywords)])
    names = {n.id for region in regions for n in ast.walk(region) if isinstance(n, ast.Name)}
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id in names for t in node.targets
        ):
            regions.append(node.value)
    return regions


def _quoted_names(region: ast.AST) -> list[tuple[str, str]]:
    """(name, form) for every tainted name quoted in ``region``, per form of quoting."""
    found: list[tuple[str, str]] = []

    def tainted(node: ast.AST) -> list[str]:
        return [n.id for n in ast.walk(node) if isinstance(n, ast.Name) and n.id in TAINTED]

    for node in ast.walk(region):
        if isinstance(node, ast.FormattedValue) and isinstance(node.value, ast.Name):
            if node.value.id in TAINTED:
                form = "!r" if node.conversion == ord("r") else "f-string"
                found.append((node.value.id, form))
        elif isinstance(node, ast.Call) and _callee(node.func) == "repr" and node.args:
            if isinstance(node.args[0], ast.Name) and node.args[0].id in TAINTED:
                found.append((node.args[0].id, "repr()"))
        elif isinstance(node, ast.Call) and _callee(node.func) == "format":
            if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Constant):
                for part in [*node.args, *(kw.value for kw in node.keywords)]:
                    found.extend((name, ".format") for name in tainted(part))
        elif (
            isinstance(node, ast.BinOp)
            and isinstance(node.op, ast.Mod)
            and isinstance(node.left, ast.Constant)
            and isinstance(node.left.value, str)
        ):
            found.extend((name, "%") for name in tainted(node.right))
    return found


def unchecked_echoes(sources: dict[str, str]) -> list[tuple[str, str, str, str]]:
    """(file, function, name, form) of every message that quotes a tainted name unchecked."""
    trees = {path: ast.parse(text) for path, text in sources.items()}
    helpers = message_helpers(list(trees.values()))
    hits: list[tuple[str, str, str, str]] = []
    for path, tree in trees.items():
        for function in _all_functions(tree):
            if (path, function.name) in RULE_FUNCTIONS:
                continue
            for region in _message_regions(function, helpers):
                for name, form in _quoted_names(region):
                    hit = (path, function.name, name, form)
                    if hit not in hits:
                        hits.append(hit)
    return hits


PLANTED_ECHOES = {
    "bang-r": "def f(value):\n    raise ToolError(message=f'{value!r} is not an id.')\n",
    "repr": "def f(raw):\n    raise ToolError(message='no ' + repr(raw))\n",
    "percent-r": "def f(token):\n    raise ToolError(message='%r is unknown' % token)\n",
    "percent-tuple": "def f(board):\n    raise ToolError(message='%s of %r' % ('x', board))\n",
    "format": "def f(fileid):\n    raise ToolError(message='{} is not numeric'.format(fileid))\n",
    "f-string": "def f(object_name):\n    raise ToolError(message=f'the event {object_name}')\n",
    "local-what": (
        "def f(object_name):\n"
        "    what = f'the event {object_name}'\n"
        "    raise ToolError(message=f'No permission to read {what}.')\n"
    ),
    "helper": (
        "def _refused(message):\n"
        "    return ToolError(message=message)\n"
        "def f(parent):\n"
        "    raise _refused(f'The task {parent} is a subtask.')\n"
    ),
    "old-ids-289": (
        "def parse(raw):\n"
        "    kind = raw.partition(':')[0]\n"
        "    raise ToolError(message=f'Unknown id type {kind!r}.', hint='x')\n"
    ),
}


@pytest.mark.parametrize("source", list(PLANTED_ECHOES.values()), ids=list(PLANTED_ECHOES))
def test_the_widened_guard_reports_each_form_of_quoting(source: str) -> None:
    assert unchecked_echoes({"planted.py": source}) != []


def test_the_widened_guard_leaves_a_value_through_the_rule_alone() -> None:
    source = (
        "def f(object_name):\n"
        "    plain = ids.shown_plain(object_name)\n"
        "    what = f'the event {plain}' if plain is not None else 'the given event'\n"
        "    shown = ids.shown_value(object_name)\n"
        "    raise ToolError(message=f'{shown} or {what}')\n"
    )
    assert unchecked_echoes({"planted.py": source}) == []


def test_no_message_in_src_quotes_a_caller_value_without_the_rule() -> None:
    hits = unchecked_echoes(_sources())
    unsanctioned = [hit for hit in hits if hit[:3] not in SANCTIONED]
    assert unsanctioned == []
    stale = [key for key in SANCTIONED if key not in {hit[:3] for hit in hits}]
    assert stale == []


def test_the_widened_guard_walks_the_real_tree() -> None:
    # Positive control on the real code: the message helpers of the clients are found.
    trees = [ast.parse(text) for text in _sources().values()]
    helpers = message_helpers(trees)
    assert {"_check", "_refused", "safe_segment", "_check_write_tail", "parse_app_json"} <= helpers


def test_no_tool_answers_with_the_ersatz_that_name() -> None:
    for module in ("tools/tasks.py", "tools/contacts.py"):
        assert '"that name"' not in (SRC / module).read_text(encoding="utf-8")

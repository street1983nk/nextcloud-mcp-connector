"""One echo rule for values the caller sent, and a guard that keeps it in one place (36.1-10).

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
    assert error.message == "This account has no task list called that name."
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
    assert error.message == "This account has no address book called that name."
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

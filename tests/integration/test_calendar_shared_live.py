"""Live proof that shared calendars are named without their owner (plan 36.1-06, SHARE-01).

The question: does any calendar path of the connector (``calendar_list_events``,
``calendar_create_event``, ``fetch``, ``search``, ``unified_search``, ``prepare_context``)
name a calendar shared into the account with its owner, the account id of the owner or the
URI with ``_shared_by_``, against a real Nextcloud and in both kinds of access the connector
has? Every measured call runs twice: once with ``mode="appapi"`` (``APP_SECRET`` is the only
credential, the user id travels inside the AppAPI header) and once with an app password of
the receiving account (``art=apppw``). The owner carries the display name
``Bärbel) (Probe :)`` (``) (`` and ``:)`` inside, ``NC_MCP_CAL_OWNER_DISPLAY`` overrides it),
so the rule of ENTSCHEID t-36-f-07 meets the hardest form the live run can give it.

Every case writes exactly one line::

    KALENDER <case> nc=<version> art=<appapi|apppw> status=<calls>
        ergebnis=<ok|befund|nicht-messbar> grund=<...> | <marks>

(one line in the protocol, wrapped here).

``status`` lists every answer the measured client received as ``METHOD:status``; a request
outside the calendar home of the receiving account carries its area in front
(``ocs.GET:200``). A case records its line first and asserts afterwards. The marks are yes/no
values, counts and roles, never a password, never an account id and never the URI of a
shared calendar. The measuring case writes one more line per shared calendar::

    OWNERDISPLAY familie=kalender nc=<version> geliefert=<ja|nein> passt=<ja|nein>
        | eigentuemer=fremd kalender=<role>

``passt=ja`` when the display name of the calendar ends in exactly `` (<delivered value>)``;
the raw values never reach a line. ``suche-geteilt`` adds one line
``LINK roh_marke=<ja|nein> form=<route without its value> ...`` about the raw link of the
calendar search provider, read with the app password of the receiving account.

Every answer and every refusal goes through a scanner of this module (36.1-RULES.md section
9a), never through a helper of the implementation: the account id of the owner, the display
name set for the run in full and in its parts of three characters and more, and
``_shared_by_``, in the text itself, percent decoded and in every path piece that decodes as
base64 or base64url. ``SCANNER positivkontrolle=ja`` shows that the scanner finds the marks
in a raw text and in a base64 link before any case runs. "Nothing was written" is read from
the table ``calendarobjects`` by PHP in the container, never from an answer of the connector.

The cases, by name: ``eigentuemer-anzeigename``, ``geteilt-liste``, ``geteilt-genannt``,
``mehrdeutig``, ``anlegen-rw``, ``anlegen-ro``, ``fetch-geteilt``, ``suche-geteilt``,
``kontext-geteilt`` and, last, ``fremdname`` (every kept answer of both kinds of access).

The accounts of the run: ``p361<stamp>o`` (the owner) and ``p361<stamp>e`` (the receiving
account), both made with ``occ user:add`` (password through ``OC_PASS`` only) and removed
with ``occ user:delete``. The display name of the owner is set right after the accounts,
before any calendar or share exists, first through OCS (the way a user changes it, which
clears the display name cache of the server) and only then with occ; set after the shares,
NC 34 still listed a read-only share with the account id of the owner in its name (gap
probe 36.1, 28.11.2026). The owner makes four event calendars with MKCALENDAR,
``p361live-<stamp>-ro`` ("Projekt Ro"), ``-rw`` ("Projekt Rw"), ``-gleich1`` and ``-gleich2``
(both "Gleich"), puts one event ``p361live-<stamp> Termin <n>`` into each, shares ``-ro`` read
only and the others with write access. The teardown withdraws the shares, deletes the
calendars with ``X-NC-CalDAV-No-Trashbin: 1``, empties the calendar trash bin of both
accounts of this run, puts the display name back (line ``ANZEIGENAME``) and deletes both
accounts (line ``AUFRAEUMEN ... rest=0``). ``BASELINE`` lines per account before and after
must be equal, for the two test accounts of the environment as well, which the run never
writes to.

Run it against the Nextcloud 34 route (``compose.exapp.yml``, default names of
``topology.py``)::

    set -a && . ./.env.exapp && set +a
    PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_calendar_shared_live.py \\
        -m integration -s -q -p no:xdist

and against Nextcloud 35 (``compose.nc35.yml``, containers started, never bootstrapped)::

    set -a && . <main checkout>/.env.nc35 && set +a
    export NC_MCP_E2E_COMPOSE_FILE=compose.nc35.yml NC_MCP_E2E_PROJECT=nc-mcp-nc35 \\
        NC_MCP_E2E_NEXTCLOUD=nc35-nc NC_MCP_E2E_HARP=nc35-harp NC_MCP_E2E_CADDY=nc35-caddy \\
        NC_MCP_E2E_CONTAINERS=nc35-nc,nc_app_mcp_connector,nc35-harp,nc35-caddy,nc35-greenmail
    PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_calendar_shared_live.py \\
        -m integration -s -q -p no:xdist

The env files are only ever loaded with ``set -a``, never read or quoted. Without that
environment the module skips; with ``NC_MCP_REQUIRE_LIVE=1`` it fails instead.
"""

import base64
import json
import os
import re
import secrets
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import canary_world as cw
import httpx
import pytest
import topology
from lxml import etree

from mcp_connector import ids, provider_map
from mcp_connector.config import normalize_base_url
from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients, capabilities
from mcp_connector.nextcloud import exclusion as exclusion_core
from mcp_connector.nextcloud.clients import caldav
from mcp_connector.nextcloud.clients import xml as dav_xml
from mcp_connector.nextcloud.credentials import MODE_APPAPI, Credentials
from mcp_connector.tools import calendar as calendar_tools
from mcp_connector.tools import chatgpt as chatgpt_tools
from mcp_connector.tools import context as context_tools
from mcp_connector.tools import search as search_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

STAMP = uuid.uuid4().hex[:8]
#: Every calendar, event and name of this run carries this head.
P = f"p361live-{STAMP}"
#: The accounts of the run: ``<head><role>``, lower case letters and digits only.
ACCOUNT_HEAD = f"p361{STAMP}"
OWNER, RECEIVER = "o", "e"
ROLES = (OWNER, RECEIVER)
ARTS = ("appapi", "apppw")
REQUIRED = {
    "base_url": "NC_MCP_URL",
    "app_id": "APP_ID",
    "app_secret": "APP_SECRET",
    "app_version": "APP_VERSION",
}
ENV_OWNER_DISPLAY = "NC_MCP_CAL_OWNER_DISPLAY"
DEFAULT_OWNER_DISPLAY = "Bärbel) (Probe :)"
#: The neutral word of a shared calendar whose name cannot lose its owner (D-36.1-01).
NEUTRAL = "a shared calendar"
NC_NS = "http://nextcloud.com/ns"
OC_SHARE_NS = "http://owncloud.org/ns"
NO_TRASHBIN = {"X-NC-CalDAV-No-Trashbin": "1"}
OCS_HEADERS = {"OCS-APIRequest": "true", "Accept": "application/json"}
_PHP_BOOT = "<?php\nrequire_once '/var/www/html/lib/base.php';\n"


@dataclass(frozen=True)
class Cal:
    """One calendar of the owner: its URI, its display name and the kind of share."""

    uri: str
    name: str
    writable: bool


#: The calendars of the owner, by role.
CALENDARS = {
    "ro": Cal(f"{P}-ro", "Projekt Ro", False),
    "rw": Cal(f"{P}-rw", "Projekt Rw", True),
    "gleich1": Cal(f"{P}-gleich1", "Gleich", True),
    "gleich2": Cal(f"{P}-gleich2", "Gleich", True),
}

#: The baseline of one principal: calendars, live and deleted objects, subscriptions, shares.
PHP_BASELINE = (
    _PHP_BOOT
    + r"""
use OCP\DB\QueryBuilder\IQueryBuilder;
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$principal = 'principals/users/' . $argv[1];
$qb = $db->getQueryBuilder();
$qb->select('id')->from('calendars')
    ->where($qb->expr()->eq('principaluri', $qb->createNamedParameter($principal)));
$ids = array_map('intval', $qb->executeQuery()->fetchAll(\PDO::FETCH_COLUMN));
$objects = 0;
$deleted = 0;
$sharedOut = 0;
if (count($ids) > 0) {
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('calendarobjects')
        ->where($qb->expr()->in(
            'calendarid', $qb->createNamedParameter($ids, IQueryBuilder::PARAM_INT_ARRAY)
        ))
        ->andWhere($qb->expr()->eq('calendartype', $qb->createNamedParameter(0)));
    $objects = (int)$qb->executeQuery()->fetchOne();
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('calendarobjects')
        ->where($qb->expr()->in(
            'calendarid', $qb->createNamedParameter($ids, IQueryBuilder::PARAM_INT_ARRAY)
        ))
        ->andWhere($qb->expr()->eq('calendartype', $qb->createNamedParameter(0)))
        ->andWhere($qb->expr()->isNotNull('deleted_at'));
    $deleted = (int)$qb->executeQuery()->fetchOne();
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('dav_shares')
        ->where($qb->expr()->in(
            'resourceid', $qb->createNamedParameter($ids, IQueryBuilder::PARAM_INT_ARRAY)
        ))
        ->andWhere($qb->expr()->eq('type', $qb->createNamedParameter('calendar')));
    $sharedOut = (int)$qb->executeQuery()->fetchOne();
}
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('calendarsubscriptions')
    ->where($qb->expr()->eq('principaluri', $qb->createNamedParameter($principal)));
$subscriptions = (int)$qb->executeQuery()->fetchOne();
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('dav_shares')
    ->where($qb->expr()->eq('principaluri', $qb->createNamedParameter($principal)));
$sharedIn = (int)$qb->executeQuery()->fetchOne();
echo count($ids), ' ', $objects, ' ', $deleted, ' ', $subscriptions, ' ',
    $sharedIn + $sharedOut, "\n";
"""
)

#: Live objects of one calendar of one owner, the independent counter of "nothing was written".
PHP_CALENDAR_OBJECTS = (
    _PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('calendarobjects', 'o')
    ->join('o', 'calendars', 'c', $qb->expr()->eq('o.calendarid', 'c.id'))
    ->where($qb->expr()->eq(
        'c.principaluri', $qb->createNamedParameter('principals/users/' . $argv[1])
    ))
    ->andWhere($qb->expr()->eq('c.uri', $qb->createNamedParameter($argv[2])))
    ->andWhere($qb->expr()->eq('o.calendartype', $qb->createNamedParameter(0)))
    ->andWhere($qb->expr()->isNull('o.deleted_at'));
echo $qb->executeQuery()->fetchOne(), "\n";
"""
)

#: What is left of the run: calendars with the head, objects with the head or a UID of the run.
PHP_REST = (
    _PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('calendars')
    ->where($qb->expr()->like(
        'uri', $qb->createNamedParameter($db->escapeLikeParameter($argv[1]) . '%')
    ));
$rest = (int)$qb->executeQuery()->fetchOne();
$uids = array_slice($argv, 2);
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('calendarobjects')
    ->where($qb->expr()->like(
        'uid', $qb->createNamedParameter($db->escapeLikeParameter($argv[1]) . '%')
    ));
$rest += (int)$qb->executeQuery()->fetchOne();
foreach ($uids as $uid) {
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('calendarobjects')
        ->where($qb->expr()->eq('uid', $qb->createNamedParameter($uid)));
    $rest += (int)$qb->executeQuery()->fetchOne();
}
echo $rest, "\n";
"""
)

type Seen = tuple[str, str, int]


# --- protocol -------------------------------------------------------------------------

_first_line_of_test = True


@pytest.fixture(autouse=True)
def _own_line() -> Iterator[None]:
    """The first line of a test starts on a line of its own, after the dot of the last one."""
    global _first_line_of_test
    _first_line_of_test = True
    yield
    _first_line_of_test = True


def record(line: str) -> None:
    """Write one protocol line to stdout; the run pipes it into the raw protocol (``-s``)."""
    global _first_line_of_test
    lead = "\n" if _first_line_of_test else ""
    _first_line_of_test = False
    sys.stdout.write(f"{lead}{line.rstrip()}\n")
    sys.stdout.flush()


def calls(seen: list[Seen]) -> str:
    return ",".join(f"{method}:{status}" for method, _, status in seen) or "keine"


def puts(seen: list[Seen]) -> list[int]:
    return [status for method, _, status in seen if method == "PUT"]


def yes(value: bool) -> str:
    return "ja" if value else "nein"


# --- the scanner of this module (36.1-RULES.md section 9a) -----------------------------

_SPLIT = re.compile(r"[()\s]+")
_TOKEN = re.compile(r"[A-Za-z0-9+/=_%.\-]{8,}")
#: Names a part of the owner name may share without being a leak: the collections themselves.
_COLLECTION_NAMES = " ".join(cal.name for cal in CALENDARS.values()) + f" {NEUTRAL} {P}"


def _unquoted(text: str) -> list[str]:
    views = [text]
    for _ in range(3):
        views.append(unquote(views[-1]))
    return views


def _decoded(token: str) -> list[str]:
    """Every run of ``/``-separated pieces of ``token`` that decodes as base64 or base64url."""
    pieces = token.split("/")[:64]
    found: list[str] = []
    for start in range(len(pieces)):
        for stop in range(start + 1, len(pieces) + 1):
            candidate = "/".join(pieces[start:stop]).rstrip("=")
            if len(candidate) < 8 or len(candidate) > 4096:
                continue
            padded = candidate + "=" * (-len(candidate) % 4)
            for decoder in (base64.b64decode, base64.urlsafe_b64decode):
                try:
                    found.append(decoder(padded).decode("utf-8", errors="ignore"))
                except ValueError:
                    continue
    return found


def _views(text: str) -> list[str]:
    views = _unquoted(text)
    for view in list(views):
        for token in _TOKEN.findall(view):
            for decoded in _decoded(token):
                views.extend(_unquoted(decoded))
    return views


def needles(account: str, display: str) -> set[str]:
    """The account id, the display name in full and its parts, and the share marker."""
    found = {"_shared_by_", account}
    if display.strip():
        found.add(display.strip())
        for part in _SPLIT.split(display):
            if len(part) >= 3 and part.casefold() not in _COLLECTION_NAMES.casefold():
                found.add(part)
    return found


def leaks(text: str, marks: set[str]) -> list[str]:
    """The marks found in ``text``, raw, percent decoded or inside a base64 piece."""
    found: list[str] = []
    for view in _views(text):
        folded = view.casefold()
        for mark in marks:
            if mark and mark.casefold() in folded and mark not in found:
                found.append(mark)
    return found


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def scanner_control(account: str, display: str) -> bool:
    """The scanner finds the marks raw and in a base64 link, and nothing in clean text."""
    marks = needles(account, display)
    dav_path = f"/remote.php/dav/calendars/x/{P}-rw_shared_by_{account}/o.ics"
    link = f"https://cloud.invalid/index.php/apps/calendar/edit/{_b64(dav_path)}"
    clean = f"Projekt Rw, Gleich, {NEUTRAL}, https://cloud.invalid/index.php/apps/calendar/"
    return (
        bool(leaks(f"Projekt Rw ({display})", marks))
        and bool(leaks(link, marks))
        and "_shared_by_" not in link
        and bool(leaks(quote(f"{P}-rw_shared_by_{account}"), marks))
        and not leaks(clean, marks)
    )


# --- container ------------------------------------------------------------------------


def php(snippet: str, *args: str) -> str:
    """One PHP snippet through stdin in the Nextcloud container; the last output line."""
    finished = subprocess.run(  # noqa: S603 - fixed argv, test harness
        [  # noqa: S607
            "docker",
            "exec",
            "-i",
            "-u",
            "www-data",
            "-w",
            "/var/www/html",
            topology.NC_CONTAINER,
            "php",
            "--",
            *args,
        ],
        input=snippet,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    lines = [line.strip() for line in (finished.stdout or "").splitlines() if line.strip()]
    assert finished.returncode == 0, f"php in the container failed: {finished.stderr[:300]}"
    return lines[-1] if lines else ""


def baseline_of(account: str) -> str:
    raw = php(PHP_BASELINE, account).split()
    assert len(raw) == 5, f"the baseline of an account could not be read: {raw}"
    assert all(part.isdigit() for part in raw), f"a baseline is not numeric: {raw}"
    return f"calendars={raw[0]} objekte={raw[1]} geloescht={raw[2]} shares={raw[4]} abos={raw[3]}"


def calendar_objects(owner: str, uri: str) -> int:
    value = php(PHP_CALENDAR_OBJECTS, owner, uri)
    assert value.isdigit(), f"no object count for a calendar: {value[:120]}"
    return int(value)


def add_account(uid: str, password: str) -> int:
    """``occ user:add`` with the password handed over through the environment only."""
    finished = subprocess.run(  # noqa: S603 - fixed argv, test harness
        [  # noqa: S607
            "docker",
            "exec",
            "-e",
            "OC_PASS",
            "-u",
            "www-data",
            topology.NC_CONTAINER,
            "php",
            "occ",
            "user:add",
            "--password-from-env",
            uid,
        ],
        env={**os.environ, "OC_PASS": password},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    return finished.returncode


def new_app_password(uid: str, password: str) -> str:
    """An app password of ``uid`` from ``occ user:auth-tokens:add``; never printed."""
    finished = subprocess.run(  # noqa: S603 - fixed argv, test harness
        [  # noqa: S607
            "docker",
            "exec",
            "-e",
            "OC_PASS",
            "-u",
            "www-data",
            topology.NC_CONTAINER,
            "php",
            "occ",
            "user:auth-tokens:add",
            uid,
            "--password-from-env",
            "--name",
            P,
        ],
        env={**os.environ, "OC_PASS": password},
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    lines = [line.strip() for line in (finished.stdout or "").splitlines() if line.strip()]
    labels = [n for n, line in enumerate(lines) if line == "app password:"]
    token = lines[labels[-1] + 1] if labels and labels[-1] + 1 < len(lines) else ""
    assert finished.returncode == 0, f"occ user:auth-tokens:add: exit {finished.returncode}"
    assert len(token) >= 20, "no app password could be parsed for a run account"
    assert " " not in token, "the parsed app password is a line of prose"
    return token


def display_name_of(uid: str) -> str:
    info = json.loads(cw.occ("user:info", uid, "--output=json"))
    return str(info.get("display_name") or info.get("displayname") or "")


def set_display(run: "Run", value: str) -> str:
    """The display name of the owner set to ``value``: first through OCS, then with occ.

    OCS goes through the user manager of the server, which clears its display name cache;
    ``occ user:setting`` writes the preference only and is the fallback.
    Returns the way that carried (``ocs`` or ``occ``), empty when neither did.
    """
    owner = run.account(OWNER)
    run.harness[OWNER].request(
        "PUT",
        f"{run.env['base_url']}/ocs/v2.php/cloud/users/{quote(owner, safe='')}",
        headers=OCS_HEADERS,
        data={"key": "displayname", "value": value},
    )
    if display_name_of(owner) == value:
        return "ocs"
    cw.occ("user:setting", owner, "settings", "display_name", value, check_status=False)
    if display_name_of(owner) == value:
        return "occ"
    return ""


# --- the run --------------------------------------------------------------------------


@dataclass
class Run:
    """The accounts, the harnesses, the measurement and every answer the run received."""

    env: dict[str, str] = field(repr=False)
    version: str
    display: str = ""
    harness: dict[str, cw.Harness] = field(default_factory=dict, repr=False)
    app_passwords: dict[str, str] = field(default_factory=dict, repr=False)
    accounts: list[str] = field(default_factory=list)
    calendars: list[str] = field(default_factory=list)
    shares: list[tuple[str, bool]] = field(default_factory=list)
    #: UIDs of events the connector wrote, for the rest count of the teardown.
    uids: set[str] = field(default_factory=set)
    #: role -> (delivered, fits) of ``owner-displayname``, measured once per run.
    measured: dict[str, tuple[bool, bool]] = field(default_factory=dict)
    #: art -> role -> event id from ``geteilt-liste``.
    event_ids: dict[str, dict[str, str]] = field(default_factory=dict)
    answers: list[str] = field(default_factory=list)

    def account(self, role: str) -> str:
        return f"{ACCOUNT_HEAD}{role}"

    @property
    def marks(self) -> set[str]:
        return needles(self.account(OWNER), self.display)


def _environment() -> dict[str, str]:
    values = {key: (os.environ.get(name) or "").strip() for key, name in REQUIRED.items()}
    missing = sorted(REQUIRED[key] for key, value in values.items() if not value)
    if missing:
        cw.skip_or_fail(f"no ExApp topology configured (missing: {', '.join(missing)})")
    values["aa_version"] = (os.environ.get("AA_VERSION") or "").strip()
    values["base_url"] = normalize_base_url(values["base_url"])
    return values


def share_body(account: str, *, writable: bool, remove: bool = False) -> bytes:
    """The share document of the calendar sharing plugin, as ``test_tasks_live.share_body``."""
    root = etree.Element(f"{{{OC_SHARE_NS}}}share", nsmap={"d": dav_xml.DAV, "o": OC_SHARE_NS})
    entry = etree.SubElement(root, f"{{{OC_SHARE_NS}}}{'remove' if remove else 'set'}")
    etree.SubElement(entry, f"{{{dav_xml.DAV}}}href").text = f"principal:principals/users/{account}"
    if writable and not remove:
        etree.SubElement(entry, f"{{{OC_SHARE_NS}}}read-write")
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def _stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def event_ics(uid: str, summary: str, start: datetime) -> bytes:
    """A minimal VEVENT built by hand, never with icalendar or a builder of the product."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//nc-mcp-connector//harness 36.1//EN",
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{_stamp(datetime.now(UTC))}",
        f"DTSTART:{_stamp(start)}",
        f"DTEND:{_stamp(start + timedelta(hours=1))}",
        f"SUMMARY:{summary}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")


#: The first event of the run starts two days from now, inside the week of prepare_context.
FIRST_EVENT = (datetime.now(UTC) + timedelta(days=2)).replace(
    hour=10, minute=0, second=0, microsecond=0
)
WINDOW_START = datetime.now(UTC).replace(microsecond=0)
WINDOW_END = WINDOW_START + timedelta(days=8)
SUMMARIES = {role: f"{P} Termin {n}" for n, role in enumerate(CALENDARS, start=1)}

_HOME_PROPFIND = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:nc="http://nextcloud.com/ns">'
    b"<d:prop><d:displayname/><d:resourcetype/><nc:owner-displayname/></d:prop></d:propfind>"
)


def _ok_text(entry: Any, tag: str) -> str:
    """The text of ``tag`` from a 200 propstat of one response, empty otherwise."""
    for propstat in entry.iter("{DAV:}propstat"):
        if " 200 " not in (propstat.findtext("{DAV:}status") or ""):
            continue
        value = propstat.findtext(f".//{tag}")
        if value is not None:
            return value.strip()
    return ""


def home_calendars(run: Run) -> dict[str, tuple[str, str]]:
    """``uri -> (display name, owner-displayname)`` in the home of the receiving account.

    Read with its app password by the harness and parsed here; never written into a line.
    """
    harness = run.harness[RECEIVER]
    response = harness.request(
        "PROPFIND",
        harness.calendar_home(),
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=_HOME_PROPFIND,
    )
    assert response.status_code == 207, f"PROPFIND calendar home: {response.status_code}"
    found: dict[str, tuple[str, str]] = {}
    for entry in etree.fromstring(response.content).iter("{DAV:}response"):
        href = unquote(entry.findtext("{DAV:}href") or "").rstrip("/")
        uri = href.rsplit("/", 1)[-1]
        if uri:
            found[uri] = (
                _ok_text(entry, "{DAV:}displayname"),
                _ok_text(entry, f"{{{NC_NS}}}owner-displayname"),
            )
    return found


def shared_uri(run: Run, role: str) -> str:
    """The URI under which the receiving account sees a calendar of the owner."""
    head = f"{CALENDARS[role].uri}_shared_by_"
    matches = [uri for uri in home_calendars(run) if uri.startswith(head)]
    assert len(matches) == 1, f"the receiving account sees {len(matches)} shares of {role}"
    return matches[0]


def measure_owner_display(run: Run) -> dict[str, tuple[bool, bool]]:
    """``owner-displayname`` per shared calendar, measured once; one OWNERDISPLAY line each."""
    if run.measured:
        return run.measured
    seen = home_calendars(run)
    for role, cal in CALENDARS.items():
        head = f"{cal.uri}_shared_by_"
        found = [value for uri, value in seen.items() if uri.startswith(head)]
        name, owner = found[0] if len(found) == 1 else ("", "")
        delivered = bool(owner)
        fits = delivered and name.endswith(f" ({owner})") and bool(name[: -len(owner) - 3].strip())
        run.measured[role] = (delivered, fits)
        record(
            f"OWNERDISPLAY familie=kalender nc={run.version} geliefert={yes(delivered)} "
            f"passt={yes(fits)} | eigentuemer=fremd kalender={role} sichtbar={yes(len(found) == 1)}"
        )
    return run.measured


def expected_label(run: Run, role: str) -> str:
    """The public name a calendar must carry: its own name when the owner can be cut off."""
    _, fits = measure_owner_display(run).get(role, (False, False))
    return CALENDARS[role].name if fits else NEUTRAL


def _accounts(run: Run) -> None:
    """The accounts of the run and their app passwords, through occ and the harness."""
    for role in ROLES:
        account = run.account(role)
        password = f"{secrets.token_urlsafe(18)}Aa1!"
        status = add_account(account, password)
        record(f"SETUP konto rolle={role} occ_user_add_exit={status}")
        assert status == 0, f"occ user:add for role {role}: exit {status}"
        run.accounts.append(account)
        run.app_passwords[role] = new_app_password(account, password)
        run.harness[role] = cw.Harness(
            cw.LiveEnv(run.env["base_url"], account, run.app_passwords[role])
        )


def _build(run: Run) -> None:
    """Calendars, events and shares of the owner, after its display name is set."""
    owner = run.harness[OWNER]
    for offset, (role, cal) in enumerate(CALENDARS.items()):
        status = owner.mkcalendar(cal.uri, cal.name)
        record(f"SETUP kalender rolle={role} weg=mkcalendar status={status}")
        assert status == 201, f"MKCALENDAR {role}: {status}"
        run.calendars.append(cal.uri)
        uid = f"{P}-{role}-{uuid.uuid4().hex[:6]}"
        response = owner.request(
            "PUT",
            f"{owner.calendar_url(cal.uri)}{uid}.ics",
            headers={"Content-Type": "text/calendar; charset=utf-8", "If-None-Match": "*"},
            content=event_ics(uid, SUMMARIES[role], FIRST_EVENT + timedelta(hours=offset)),
        )
        record(f"SETUP termin rolle={role} status={response.status_code}")
        assert response.status_code == 201, f"PUT event {role}: {response.status_code}"
    for role, cal in CALENDARS.items():
        response = owner.request(
            "POST",
            owner.calendar_url(cal.uri),
            headers={"Content-Type": "application/xml; charset=utf-8"},
            content=share_body(run.account(RECEIVER), writable=cal.writable),
        )
        record(
            f"SETUP freigabe kalender={role} schreibend={yes(cal.writable)} "
            f"status={response.status_code}"
        )
        assert response.status_code < 300, f"share {role}: {response.status_code}"
        run.shares.append((cal.uri, cal.writable))
    seen = home_calendars(run)
    visible = {
        role: any(uri.startswith(f"{cal.uri}_shared_by_") for uri in seen)
        for role, cal in CALENDARS.items()
    }
    record("SETUP sichtbar-e " + " ".join(f"{role}={yes(v)}" for role, v in visible.items()))
    assert all(visible.values()), f"the receiving account misses a share: {visible}"


def _purge_calendar_trash(harness: cw.Harness) -> tuple[int, int]:
    """Delete every object of this run from the calendar trash bin of the harness account."""
    root = etree.Element(
        f"{{{dav_xml.CAL}}}calendar-query", nsmap={"d": dav_xml.DAV, "c": dav_xml.CAL}
    )
    prop = etree.SubElement(root, f"{{{dav_xml.DAV}}}prop")
    etree.SubElement(prop, f"{{{dav_xml.CAL}}}calendar-data")
    scope = etree.SubElement(root, f"{{{dav_xml.CAL}}}filter")
    etree.SubElement(scope, f"{{{dav_xml.CAL}}}comp-filter", name="VCALENDAR")
    response = harness.request(
        "REPORT",
        f"{harness.calendar_home()}trashbin/objects/",
        headers={"Depth": "1", "Content-Type": "application/xml; charset=utf-8"},
        content=etree.tostring(root, xml_declaration=True, encoding="utf-8"),
    )
    if response.status_code != 207:
        return 0, 0
    found = cleared = 0
    origin = httpx.URL(harness.base_url)
    for entry in etree.fromstring(response.content).iter("{DAV:}response"):
        data = "".join(str(part) for part in entry.itertext())
        data = data.replace("\r\n ", "").replace("\n ", "")
        href = entry.findtext("{DAV:}href") or ""
        if P in data and href:
            gone = harness.request(
                "DELETE", str(origin.copy_with(path=href, query=None)), headers=NO_TRASHBIN
            )
            found += 1
            cleared += 1 if gone.status_code in (200, 204) else 0
    return found, cleared


def _teardown(run: Run, display_before: str, display_way: str) -> list[str]:
    """Remove everything of this run through the harness, never through the connector."""
    lines: list[str] = []
    owner = run.harness.get(OWNER)
    withdrawn = removed = 0
    if owner is not None:
        for uri, _ in run.shares:
            response = owner.request(
                "POST",
                owner.calendar_url(uri),
                headers={"Content-Type": "application/xml; charset=utf-8"},
                content=share_body(run.account(RECEIVER), writable=False, remove=True),
            )
            withdrawn += 1 if response.status_code < 300 else 0
            lines.append(f"RUECKBAU freigabe status={response.status_code}")
        for uri in run.calendars:
            status = owner.delete_calendar_url(owner.calendar_url(uri))
            left = owner.status_of(owner.calendar_url(uri))
            removed += 1 if left == 404 else 0
            lines.append(f"RUECKBAU kalender delete={status} no_trashbin=1 danach={left}")
    for role, harness in run.harness.items():
        found, cleared = _purge_calendar_trash(harness)
        lines.append(f"PAPIERKORB nc{run.version} rolle={role} gefunden={found} geleert={cleared}")
    if display_way:
        back = set_display(run, display_before)
        lines.append(
            f"ANZEIGENAME eigentuemer gesetzt=ja zurueck={yes(bool(back))} weg={display_way}"
        )
    else:
        lines.append("ANZEIGENAME eigentuemer gesetzt=nein zurueck=entfaellt")
    for harness in run.harness.values():
        harness.close()
    deleted = 0
    for account in run.accounts:
        out = cw.occ("user:delete", account, check_status=False)
        deleted += 1 if "deleted" in out.lower() else 0
    rest = php(PHP_REST, P, *sorted(run.uids))
    lines.append(
        f"AUFRAEUMEN kalender={removed} freigaben={withdrawn} konten={deleted} rest={rest}"
    )
    return lines


@pytest.fixture(scope="module")
def run() -> Iterator[Run]:
    env = _environment()
    live = cw.live_env()
    status = json.loads(cw.occ("status", "--output=json"))
    wanted = (os.environ.get(ENV_OWNER_DISPLAY) or "").strip() or DEFAULT_OWNER_DISPLAY
    state = Run(env=env, version=str(status["version"]), display=wanted)
    record(f"LAUF kalender361 stempel={STAMP} kopf={P} container={topology.NC_CONTAINER}")
    record(f"VERSION nc={state.version} versionstring={status['versionstring']} (occ status)")
    control = scanner_control(state.account(OWNER), wanted)
    record(f"SCANNER positivkontrolle={yes(control)}")
    assert control, "the scanner of this module does not find a planted mark"
    existing = [live.user, *([live.user2] if live.user2 else [])]
    watched = [*existing, *(state.account(role) for role in ROLES)]
    before = {account: baseline_of(account) for account in watched}
    for account, value in before.items():
        record(f"BASELINE nc{state.version} konto={account} {value} phase=vorher")
    lines: list[str] = []
    display_before = ""
    display_way = ""
    try:
        _accounts(state)
        display_before = display_name_of(state.account(OWNER))
        display_way = set_display(state, wanted)
        if not display_way:
            record("ANZEIGENAME eigentuemer gesetzt=nein grund=kein-weg-traegt")
        assert display_way, "the display name of the owner could not be set"
        record(f"ANZEIGENAME eigentuemer gesetzt=ja weg={display_way} vor_freigaben=ja")
        _build(state)
        yield state
    finally:
        try:
            lines = _teardown(state, display_before, display_way)
        finally:
            for line in lines:
                record(line)
    after = {account: baseline_of(account) for account in watched}
    for account, value in after.items():
        same = yes(before[account] == value)
        record(f"BASELINE nc{state.version} konto={account} {value} phase=nachher gleich={same}")
    assert before == after, f"baseline differs: {before} / {after}"
    assert lines, "no teardown line"
    assert lines[-1].endswith("rest=0"), lines[-1]
    assert f"konten={len(state.accounts)}" in lines[-1], lines[-1]
    assert any("zurueck=ja" in line for line in lines), "the display name is not back"


class Case:
    """One protocol line: collects the calls and the marks, records, then asserts."""

    def __init__(self, run: Run, label: str, art: str) -> None:
        self.run = run
        self.label = label
        self.art = art
        self.seen: list[Seen] = []
        self.notes: list[str] = []
        self.ok = True
        self.reason = ""

    def expect(self, ok: bool, note: str) -> None:
        self.notes.append(note if ok else f"DEVIATION {note}")
        self.ok = self.ok and ok

    def note(self, note: str) -> None:
        self.notes.append(note)

    def unmeasurable(self, reason: str) -> None:
        """The case cannot prove its statement in this run; the line says why."""
        self.reason = reason

    def clean(self, text: str, what: str) -> None:
        found = leaks(text, self.run.marks)
        self.expect(not found, f"{what} ohne eigentuemer, konto-id, marke (funde={len(found)})")

    def __enter__(self) -> "Case":
        return self

    def __exit__(self, kind: object, exc: BaseException | None, trace: object) -> None:
        if exc is not None:
            text = str(exc)[:300]
            shown = "<text mit marke>" if leaks(text, self.run.marks) else text
            self.expect(False, f"{type(exc).__name__}: {shown}")
        verdict = "befund" if not self.ok else ("nicht-messbar" if self.reason else "ok")
        record(
            f"KALENDER {self.label} nc={self.run.version} art={self.art} "
            f"status={calls(self.seen)} ergebnis={verdict} grund={self.reason or '-'} | "
            f"{'; '.join(self.notes)}"
        )
        if exc is None:
            assert self.ok, f"{self.label} {self.art}: {'; '.join(self.notes)}"


def credentials(run: Run, art: str) -> Credentials:
    """The credential of one kind of access for the receiving account."""
    if art == "appapi":
        return Credentials(
            base_url=run.env["base_url"],
            user=run.account(RECEIVER),
            secret=run.env["app_secret"],
            mode=MODE_APPAPI,
            app_id=run.env["app_id"],
            app_version=run.env["app_version"],
            aa_version=run.env["aa_version"],
        )
    return Credentials(
        base_url=run.env["base_url"],
        user=run.account(RECEIVER),
        secret=run.app_passwords[RECEIVER],
    )


def measured_clients(run: Run, art: str, seen: list[Seen]) -> NcClients:
    """The clients of one measured call; the hook notes method, path below home, status."""
    prefix = f"{caldav.DAV_CALENDARS_PREFIX}{run.account(RECEIVER)}"

    async def hook(response: httpx.Response) -> None:
        path = unquote(response.request.url.path)
        method = response.request.method
        if prefix in path:
            below = path.split(prefix, 1)[1] or "/"
        else:
            _, found, rest = path.partition("/remote.php/dav/")
            method, below = f"{rest.split('/', 1)[0] if found else 'ocs'}.{method}", ""
        seen.append((method, below, response.status_code))

    return NcClients(
        client=httpx.AsyncClient(
            follow_redirects=False, timeout=30.0, event_hooks={"response": [hook]}
        ),
        creds=credentials(run, art),
    )


@asynccontextmanager
async def measured(case: Case) -> AsyncIterator[NcClients]:
    exclusion_core.clear_cache()
    capabilities.clear_cache()
    clients = measured_clients(case.run, case.art, case.seen)
    async with clients.client:
        yield clients


def keep(run: Run, answer: Any) -> Any:
    run.answers.append(json.dumps(answer, ensure_ascii=False, default=str))
    if isinstance(answer, dict):
        uid = answer.get("uid")
        if isinstance(uid, str) and uid:
            run.uids.add(uid)
    return answer


async def refusal(run: Run, call: Any) -> ToolError:
    """The ToolError a call raises; an answer fails the case (and is kept for the teardown)."""
    try:
        answer = await call
    except ToolError as exc:
        run.answers.append(f"{exc.message} {exc.hint}")
        return exc
    keep(run, answer)
    raise AssertionError("expected a refusal, got an answer")


def own_events(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Events of this run by role, found by their summary."""
    by_summary = {summary: role for role, summary in SUMMARIES.items()}
    found: dict[str, dict[str, Any]] = {}
    for event in answer.get("events") or []:
        if isinstance(event, dict) and str(event.get("summary")) in by_summary:
            found[by_summary[str(event.get("summary"))]] = event
    return found


def key_of(run: Run, art: str, role: str) -> tuple[str, str]:
    """``(key, object name)`` of the event of ``role`` as ``geteilt-liste`` saw it."""
    identifier = run.event_ids.get(art, {}).get(role)
    if not identifier:
        pytest.fail(f"geteilt-liste left no event id of {role} for art={art}", pytrace=False)
    _, parts = ids.parse(identifier)
    return parts[0], parts[1]


async def window_events(case: Case, calendar: str | None = None) -> dict[str, Any]:
    async with measured(case) as clients:
        return keep(
            case.run,
            await calendar_tools.list_events(
                clients,
                start=WINDOW_START.isoformat(),
                end=WINDOW_END.isoformat(),
                calendar=calendar,
            ),
        )


def new_event_times(offset_hours: int) -> tuple[str, str]:
    start = FIRST_EVENT + timedelta(days=1, hours=offset_hours)
    return start.isoformat(), (start + timedelta(hours=1)).isoformat()


# --- the cases ------------------------------------------------------------------------


@pytest.mark.parametrize("art", ARTS)
async def test_eigentuemer_anzeigename_is_delivered_and_fits(run: Run, art: str) -> None:
    measured_values = measure_owner_display(run)
    with Case(run, "eigentuemer-anzeigename", art) as case:
        for role, (delivered, fits) in measured_values.items():
            case.expect(delivered, f"{role} geliefert={yes(delivered)}")
            case.expect(fits, f"{role} passt={yes(fits)}")
        answer = await window_events(case)
        events = own_events(answer)
        for role, cal in CALENDARS.items():
            shown = str((events.get(role) or {}).get("calendar"))
            kind = (
                "oeffentlich"
                if shown == cal.name
                else ("neutral" if shown == NEUTRAL else "anders")
            )
            case.expect(kind != "anders", f"{role} name={kind}")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_liste_shows_shared_events_by_public_name(run: Run, art: str) -> None:
    with Case(run, "geteilt-liste", art) as case:
        answer = await window_events(case)
        events = own_events(answer)
        case.expect(set(events) == set(CALENDARS), f"termine={len(events)} von {len(CALENDARS)}")
        for role in CALENDARS:
            shown = str((events.get(role) or {}).get("calendar"))
            case.expect(shown == expected_label(run, role), f"{role} kalendername wie erwartet")
        run.event_ids[art] = {role: str(event.get("id")) for role, event in events.items()}
        case.expect("degraded" not in answer, "kein degraded")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_genannt_lists_only_the_named_shared_calendar(run: Run, art: str) -> None:
    label = expected_label(run, "rw")
    key, _ = key_of(run, art, "rw")
    wanted = label if label != NEUTRAL else key
    with Case(run, "geteilt-genannt", art) as case:
        case.note(f"genannt={'name' if wanted == label else 'schluessel'}")
        answer = await window_events(case, calendar=wanted)
        events = own_events(answer)
        case.expect(set(events) == {"rw"}, f"termine={sorted(events)}")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort")


@pytest.mark.parametrize("art", ARTS)
async def test_mehrdeutig_two_calendars_called_gleich_are_refused(run: Run, art: str) -> None:
    owner = run.account(OWNER)
    before = {role: calendar_objects(owner, CALENDARS[role].uri) for role in ("gleich1", "gleich2")}
    start, end = new_event_times(0)
    with Case(run, "mehrdeutig", art) as case:
        if expected_label(run, "gleich1") != "Gleich" or expected_label(run, "gleich2") != "Gleich":
            case.unmeasurable("name-neutral")
        async with measured(case) as clients:
            exc = await refusal(
                run,
                calendar_tools.create_event(
                    clients,
                    summary=f"{P} mehrdeutig {art}",
                    start=start,
                    end=end,
                    calendar="Gleich",
                ),
            )
        text = f"{exc.message} {exc.hint}"
        after = {role: calendar_objects(owner, CALENDARS[role].uri) for role in before}
        if not case.reason:
            case.expect("more than one calendar" in exc.message, "fehler mehrdeutig")
            case.expect(text.count("(key s") == 2, f"schluessel im hinweis={text.count('(key s')}")
        case.expect(not puts(case.seen), "kein PUT")
        case.expect(before == after, f"calendarobjects vorher={before} nachher={after}")
        case.clean(text, "fehlertext")


@pytest.mark.parametrize("art", ARTS)
async def test_anlegen_rw_writes_into_the_shared_calendar_by_key(run: Run, art: str) -> None:
    owner = run.account(OWNER)
    uri = CALENDARS["rw"].uri
    key, _ = key_of(run, art, "rw")
    before = calendar_objects(owner, uri)
    start, end = new_event_times(1 if art == "appapi" else 2)
    with Case(run, "anlegen-rw", art) as case:
        async with measured(case) as clients:
            answer = keep(
                run,
                await calendar_tools.create_event(
                    clients, summary=f"{P} neu {art}", start=start, end=end, calendar=key
                ),
            )
        after = calendar_objects(owner, uri)
        case.expect(puts(case.seen) == [201], f"PUT {puts(case.seen)}")
        case.expect(
            answer.get("calendar") == expected_label(run, "rw"), "calendar ohne eigentuemer"
        )
        case.expect(after == before + 1, f"calendarobjects vorher={before} nachher={after}")
        case.clean(str(answer.get("id")), "id")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort")


@pytest.mark.parametrize("art", ARTS)
async def test_anlegen_ro_into_the_read_only_share_is_refused(run: Run, art: str) -> None:
    owner = run.account(OWNER)
    uri = CALENDARS["ro"].uri
    key, _ = key_of(run, art, "ro")
    before = calendar_objects(owner, uri)
    start, end = new_event_times(3)
    with Case(run, "anlegen-ro", art) as case:
        async with measured(case) as clients:
            exc = await refusal(
                run,
                calendar_tools.create_event(
                    clients, summary=f"{P} ro {art}", start=start, end=end, calendar=key
                ),
            )
        after = calendar_objects(owner, uri)
        case.note(f"PUT {puts(case.seen)}")
        case.expect(not any(200 <= status < 300 for status in puts(case.seen)), "kein PUT 2xx")
        case.expect(before == after, f"calendarobjects vorher={before} nachher={after}")
        case.clean(f"{exc.message} {exc.hint}", "fehlertext")


@pytest.mark.parametrize("art", ARTS)
async def test_fetch_geteilt_reads_key_and_old_ids_without_the_owner(run: Run, art: str) -> None:
    key, object_name = key_of(run, art, "rw")
    key_id = run.event_ids[art]["rw"]
    # The old form of an event id, built in memory from the discovery of the harness only.
    old_id = ids.encode_event(shared_uri(run, "rw"), object_name)
    with Case(run, "fetch-geteilt", art) as case:
        async with measured(case) as clients:
            answer = keep(run, await chatgpt_tools.fetch(clients, key_id))
        case.expect(answer.get("id") == key_id, "fetch schluessel-id: id gleich")
        case.expect(answer.get("title") == SUMMARIES["rw"], "fetch schluessel-id: termin")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort schluessel-id")
        async with measured(case) as clients:
            old = keep(run, await chatgpt_tools.fetch(clients, old_id))
        case.expect(old.get("id") == key_id, "fetch alte id: antwort mit schluessel-id")
        case.expect(key.startswith("s") and len(key) == 17, "schluessel s+16")
        case.clean(json.dumps(old, ensure_ascii=False), "antwort alte id")


def _link_form(url: str) -> tuple[str, bool]:
    """The route of a link without its value, and whether the value spans a ``/``."""
    path = urlsplit(url).path
    index = path.find("/edit/")
    if index < 0:
        return "andere", False
    value = path[index + len("/edit/") :]
    return f"{path[:index]}/edit/<wert>", "/" in value.strip("/")


def raw_provider_links(run: Run) -> list[str]:
    """The ``resourceUrl`` of every hit of the calendar provider, read with the app password."""
    response = run.harness[RECEIVER].request(
        "GET",
        f"{run.env['base_url']}/ocs/v2.php/search/providers/calendar/search",
        params={"term": P},
        headers=OCS_HEADERS,
    )
    if response.status_code != 200:
        return []
    entries = (response.json().get("ocs") or {}).get("data", {}).get("entries") or []
    return [str(entry.get("resourceUrl") or "") for entry in entries if isinstance(entry, dict)]


@pytest.mark.parametrize("art", ARTS)
async def test_suche_geteilt_gives_calendar_hits_no_owner(run: Run, art: str) -> None:
    links = raw_provider_links(run)
    base = run.env["base_url"]
    with Case(run, "suche-geteilt", art) as case:
        for link in links:
            absolute = provider_map.absolute_url(base, link) or link
            form, slash = _link_form(absolute)
            neutral = provider_map.public_link(base, absolute, "calendar") != absolute
            record(
                f"LINK roh_marke={yes(bool(leaks(absolute, run.marks)))} form={form} "
                f"wert_mit_schraegstrich={yes(slash)} neutralisiert={yes(neutral)}"
            )
        async with measured(case) as clients:
            unified = keep(run, await search_tools.unified_search(clients, query=P))
        async with measured(case) as clients:
            hits = keep(run, await chatgpt_tools.search(clients, query=P))
        calendar_hits = [
            hit
            for hit in unified.get("results") or []
            if isinstance(hit, dict) and hit.get("provider") == "calendar"
        ]
        case.note(f"roh={len(links)} unified-kalender={len(calendar_hits)} chatgpt={len(hits)}")
        if not links:
            case.unmeasurable("provider-ohne-treffer")
        else:
            case.expect(bool(calendar_hits), "unified_search zeigt kalendertreffer")
        case.clean(json.dumps(unified, ensure_ascii=False), "unified_search")
        case.clean(json.dumps(hits, ensure_ascii=False), "search")


@pytest.mark.parametrize("art", ARTS)
async def test_kontext_geteilt_bundles_no_owner(run: Run, art: str) -> None:
    with Case(run, "kontext-geteilt", art) as case:
        async with measured(case) as clients:
            answer = keep(run, await context_tools.prepare_context(clients, query=P))
        events = own_events(answer)
        case.expect(set(events) == set(CALENDARS), f"terminbein termine={len(events)}")
        for role, event in events.items():
            case.expect(event.get("calendar") == expected_label(run, role), f"{role} name")
        case.note(f"suchbein treffer={len(answer.get('results') or [])}")
        case.clean(json.dumps(answer.get("events"), ensure_ascii=False), "terminbein")
        case.clean(json.dumps(answer.get("results"), ensure_ascii=False), "suchbein")
        case.clean(json.dumps(answer, ensure_ascii=False), "antwort")


FREMDNAME = "fremdname"


async def test_fremdname_no_answer_of_the_run_names_the_owner(run: Run) -> None:
    """Every answer and refusal of both kinds of access, through the scanner (runs last)."""
    found = [text for text in run.answers if leaks(text, run.marks)]
    record(
        f"KALENDER {FREMDNAME} nc={run.version} art=beide status=keine "
        f"ergebnis={'ok' if not found else 'befund'} | antworten={len(run.answers)} "
        f"mit-konto-id-oder-uri={len(found)}"
    )
    assert run.answers, "the run kept no answer"
    assert not found, f"{len(found)} answers name the owner"

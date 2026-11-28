"""Live proof of ``contacts_create`` under AppAPI impersonation and with an app password (36-07).

The question: does ``contacts_create`` keep every promise of phase 36 against a real Nextcloud
(CONT-06), in both kinds of access the connector has? Every measured call runs twice: once
with ``mode="appapi"`` (``APP_SECRET`` is the only credential, the user id travels inside the
AppAPI header) and once with an app password of the account (``art=apppw``). The run makes
its own accounts, so no book and no card of an existing account is ever touched.

Every case writes exactly one line::

    KONTAKT <case> nc=<version> art=<appapi|apppw> status=<calls> ergebnis=<ok|befund> | <marks>

``status`` lists every answer the measured client received as ``METHOD:status``; a request
outside the address book home of the acting account carries its area in front
(``addressbooks.PUT:404``). The hook stores the method, the path below the home and the
status, nothing else. A case records its line first and asserts afterwards. The marks are
yes/no values, counts and roles, never a password, never a contact value and never the URI of
a shared book (it carries the account id of its owner).

Each statement "nothing was written" is checked with a pattern the implementation does not
use (R9 of 36-RULES.md): the rows of the table ``cards`` read by PHP in the container (per
book, per UID and the ETag with a sha256 of ``carddata``), and the raw card read with the app
password of its owner and taken apart by a line reader of this module, never by vobject and
never by ``contacts_search`` alone. Direct writes of the harness (the second PUT, the taken
UID, the system book, the read only share, the path of another account) send a card this
module builds by hand, with the credential of the kind of access under test and never through
a write function of the product.

The cases, by name: ``anlegen-eigen``, ``suche-findet``, ``zweites-put``, ``uid-belegt``,
``system-genannt``, ``system-direkt``, ``geteilt-lesend-genannt``, ``geteilt-lesend-direkt``,
``geteilt-schreibend-ohne-nennung``, ``geteilt-schreibend-genannt``, ``selbst-geteilt``,
``zwei-konten``, ``ohne-buch``, ``eingabe-abgelehnt``, ``audit`` and ``suche-geteilt``
(contacts_search names the shared books of b without their owner, T-36-F-02).

The accounts of the run (``p36live<stamp><role>``): ``a`` owns ``contacts`` and a second
private book and sees two books of ``b``, one shared read only and one shared with write
access; ``s`` owns only ``contacts`` and shares it with ``b`` (ENTSCHEID q-36-01,
``selbst_geteilt=nur-nennung``); ``n`` owns no book and sees the writable book of ``b``;
``o`` is created with ``occ`` and never used before its case. Every book, card and share of
the run carries the head ``p36live-<stamp>`` or lives in one of these accounts, and the
module teardown removes all of it: cards through the harness, shares withdrawn, books
deleted, the five accounts deleted with ``occ user:delete``. ``BASELINE`` lines per account
(``addressbooks``, ``cards``, address book rows of ``dav_shares``) before and after must be
equal, for the two test accounts of the environment as well, which the run never writes to.

Run it against the Nextcloud 34 route (``compose.exapp.yml``, default names of
``topology.py``)::

    set -a && . ./.env.exapp && set +a
    PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_contacts_create_live.py \\
        -m integration -s -q -p no:xdist

and against Nextcloud 35 (``compose.nc35.yml``, containers started, never bootstrapped)::

    set -a && . <main checkout>/.env.nc35 && set +a
    export NC_MCP_E2E_COMPOSE_FILE=compose.nc35.yml NC_MCP_E2E_PROJECT=nc-mcp-nc35 \\
        NC_MCP_E2E_NEXTCLOUD=nc35-nc NC_MCP_E2E_HARP=nc35-harp NC_MCP_E2E_CADDY=nc35-caddy \\
        NC_MCP_E2E_CONTAINERS=nc35-nc,nc_app_mcp_connector,nc35-harp,nc35-caddy,nc35-greenmail
    PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_contacts_create_live.py \\
        -m integration -s -q -p no:xdist

The env files are only ever loaded with ``set -a``, never read or quoted. Without that
environment the module skips; with ``NC_MCP_REQUIRE_LIVE=1`` it fails instead, which is how
the CI steps run it.

Plan 36.1-06 adds the measuring case ``eigentuemer-anzeigename`` before the last scan: it
reads ``owner-displayname`` of both shared books of b in the home of a (line ``OWNERDISPLAY
familie=adressbuch``) and puts ``contacts_search`` and the candidate list of
``contacts_create`` through a scanner that also decodes percent and base64. With
``NC_MCP_CONTACTS_OWNER_DISPLAY`` (for the live run ``Bärbel) (Probe :)``) b carries that
display name for the whole module and gets the old one back in the teardown (line
``ANZEIGENAME``). It is set right after the accounts, before any book or share exists: set
after the shares, NC 34 still listed the read-only share with the account id of b in its
name (gap of 36.1-07, 28.11.2026).
"""

import base64
import json
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import uuid
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

import canary_world as cw
import httpx
import pytest
import topology
from lxml import etree
from mcp.server.mcpserver.exceptions import ToolError as McpToolError
from starlette.requests import Request

from mcp_connector import deps
from mcp_connector.audit import AUDIT_STATE_ATTR
from mcp_connector.audit.record import Recorder
from mcp_connector.audit.store import AuditStore
from mcp_connector.config import normalize_base_url
from mcp_connector.errors import REASON_GUARD_TRIPPED, ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import carddav
from mcp_connector.nextcloud.clients import xml as dav_xml
from mcp_connector.nextcloud.credentials import MODE_APPAPI, Credentials
from mcp_connector.oauth.verifier import OAUTH_STATE_ATTR, OAuthIdentity
from mcp_connector.server import reg_contacts
from mcp_connector.tools import contacts as contacts_tools

pytestmark = [pytest.mark.integration, pytest.mark.anyio]

STAMP = uuid.uuid4().hex[:8]
#: Every book, card and name of this run carries this head.
P = f"p36live-{STAMP}"
#: The accounts of the run: ``<head><role>``, lower case letters and digits only.
ACCOUNT_HEAD = f"p36live{STAMP}"
ARTS = ("appapi", "apppw")
ROLES = ("a", "b", "s", "n", "o")
REQUIRED = {
    "base_url": "NC_MCP_URL",
    "app_id": "APP_ID",
    "app_secret": "APP_SECRET",
    "app_version": "APP_VERSION",
}
#: The books of the run besides the two ``contacts`` made with occ: (owner, uri = name).
PRIVATE_BOOK = f"{P}-a-privat"
READ_BOOK = f"{P}-ro"
WRITE_BOOK = f"{P}-rw"
OWN_DEFAULT = contacts_tools.DEFAULT_ADDRESSBOOK_URI
SYSTEM_URI = "z-server-generated--system"
SYSTEM_PRINCIPAL = "principals/system/system"
SYSTEM_BOOK = "system"
VCARD_TYPE = "text/vcard; charset=utf-8"
ACCEPT_V4 = "text/vcard; version=4.0"
SHARE_NS = "http://owncloud.org/ns"
_PHP_BOOT = "<?php\nrequire_once '/var/www/html/lib/base.php';\n"

#: The baseline of one principal: address books, cards in them, address book share rows.
PHP_BASELINE = (
    _PHP_BOOT
    + r"""
use OCP\DB\QueryBuilder\IQueryBuilder;
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$principal = 'principals/users/' . $argv[1];
$qb = $db->getQueryBuilder();
$qb->select('id')->from('addressbooks')
    ->where($qb->expr()->eq('principaluri', $qb->createNamedParameter($principal)));
$ids = array_map('intval', $qb->executeQuery()->fetchAll(\PDO::FETCH_COLUMN));
$cards = 0;
$sharedOut = 0;
if (count($ids) > 0) {
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('cards')
        ->where($qb->expr()->in(
            'addressbookid', $qb->createNamedParameter($ids, IQueryBuilder::PARAM_INT_ARRAY)
        ));
    $cards = (int)$qb->executeQuery()->fetchOne();
    $qb = $db->getQueryBuilder();
    $qb->select($qb->func()->count('*', 'n'))->from('dav_shares')
        ->where($qb->expr()->in(
            'resourceid', $qb->createNamedParameter($ids, IQueryBuilder::PARAM_INT_ARRAY)
        ))
        ->andWhere($qb->expr()->eq('type', $qb->createNamedParameter('addressbook')));
    $sharedOut = (int)$qb->executeQuery()->fetchOne();
}
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('dav_shares')
    ->where($qb->expr()->eq('principaluri', $qb->createNamedParameter($principal)))
    ->andWhere($qb->expr()->eq('type', $qb->createNamedParameter('addressbook')));
$sharedIn = (int)$qb->executeQuery()->fetchOne();
echo count($ids), ' ', $cards, ' ', $sharedIn + $sharedOut, "\n";
"""
)

#: Cards of one book of one principal (full principal URI, book URI).
PHP_BOOK_CARDS = (
    _PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('cards', 'c')
    ->join('c', 'addressbooks', 'a', $qb->expr()->eq('c.addressbookid', 'a.id'))
    ->where($qb->expr()->eq('a.principaluri', $qb->createNamedParameter($argv[1])))
    ->andWhere($qb->expr()->eq('a.uri', $qb->createNamedParameter($argv[2])));
echo $qb->executeQuery()->fetchOne(), "\n";
"""
)

#: One card row: its ETag and a sha256 of ``carddata``, or ``fehlt``.
PHP_CARD_ROW = (
    _PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$qb = $db->getQueryBuilder();
$qb->select('c.etag', 'c.carddata')->from('cards', 'c')
    ->join('c', 'addressbooks', 'a', $qb->expr()->eq('c.addressbookid', 'a.id'))
    ->where($qb->expr()->eq('a.principaluri', $qb->createNamedParameter($argv[1])))
    ->andWhere($qb->expr()->eq('a.uri', $qb->createNamedParameter($argv[2])))
    ->andWhere($qb->expr()->eq('c.uri', $qb->createNamedParameter($argv[3])));
$row = $qb->executeQuery()->fetch();
if ($row === false) {
    echo "fehlt\n";
} else {
    $data = $row['carddata'];
    if (is_resource($data)) {
        $data = stream_get_contents($data);
    }
    echo $row['etag'], ' ', hash('sha256', (string)$data), "\n";
}
"""
)

#: Rows of ``cards`` with one UID, across every book of the instance.
PHP_UID_ROWS = (
    _PHP_BOOT
    + r"""
$db = \OCP\Server::get(\OCP\IDBConnection::class);
$qb = $db->getQueryBuilder();
$qb->select($qb->func()->count('*', 'n'))->from('cards')
    ->where($qb->expr()->eq('uid', $qb->createNamedParameter($argv[1])));
echo $qb->executeQuery()->fetchOne(), "\n";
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


def told(exc: ToolError) -> str:
    return f"{type(exc).__name__} reason={exc.reason}"


def calls(seen: list[Seen]) -> str:
    return ",".join(f"{method}:{status}" for method, _, status in seen) or "keine"


def puts(seen: list[Seen]) -> list[tuple[str, int]]:
    """``(path below the home, status)`` of every PUT the measured client sent."""
    return [(below, status) for method, below, status in seen if method.endswith("PUT")]


def yes(value: bool) -> str:
    return "ja" if value else "nein"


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


def principal_of(account: str) -> str:
    return f"principals/users/{account}"


def book_cards(principal: str, uri: str) -> int:
    value = php(PHP_BOOK_CARDS, principal, uri)
    assert value.isdigit(), f"no card count for a book: {value[:120]}"
    return int(value)


def card_row(principal: str, uri: str, name: str) -> str:
    return php(PHP_CARD_ROW, principal, uri, name)


def uid_rows(uid: str) -> int:
    value = php(PHP_UID_ROWS, uid)
    assert value.isdigit(), f"no row count for a uid: {value[:120]}"
    return int(value)


def baseline_of(account: str) -> str:
    raw = php(PHP_BASELINE, account).split()
    assert len(raw) == 3, f"the baseline of {account} could not be read: {raw}"
    assert all(part.isdigit() for part in raw), f"the baseline of {account} is not numeric: {raw}"
    return f"addressbooks={raw[0]} cards={raw[1]} shares={raw[2]}"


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


# --- vCards of the harness and their reader -------------------------------------------


def _escaped(value: str) -> str:
    return value.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")


def harness_card(uid: str, full_name: str) -> bytes:
    """A minimal vCard 4.0 built by hand, never with vobject or ``carddav.build_vcard``."""
    lines = [
        "BEGIN:VCARD",
        "VERSION:4.0",
        "PRODID:-//nc-mcp-connector//harness 36//EN",
        f"UID:{uid}",
        f"FN:{_escaped(full_name)}",
        "END:VCARD",
    ]
    return ("\r\n".join(lines) + "\r\n").encode("utf-8")


def _components(value: str) -> list[str]:
    """A vCard value split at unescaped ``;`` and unescaped (RFC 6350 section 3.4)."""
    parts: list[str] = [""]
    chars = iter(value)
    for char in chars:
        if char == "\\":
            following = next(chars, "")
            parts[-1] += "\n" if following in ("n", "N") else following
        elif char == ";":
            parts.append("")
        else:
            parts[-1] += char
    return parts


def card_props(text: str) -> dict[str, list[str]]:
    """``NAME -> raw values`` of one vCard, unfolded (RFC 6350 section 3.2), no vobject."""
    unfolded = re.sub(r"\r?\n[ \t]", "", text)
    props: dict[str, list[str]] = {}
    for line in unfolded.splitlines():
        head, colon, value = line.partition(":")
        if not colon:
            continue
        name = head.split(";", 1)[0].split(".")[-1].upper()
        props.setdefault(name, []).append(value)
    return props


def text_of(props: dict[str, list[str]], name: str) -> list[str]:
    """Every value of a text property, unescaped as one piece (``;`` is no separator there)."""
    return [";".join(_components(value)) for value in props.get(name, [])]


# --- the run --------------------------------------------------------------------------


@dataclass
class Written:
    """The card of ``anlegen-eigen`` in one kind of access, the reference of later cases."""

    uid: str
    full_name: str
    row: str


@dataclass
class Run:
    """The accounts, the harnesses, the cards of the run and every answer it received."""

    env: dict[str, str] = field(repr=False)
    version: str
    harness: dict[str, cw.Harness] = field(default_factory=dict, repr=False)
    app_passwords: dict[str, str] = field(default_factory=dict, repr=False)
    accounts: list[str] = field(default_factory=list)
    #: (owner role, book uri, card name) of every card that came into being.
    cards: list[tuple[str, str, str]] = field(default_factory=list)
    #: (owner role, book uri, sharee account) of every share set.
    shares: list[tuple[str, str, str]] = field(default_factory=list)
    #: (owner role, book uri) of every book the harness made.
    books: list[tuple[str, str]] = field(default_factory=list)
    uids: set[str] = field(default_factory=set)
    written: dict[str, Written] = field(default_factory=dict)
    answers: list[str] = field(default_factory=list)
    #: The display name of b before the run, and the way that set the wanted one (or "").
    display_before: str = ""
    display_way: str = ""

    def account(self, role: str) -> str:
        return f"{ACCOUNT_HEAD}{role}"

    def home(self, role: str) -> str:
        return f"{self.env['base_url']}{carddav.DAV_ADDRESSBOOKS_PREFIX}{self.account(role)}/"

    def book_url(self, role: str, uri: str) -> str:
        return f"{self.home(role)}{quote(uri, safe='')}/"

    def card_url(self, role: str, uri: str, name: str) -> str:
        return f"{self.book_url(role, uri)}{quote(name, safe='')}"


def _environment() -> dict[str, str]:
    values = {key: (os.environ.get(name) or "").strip() for key, name in REQUIRED.items()}
    missing = sorted(REQUIRED[key] for key, value in values.items() if not value)
    if missing:
        cw.skip_or_fail(f"no ExApp topology configured (missing: {', '.join(missing)})")
    values["aa_version"] = (os.environ.get("AA_VERSION") or "").strip()
    values["base_url"] = normalize_base_url(values["base_url"])
    return values


def mkcol_body(name: str) -> bytes:
    """An extended MKCOL for an address book with a display name, as the Contacts app does."""
    root = etree.Element(f"{{{dav_xml.DAV}}}mkcol", nsmap={"d": dav_xml.DAV, "card": dav_xml.CARD})
    prop = etree.SubElement(
        etree.SubElement(root, f"{{{dav_xml.DAV}}}set"), f"{{{dav_xml.DAV}}}prop"
    )
    kind = etree.SubElement(prop, f"{{{dav_xml.DAV}}}resourcetype")
    etree.SubElement(kind, f"{{{dav_xml.DAV}}}collection")
    etree.SubElement(kind, f"{{{dav_xml.CARD}}}addressbook")
    etree.SubElement(prop, f"{{{dav_xml.DAV}}}displayname").text = name
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def share_body(account: str, *, writable: bool, remove: bool = False) -> bytes:
    """The share document of the sharing plugin, as ``test_tasks_live.share_body``."""
    root = etree.Element(f"{{{SHARE_NS}}}share", nsmap={"d": dav_xml.DAV, "o": SHARE_NS})
    entry = etree.SubElement(root, f"{{{SHARE_NS}}}{'remove' if remove else 'set'}")
    etree.SubElement(entry, f"{{{dav_xml.DAV}}}href").text = f"principal:principals/users/{account}"
    if writable and not remove:
        etree.SubElement(entry, f"{{{SHARE_NS}}}read-write")
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


_BOOKS_PROPFIND = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:"><d:prop><d:displayname/>'
    b"<d:resourcetype/></d:prop></d:propfind>"
)


def home_books(run: Run, role: str) -> dict[str, str]:
    """``uri -> display name`` of every address book in the home of ``role``, own parser."""
    response = run.harness[role].request(
        "PROPFIND",
        run.home(role),
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=_BOOKS_PROPFIND,
    )
    assert response.status_code == 207, f"PROPFIND home of {role}: {response.status_code}"
    found: dict[str, str] = {}
    for entry in etree.fromstring(response.content).iter("{DAV:}response"):
        if entry.find(f".//{{{dav_xml.CARD}}}addressbook") is None:
            continue
        href = unquote(entry.findtext("{DAV:}href") or "").rstrip("/")
        uri = href.rsplit("/", 1)[-1]
        found[uri] = (entry.findtext(".//{DAV:}displayname") or "").strip()
    return found


def shared_uri(run: Run, role: str, book: str) -> str:
    """The URI under which ``role`` sees a book of ``b``; never written into a line."""
    matches = [uri for uri in home_books(run, role) if uri.startswith(f"{book}_shared_by_")]
    assert len(matches) == 1, f"{role} sees {len(matches)} shares of one book"
    return matches[0]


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


def _owner_display(run: Run) -> None:
    """b gets the wanted display name before any book or share exists (plan 36.1-07)."""
    wanted = (os.environ.get(ENV_OWNER_DISPLAY_361) or "").strip()
    if not wanted:
        return
    run.display_before = display_name_361(run.account("b"))
    run.display_way = set_display_361(run, wanted)
    record(
        f"ANZEIGENAME eigentuemer gesetzt={yes(bool(run.display_way))} "
        f"weg={run.display_way or '-'} vor_freigaben=ja"
    )
    assert run.display_way, "the display name of b could not be set"


def _build(run: Run) -> None:
    """Books and shares, all through occ and the harness, after the display name of b."""
    for role in ("a", "s"):
        cw.occ("dav:create-addressbook", run.account(role), OWN_DEFAULT)
        record(f"SETUP buch rolle={role} uri={OWN_DEFAULT} weg=occ")
    for role, uri in (("a", PRIVATE_BOOK), ("b", READ_BOOK), ("b", WRITE_BOOK)):
        response = run.harness[role].request(
            "MKCOL",
            run.book_url(role, uri),
            headers={"Content-Type": "application/xml; charset=utf-8"},
            content=mkcol_body(uri),
        )
        record(f"SETUP buch rolle={role} name={uri} weg=mkcol status={response.status_code}")
        assert response.status_code == 201, f"MKCOL {uri}: {response.status_code}"
        run.books.append((role, uri))
    for owner, uri, sharee, writable in (
        ("b", READ_BOOK, "a", False),
        ("b", WRITE_BOOK, "a", True),
        ("b", WRITE_BOOK, "n", True),
        ("s", OWN_DEFAULT, "b", False),
    ):
        response = run.harness[owner].request(
            "POST",
            run.book_url(owner, uri),
            headers={"Content-Type": "application/xml; charset=utf-8"},
            content=share_body(run.account(sharee), writable=writable),
        )
        record(
            f"SETUP freigabe besitzer={owner} an={sharee} schreibend={yes(writable)} "
            f"status={response.status_code}"
        )
        assert response.status_code < 300, f"share by {owner}: {response.status_code}"
        run.shares.append((owner, uri, run.account(sharee)))
    seen = home_books(run, "a")
    kinds = {
        "eigen": OWN_DEFAULT in seen,
        "privat": PRIVATE_BOOK in seen,
        "geteilt-lesend": any(uri.startswith(f"{READ_BOOK}_shared_by_") for uri in seen),
        "geteilt-schreibend": any(uri.startswith(f"{WRITE_BOOK}_shared_by_") for uri in seen),
        "system": SYSTEM_URI in seen,
    }
    record("SETUP buecher-a " + " ".join(f"{kind}={yes(v)}" for kind, v in kinds.items()))
    for kind in ("eigen", "privat", "geteilt-lesend", "geteilt-schreibend"):
        assert kinds[kind], f"account a does not see its {kind} book"


def _teardown(run: Run) -> list[str]:
    """Remove everything of this run through the harness, never through the connector."""
    lines: list[str] = []
    removed = 0
    for role, uri, name in run.cards:
        url = run.card_url(role, uri, name)
        status = run.harness[role].request("DELETE", url).status_code
        left = run.harness[role].request("GET", url).status_code
        removed += 1 if left == 404 else 0
        lines.append(f"RUECKBAU karte rolle={role} delete={status} danach={left}")
    withdrawn = 0
    for owner, uri, sharee in run.shares:
        response = run.harness[owner].request(
            "POST",
            run.book_url(owner, uri),
            headers={"Content-Type": "application/xml; charset=utf-8"},
            content=share_body(sharee, writable=False, remove=True),
        )
        withdrawn += 1 if response.status_code < 300 else 0
        lines.append(f"RUECKBAU freigabe besitzer={owner} status={response.status_code}")
    for role, uri in run.books:
        status = run.harness[role].request("DELETE", run.book_url(role, uri)).status_code
        lines.append(f"RUECKBAU buch rolle={role} name={uri} delete={status}")
    for harness in run.harness.values():
        harness.close()
    deleted = 0
    for account in run.accounts:
        out = cw.occ("user:delete", account, check_status=False)
        deleted += 1 if "deleted" in out.lower() else 0
    rest = sum(uid_rows(uid) for uid in sorted(run.uids))
    lines.append(f"AUFRAEUMEN karten={removed} freigaben={withdrawn} konten={deleted} rest={rest}")
    return lines


@pytest.fixture(scope="module")
def run() -> Iterator[Run]:
    env = _environment()
    live = cw.live_env()
    status = json.loads(cw.occ("status", "--output=json"))
    state = Run(env=env, version=str(status["version"]))
    record(f"LAUF kontakte36 stempel={STAMP} kopf={P} container={topology.NC_CONTAINER}")
    record(f"VERSION nc={state.version} versionstring={status['versionstring']} (occ status)")
    existing = [live.user, *([live.user2] if live.user2 else [])]
    watched = [*existing, *(state.account(role) for role in ROLES)]
    before = {account: baseline_of(account) for account in watched}
    for account, value in before.items():
        record(f"BASELINE nc{state.version} konto={account} {value} phase=vorher")
    lines: list[str] = []
    back = True
    try:
        _accounts(state)
        _owner_display(state)
        _build(state)
        yield state
    finally:
        try:
            if state.display_way:
                back = bool(set_display_361(state, state.display_before))
                same = display_name_361(state.account("b")) == state.display_before
                back = back and same
                record(
                    f"ANZEIGENAME eigentuemer gesetzt=ja zurueck={yes(back)} "
                    f"gleich_vorher={yes(same)} weg={state.display_way}"
                )
            lines = _teardown(state)
        finally:
            for line in lines:
                record(line)
    assert back, "the display name of b is not back"
    after = {account: baseline_of(account) for account in watched}
    for account, value in after.items():
        same = yes(before[account] == value)
        record(f"BASELINE nc{state.version} konto={account} {value} phase=nachher gleich={same}")
    assert before == after, f"baseline differs: {before} / {after}"
    assert lines, "no teardown line"
    assert lines[-1].endswith("rest=0"), lines[-1]
    assert f"konten={len(state.accounts)}" in lines[-1], lines[-1]


class Case:
    """One protocol line: collects the calls and the marks, records, then asserts."""

    def __init__(self, run: Run, label: str, art: str, role: str = "a") -> None:
        self.run = run
        self.label = label
        self.art = art
        self.role = role
        self.seen: list[Seen] = []
        self.notes: list[str] = [f"rolle={role}"]
        self.ok = True

    def expect(self, ok: bool, note: str) -> None:
        self.notes.append(note if ok else f"DEVIATION {note}")
        self.ok = self.ok and ok

    def note(self, note: str) -> None:
        self.notes.append(note)

    def __enter__(self) -> "Case":
        return self

    def __exit__(self, kind: object, exc: BaseException | None, trace: object) -> None:
        if exc is not None:
            self.expect(False, f"{type(exc).__name__}: {str(exc)[:300]}")
        verdict = "ok" if self.ok else "befund"
        record(
            f"KONTAKT {self.label} nc={self.run.version} art={self.art} "
            f"status={calls(self.seen)} ergebnis={verdict} | {'; '.join(self.notes)}"
        )
        if exc is None:
            assert self.ok, f"{self.label} {self.art}: {'; '.join(self.notes)}"


def credentials(run: Run, art: str, role: str) -> Credentials:
    """The credential of one kind of access: ``APP_SECRET`` or the app password of ``role``."""
    if art == "appapi":
        return Credentials(
            base_url=run.env["base_url"],
            user=run.account(role),
            secret=run.env["app_secret"],
            mode=MODE_APPAPI,
            app_id=run.env["app_id"],
            app_version=run.env["app_version"],
            aa_version=run.env["aa_version"],
        )
    return Credentials(
        base_url=run.env["base_url"], user=run.account(role), secret=run.app_passwords[role]
    )


def measured_clients(run: Run, art: str, role: str, seen: list[Seen]) -> NcClients:
    """The clients of one measured call; the hook notes method, path below home, status."""
    prefix = f"{carddav.DAV_ADDRESSBOOKS_PREFIX}{run.account(role)}"

    async def hook(response: httpx.Response) -> None:
        path = unquote(response.request.url.path)
        method = response.request.method
        if prefix in path:
            below = path.split(prefix, 1)[1] or "/"
        else:
            _, found, rest = path.partition("/remote.php/dav/")
            method, below = f"{rest.split('/', 1)[0] if found else 'ocs'}.{method}", path
        seen.append((method, below, response.status_code))

    return NcClients(
        client=httpx.AsyncClient(
            follow_redirects=False, timeout=30.0, event_hooks={"response": [hook]}
        ),
        creds=credentials(run, art, role),
    )


@asynccontextmanager
async def measured(case: Case, role: str | None = None) -> AsyncIterator[NcClients]:
    clients = measured_clients(case.run, case.art, role or case.role, case.seen)
    async with clients.client:
        yield clients


def keep(run: Run, answer: dict[str, Any]) -> dict[str, Any]:
    run.answers.append(json.dumps(answer, ensure_ascii=False))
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


async def direct_put(case: Case, role: str, url: str, body: bytes) -> int:
    """One PUT of the harness with the credential of the kind of access under test."""
    async with measured(case, role) as clients:
        response = await clients.client.request(
            "PUT",
            url,
            content=body,
            headers={"If-None-Match": "*", "Content-Type": VCARD_TYPE},
            auth=clients.creds.auth(),
        )
    return response.status_code


def raw_card(run: Run, role: str, uri: str, name: str) -> tuple[int, str]:
    """The stored card read with the app password of its owner, as vCard 4.0."""
    response = run.harness[role].request(
        "GET", run.card_url(role, uri, name), headers={"Accept": ACCEPT_V4}
    )
    return response.status_code, response.text


def values_for(art: str) -> dict[str, Any]:
    """Umlauts, sharp s and the three vCard separators, all of them test values."""
    return {
        "full_name": f"{P}-{art} Jürgen Groß-Weiß; Teil, Rest\\Ende",
        "emails": [f"{art}.{STAMP}@example.invalid"],
        "phones": ["+49 40 123456"],
        "organization": "Öko; Abteilung, Süd\\Nord",
    }


def label_of(run: Run, role: str, uri: str) -> str:
    """The name a book is shown under: its display name, else its URI."""
    return home_books(run, role).get(uri) or uri


def written_of(run: Run, art: str) -> Written:
    written = run.written.get(art)
    if written is None:
        pytest.fail(f"anlegen-eigen did not leave a card for art={art}", pytrace=False)
    return written


def names_b(run: Run, text: str) -> bool:
    return run.account("b").casefold() in text.casefold() or "_shared_by_" in text


# --- the cases ------------------------------------------------------------------------


@pytest.mark.parametrize("art", ARTS)
async def test_anlegen_eigen_writes_the_card_into_contacts_as_sent(run: Run, art: str) -> None:
    values = values_for(art)
    principal = principal_of(run.account("a"))
    before = book_cards(principal, OWN_DEFAULT)
    expected_label = label_of(run, "a", OWN_DEFAULT)
    with Case(run, "anlegen-eigen", art) as case:
        async with measured(case) as clients:
            answer = keep(run, await contacts_tools.create(clients, **values))
        uid = str(answer.get("uid") or "")
        name = f"{uid}.vcf"
        if uid:
            run.cards.append(("a", OWN_DEFAULT, name))
        after = book_cards(principal, OWN_DEFAULT)
        status, text = raw_card(run, "a", OWN_DEFAULT, name)
        props = card_props(text)
        org = [_components(value) for value in props.get("ORG", [])]
        row = card_row(principal, OWN_DEFAULT, name)
        case.expect(puts(case.seen) == [(f"/{OWN_DEFAULT}/{name}", 201)], "ein PUT 201 in contacts")
        case.expect(answer.get("created") is True, f"created={answer.get('created')}")
        case.expect(answer.get("confirmed") is True, f"confirmed={answer.get('confirmed')}")
        case.expect(answer.get("addressbook") == expected_label, "addressbook=Anzeigename")
        case.expect(
            all(answer.get(key) == value for key, value in values.items()),
            "antwort gleich gesendet",
        )
        case.expect(after == before + 1, f"cards contacts vorher={before} nachher={after}")
        case.expect(status == 200, f"rohlesen status={status}")
        case.expect(text_of(props, "FN") == [values["full_name"]], "FN gleich (eigener leser)")
        case.expect(text_of(props, "EMAIL") == values["emails"], "EMAIL gleich")
        case.expect(text_of(props, "TEL") == values["phones"], "TEL gleich")
        case.expect(org == [[values["organization"]]], "ORG eine komponente gleich")
        case.expect(text_of(props, "UID") == [uid], "UID gleich dateiname")
        case.expect(row != "fehlt", f"zeile in cards {'da' if row != 'fehlt' else 'fehlt'}")
        if case.ok:
            run.written[art] = Written(uid=uid, full_name=values["full_name"], row=row)


@pytest.mark.parametrize("art", ARTS)
async def test_suche_findet_the_new_card_in_the_same_run(run: Run, art: str) -> None:
    written = written_of(run, art)
    with Case(run, "suche-findet", art) as case:
        async with measured(case) as clients:
            answer = keep(run, await contacts_tools.search(clients, f"{P}-{art}"))
        hits = [hit for hit in answer.get("contacts") or [] if isinstance(hit, dict)]
        case.expect([hit.get("uid") for hit in hits] == [written.uid], f"treffer={len(hits)}")
        case.expect(
            bool(hits) and hits[0].get("full_name") == written.full_name, "full_name gleich"
        )
        case.expect(not any(method.endswith("PUT") for method, _, _ in case.seen), "kein PUT")


@pytest.mark.parametrize("art", ARTS)
async def test_zweites_put_on_the_same_address_is_412_and_the_card_stays(
    run: Run, art: str
) -> None:
    written = written_of(run, art)
    principal = principal_of(run.account("a"))
    name = f"{written.uid}.vcf"
    _, text_before = raw_card(run, "a", OWN_DEFAULT, name)
    with Case(run, "zweites-put", art) as case:
        url = run.card_url("a", OWN_DEFAULT, name)
        status = await direct_put(case, "a", url, harness_card(str(uuid.uuid4()), f"{P}-zweit"))
        _, text_after = raw_card(run, "a", OWN_DEFAULT, name)
        row = card_row(principal, OWN_DEFAULT, name)
        case.expect(status == 412, f"PUT If-None-Match status={status}")
        case.expect(row == written.row, "etag und sha256(carddata) unveraendert")
        case.expect(text_after == text_before, "rohlesen unveraendert")


@pytest.mark.parametrize("art", ARTS)
async def test_uid_belegt_a_second_name_with_the_same_uid_is_refused(run: Run, art: str) -> None:
    written = written_of(run, art)
    principal = principal_of(run.account("a"))
    other = f"{uuid.uuid4()}.vcf"
    with Case(run, "uid-belegt", art) as case:
        url = run.card_url("a", OWN_DEFAULT, other)
        status = await direct_put(case, "a", url, harness_card(written.uid, f"{P}-uid"))
        if 200 <= status < 300:
            run.cards.append(("a", OWN_DEFAULT, other))
        probe, _ = raw_card(run, "a", OWN_DEFAULT, other)
        rows = uid_rows(written.uid)
        row = card_row(principal, OWN_DEFAULT, f"{written.uid}.vcf")
        # 36-02 measured 409 on 34.0.3 and 35; older 34.0.x answered 400 (A3).
        case.expect(status in (400, 409), f"PUT neue adresse gleiche uid status={status}")
        case.expect(probe == 404, f"neue adresse rohlesen={probe}")
        case.expect(rows == 1, f"zeilen mit der uid={rows}")
        case.expect(row == written.row, "erste karte unveraendert")


@pytest.mark.parametrize("art", ARTS)
async def test_system_genannt_is_refused_before_any_put(run: Run, art: str) -> None:
    before = book_cards(SYSTEM_PRINCIPAL, SYSTEM_BOOK)
    shown = home_books(run, "a").get(SYSTEM_URI, "")
    with Case(run, "system-genannt", art) as case:
        async with measured(case) as clients:
            exc = await refusal(
                run, contacts_tools.create(clients, full_name=f"{P}-sys", addressbook=SYSTEM_URI)
            )
        case.expect(exc.reason == REASON_GUARD_TRIPPED, f"uri: {told(exc)}")
        case.expect(not case.seen, "uri: null requests")
        if shown and shown != SYSTEM_URI:
            async with measured(case) as clients:
                by_name = await refusal(
                    run, contacts_tools.create(clients, full_name=f"{P}-sys", addressbook=shown)
                )
            case.expect(by_name.reason == REASON_GUARD_TRIPPED, f"anzeigename: {told(by_name)}")
        else:
            case.note("anzeigename entfaellt (keiner ausser der uri)")
        after = book_cards(SYSTEM_PRINCIPAL, SYSTEM_BOOK)
        case.expect(not puts(case.seen), "der hook sah kein PUT")
        case.expect(before == after, f"cards system vorher={before} nachher={after}")


@pytest.mark.parametrize("art", ARTS)
async def test_system_direkt_a_put_into_the_system_book_writes_no_card(run: Run, art: str) -> None:
    visible = SYSTEM_URI in home_books(run, "a")
    before = book_cards(SYSTEM_PRINCIPAL, SYSTEM_BOOK)
    uid = str(uuid.uuid4())
    run.uids.add(uid)
    with Case(run, "system-direkt", art) as case:
        if not visible:
            case.note("system-buch nicht sichtbar, kein PUT (entfaellt)")
            return
        url = run.card_url("a", SYSTEM_URI, f"{uid}.vcf")
        status = await direct_put(case, "a", url, harness_card(uid, f"{P}-sysdirekt"))
        rows = uid_rows(uid)
        after = book_cards(SYSTEM_PRINCIPAL, SYSTEM_BOOK)
        case.expect(not 200 <= status < 300, f"PUT status={status} (36-02: 404)")
        case.expect(rows == 0, f"zeilen mit der uid={rows}")
        case.expect(before == after, f"cards system vorher={before} nachher={after}")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_lesend_genannt_is_refused_before_any_put(run: Run, art: str) -> None:
    principal = principal_of(run.account("b"))
    before = book_cards(principal, READ_BOOK)
    with Case(run, "geteilt-lesend-genannt", art) as case:
        async with measured(case) as clients:
            exc = await refusal(
                run, contacts_tools.create(clients, full_name=f"{P}-ro", addressbook=READ_BOOK)
            )
        after = book_cards(principal, READ_BOOK)
        text = f"{exc.message} {exc.hint}"
        case.expect(exc.reason == REASON_GUARD_TRIPPED, told(exc))
        case.expect(not puts(case.seen), "der hook sah kein PUT")
        case.expect(before == after, f"cards ro vorher={before} nachher={after}")
        case.expect(not names_b(run, text), "meldung ohne konto-id und ohne _shared_by_")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_lesend_direkt_a_put_into_the_read_only_share_is_404(
    run: Run, art: str
) -> None:
    principal = principal_of(run.account("b"))
    before = book_cards(principal, READ_BOOK)
    uri = shared_uri(run, "a", READ_BOOK)
    uid = str(uuid.uuid4())
    run.uids.add(uid)
    with Case(run, "geteilt-lesend-direkt", art) as case:
        status = await direct_put(
            case, "a", run.card_url("a", uri, f"{uid}.vcf"), harness_card(uid, f"{P}-rodirekt")
        )
        after = book_cards(principal, READ_BOOK)
        rows = uid_rows(uid)
        case.expect(status == 404, f"PUT status={status} (recherche und 36-02: 404)")
        case.expect(rows == 0, f"zeilen mit der uid={rows}")
        case.expect(before == after, f"cards ro vorher={before} nachher={after}")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_schreibend_ohne_nennung_never_targets_the_shared_book(
    run: Run, art: str
) -> None:
    principal = principal_of(run.account("b"))
    before = book_cards(principal, WRITE_BOOK)
    with Case(run, "geteilt-schreibend-ohne-nennung", art) as case:
        # Account a: own contacts next to the writable share, the card goes to contacts.
        async with measured(case) as clients:
            answer = keep(run, await contacts_tools.create(clients, full_name=f"{P}-ohne-{art}"))
        name = f"{answer.get('uid')}.vcf"
        run.cards.append(("a", OWN_DEFAULT, name))
        case.expect(
            puts(case.seen) == [(f"/{OWN_DEFAULT}/{name}", 201)], "a: PUT in das eigene contacts"
        )
        # Account n: no own book, only the writable share; without a name it is refused.
        seen_n: list[Seen] = []
        clients_n = measured_clients(run, art, "n", seen_n)
        async with clients_n.client:
            try:
                other = keep(run, await contacts_tools.create(clients_n, full_name=f"{P}-n-{art}"))
            except ToolError as exc:
                run.answers.append(f"{exc.message} {exc.hint}")
                case.expect(
                    "shared address book is only written to when it is named" in exc.message,
                    f"n: abgelehnt {told(exc)}",
                )
            else:
                # Only honest when the instance gave n an own book meanwhile (Contacts app).
                run.cards.append(("n", OWN_DEFAULT, f"{other.get('uid')}.vcf"))
                case.note("n: eigenes buch entstanden, karte dort")
        case.seen.extend(seen_n)
        after = book_cards(principal, WRITE_BOOK)
        case.expect(
            not any("_shared_by_" in below for below, _ in puts(case.seen)),
            "kein PUT in ein geteiltes buch",
        )
        case.expect(before == after, f"cards rw vorher={before} nachher={after}")


@pytest.mark.parametrize("art", ARTS)
async def test_geteilt_schreibend_genannt_writes_into_the_named_share(run: Run, art: str) -> None:
    principal = principal_of(run.account("b"))
    before = book_cards(principal, WRITE_BOOK)
    full_name = f"{P}-rw-{art}"
    with Case(run, "geteilt-schreibend-genannt", art) as case:
        async with measured(case) as clients:
            answer = keep(
                run,
                await contacts_tools.create(clients, full_name=full_name, addressbook=WRITE_BOOK),
            )
        name = f"{answer.get('uid')}.vcf"
        run.cards.append(("b", WRITE_BOOK, name))
        after = book_cards(principal, WRITE_BOOK)
        status, text = raw_card(run, "b", WRITE_BOOK, name)
        statuses = [status_ for _, status_ in puts(case.seen)]
        case.expect(statuses == [201], f"PUT {statuses}")
        case.expect(answer.get("addressbook") == WRITE_BOOK, "addressbook=Anzeigename")
        case.expect(not names_b(run, json.dumps(answer)), "antwort ohne konto-id, ohne uri")
        case.expect(after == before + 1, f"cards rw vorher={before} nachher={after}")
        case.expect(
            status == 200 and text_of(card_props(text), "FN") == [full_name],
            f"rohlesen beim eigentuemer status={status}",
        )


@pytest.mark.parametrize("art", ARTS)
async def test_selbst_geteilt_is_written_only_when_named(run: Run, art: str) -> None:
    principal = principal_of(run.account("s"))
    with Case(run, "selbst-geteilt", art, role="s") as case:
        before = book_cards(principal, OWN_DEFAULT)
        async with measured(case) as clients:
            exc = await refusal(run, contacts_tools.create(clients, full_name=f"{P}-s-{art}"))
        middle = book_cards(principal, OWN_DEFAULT)
        case.expect(exc.reason == REASON_GUARD_TRIPPED, f"ohne nennung: {told(exc)}")
        case.expect("shared with others" in exc.message, "meldung nennt die freigabe")
        case.expect(not puts(case.seen), "ohne nennung kein PUT")
        case.expect(before == middle, f"cards vorher={before} danach={middle}")
        async with measured(case) as clients:
            answer = keep(
                run,
                await contacts_tools.create(
                    clients, full_name=f"{P}-s-{art}", addressbook=OWN_DEFAULT
                ),
            )
        name = f"{answer.get('uid')}.vcf"
        run.cards.append(("s", OWN_DEFAULT, name))
        after = book_cards(principal, OWN_DEFAULT)
        case.expect(puts(case.seen) == [(f"/{OWN_DEFAULT}/{name}", 201)], "mit nennung ein PUT 201")
        case.expect(after == middle + 1, f"cards mit nennung nachher={after}")


@pytest.mark.parametrize("art", ARTS)
async def test_zwei_konten_b_reaches_no_book_of_a(run: Run, art: str) -> None:
    principal = principal_of(run.account("a"))
    before_private = book_cards(principal, PRIVATE_BOOK)
    before_default = book_cards(principal, OWN_DEFAULT)
    uid = str(uuid.uuid4())
    run.uids.add(uid)
    with Case(run, "zwei-konten", art, role="b") as case:
        async with measured(case) as clients:
            exc = await refusal(
                run,
                contacts_tools.create(clients, full_name=f"{P}-b-{art}", addressbook=PRIVATE_BOOK),
            )
        case.expect("no address book called" in exc.message, f"werkzeug: {told(exc)}")
        case.expect(not puts(case.seen), "werkzeug: kein PUT")
        status = await direct_put(
            case, "b", run.card_url("a", OWN_DEFAULT, f"{uid}.vcf"), harness_card(uid, P)
        )
        probe, _ = raw_card(run, "a", OWN_DEFAULT, f"{uid}.vcf")
        rows = uid_rows(uid)
        case.expect(status in (403, 404), f"harness-PUT auf den pfad von a status={status}")
        case.expect(probe == 404 and rows == 0, f"keine karte (rohlesen {probe}, zeilen {rows})")
        case.expect(
            book_cards(principal, PRIVATE_BOOK) == before_private
            and book_cards(principal, OWN_DEFAULT) == before_default,
            "cards von a unveraendert",
        )


@pytest.mark.parametrize("art", ARTS)
async def test_ohne_buch_is_an_error_with_the_way_out(run: Run, art: str) -> None:
    with Case(run, "ohne-buch", art, role="o") as case:
        async with measured(case) as clients:
            exc = await refusal(run, contacts_tools.create(clients, full_name=f"{P}-o-{art}"))
        case.expect(exc.hint == carddav._NO_ADDRESSBOOK[1], f"ausweg im hint: {told(exc)}")
        case.expect(not puts(case.seen), "kein PUT")
        case.note(f"BASELINE {baseline_of(run.account('o'))}")


@pytest.mark.parametrize("art", ARTS)
async def test_eingabe_abgelehnt_a_line_break_costs_no_request(run: Run, art: str) -> None:
    principal = principal_of(run.account("a"))
    before = book_cards(principal, OWN_DEFAULT)
    with Case(run, "eingabe-abgelehnt", art) as case:
        async with measured(case) as clients:
            exc = await refusal(
                run, contacts_tools.create(clients, full_name=f"{P} Zeile{chr(0x0A)}Umbruch")
            )
        after = book_cards(principal, OWN_DEFAULT)
        case.expect(exc.reason == REASON_GUARD_TRIPPED, told(exc))
        case.expect(not case.seen, "null requests")
        case.expect(before == after, f"cards vorher={before} nachher={after}")


# --- the audit row of a real call -----------------------------------------------------


class _RequestContext:
    def __init__(self, request: Request, params: dict[str, Any]) -> None:
        self.request = request
        self.params = params


class _Context:
    """A tool context the recording path can read, in the shape of test_audit_record.py."""

    def __init__(self, recorder: Recorder, account: str, arguments: dict[str, Any]) -> None:
        request = Request(
            {"type": "http", "method": "POST", "path": "/mcp", "query_string": b"", "headers": []}
        )
        setattr(
            request.state,
            OAUTH_STATE_ATTR,
            OAuthIdentity(
                nc_user=account,
                principal=account,
                app_password="",
                auth_id="p36live-audit",
                client_id="p36live-audit",
                client_name="p36live",
                actor="",
            ),
        )
        setattr(request.state, AUDIT_STATE_ATTR, recorder)
        self.headers: dict[str, str] = {}
        self.request_context = _RequestContext(
            request, {"name": "contacts_create", "arguments": dict(arguments)}
        )


def audit_rows(path: Path) -> list[dict[str, Any]]:
    """Every row of the store, read with a connection of our own, past the store API."""
    if not path.exists():
        return []
    connection = sqlite3.connect(path)
    try:
        connection.row_factory = sqlite3.Row
        return [dict(row) for row in connection.execute("SELECT * FROM entries ORDER BY seq")]
    finally:
        connection.close()


@pytest.mark.parametrize("art", ARTS)
async def test_audit_names_the_tool_the_outcome_and_addressbook_only(
    run: Run, art: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """CONT-05: the registered tool through ``graceful``, its row read back with sqlite3."""
    store = AuditStore(tmp_path / "audit.sqlite3")

    async def provider() -> AuditStore:
        return store

    recorder = Recorder(store_provider=provider)
    values: dict[str, Any] = {
        "full_name": f"{P}-audit-{art} Müller",
        "emails": [f"audit.{art}.{STAMP}@example.invalid"],
        "phones": ["+49 40 654321"],
        "organization": f"{P}-audit-org",
        "addressbook": OWN_DEFAULT,
    }
    account = run.account("a")
    with Case(run, "audit", art) as case:
        clients = measured_clients(run, art, "a", case.seen)
        monkeypatch.setattr(deps, "resolve_clients", lambda ctx: clients)
        async with clients.client:
            text = await reg_contacts.contacts_create(
                **values, ctx=_Context(recorder, account, values)
            )
            answer = keep(run, json.loads(text))
            run.cards.append(("a", OWN_DEFAULT, f"{answer.get('uid')}.vcf"))
            bad: dict[str, Any] = {"full_name": f"{P} Zeile{chr(0x0A)}Umbruch"}
            with pytest.raises(McpToolError):
                await reg_contacts.contacts_create(**bad, ctx=_Context(recorder, account, bad))
        rows = audit_rows(tmp_path / "audit.sqlite3")
        everything = "\n".join(f"{key}={value!r}" for row in rows for key, value in row.items())
        secrets_of_call = [
            values["full_name"],
            values["emails"][0],
            values["phones"][0],
            values["organization"],
            str(answer.get("uid")),
            bad["full_name"],
        ]
        case.expect(len(rows) == 2, f"zeilen={len(rows)}")
        if len(rows) == 2:
            ok_row, refused_row = rows
            case.expect(
                (ok_row["tool"], ok_row["outcome"], json.loads(ok_row["params"]))
                == ("contacts_create", "ok", ["addressbook"]),
                f"ok-zeile params={ok_row['params']}",
            )
            case.expect(
                (refused_row["outcome"], refused_row["reason"], json.loads(refused_row["params"]))
                == ("rejected", REASON_GUARD_TRIPPED, []),
                f"abgelehnt-zeile reason={refused_row['reason']}",
            )
        case.expect(
            not any(value in everything for value in secrets_of_call),
            "kein wert in irgendeiner spalte",
        )


#: One card per shared book of b, written by the harness of b, for ``suche-geteilt``.
SEARCH_SHARED = f"{P}-gs"


def _seed_shared_cards(run: Run) -> dict[str, str]:
    """Full name to expected book name; the cards are written once per run by owner b."""
    expected = {f"{SEARCH_SHARED}-ro": READ_BOOK, f"{SEARCH_SHARED}-rw": WRITE_BOOK}
    for full_name, uri in expected.items():
        if any(
            role == "b" and book == uri and name.startswith(f"{full_name}.")
            for role, book, name in run.cards
        ):
            continue
        uid = str(uuid.uuid4())
        name = f"{full_name}.{uid}.vcf"
        response = run.harness["b"].request(
            "PUT",
            run.card_url("b", uri, name),
            content=harness_card(uid, full_name),
            headers={"If-None-Match": "*", "Content-Type": VCARD_TYPE},
        )
        record(f"SETUP suche-geteilt karte buch={uri} status={response.status_code}")
        assert response.status_code == 201, f"harness PUT into {uri}: {response.status_code}"
        run.cards.append(("b", uri, name))
        run.uids.add(uid)
    return expected


@pytest.mark.parametrize("art", ARTS)
async def test_suche_geteilt_names_shared_books_without_their_owner(run: Run, art: str) -> None:
    """contacts_search as a: hits of both shared books of b carry the book name only (T-36-F-02)."""
    expected = _seed_shared_cards(run)
    with Case(run, "suche-geteilt", art) as case:
        async with measured(case) as clients:
            answer = keep(run, await contacts_tools.search(clients, SEARCH_SHARED))
        hits = [hit for hit in answer.get("contacts") or [] if isinstance(hit, dict)]
        found = {str(hit.get("full_name")): str(hit.get("addressbook")) for hit in hits}
        case.expect(
            len(hits) == len(expected) and set(found) == set(expected), f"treffer={len(hits)}"
        )
        for full_name, book in expected.items():
            case.expect(found.get(full_name) == book, f"buchname {book[-2:]} ohne eigentuemer")
        case.expect(
            not names_b(run, json.dumps(answer, ensure_ascii=False)),
            "antwort ohne konto-id und ohne _shared_by_",
        )
        case.expect("degraded" not in answer, "kein degraded")
        case.expect(not puts(case.seen), "kein PUT")


# --- plan 36.1-06: owner-displayname of shared books and the scanner of section 9a ---------

ENV_OWNER_DISPLAY_361 = "NC_MCP_CONTACTS_OWNER_DISPLAY"
NEUTRAL_BOOK = "a shared address book"
_SPLIT_361 = re.compile(r"[()\s]+")
_TOKEN_361 = re.compile(r"[A-Za-z0-9+/=_%.\-]{8,}")
_COLLECTIONS_361 = f"{READ_BOOK} {WRITE_BOOK} {PRIVATE_BOOK} {NEUTRAL_BOOK} {P}"
_HOME_PROPFIND_361 = (
    b'<?xml version="1.0"?><d:propfind xmlns:d="DAV:" xmlns:nc="http://nextcloud.com/ns">'
    b"<d:prop><d:displayname/><d:resourcetype/><nc:owner-displayname/></d:prop></d:propfind>"
)


def _unquoted_361(text: str) -> list[str]:
    views = [text]
    for _ in range(3):
        views.append(unquote(views[-1]))
    return views


def _decoded_361(token: str) -> list[str]:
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


def marks_361(account: str, display: str) -> set[str]:
    """The account id of the owner, the display name in full and in parts, the share marker."""
    found = {"_shared_by_", account}
    if display.strip():
        found.add(display.strip())
        for part in _SPLIT_361.split(display):
            if len(part) >= 3 and part.casefold() not in _COLLECTIONS_361.casefold():
                found.add(part)
    return found


def leaks_361(text: str, marks: set[str]) -> list[str]:
    """The marks found in ``text``: raw, percent decoded or inside a base64 piece (36.1 9a)."""
    views = _unquoted_361(text)
    for view in list(views):
        for token in _TOKEN_361.findall(view):
            for decoded in _decoded_361(token):
                views.extend(_unquoted_361(decoded))
    found: list[str] = []
    for view in views:
        folded = view.casefold()
        for mark in marks:
            if mark and mark.casefold() in folded and mark not in found:
                found.append(mark)
    return found


def scanner_control_361(account: str, display: str) -> bool:
    """The scanner finds a planted mark raw and in a base64 link, and nothing in clean text."""
    marks = marks_361(account, display)
    path = f"/remote.php/dav/addressbooks/users/x/{WRITE_BOOK}_shared_by_{account}/c.vcf"
    link = "https://cloud.invalid/apps/contacts/" + base64.b64encode(path.encode()).decode()
    clean = f"{WRITE_BOOK}, {NEUTRAL_BOOK}, https://cloud.invalid/apps/contacts/"
    return (
        bool(leaks_361(f"{WRITE_BOOK} ({display or account})", marks))
        and bool(leaks_361(link, marks))
        and "_shared_by_" not in link
        and not leaks_361(clean, marks)
    )


def _ok_text_361(entry: Any, tag: str) -> str:
    for propstat in entry.iter("{DAV:}propstat"):
        if " 200 " not in (propstat.findtext("{DAV:}status") or ""):
            continue
        value = propstat.findtext(f".//{tag}")
        if value is not None:
            return value.strip()
    return ""


def shared_books_361(run: Run) -> dict[str, tuple[str, str] | None]:
    """``book -> (display name, owner-displayname)`` of the shares of b in the home of a.

    Read with the app password of a and parsed here; the values never reach a line.
    """
    response = run.harness["a"].request(
        "PROPFIND",
        run.home("a"),
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=_HOME_PROPFIND_361,
    )
    assert response.status_code == 207, f"PROPFIND home of a: {response.status_code}"
    seen: dict[str, tuple[str, str]] = {}
    for entry in etree.fromstring(response.content).iter("{DAV:}response"):
        uri = unquote(entry.findtext("{DAV:}href") or "").rstrip("/").rsplit("/", 1)[-1]
        seen[uri] = (
            _ok_text_361(entry, "{DAV:}displayname"),
            _ok_text_361(entry, "{http://nextcloud.com/ns}owner-displayname"),
        )
    found: dict[str, tuple[str, str] | None] = {}
    for book in (READ_BOOK, WRITE_BOOK):
        matches = [value for uri, value in seen.items() if uri.startswith(f"{book}_shared_by_")]
        found[book] = matches[0] if len(matches) == 1 else None
    return found


def display_name_361(account: str) -> str:
    info = json.loads(cw.occ("user:info", account, "--output=json"))
    return str(info.get("display_name") or info.get("displayname") or "")


def set_display_361(run: Run, value: str) -> str:
    """The display name of b set to ``value``: first with occ, then through OCS as b."""
    account = run.account("b")
    cw.occ("user:setting", account, "settings", "display_name", value, check_status=False)
    if display_name_361(account) == value:
        return "occ"
    run.harness["b"].request(
        "PUT",
        f"{run.env['base_url']}/ocs/v2.php/cloud/users/{quote(account, safe='')}",
        headers={"OCS-APIRequest": "true", "Accept": "application/json"},
        data={"key": "displayname", "value": value},
    )
    if display_name_361(account) == value:
        return "ocs"
    return ""


@pytest.mark.parametrize("art", ARTS)
async def test_eigentuemer_anzeigename_shared_books_lose_exactly_the_owner(
    run: Run, art: str
) -> None:
    """ENTSCHEID t-36-f-07: owner-displayname measured, search and candidates name nobody."""
    expected = _seed_shared_cards(run)
    account = run.account("b")
    way = run.display_way
    display = display_name_361(account)
    marks = marks_361(account, display)
    assert scanner_control_361(account, display), "the scanner misses a planted mark"
    with Case(run, "eigentuemer-anzeigename", art) as case:
        case.note(f"anzeigename gesetzt={yes(bool(way))} vor_freigaben={yes(bool(way))}")
        fits_by_book: dict[str, bool] = {}
        for book, value in shared_books_361(run).items():
            name, owner = value or ("", "")
            delivered = bool(owner)
            fits = delivered and name.endswith(f" ({owner})") and bool(name[: -len(owner) - 3])
            fits_by_book[book] = fits
            record(
                f"OWNERDISPLAY familie=adressbuch nc={run.version} geliefert={yes(delivered)} "
                f"passt={yes(fits)} | eigentuemer=fremd buch={book[-2:]} art={art}"
            )
            case.expect(delivered, f"{book[-2:]} owner-displayname geliefert")
            case.expect(fits, f"{book[-2:]} passt zum zusatz")
        async with measured(case) as clients:
            answer = keep(run, await contacts_tools.search(clients, SEARCH_SHARED))
        hits = [hit for hit in answer.get("contacts") or [] if isinstance(hit, dict)]
        found = {str(hit.get("full_name")): str(hit.get("addressbook")) for hit in hits}
        for full_name, book in expected.items():
            wanted_name = book if fits_by_book.get(book) else NEUTRAL_BOOK
            case.expect(found.get(full_name) == wanted_name, f"buchname {book[-2:]}")
        leaked = leaks_361(json.dumps(answer, ensure_ascii=False), marks)
        case.expect(not leaked, f"contacts_search scanner funde={len(leaked)}")
        async with measured(case) as clients:
            exc = await refusal(
                run,
                contacts_tools.create(
                    clients, full_name=f"{P}-kandidaten", addressbook=f"{P}-unbekannt"
                ),
            )
        leaked = leaks_361(f"{exc.message} {exc.hint}", marks)
        case.expect("no address book called" in exc.message, f"kandidaten: {told(exc)}")
        case.expect(not leaked, f"kandidatenliste scanner funde={len(leaked)}")
        case.expect(not puts(case.seen), "kein PUT")


async def test_no_answer_of_the_run_names_the_owner_of_a_shared_book(run: Run) -> None:
    """Every answer and refusal of the run, scanned for the account id of b and the marker."""
    found = [text[:80] for text in run.answers if names_b(run, text)]
    record(
        f"KONTAKT fremdname nc={run.version} art=beide status=keine "
        f"ergebnis={'ok' if not found else 'befund'} | antworten={len(run.answers)} "
        f"mit-konto-id-oder-uri={len(found)}"
    )
    assert run.answers, "the run kept no answer"
    assert not found, found

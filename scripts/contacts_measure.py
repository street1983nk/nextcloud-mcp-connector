"""The measurements of plan 36-02, taken before any product code of ``contacts_create`` exists.

Phase 36 builds ``contacts_create``. The owner questions Q-36-01 (default address book) and
the wording of CONT-05/CONT-06 rest on assumptions the research only read out of the server
source (A1 to A6 of 36-RESEARCH.md). This program asks a running Nextcloud 34 and 35 instead,
one instance at a time:

* step ``buecher``: how many address books a fresh account has before and after its first
  login, and whether the system address book is exposed (read only, never set);
* step ``eigenschaften``: per kind of book (own, shared for reading, shared for writing, own
  and shared by the account itself, system, contacts interaction) the privilege set,
  ``oc:owner-principal``, ``oc:read-only`` and ``oc:invite``, as marks and counts;
* step ``schreiben``: a ``PUT`` with ``If-None-Match: *`` into the own book, a second one on
  the same address, the same UID under a new name, into a book shared for reading, into a
  book shared for writing, into the system and the contacts interaction book, and one
  account on the path of the other; after every refused case a ``GET`` that proves no card
  came into being and the first card is unchanged (same ETag);
* step ``lesen``: the vCard version of a ``GET`` with and without ``Accept``, whether an
  ``addressbook-query`` finds the new card, and whether every field reads back equal.

Subcommands::

    uv run --no-sync python scripts/contacts_measure.py up --instance nc34 --out <file>
    uv run --no-sync python scripts/contacts_measure.py live --instance nc34 \
        --env-file .env.exapp --steps buecher,eigenschaften,schreiben,lesen --out <file>
    uv run --no-sync python scripts/contacts_measure.py teardown --instance nc34 \
        --env-file .env.exapp --out <file>
    uv run --no-sync python scripts/contacts_measure.py stop --instance nc34 --out <file>
    uv run --no-sync python scripts/contacts_measure.py classify --fixture <xml> [--own <id>]

Every case runs in two kinds of access where it can be made: ``appapi`` (AppAPI
impersonation, needs ``APP_SECRET`` in the environment file) and ``apppw`` (an app password
of the test account). A case that cannot be made in one kind is written as
``nicht-messbar grund=<...>``, never left out.

The program writes only into the two accounts it creates itself (``mcp36<hex8>a`` and
``mcp36<hex8>b``) and takes everything back at the end of ``live``: its cards, its shares
and both accounts. ``teardown`` is the second way back for a run that broke off; it deletes
only accounts of exactly that name form. Existing accounts are never touched.

``up`` and ``stop`` use only the commands of 36-RULES.md section 5 (NC34 with ``docker
compose -f compose.exapp.yml up -d --wait`` and ``stop``, NC35 with ``docker start`` and
``docker stop``), after the ``docker ps`` gate and the RAM gate. The helpers of the spike
(RAM probe, ``occ``, DAV request, secret scan) are loaded from ``scripts/tasks_spike.py`` by
path and not copied. Account ids never reach a protocol line: a shared book is written as
``<uri>_shared_by_<eigen|fremd>``, an owner as ``eigentuemer=eigen|fremd|fehlt``, and both
account ids are registered with the secret scan as a second lock.
"""

import argparse
import asyncio
import importlib.util
import json
import re
import secrets
import sys
import uuid
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType
from urllib.parse import quote, unquote, urlsplit

import httpx
import vobject
from lxml import etree

from mcp_connector.nextcloud.clients import carddav, xml
from mcp_connector.nextcloud.credentials import MODE_APPAPI, MODE_BASIC, Credentials

REPO_ROOT = Path(__file__).resolve().parents[1]
SPIKE_FILE = REPO_ROOT / "scripts" / "tasks_spike.py"


def _load_spike() -> ModuleType:
    """The measuring script of phase 30, loaded from its file instead of being repeated."""
    spec = importlib.util.spec_from_file_location("tasks_spike", SPIKE_FILE)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{SPIKE_FILE} could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


spike = _load_spike()

# --- what this program may touch -----------------------------------------------------------------

#: The stem of every account of a run; the two accounts are ``<stamm>a`` and ``<stamm>b``.
STAMM_PREFIX = "mcp36"
_RUN_ACCOUNT = re.compile(rf"^{STAMM_PREFIX}[0-9a-f]{{8}}[ab]$")
#: The container names of the two own stacks (36-RULES.md section 5).
OWN_PREFIXES = ("nc-mcp-exapp-", "nc35-")
EXAPP_CONTAINER = "nc_app_mcp_connector"
#: 4 GiB, the RAM gate of 36-RULES.md section 5.
MIN_FREE_KIB = 4_194_304
ARTS = ("appapi", "apppw")
STEPS = ("buecher", "eigenschaften", "schreiben", "lesen")
BOOK_CASES = (
    "buch-eigen",
    "buch-geteilt-lesend",
    "buch-geteilt-schreibend",
    "buch-selbst-geteilt",
    "buch-system",
    "buch-interaktion",
)
SHARE_NS = "http://owncloud.org/ns"
VCARD_TYPE = "text/vcard; charset=utf-8"
PRODID = "-//Nextcloud MCP Connector//contacts_measure 36-01//EN"


@dataclass(frozen=True, slots=True)
class Target:
    """A standing instance this program may measure."""

    name: str
    base_url: str
    container: str
    stack_prefix: str


TARGETS = {
    "nc34": Target("nc34", "http://127.0.0.1:8081", "nc-mcp-exapp-nc", "nc-mcp-exapp-"),
    "nc35": Target("nc35", "http://127.0.0.1:8082", "nc35-nc", "nc35-"),
}
NC34_COMPOSE = REPO_ROOT / "compose.exapp.yml"
NC34_IMAGE = "nextcloud:34.0.3-apache"
NC35_CONTAINERS = ("nc35-nc", "nc35-harp", "nc35-caddy")


# --- pure helpers ---------------------------------------------------------------------------------


def new_stamm() -> str:
    """A fresh stem ``mcp36<hex8>``; the accounts of a run append ``a`` and ``b``."""
    return f"{STAMM_PREFIX}{secrets.token_hex(4)}"


def is_run_account(name: str) -> bool:
    """Whether ``name`` is an account this program creates, and nothing else."""
    return bool(_RUN_ACCOUNT.fullmatch(name))


def foreign_containers(names: Iterable[str]) -> list[str]:
    """Every running container that belongs to none of the own stacks."""
    return [
        name
        for name in names
        if name and not name.startswith(OWN_PREFIXES) and name != EXAPP_CONTAINER
    ]


def other_stack_running(instance: str, names: Iterable[str]) -> bool:
    """Whether a container of the stack of the other instance runs (one at a time)."""
    others = [t.stack_prefix for t in TARGETS.values() if t.name != instance]
    return any(name.startswith(tuple(others)) for name in names)


def ram_line(free_kib: int) -> str:
    """The protocol line of the RAM gate."""
    return f"RAM frei_kib={free_kib} gate={'ok' if free_kib >= MIN_FREE_KIB else 'rot'}"


def owner_mark(principal: str | None, own_account: str) -> str:
    """``eigen``, ``fremd`` or ``fehlt`` for a principal URL; the id itself never leaves."""
    raw = (principal or "").strip().strip("/")
    if not raw:
        return "fehlt"
    marker = "principals/users/"
    if marker in raw:
        account = unquote(raw.split(marker, 1)[1].split("/", 1)[0])
        return "eigen" if account == own_account else "fremd"
    return "fremd"


def uri_form(uri: str, own_account: str) -> str:
    """The URI of a book as it may stand in a protocol line.

    A shared book is ``<uri>_shared_by_<owner id>`` on the wire; the owner id is replaced by
    its mark (36-RULES.md section 6).
    """
    base, separator, owner = uri.partition("_shared_by_")
    if not separator:
        return uri
    return f"{base}_shared_by_{'eigen' if owner == own_account else 'fremd'}"


@dataclass(frozen=True, slots=True)
class Book:
    """One collection of an address book home, as marks and counts."""

    uri: str
    shown_uri: str
    is_addressbook: bool
    uri_kind: str
    owner_mark: str
    read_only_text: str | None
    privileges: frozenset[str] = field(default_factory=frozenset)
    invite_entries: int = 0

    def line_fields(self) -> dict[str, object]:
        """The fields of one ``MESSUNG`` line; no display name, no account id."""
        read_only = "fehlt" if self.read_only_text is None else (self.read_only_text or "leer")
        return {
            "uri": self.shown_uri,
            "buchart": self.uri_kind,
            "eigentuemer": self.owner_mark,
            "read_only": read_only,
            "privilegien": ",".join(sorted(self.privileges)) or "keine",
            "invite": self.invite_entries,
        }


def _ok_props(response: etree._Element) -> list[etree._Element]:
    """The property elements of every 2xx propstat of one ``d:response``."""
    found: list[etree._Element] = []
    for propstat in response.findall(f"{{{xml.DAV}}}propstat"):
        status = propstat.find(f"{{{xml.DAV}}}status")
        text = (status.text or "") if status is not None else ""
        if text and " 2" not in text:
            continue
        prop = propstat.find(f"{{{xml.DAV}}}prop")
        if prop is not None:
            found.extend(child for child in prop if isinstance(child.tag, str))
    return found


def _privileges(element: etree._Element | None) -> frozenset[str]:
    """Short names of ``current-user-privilege-set``; unknown names are kept."""
    if element is None:
        return frozenset()
    names = set()
    for privilege in element.findall(f"{{{xml.DAV}}}privilege"):
        names.update(
            etree.QName(child).localname for child in privilege if isinstance(child.tag, str)
        )
    return frozenset(names)


def _principal_text(element: etree._Element | None) -> str | None:
    if element is None:
        return None
    href = element.find(f"{{{xml.DAV}}}href")
    if href is not None:
        return (href.text or "").strip()
    return (element.text or "").strip()


def _uri_of(href: str) -> str:
    segments = [segment for segment in urlsplit(href).path.split("/") if segment]
    return unquote(segments[-1]) if segments else ""


def classify_book(response: str | bytes | etree._Element, own_account: str) -> Book:
    """Read one ``d:response`` of the address book home into a :class:`Book`."""
    element = xml.parse_root(response) if isinstance(response, str | bytes) else response
    href = element.find(f"{{{xml.DAV}}}href")
    uri = _uri_of((href.text or "") if href is not None else "")
    props = {str(child.tag): child for child in _ok_props(element)}
    resourcetype = props.get(f"{{{xml.DAV}}}resourcetype")
    types = (
        {str(child.tag) for child in resourcetype if isinstance(child.tag, str)}
        if resourcetype is not None
        else set()
    )
    if uri.startswith(carddav.GENERATED_PREFIXES):
        kind = "generiert"
    elif "_shared_by_" in uri:
        kind = "geteilt"
    else:
        kind = "eigen"
    read_only = props.get(f"{{{xml.OC}}}read-only")
    invite = props.get(f"{{{xml.OC}}}invite")
    return Book(
        uri=uri,
        shown_uri=uri_form(uri, own_account),
        is_addressbook=f"{{{xml.CARD}}}addressbook" in types,
        uri_kind=kind,
        owner_mark=owner_mark(
            _principal_text(props.get(f"{{{xml.OC}}}owner-principal")), own_account
        ),
        read_only_text=None if read_only is None else (read_only.text or "").strip(),
        privileges=_privileges(props.get(f"{{{xml.DAV}}}current-user-privilege-set")),
        invite_entries=(
            0
            if invite is None
            else sum(
                1
                for child in invite
                if isinstance(child.tag, str) and etree.QName(child).localname == "user"
            )
        ),
    )


def classify_home(body: str | bytes, own_account: str) -> list[Book]:
    """Every address book of a home Multi-Status; the home and plain folders are dropped."""
    root = xml.parse_root(body)
    books = [
        classify_book(response, own_account) for response in root.findall(f"{{{xml.DAV}}}response")
    ]
    return [book for book in books if book.is_addressbook]


def classify_put(status: int, body: str | bytes) -> str:
    """The meaning of the answer to a ``PUT`` of a new card, status plus error body."""
    text = body.decode("utf-8", "replace") if isinstance(body, bytes) else body
    if status == 201:
        return "angelegt"
    if status in (200, 204):
        return "ersetzt"
    if status == 412:
        return "adresse-belegt"
    if status == 409:
        return "uid-belegt" if "no-uid-conflict" in text else "sammlung-fehlt"
    if status == 400 and "VCard object with uid already exists" in text:
        return "uid-belegt"
    return {404: "nicht-gefunden", 403: "verboten", 415: "abgelehnt-format"}.get(status, "anders")


_PLAIN_VALUE = re.compile(r"[^\s\"'=\\\x00-\x1f\x7f]+")


def _shown(value: object) -> str:
    text = str(value)
    return text if _PLAIN_VALUE.fullmatch(text) else json.dumps(text, ensure_ascii=False)


def format_line(
    instance: str, art: str, fall: str, status: int | str, fields: Mapping[str, object]
) -> str:
    """Exactly one ``MESSUNG`` line, refused when the secret scan of the spike finds a value."""
    parts = [f"MESSUNG instanz={instance}", f"art={art}", f"fall={fall}", f"status={status}"]
    parts.extend(f"{key}={_shown(value)}" for key, value in fields.items())
    line = " ".join(parts)
    findings = spike.scan_for_secrets({"zeile": line}, spike._secrets)
    if findings:
        raise spike.RunFailed(f"line refused by the secret scan: {', '.join(findings)}")
    return line


def book_discovery_body() -> bytes:
    """The PROPFIND body of the measurement, as ``tasks.build_task_discovery_body`` builds it."""
    root = etree.Element(
        f"{{{xml.DAV}}}propfind", nsmap={"d": xml.DAV, "oc": xml.OC, "card": xml.CARD}
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    for name in (
        f"{{{xml.DAV}}}displayname",
        f"{{{xml.DAV}}}resourcetype",
        f"{{{xml.DAV}}}current-user-privilege-set",
        f"{{{xml.OC}}}owner-principal",
        f"{{{xml.OC}}}read-only",
        f"{{{xml.OC}}}invite",
    ):
        etree.SubElement(prop, name)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def share_body(user: str, *, writable: bool, remove: bool = False) -> bytes:
    """The share document of the sharing plugin, as ``tests/integration/test_tasks_live.py``."""
    root = etree.Element(f"{{{SHARE_NS}}}share", nsmap={"d": xml.DAV, "o": SHARE_NS})
    entry = etree.SubElement(root, f"{{{SHARE_NS}}}{'remove' if remove else 'set'}")
    etree.SubElement(entry, f"{{{xml.DAV}}}href").text = f"principal:principals/users/{user}"
    if writable and not remove:
        etree.SubElement(entry, f"{{{SHARE_NS}}}read-write")
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


@dataclass(frozen=True, slots=True)
class CardValues:
    """What the measurement writes into a card; umlauts and the vCard separators on purpose."""

    uid: str
    full_name: str
    email: str
    phone: str
    organization: str


def card_values(word: str) -> CardValues:
    return CardValues(
        uid=str(uuid.uuid4()),
        full_name=f"J\u00f6rg Gr\u00f6\u00dfe-\u00c4rger {word}; Komma, R\u00fcck\\strich",
        email=f"{word}@example.invalid",
        phone="+49 40 1234;5,6",
        organization="\u00d6ko; Abteilung, S\u00fcd\\Nord",
    )


def build_card(values: CardValues) -> bytes:
    """A vCard 4.0 built with vobject, the way 36-RESEARCH.md recommends for the product."""
    card = vobject.vCard()
    card.add("version").value = "4.0"
    card.add("prodid").value = PRODID
    card.add("uid").value = values.uid
    card.add("fn").value = values.full_name
    card.add("email").value = values.email
    card.add("tel").value = values.phone
    card.add("org").value = [values.organization]
    return card.serialize().encode("utf-8")


def card_version(text: str) -> str:
    """The ``VERSION`` of a vCard text, ``fehlt`` without one."""
    unfolded = re.sub(r"\r?\n[ \t]", "", text)
    for line in unfolded.splitlines():
        if line.upper().startswith("VERSION:"):
            return line.split(":", 1)[1].strip()
    return "fehlt"


# --- the run --------------------------------------------------------------------------------------


def note(line: str) -> None:
    spike.note(line)


def yes_no(value: bool) -> str:
    return "ja" if value else "nein"


@dataclass(slots=True)
class Run:
    """The state of one ``live`` run, everything the teardown needs to take back."""

    target: Target
    env: Mapping[str, str]
    stamm: str
    passwords: dict[str, str] = field(default_factory=dict)
    app_passwords: dict[str, str] = field(default_factory=dict)
    #: (owner role, URL) of every card that came into being, for the teardown.
    cards: list[tuple[str, str]] = field(default_factory=list)
    #: (owner role, book URI, sharee role) of every share set.
    shares: list[tuple[str, str, str]] = field(default_factory=list)
    accounts_made: list[str] = field(default_factory=list)

    def account(self, role: str) -> str:
        return f"{self.stamm}{role}"

    @property
    def read_book(self) -> str:
        return f"{self.stamm}-lesen"

    @property
    def write_book(self) -> str:
        return f"{self.stamm}-schreiben"

    def creds(self, art: str, role: str) -> Credentials | None:
        account = self.account(role)
        if art == "appapi":
            secret = self.env.get("APP_SECRET", "")
            if not secret:
                return None
            return Credentials(
                base_url=self.target.base_url,
                user=account,
                secret=secret,
                mode=MODE_APPAPI,
                app_id=self.env.get("APP_ID", ""),
                app_version=self.env.get("APP_VERSION", ""),
                aa_version=self.env.get("AA_VERSION", ""),
            )
        token = self.app_passwords.get(role, "")
        if not token:
            return None
        return Credentials(
            base_url=self.target.base_url, user=account, secret=token, mode=MODE_BASIC
        )

    def line(self, art: str, fall: str, status: int | str, **fields: object) -> None:
        note(format_line(self.target.name, art, fall, status, fields))

    def unmeasurable(self, art: str, fall: str, reason: str) -> None:
        self.line(art, fall, "-", ergebnis="nicht-messbar", grund=reason)


def home_url(base: str, account: str) -> str:
    return f"{base}{carddav.DAV_ADDRESSBOOKS_PREFIX}{quote(account, safe='')}/"


def book_url(base: str, account: str, uri: str) -> str:
    return f"{home_url(base, account)}{quote(uri, safe='')}/"


def card_url(base: str, account: str, uri: str, name: str) -> str:
    return f"{book_url(base, account, uri)}{quote(name, safe='')}"


def remember_env(env: Mapping[str, str]) -> None:
    """Every value of the environment file and its first 12 chars go to the secret scan.

    Values shorter than four characters are left out: they would redact ordinary words of
    every line, and none of them is a secret.
    """
    spike.remember_env_secrets(env)
    for name, value in env.items():
        if len(value.strip()) >= 4:
            spike.remember_secret(f"ENV_{name}", value)
            if len(value) > 12:
                spike.remember_secret(f"ENV_{name}_12", value[:12])


async def propfind_home(client: httpx.AsyncClient, creds: Credentials) -> tuple[int, list[Book]]:
    result = await spike.dav_request(
        client,
        creds,
        "PROPFIND",
        home_url(creds.base_url, creds.account),
        depth="1",
        body=book_discovery_body(),
    )
    if result.status != 207:
        return result.status, []
    return result.status, classify_home(result.body, creds.account)


async def setup_accounts(run: Run) -> None:
    """Two fresh accounts with random passwords that live only in this process."""
    container = run.target.container
    for role in ("a", "b"):
        account = run.account(role)
        spike.remember_secret(f"KONTO_{role}", account)
        password = secrets.token_urlsafe(24)
        spike.remember_secret(f"PASSWORT_{role}", password)
        run.passwords[role] = password
        spike.occ_pw(container, password, "user:add", "--password-from-env", account)
        run.accounts_made.append(role)
        note(f"KONTO angelegt rolle={role}")
        run.app_passwords[role] = spike.new_app_password(
            container, account, password, f"APPPW_{role}"
        )


async def login(client: httpx.AsyncClient, run: Run, role: str) -> int:
    """One login with the account password, the way a browser session would start one."""
    response = await client.get(
        f"{run.target.base_url}/ocs/v2.php/cloud/user",
        headers={"OCS-APIRequest": "true", "Accept": "application/json"},
        auth=(run.account(role), run.passwords[role]),
    )
    return response.status_code


async def step_books(client: httpx.AsyncClient, run: Run, *, measure: bool) -> None:
    """``buecher``: the home before and after the first login of both accounts."""
    if measure:
        for art in ARTS:
            creds = run.creds(art, "a")
            if creds is None:
                run.unmeasurable(art, "buecher-vor-login", "kein-zugang")
                continue
            status, books = await propfind_home(client, creds)
            run.line(
                art,
                "buecher-vor-login",
                status,
                anzahl=len(books),
                uris=",".join(book.shown_uri for book in books) or "keine",
            )
    for role in ("a", "b"):
        note(f"LOGIN rolle={role} status={await login(client, run, role)}")
    if measure:
        for art in ARTS:
            creds = run.creds(art, "a")
            if creds is None:
                run.unmeasurable(art, "buecher-nach-login", "kein-zugang")
                continue
            status, books = await propfind_home(client, creds)
            run.line(
                art,
                "buecher-nach-login",
                status,
                anzahl=len(books),
                uris=",".join(book.shown_uri for book in books) or "keine",
            )
        exposed = spike.occ(
            run.target.container, "config:app:get", "dav", "system_addressbook_exposed", check=False
        )
        note(f"KONFIG dav system_addressbook_exposed={_shown(exposed.strip() or 'nicht-gesetzt')}")


async def ensure_books(client: httpx.AsyncClient, run: Run) -> None:
    """The own ``contacts`` of both accounts and the two books ``b`` shares with ``a``."""
    for role in ("a", "b"):
        creds = run.creds("apppw", role)
        if creds is None:
            raise spike.RunFailed(f"no app password for role {role}")
        _status, books = await propfind_home(client, creds)
        if not any(book.uri == "contacts" for book in books):
            spike.occ(run.target.container, "dav:create-addressbook", run.account(role), "contacts")
            note(f"BUCH contacts rolle={role} angelegt_per_occ=ja")
        else:
            note(f"BUCH contacts rolle={role} angelegt_per_occ=nein")
    for uri in (run.read_book, run.write_book):
        spike.occ(run.target.container, "dav:create-addressbook", run.account("b"), uri)


async def share(
    client: httpx.AsyncClient, run: Run, owner: str, uri: str, sharee: str, *, writable: bool
) -> None:
    creds = run.creds("apppw", owner)
    if creds is None:
        raise spike.RunFailed(f"no app password for role {owner}")
    result = await spike.dav_request(
        client,
        creds,
        "POST",
        book_url(run.target.base_url, run.account(owner), uri),
        body=share_body(run.account(sharee), writable=writable),
    )
    if 200 <= result.status < 300:
        run.shares.append((owner, uri, sharee))
    shown = "contacts" if uri == "contacts" else ("schreiben" if writable else "lesen")
    note(
        f"FREIGABE besitzer={owner} buch={shown} an={sharee} "
        f"schreibend={yes_no(writable)} status={result.status}"
    )


def _book_case(book: Book, run: Run) -> str | None:
    if book.uri == "contacts":
        return "buch-selbst-geteilt" if book.invite_entries else "buch-eigen"
    if book.uri.startswith(f"{run.read_book}_shared_by_"):
        return "buch-geteilt-lesend"
    if book.uri.startswith(f"{run.write_book}_shared_by_"):
        return "buch-geteilt-schreibend"
    if book.uri.startswith("z-server-generated--system"):
        return "buch-system"
    if book.uri.startswith("z-app-generated--contactsinteraction"):
        return "buch-interaktion"
    return None


async def step_properties(client: httpx.AsyncClient, run: Run) -> None:
    """``eigenschaften``: one line per kind of book, before and after the shares."""
    seen: dict[str, set[str]] = {art: set() for art in ARTS}

    async def round_of(label: str) -> None:
        for art in ARTS:
            creds = run.creds(art, "a")
            if creds is None:
                continue
            status, books = await propfind_home(client, creds)
            for book in books:
                case = _book_case(book, run)
                if case is None or case in seen[art]:
                    continue
                seen[art].add(case)
                run.line(art, case, status, runde=label, **book.line_fields())

    await round_of("vor-freigabe")
    await share(client, run, "b", run.read_book, "a", writable=False)
    await share(client, run, "b", run.write_book, "a", writable=True)
    await share(client, run, "a", "contacts", "b", writable=False)
    await round_of("nach-freigabe")
    for art in ARTS:
        reason = "kein-zugang" if run.creds(art, "a") is None else "nicht-sichtbar"
        for case in BOOK_CASES:
            if case not in seen[art]:
                run.unmeasurable(art, case, reason)


@dataclass(slots=True)
class Written:
    """The card of ``anlegen`` in one kind of access, the reference of every later case."""

    values: CardValues
    name: str
    etag: str


def _header(result: object, name: str) -> str:
    return spike.header_of(result, name)


async def _put(
    client: httpx.AsyncClient, creds: Credentials, url: str, body: bytes
) -> tuple[int, str, bytes, object]:
    result = await spike.dav_request(
        client,
        creds,
        "PUT",
        url,
        body=body,
        content_type=VCARD_TYPE,
        extra_headers={"If-None-Match": "*"},
    )
    return result.status, classify_put(result.status, result.body), result.body, result


async def _get(
    client: httpx.AsyncClient, creds: Credentials, url: str, accept: str | None = None
) -> tuple[int, str, str]:
    result = await spike.dav_request(
        client,
        creds,
        "GET",
        url,
        content_type=None,
        extra_headers={"Accept": accept} if accept else None,
    )
    return result.status, _header(result, "ETag"), result.body.decode("utf-8", "replace")


async def _first_unchanged(
    client: httpx.AsyncClient, creds: Credentials, run: Run, written: Written
) -> str:
    url = card_url(run.target.base_url, creds.account, "contacts", written.name)
    _status, etag, _text = await _get(client, creds, url)
    return yes_no(bool(etag) and etag == written.etag)


async def _refused_case(
    client: httpx.AsyncClient,
    run: Run,
    art: str,
    fall: str,
    writer: Credentials,
    reader: Credentials,
    owner_role: str,
    url: str,
    body: bytes,
    written: Written | None,
) -> None:
    """One ``PUT`` that is expected to be refused, then the proof by ``GET``."""
    status, meaning, _body, _result = await _put(client, writer, url, body)
    if 200 <= status < 300:
        run.cards.append((owner_role, url))
    probe_status, _etag, _text = await _get(client, reader, url)
    fields: dict[str, object] = {
        "ergebnis": meaning,
        # On the address of the first card a 200 is that card; the ETag below is the proof.
        "karte_entstanden": "entfaellt" if fall == "zweites-put" else yes_no(probe_status == 200),
    }
    if written is not None:
        fields["erste_unveraendert"] = await _first_unchanged(client, reader, run, written)
    run.line(art, fall, status, **fields)
    if fall != "geteilt-schreibend" and 200 <= status < 300:
        note(f"BEFUND instanz={run.target.name} art={art} fall={fall} status={status}")


async def step_write(client: httpx.AsyncClient, run: Run, art: str, word: str) -> Written | None:
    """``schreiben`` in one kind of access."""
    alice = run.creds(art, "a")
    bob = run.creds(art, "b")
    if alice is None or bob is None:
        for fall in (
            "anlegen",
            "zweites-put",
            "uid-belegt",
            "geteilt-lesend",
            "geteilt-schreibend",
            "system",
            "interaktion",
            "zwei-konten",
        ):
            run.unmeasurable(art, fall, "kein-zugang")
        return None
    base = run.target.base_url
    a_id, b_id = run.account("a"), run.account("b")
    values = card_values(word)
    name = f"{values.uid}.vcf"
    url = card_url(base, a_id, "contacts", name)
    body = build_card(values)
    status, meaning, _body, result = await _put(client, alice, url, body)
    if 200 <= status < 300:
        run.cards.append(("a", url))
    _gstatus, etag, _text = await _get(client, alice, url)
    run.line(
        art,
        "anlegen",
        status,
        ergebnis=meaning,
        etag=yes_no(bool(_header(result, "ETag"))),
        repariert=yes_no(bool(_header(result, "X-Sabre-Ew-Gross"))),
    )
    if status != 201:
        return None
    written = Written(values=values, name=name, etag=etag)

    await _refused_case(client, run, art, "zweites-put", alice, alice, "a", url, body, written)
    other_name = f"{uuid.uuid4()}.vcf"
    await _refused_case(
        client,
        run,
        art,
        "uid-belegt",
        alice,
        alice,
        "a",
        card_url(base, a_id, "contacts", other_name),
        body,
        written,
    )
    _status, books = await propfind_home(client, alice)
    uris = {(_book_case(book, run) or ""): book.uri for book in books}
    for fall, case in (
        ("geteilt-lesend", "buch-geteilt-lesend"),
        ("geteilt-schreibend", "buch-geteilt-schreibend"),
        ("system", "buch-system"),
        ("interaktion", "buch-interaktion"),
    ):
        uri = uris.get(case)
        if uri is None:
            run.unmeasurable(art, fall, "nicht-sichtbar")
            continue
        fresh = card_values(word)
        target_url = card_url(base, a_id, uri, f"{fresh.uid}.vcf")
        owner = "b" if case.startswith("buch-geteilt") else "a"
        if case == "buch-geteilt-schreibend":
            # Taken back through the canonical path of the owner, who may always delete.
            canonical = card_url(base, b_id, run.write_book, f"{fresh.uid}.vcf")
            status, meaning, _b, _r = await _put(client, alice, target_url, build_card(fresh))
            if 200 <= status < 300:
                run.cards.append(("b", canonical))
            probe, _e, _t = await _get(client, alice, target_url)
            run.line(
                art,
                fall,
                status,
                ergebnis=meaning,
                karte_entstanden=yes_no(probe == 200),
                erste_unveraendert=await _first_unchanged(client, alice, run, written),
            )
            continue
        await _refused_case(
            client, run, art, fall, alice, alice, owner, target_url, build_card(fresh), written
        )
    fresh = card_values(word)
    await _refused_case(
        client,
        run,
        art,
        "zwei-konten",
        bob,
        alice,
        "a",
        card_url(base, a_id, "contacts", f"{fresh.uid}.vcf"),
        build_card(fresh),
        written,
    )
    return written


async def step_read(
    client: httpx.AsyncClient, run: Run, art: str, word: str, written: Written | None
) -> None:
    """``lesen``: version with and without ``Accept``, the query and the equality."""
    alice = run.creds(art, "a")
    if alice is None or written is None:
        for fall in ("rueckleser-ohne-accept", "rueckleser-v4", "suche", "gleichheit"):
            run.unmeasurable(art, fall, "keine-karte" if alice else "kein-zugang")
        return
    url = card_url(run.target.base_url, alice.account, "contacts", written.name)
    status, _etag, text = await _get(client, alice, url)
    run.line(art, "rueckleser-ohne-accept", status, version=card_version(text))
    status4, _etag4, text4 = await _get(client, alice, url, accept="text/vcard; version=4.0")
    run.line(art, "rueckleser-v4", status4, version=card_version(text4))
    query = await spike.dav_request(
        client,
        alice,
        "REPORT",
        book_url(run.target.base_url, alice.account, "contacts"),
        depth="1",
        body=carddav.build_addressbook_query(word, 10),
    )
    found = query.status == 207 and written.values.uid in query.body.decode("utf-8", "replace")
    run.line(art, "suche", query.status, gefunden=yes_no(found))
    if status != 200:
        run.unmeasurable(art, "gleichheit", "kein-rueckleser")
        return
    cards = carddav.parse_vcard(text, addressbook="contacts")
    card = cards[0] if cards else {}
    values = written.values
    run.line(
        art,
        "gleichheit",
        status,
        fn=yes_no(card.get("full_name") == values.full_name),
        email=yes_no(card.get("emails") == [values.email]),
        tel=yes_no(card.get("phones") == [values.phone]),
        org=yes_no(card.get("organization") == values.organization),
        uid=yes_no(card.get("uid") == values.uid),
    )


def user_ids(container: str) -> set[str]:
    raw = spike.occ(container, "user:list", "--output=json", check=False)
    start = raw.find("{")
    try:
        data = json.loads(raw[start:]) if start >= 0 else {}
    except json.JSONDecodeError as failure:
        raise spike.RunFailed("occ user:list returned no JSON object") from failure
    return {str(key) for key in data} if isinstance(data, dict) else set()


async def take_back(client: httpx.AsyncClient, run: Run, baseline: set[str]) -> None:
    """Cards, shares and accounts of the run, then ``AUFRAEUMEN`` against the baseline."""
    cards = 0
    for role, url in run.cards:
        creds = run.creds("apppw", role)
        if creds is None:
            continue
        result = await spike.dav_request(client, creds, "DELETE", url, content_type=None)
        cards += 1 if result.status in (200, 204) else 0
    shares = 0
    for owner, uri, sharee in run.shares:
        creds = run.creds("apppw", owner)
        if creds is None:
            continue
        result = await spike.dav_request(
            client,
            creds,
            "POST",
            book_url(run.target.base_url, run.account(owner), uri),
            body=share_body(run.account(sharee), writable=False, remove=True),
        )
        shares += 1 if 200 <= result.status < 300 else 0
    accounts = 0
    for role in run.accounts_made:
        out = spike.occ(run.target.container, "user:delete", run.account(role), check=False)
        accounts += 1 if "deleted" in out.lower() else 0
    after = user_ids(run.target.container)
    rest = len([name for name in after if is_run_account(name)])
    note(
        f"AUFRAEUMEN karten={cards} freigaben={shares} konten={accounts} rest={rest} "
        f"grundlinie_gleich={yes_no(after == baseline)}"
    )


async def live(target: Target, env: Mapping[str, str], steps: Sequence[str]) -> None:
    unknown = [step for step in steps if step not in STEPS]
    if unknown:
        raise spike.RunFailed(f"unknown steps {unknown}, expected some of {STEPS}")
    spike.section(f"live {target.name} steps={','.join(steps)}, start {spike.now_stamp()}")
    baseline = user_ids(target.container)
    if any(is_run_account(name) for name in baseline):
        raise spike.RunFailed("accounts of an earlier run are left; run teardown first")
    note(f"GRUNDLINIE konten={len(baseline)}")
    run = Run(target=target, env=env, stamm=new_stamm())
    word = f"{run.stamm}such"
    async with spike.new_client() as client:
        try:
            await setup_accounts(run)
            await step_books(client, run, measure="buecher" in steps)
            if {"eigenschaften", "schreiben", "lesen"} & set(steps):
                await ensure_books(client, run)
            if "eigenschaften" in steps:
                await step_properties(client, run)
            elif {"schreiben", "lesen"} & set(steps):
                await share(client, run, "b", run.read_book, "a", writable=False)
                await share(client, run, "b", run.write_book, "a", writable=True)
            for art in ARTS:
                written = None
                if {"schreiben", "lesen"} & set(steps):
                    written = await step_write(client, run, art, word)
                if "lesen" in steps:
                    await step_read(client, run, art, word, written)
        except Exception as failure:
            kind = type(failure).__name__
            note(f"BLOCK FAILED | live {target.name} | {kind}: {str(failure)[:300]}")
            raise
        finally:
            await take_back(client, run, baseline)


def teardown(target: Target) -> None:
    """The way back for a run that broke off: only accounts of the name form of this program."""
    spike.section(f"teardown {target.name}")
    left = sorted(name for name in user_ids(target.container) if is_run_account(name))
    deleted = 0
    for name in left:
        out = spike.occ(target.container, "user:delete", name, check=False)
        deleted += 1 if "deleted" in out.lower() else 0
    rest = len([name for name in user_ids(target.container) if is_run_account(name)])
    note(f"AUFRAEUMEN karten=0 freigaben=0 konten={deleted} rest={rest}")


# --- docker --------------------------------------------------------------------------------------


def running_names() -> list[str]:
    return spike.docker("ps", "--format", "{{.Names}}", check=False).split()


def docker_gate(target: Target) -> None:
    names = running_names()
    foreign = foreign_containers(names)
    note(f"DOCKER laufend={len(names)} fremd={len(foreign)}")
    if foreign:
        raise spike.RunFailed("a foreign container runs; nothing was started (wait, then ask)")
    if other_stack_running(target.name, names):
        raise spike.RunFailed("the other instance runs; one at a time")
    free_gb = spike.free_host_memory_gb(spike.host_memory_probe())
    free_kib = round(free_gb * 1024**2)
    line = ram_line(free_kib)
    note(line)
    if line.endswith("gate=rot"):
        raise spike.RunFailed("RAM gate shut; nothing was started")


def up(target: Target) -> None:
    spike.section(f"up {target.name}")
    docker_gate(target)
    if target.name == "nc34":
        out = spike.run(
            ["docker", "compose", "-f", str(NC34_COMPOSE), "up", "-d", "--wait"],
            env={"NC_EXAPP_NEXTCLOUD_IMAGE": NC34_IMAGE},
        )
        note(f"docker compose up -> {len(out.splitlines())} Zeilen")
    else:
        for name in NC35_CONTAINERS:
            note(f"docker start {name} -> {spike.docker('start', name).strip()}")
    spike.wait_for_http(target.base_url)
    spike.wait_for_install(target.container)


def stop(target: Target) -> None:
    spike.section(f"stop {target.name}")
    if target.name == "nc34":
        spike.run(["docker", "compose", "-f", str(NC34_COMPOSE), "stop"], check=False)
    else:
        for name in NC35_CONTAINERS:
            spike.docker("stop", name, check=False)
    own = [name for name in running_names() if name.startswith(target.stack_prefix)]
    note(f"DOCKER ende eigene={len(own)}")


# --- main ----------------------------------------------------------------------------------------


def classify_fixture(path: Path, own: str) -> None:
    for number, book in enumerate(classify_home(path.read_bytes(), own), start=1):
        note(format_line("fixture", "keine", f"buch-{number}", "-", book.line_fields()))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("up", "stop", "live", "teardown"):
        command = sub.add_parser(name)
        command.add_argument("--instance", choices=sorted(TARGETS), required=True)
        command.add_argument("--out", type=Path, required=True)
        if name in ("live", "teardown"):
            command.add_argument("--env-file", type=Path, required=True)
        if name == "live":
            command.add_argument("--steps", default=",".join(STEPS))
    fixture = sub.add_parser("classify")
    fixture.add_argument("--fixture", type=Path, required=True)
    fixture.add_argument("--own", default="", help="the account id the fixture belongs to")
    args = parser.parse_args(argv)

    if args.command == "classify":
        classify_fixture(args.fixture, args.own)
        return 0
    header = f"# contacts_measure.py {args.command} {args.instance} {spike.now_stamp()}"
    target = TARGETS[args.instance]
    code = 0
    try:
        if args.command == "up":
            up(target)
        elif args.command == "stop":
            stop(target)
        else:
            env = spike.read_env_file(args.env_file)
            remember_env(env)
            if args.command == "teardown":
                teardown(target)
            else:
                steps = [step.strip() for step in args.steps.split(",") if step.strip()]
                asyncio.run(live(target, env, steps))
    except spike.RunFailed as failure:
        note(f"ABBRUCH {failure}")
        code = 1
    finally:
        spike.write_protocol(args.out, header)
    return code


if __name__ == "__main__":
    sys.exit(main())

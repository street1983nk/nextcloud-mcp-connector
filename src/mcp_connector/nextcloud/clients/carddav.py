"""CardDAV client: address book discovery, a filtered ``addressbook-query`` and one new card.

Three decisions carry this module.

**The path has a ``users/`` segment.** Address books live under
``addressbooks/users/<uid>/<addressbookUri>/`` while calendars live under
``calendars/<uid>/<calendarUri>/``. The address book root is a plain collection named
``users`` below ``addressbooks``, and the difference is a classic source of a 404 that
reads like "this account has no contacts". Verified against
``apps/dav/lib/RootCollection.php`` and ``CardDAV/AddressBookRoot.php``.

**The server filters, not this process.** The query carries one filter with a
``text-match`` per property and a result limit, so a large address book stays a small
answer (threat T-01-58). Downloading every card and matching locally would be both slower
and less correct: the ``i;unicode-casemap`` collation is the server's job.

**Every request body is built with lxml and every card is read with vobject.** A search
term that contains ``&`` or ``<`` cannot close a tag this way (threat T-01-53), and RFC
6350 escaping, line folding and multi value properties stay with the library that knows
them (D-17, threat T-01-55). There is no XML literal and no regular expression in this
file.

What this module sends: PROPFIND for the address book list and the write target list,
REPORT for the search, GET for the read back of a new card, and exactly one write, the PUT
of :func:`put_new_card`. That PUT carries ``If-None-Match: *``, so a card that already has
the name answers 412 instead of being replaced, and a taken UID answers 409 (CONT-03). No
request of this module removes, renames, duplicates or changes the properties of anything.

Until phase 36 this module only read, held by a grep over the whole file (threat T-01-57).
T-01-57 was replaced in phase 36 by T-36-01, see docs/threat-model.md: exactly one
create-only write in the contacts client. Two tests hold it, written independently of each
other: ``test_the_module_has_exactly_one_create_only_write`` in
``tests/unit/test_carddav_client.py`` reads the syntax tree without docstrings, and
``test_contact_writes_are_create_only`` with ``EXPECTED_PUT_CALLS`` in
``tests/contract/test_no_destructive_calls.py`` pins the same call from the code base gate.
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote, unquote, urlsplit

import httpx
import vobject
from lxml import etree
from vobject.base import ParseError

from ... import config
from ...errors import REASON_PERMISSION_DENIED, REASON_UNKNOWN_ID, ConflictError, ToolError
from ..credentials import Credentials
from . import caldav, shared_names, xml

#: Everything below the CardDAV root of one user. The ``users/`` segment is not a typo.
DAV_ADDRESSBOOKS_PREFIX = "/remote.php/dav/addressbooks/users/"

#: sabre accepts ``anyof`` and ``allof`` here and answers 400 for anything else.
FILTER_TEST = "anyof"

#: Case and accent insensitive matching, as the CardDAV default collation prescribes.
COLLATION = "i;unicode-casemap"

#: The properties a search term is matched against. Order is the order in the body.
SEARCH_PROPERTIES = ("FN", "EMAIL")

#: URI prefixes of the address books Nextcloud generates for every account: the system
#: directory of all accounts and the "recently contacted" collection of the Contacts
#: interaction app. Neither is a book the user created (see :func:`parse_addressbook_home`).
GENERATED_PREFIXES = ("z-server-generated--", "z-app-generated--")

_URI_HINT = (
    "Use an address book exactly as contacts_search reports it, for example 'contacts'. "
    "An address book name is one path segment, not a path."
)

_NO_ADDRESSBOOK = (
    "No address book found for this account.",
    (
        "Ask the user to open the Contacts app once in Nextcloud, or an administrator "
        "to run 'occ dav:create-addressbook <user> contacts'."
    ),
)

_TERM_HINT = "Give at least one word, for example a last name or a part of a mail address."

#: The vCard version of a new card (plan 36-03, measured in 36-02: sabre stores it as sent
#: and repairs nothing when VERSION, UID and one FN are present).
VCARD_VERSION = "4.0"

#: Privileges that allow adding a card to a book, at least one of them. Measured in 36-02
#: on Nextcloud 34.0.3 and 35: own books and writable shares carry ``bind`` and ``write``,
#: read only shares and the system directory carry neither, the interaction book carries
#: ``unbind`` only. ``write-properties`` does not count, it stands on read only shares too.
WRITE_PRIVILEGES = frozenset({"bind", "write", "all"})

#: ``oc:read-only`` texts that do not make a book read only. Measured in 36-02: the
#: property is missing on own books and empty on a writable share; ``1`` on read only ones.
_NOT_READ_ONLY = ("", "0", "false")

_OWNER_PRINCIPAL = f"{{{xml.OC}}}owner-principal"
_READ_ONLY = f"{{{xml.OC}}}read-only"
_INVITE = f"{{{xml.OC}}}invite"
_PRIVILEGE_SET = f"{{{xml.DAV}}}current-user-privilege-set"
_PRINCIPAL_USERS = "principals/users/"
_SHARED_MARKER = shared_names.SHARED_MARKER
#: How a book shared into the account is named when its name cannot be cut safely.
SHARED_LABEL = shared_names.SHARED_ADDRESS_BOOK


def public_name(display_name: str, *, shared: bool, owner_display: str | None = None) -> str:
    """The name of a book for answers and messages, without the owner of a shared book.

    A thin wrapper around :func:`shared_names.public_name` with the neutral word of the
    contacts family. Nextcloud shows a book shared into the account as
    "<name> (<owner display name>)"; exactly " (<owner_display>)" is cut off, where
    ``owner_display`` is the ``owner-displayname`` of the discovery. Without it, or when the
    name does not end that way, the book is shown generically (ENTSCHEID t-36-f-07, which
    replaced the parenthesis rule of T-36-F-05 after T-36-F-07). A book without a display
    name falls back to its URI in the discovery; on a shared book that carries the account
    id of its owner, so it is shown generically too (T-36-F-01, T-36-F-02).
    """
    return shared_names.public_name(
        display_name, shared=shared, neutral=SHARED_LABEL, owner_display=owner_display
    )


@dataclass(frozen=True, slots=True)
class AddressBookRef:
    """One address book of the user: its URI on the wire and its name for humans.

    ``owner_display`` is the ``owner-displayname`` of the discovery, read only to cut it
    from the name of a shared book; it stays out of the repr.
    """

    uri: str
    display_name: str
    owner_display: str = field(default="", repr=False)

    @property
    def label(self) -> str:
        """The name to show; a book shared into the account carries the marker in its URI."""
        return shared_names.public_name(
            self.display_name,
            shared=_SHARED_MARKER in self.uri,
            neutral=SHARED_LABEL,
            owner_display=self.owner_display,
        )


def addressbooks_home_url(creds: Credentials) -> str:
    """The CardDAV home collection of the authenticated user."""
    return f"{creds.base_url}{DAV_ADDRESSBOOKS_PREFIX}{quote(creds.account, safe='')}/"


def addressbook_url(creds: Credentials, addressbook_uri: str) -> str:
    """The URL of one address book collection, with the URI checked and quoted."""
    segment = safe_segment(addressbook_uri, "address book")
    return f"{addressbooks_home_url(creds)}{quote(segment, safe='')}/"


def safe_segment(value: str, what: str) -> str:
    """Return a single path segment or raise (threat T-01-59, path traversal).

    Runs before the URL is built, so a name with a separator never becomes a path. The
    tool layer additionally only ever passes URIs that the discovery reported, so this is
    the second of two locks on the same door.
    """
    raw = (value or "").strip()
    if not raw:
        raise ToolError(message=f"No {what} was given.", hint=_URI_HINT)
    # The value itself stays out of every message: a discovered URI of a shared book carries
    # the account id of its owner (T-36-F-04).
    if raw in (".", ".."):
        raise ToolError(message=f"The {what} name is a dot path segment.", hint=_URI_HINT)
    if "/" in raw or "\\" in raw:
        raise ToolError(
            message=f"The {what} name contains a path separator.",
            hint=_URI_HINT,
        )
    if any(ord(char) < 32 or ord(char) == 127 for char in raw):
        raise ToolError(
            message=f"The {what} name contains a control character.",
            hint=_URI_HINT,
        )
    return raw


def build_discovery_body() -> bytes:
    """Build the PROPFIND body of the address book discovery.

    ``owner-displayname`` is asked for so a shared book can be named without its owner
    (ENTSCHEID t-36-f-07, :mod:`shared_names`).
    """
    root = etree.Element(
        f"{{{xml.DAV}}}propfind",
        nsmap={"d": xml.DAV, "card": xml.CARD, "nc": shared_names.NS_NEXTCLOUD_COM},
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    etree.SubElement(prop, f"{{{xml.DAV}}}displayname")
    etree.SubElement(prop, f"{{{xml.DAV}}}resourcetype")
    etree.SubElement(prop, shared_names.OWNER_DISPLAY_PROP)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


def build_addressbook_query(term: str, limit: int) -> bytes:
    """Build the ``addressbook-query`` body for one search term.

    Exactly one filter element, because sabre parses one and answers 400 for a second.
    The term itself never becomes markup: lxml writes it as text and escapes it.
    """
    needle = (term or "").strip()
    if not needle:
        raise ToolError(message="The search term is empty.", hint=_TERM_HINT)
    if limit < 1:
        raise ToolError(
            message=f"The result limit must be at least 1 (got {limit}).",
            hint="Leave the limit out to use the default.",
        )

    root = etree.Element(f"{{{xml.CARD}}}addressbook-query", nsmap={"d": xml.DAV, "card": xml.CARD})
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    etree.SubElement(prop, f"{{{xml.DAV}}}getetag")
    etree.SubElement(prop, f"{{{xml.CARD}}}address-data")

    filter_element = etree.SubElement(root, f"{{{xml.CARD}}}filter", test=FILTER_TEST)
    for name in SEARCH_PROPERTIES:
        prop_filter = etree.SubElement(filter_element, f"{{{xml.CARD}}}prop-filter", name=name)
        match = etree.SubElement(
            prop_filter,
            f"{{{xml.CARD}}}text-match",
            attrib={"collation": COLLATION, "match-type": "contains"},
        )
        match.text = needle

    limit_element = etree.SubElement(root, f"{{{xml.CARD}}}limit")
    nresults = etree.SubElement(limit_element, f"{{{xml.CARD}}}nresults")
    nresults.text = str(limit)

    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


async def discover_addressbooks(
    client: httpx.AsyncClient, creds: Credentials
) -> list[AddressBookRef]:
    """List the address books of the user, one request.

    An account without a single address book is an error with a way out, not an empty
    list: ``occ user:add`` does not fire the event that creates the default address book,
    so "no address book" and "no matching contact" look identical from the outside
    (pitfall 3).
    """
    home = addressbooks_home_url(creds)
    response = await client.request(
        "PROPFIND",
        home,
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=build_discovery_body(),
        auth=creds.auth(),
    )
    _check(response, "the address book list")

    books = parse_addressbook_home(response.content, home_path=urlsplit(home).path)
    if not books:
        message, hint = _NO_ADDRESSBOOK
        raise ToolError(message=message, hint=hint)
    return books


def parse_addressbook_home(body: str | bytes, home_path: str = "") -> list[AddressBookRef]:
    """Read a discovery Multi-Status and keep only real address book collections.

    Dropped: the home collection itself and every collection whose resource type does not
    carry ``card:addressbook``. A plain folder below the home is not an address book, and
    querying it would answer 415 instead of a useful error.

    Also dropped: the generated collections. Every account that has ever authenticated
    carries ``z-server-generated--system`` (the directory of all accounts of the instance)
    and ``z-app-generated--contactsinteraction--recent`` (whoever the user wrote to
    lately). Both are address books to sabre, and neither is a book the user keeps. Two
    reasons to leave them out here: they would make the "this account has no address book"
    case unreachable on every real server, and the account directory of a whole
    organisation is not something an assistant should receive as a side effect of a name
    search (threat T-01-56). Reading the directory on purpose is a separate decision with
    its own parameter, not a default.
    """
    root = xml.parse_root(body)
    if root.tag != f"{{{xml.DAV}}}multistatus":
        raise ToolError(
            message="Expected a DAV Multi-Status response for the address book list.",
            hint="Check that the base URL points at Nextcloud itself and not at a login page.",
        )

    home = (home_path or "").rstrip("/")
    found: list[AddressBookRef] = []
    for response in root.findall(f"{{{xml.DAV}}}response"):
        href_element = response.find(f"{{{xml.DAV}}}href")
        href = (href_element.text or "").strip() if href_element is not None else ""
        path = urlsplit(href).path.rstrip("/")
        if not path or (home and path == home):
            continue

        props = _ok_props(response)
        if props is None or not _is_addressbook(props):
            continue

        uri = unquote(path.rsplit("/", 1)[-1])
        if not uri or uri.startswith(GENERATED_PREFIXES):
            continue
        name_element = props.find(f"{{{xml.DAV}}}displayname")
        display_name = (name_element.text or "").strip() if name_element is not None else ""
        found.append(
            AddressBookRef(
                uri=uri,
                display_name=display_name or uri,
                owner_display=shared_names.owner_display_of(
                    props.find(shared_names.OWNER_DISPLAY_PROP)
                ),
            )
        )
    return found


def _ok_props(response: etree._Element) -> etree._Element | None:
    """Return the ``d:prop`` of the 2xx propstat, or ``None`` if there is none."""
    for propstat in response.findall(f"{{{xml.DAV}}}propstat"):
        status = propstat.find(f"{{{xml.DAV}}}status")
        text = (status.text or "") if status is not None else ""
        if text and " 2" not in text:
            continue
        prop = propstat.find(f"{{{xml.DAV}}}prop")
        if prop is not None and len(prop):
            return prop
    return None


def _is_addressbook(props: etree._Element) -> bool:
    resourcetype = props.find(f"{{{xml.DAV}}}resourcetype")
    if resourcetype is None:
        return False
    types = {str(child.tag) for child in resourcetype if isinstance(child.tag, str)}
    return f"{{{xml.CARD}}}addressbook" in types


# --------------------------------------------------------------------------------------
# Building a new card (CONT-04)
# --------------------------------------------------------------------------------------


def has_forbidden_char(value: str) -> bool:
    """Whether a text value carries a character a card value may not hold.

    True for every character below U+0020 (TAB, CR and LF included), U+007F, the C1
    controls U+0080 to U+009F, the Unicode line and paragraph separators U+2028 and U+2029,
    and for a value that cannot be encoded as UTF-8 (a lone surrogate). The tool layer and
    :func:`build_vcard` both call this one function, so the two checks cannot drift apart.
    """
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return True
    for char in value:
        code = ord(char)
        if code < 0x20 or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029):
            return True
    return False


def build_vcard(
    *,
    uid: str,
    full_name: str,
    emails: Sequence[str],
    phones: Sequence[str],
    organization: str | None,
    prodid: str,
) -> bytes:
    """Build the card the create path sends, as UTF-8 bytes with CRLF line ends.

    One ``VERSION:4.0``, one ``PRODID``, one ``UID``, one ``FN``, one ``EMAIL`` line per
    address, one ``TEL`` line per number and at most one ``ORG`` with a single component.
    No parameter (``TYPE=`` and the like) comes from an input. vobject escapes ``;``, ``,``,
    ``\\`` and line breaks and folds at 75 bytes without splitting a character; the
    character check in front of it refuses what vobject would let through unchanged (NUL,
    BEL, TAB, VT, DEL, see pitfall 4 of 36-RESEARCH.md). A refusal raises ``ValueError``
    before anything is built; nothing is quietly removed (D-31-08).
    """
    _require_text(uid, "uid")
    _require_text(prodid, "prodid")
    _require_text(full_name, "full_name")
    for address in emails:
        _require_text(address, "emails")
    for number in phones:
        _require_text(number, "phones")
    if organization:
        _require_text(organization, "organization")

    card = vobject.vCard()
    card.add("version").value = VCARD_VERSION
    card.add("prodid").value = prodid
    card.add("uid").value = uid
    card.add("fn").value = full_name
    for address in emails:
        card.add("email").value = address
    for number in phones:
        card.add("tel").value = number
    if organization:
        # A list with one element: ORG is structured, and the separator inside the name
        # is escaped instead of starting a second component.
        card.add("org").value = [organization]
    return card.serialize().encode("utf-8")


def _require_text(value: str, field: str) -> None:
    if not value.strip():
        raise ValueError(f"An empty value is not allowed in {field}.")
    if has_forbidden_char(value):
        raise ValueError(f"A control or line separator character is not allowed in {field}.")


# --------------------------------------------------------------------------------------
# Where a new card may go (CONT-02)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class WriteTarget:
    """One address book of the home, with what the create path needs to know about it.

    ``uri`` is for request URLs only: on a shared book it carries the account id of its
    owner, so it stays out of every answer, message and hint; ``display_name`` is the name
    that may be shown. ``own`` is a book of this account, ``writable`` allows adding a card,
    ``shared_out`` is an own book this account shares with others, ``generated`` is one of
    the books Nextcloud creates by itself (system directory, recently contacted).
    ``owner_display`` is the ``owner-displayname`` of the discovery, read only to cut it
    from the name of a shared book (:mod:`shared_names`); it stays out of the repr.
    """

    uri: str
    display_name: str
    own: bool
    writable: bool
    shared_out: bool
    generated: bool
    owner_display: str = field(default="", repr=False)


def build_write_discovery_body() -> bytes:
    """The PROPFIND body of the write target discovery.

    A body of its own: the discovery of contacts_search asks for less (byte pin in
    ``tests/unit/test_carddav_write_discovery.py``). Both ask for ``owner-displayname``
    (ENTSCHEID t-36-f-07, :mod:`shared_names`).
    """
    root = etree.Element(
        f"{{{xml.DAV}}}propfind",
        nsmap={"d": xml.DAV, "oc": xml.OC, "card": xml.CARD, "nc": shared_names.NS_NEXTCLOUD_COM},
    )
    prop = etree.SubElement(root, f"{{{xml.DAV}}}prop")
    etree.SubElement(prop, f"{{{xml.DAV}}}displayname")
    etree.SubElement(prop, f"{{{xml.DAV}}}resourcetype")
    etree.SubElement(prop, _PRIVILEGE_SET)
    etree.SubElement(prop, _OWNER_PRINCIPAL)
    etree.SubElement(prop, _READ_ONLY)
    etree.SubElement(prop, _INVITE)
    etree.SubElement(prop, shared_names.OWNER_DISPLAY_PROP)
    return etree.tostring(root, xml_declaration=True, encoding="utf-8")


async def discover_write_targets(
    client: httpx.AsyncClient, creds: Credentials
) -> list[WriteTarget]:
    """List every address book of the account with its rights, one request.

    Generated books stay in the list, marked, so the caller can tell "only generated books"
    apart from "nothing at all". A home without a single address book is the same error
    with a way out as in :func:`discover_addressbooks` (pitfall 8 of 36-RESEARCH.md).
    """
    home = addressbooks_home_url(creds)
    response = await client.request(
        "PROPFIND",
        home,
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=build_write_discovery_body(),
        auth=creds.auth(),
    )
    _check(response, "the address book list")

    targets = parse_write_targets(
        response.content, home_path=urlsplit(home).path, own_account=creds.account
    )
    if not targets:
        message, hint = _NO_ADDRESSBOOK
        raise ToolError(message=message, hint=hint)
    return targets


def parse_write_targets(
    body: str | bytes, *, home_path: str, own_account: str
) -> list[WriteTarget]:
    """Read the write discovery Multi-Status into :class:`WriteTarget` entries.

    The rules, each tied to a measured line of 36-02:

    * ``own``: ``oc:owner-principal`` is missing or names ``own_account``, and the URI does
      not carry the share marker. Own books had no owner principal, shares a foreign one.
    * ``writable``: one of :data:`WRITE_PRIVILEGES` and an ``oc:read-only`` text in
      :data:`_NOT_READ_ONLY` (or none). Any other read-only text wins over the privileges.
    * ``shared_out``: ``oc:invite`` holds at least one ``oc:user`` entry.
    * ``generated``: the URI starts with one of :data:`GENERATED_PREFIXES`.

    The home collection itself and every collection that is no address book are dropped.
    """
    root = xml.parse_root(body)
    if root.tag != f"{{{xml.DAV}}}multistatus":
        raise ToolError(
            message="Expected a DAV Multi-Status response for the address book list.",
            hint="Check that the base URL points at Nextcloud itself and not at a login page.",
        )

    home = (home_path or "").rstrip("/")
    found: list[WriteTarget] = []
    for response in root.findall(f"{{{xml.DAV}}}response"):
        href = (response.findtext(f"{{{xml.DAV}}}href") or "").strip()
        path = urlsplit(href).path.rstrip("/")
        if not path or (home and path == home):
            continue
        uri = unquote(path.rsplit("/", 1)[-1])
        if not uri:
            continue
        props = _all_ok_props(response)
        if not _is_addressbook_props(props):
            continue

        name_element = props.get(f"{{{xml.DAV}}}displayname")
        display_name = (name_element.text or "").strip() if name_element is not None else ""
        read_only = props.get(_READ_ONLY)
        read_only_text = (read_only.text or "").strip().lower() if read_only is not None else ""
        found.append(
            WriteTarget(
                uri=uri,
                display_name=display_name or uri,
                own=_is_own(props.get(_OWNER_PRINCIPAL), own_account) and _SHARED_MARKER not in uri,
                writable=read_only_text in _NOT_READ_ONLY
                and bool(WRITE_PRIVILEGES & _granted(props.get(_PRIVILEGE_SET))),
                shared_out=_invite_entries(props.get(_INVITE)) > 0,
                generated=uri.startswith(GENERATED_PREFIXES),
                owner_display=shared_names.owner_display_of(
                    props.get(shared_names.OWNER_DISPLAY_PROP)
                ),
            )
        )
    return found


def _all_ok_props(response: etree._Element) -> dict[str, etree._Element]:
    """Every property of every 2xx propstat of one response, by its tag."""
    props: dict[str, etree._Element] = {}
    for propstat in response.findall(f"{{{xml.DAV}}}propstat"):
        status = propstat.find(f"{{{xml.DAV}}}status")
        text = (status.text or "") if status is not None else ""
        if text and " 2" not in text:
            continue
        prop = propstat.find(f"{{{xml.DAV}}}prop")
        if prop is None:
            continue
        for child in prop:
            if isinstance(child.tag, str):
                props[child.tag] = child
    return props


def _is_addressbook_props(props: dict[str, etree._Element]) -> bool:
    resourcetype = props.get(f"{{{xml.DAV}}}resourcetype")
    if resourcetype is None:
        return False
    return any(child.tag == f"{{{xml.CARD}}}addressbook" for child in resourcetype)


def _is_own(principal: etree._Element | None, own_account: str) -> bool:
    """No owner principal, or the principal of this very account id."""
    if principal is None:
        return True
    href = principal.find(f"{{{xml.DAV}}}href")
    text = ((href.text if href is not None else principal.text) or "").strip().strip("/")
    if not text:
        return True
    if _PRINCIPAL_USERS not in text:
        return False
    account = unquote(text.split(_PRINCIPAL_USERS, 1)[1].split("/", 1)[0])
    return bool(own_account) and account == own_account


def _granted(privilege_set: etree._Element | None) -> set[str]:
    """Local names of the DAV privileges in ``current-user-privilege-set``."""
    names: set[str] = set()
    if privilege_set is None:
        return names
    for privilege in privilege_set.findall(f"{{{xml.DAV}}}privilege"):
        for child in privilege:
            if isinstance(child.tag, str) and child.tag.startswith(f"{{{xml.DAV}}}"):
                names.add(etree.QName(child).localname)
    return names


def _invite_entries(invite: etree._Element | None) -> int:
    if invite is None:
        return 0
    return sum(1 for child in invite if child.tag == f"{{{xml.OC}}}user")


# --------------------------------------------------------------------------------------
# Writing a new card and reading it back (CONT-01, CONT-03)
# --------------------------------------------------------------------------------------

#: The sentences of the contacts family for the answers to a create-only PUT. ``{label}``
#: is the display name of the book, never its URI: the URI of a shared book carries the
#: account id of its owner. The 404 sentence does not claim the book is gone, because a
#: read only share, the system directory and a path of another account all answer 404
#: (measured in 36-02). The taken UID has its own sentence in :func:`_check_new_card`.
CARD_WORDING = caldav.WriteWording(
    replaced=(
        "Nextcloud reports that the write replaced an existing contact {name} (status {status})."
    ),
    replaced_hint=(
        "This server sends If-None-Match: * and expects a refusal instead. Report "
        "this instance: it does not honour the precondition."
    ),
    exists="A contact named {name} already exists in {label}.",
    exists_hint="Create the contact again; it gets a new name.",
    forbidden="No permission to write to the address book {label}.",
    forbidden_hint=(
        "Name one of your own address books, or ask the owner of this one for write permission."
    ),
    missing="The address book {label} was not found or does not allow writing.",
    missing_hint=(
        "Name an address book of this account that allows writing; an address book shared "
        "read only answers like a missing one."
    ),
    unsupported="Nextcloud rejected the contact card as an unsupported media type.",
    unsupported_hint=("This is a bug in this connector; please report it with the contact data."),
    what="the address book {label}",
    unexpected="Nextcloud answered the new contact with an unexpected status {status}.",
    unexpected_hint=(
        "Check the Nextcloud log for that request; the contact was probably not created."
    ),
)

#: How much of an error body the status check reads, at most (T-36-04-06).
_ERROR_BODY_LIMIT = 64 * 1024

#: The sentence of Nextcloud 34.0.0 for a taken UID, a 400 from ``CardDavBackend``
#: (36-RESEARCH.md). 34.0.3 and 35 answer 409 with :data:`_NO_UID_CONFLICT` instead
#: (measured in 36-02).
_UID_TAKEN_400 = "VCard object with uid already exists"

#: The precondition element of RFC 6352 section 6.3.2.1 below ``d:error``.
_NO_UID_CONFLICT = f"{{{xml.CARD}}}no-uid-conflict"


def card_url(creds: Credentials, addressbook_uri: str, object_name: str) -> str:
    """The URL of one card: both segments checked and quoted, below the account id."""
    segment = safe_segment(object_name, "object")
    return f"{addressbook_url(creds, addressbook_uri)}{quote(segment, safe='')}"


async def put_new_card(
    client: httpx.AsyncClient,
    creds: Credentials,
    addressbook_uri: str,
    object_name: str,
    vcard: bytes,
    label: str,
) -> dict[str, Any]:
    """Create one card that must not exist yet, in one request.

    ``If-None-Match: *`` is the whole overwrite protection and sabre evaluates it inside the
    same request, so there is no probe before it and no race after it. A refusal is not
    repeated and the request has no timeout of its own: a write that timed out may still
    have happened, and a second attempt would be a second card. ``label`` is the only name
    of the book a sentence carries; the result does not carry the URI either.
    """
    response = await client.put(
        card_url(creds, addressbook_uri, object_name),
        content=vcard,
        headers={"If-None-Match": "*", "Content-Type": "text/vcard; charset=utf-8"},
        auth=creds.auth(),
    )
    _check_new_card(response, label, object_name)
    return {
        "object_name": object_name,
        "etag": response.headers.get("etag", ""),
        "created": True,
    }


async def get_card(
    client: httpx.AsyncClient,
    creds: Credentials,
    addressbook_uri: str,
    object_name: str,
) -> str:
    """Read one card back as text, without a version in ``Accept``.

    sabre then answers vCard 3.0, the same form the search reads (36-02), so the read back
    goes through :func:`parse_vcard` exactly like a search hit. The sentences name the card,
    not the book, because the URI of a shared book carries the account id of its owner.
    """
    response = await client.get(card_url(creds, addressbook_uri, object_name), auth=creds.auth())
    _check(response, "the new contact card")
    if response.status_code != 200:
        raise ToolError(
            message=(
                "Nextcloud answered the read of the new contact card with an unexpected "
                f"status {response.status_code}."
            ),
            hint="Search for the contact with contacts_search to see whether it exists.",
        )
    return response.text


def _check_new_card(response: httpx.Response, label: str, object_name: str) -> None:
    """Translate the answer to the create-only PUT; 412 and a taken UID are conflicts.

    Not :func:`caldav._check_new_object`: that one reads every 409 as a missing collection,
    and here a 409 can also be a taken UID, which is a conflict and not a missing book.
    """
    status = response.status_code
    wording = CARD_WORDING
    fields = {"label": label, "name": object_name, "status": status}
    if status == 201:
        return
    if status in (200, 204):
        raise ToolError(
            message=wording.replaced.format(**fields),
            hint=wording.replaced_hint,
        )
    if status == 412:
        raise ConflictError(
            message=wording.exists.format(**fields),
            hint=wording.exists_hint,
        )
    if status in (400, 409) and _is_uid_conflict(status, response.content[:_ERROR_BODY_LIMIT]):
        raise ConflictError(
            message=f"A contact with this UID already exists in {label}; nothing was written.",
            hint="Create the contact again; it gets a new UID.",
        )
    if status == 403:
        raise ToolError(
            message=wording.forbidden.format(**fields),
            hint=wording.forbidden_hint,
            # Why the identifier sits at the status branches only: see the docstring of
            # ``_status_error`` in ``ocs.py`` (D-17).
            reason=REASON_PERMISSION_DENIED,
        )
    if status in (404, 409):
        raise ToolError(
            message=wording.missing.format(**fields),
            hint=wording.missing_hint,
            reason=REASON_UNKNOWN_ID,
        )
    if status == 415:
        raise ToolError(
            message=wording.unsupported.format(**fields),
            hint=wording.unsupported_hint,
        )
    _check(response, wording.what.format(**fields))
    raise ToolError(
        message=wording.unexpected.format(**fields),
        hint=wording.unexpected_hint,
    )


def _is_uid_conflict(status: int, head: bytes) -> bool:
    """Whether the first bytes of an error body say that the UID is taken.

    A 409 counts only with ``card:no-uid-conflict`` as a child element of ``d:error``, read
    with the hardened parser; a body that does not parse, carries a DTD or merely mentions
    the name in a text is sabre's other 409, a missing parent collection. A 400 counts only
    with the sentence of 34.0.0. ``head`` is already cut to :data:`_ERROR_BODY_LIMIT`.
    """
    if status == 400:
        return _UID_TAKEN_400 in head.decode("utf-8", errors="replace")
    try:
        root = etree.fromstring(head, parser=xml.hardened_parser())
    except (etree.XMLSyntaxError, ValueError):
        return False
    docinfo = root.getroottree().docinfo
    if docinfo.internalDTD is not None or docinfo.externalDTD is not None:
        return False
    return root.tag == f"{{{xml.DAV}}}error" and root.find(_NO_UID_CONFLICT) is not None


async def query_contacts(
    client: httpx.AsyncClient,
    creds: Credentials,
    addressbook_uri: str,
    term: str,
    limit: int,
    addressbook: str | None = None,
) -> list[dict[str, Any]]:
    """Search one address book on the server and return the stable contact shape."""
    body = build_addressbook_query(term, limit)
    url = addressbook_url(creds, addressbook_uri)
    response = await client.request(
        "REPORT",
        url,
        headers={"Depth": "1", "Content-Type": "application/xml"},
        content=body,
        auth=creds.auth(),
    )
    # The label and not the URI: the URI of a shared book carries its owner (T-36-F-02).
    label = addressbook or public_name(addressbook_uri, shared=_SHARED_MARKER in addressbook_uri)
    _check(response, f"the address book {label}")
    return parse_contacts(response.content, addressbook=label)


def parse_contacts(body: str | bytes, *, addressbook: str) -> list[dict[str, Any]]:
    """Turn a Multi-Status full of ``card:address-data`` into contacts."""
    contacts: list[dict[str, Any]] = []
    for _href, props in xml.parse_multistatus(body):
        card = props.get(f"{{{xml.CARD}}}address-data")
        if not card:
            continue
        contacts.extend(parse_vcard(card, addressbook=addressbook))
    return contacts


def parse_vcard(text: str, *, addressbook: str) -> list[dict[str, Any]]:
    """Read one ``card:address-data`` payload defensively.

    Every property is optional in practice, so nothing here assumes a field exists. A card
    that cannot be read at all is an error with a hint instead of a half filled contact:
    a wrong mail address is worse than a missing one.
    """
    try:
        cards = list(vobject.readComponents(text))
    except (ParseError, ValueError, UnicodeDecodeError) as exc:
        raise ToolError(
            message=f"Nextcloud returned a contact that could not be read ({exc}).",
            hint=(
                "Ask the user to check that contact in the Nextcloud Contacts app; "
                "it may be damaged."
            ),
        ) from None

    found: list[dict[str, Any]] = []
    for card in cards:
        if getattr(card, "name", "").upper() != "VCARD":
            continue
        found.append(
            {
                "full_name": _single(card, "fn"),
                "emails": _many(card, "email"),
                "phones": _many(card, "tel"),
                "organization": _organization(card),
                "addressbook": addressbook,
                "uid": _single(card, "uid"),
            }
        )
    return found


def _entries(card: Any, name: str) -> list[Any]:
    contents = getattr(card, "contents", None)
    if not isinstance(contents, dict):
        return []
    return list(contents.get(name, []))


def _single(card: Any, name: str) -> str:
    for entry in _entries(card, name):
        value = _as_text(getattr(entry, "value", ""))
        if value:
            return value
    return ""


def _many(card: Any, name: str) -> list[str]:
    values: list[str] = []
    for entry in _entries(card, name):
        value = _as_text(getattr(entry, "value", ""))
        if value and value not in values:
            values.append(value)
    return values


def _organization(card: Any) -> str:
    """``ORG`` is a structured property: company, unit, sub unit."""
    for entry in _entries(card, "org"):
        value = getattr(entry, "value", "")
        if isinstance(value, list | tuple):
            parts = [_as_text(part) for part in value]
            joined = ", ".join(part for part in parts if part)
            if joined:
                return joined
            continue
        text = _as_text(value)
        if text:
            return text
    return ""


def _as_text(value: Any) -> str:
    if isinstance(value, list | tuple):
        return ", ".join(_as_text(part) for part in value if _as_text(part))
    return str(value).strip() if value is not None else ""


def _check(response: httpx.Response, what: str) -> None:
    """Translate a Nextcloud status into message plus hint. No retry, ever (pitfall 8)."""
    status = response.status_code
    if status in (200, 207):
        return
    if 300 <= status < 400:
        raise ToolError(
            message=f"Nextcloud answered the request for {what} with a redirect ({status}).",
            hint=config.REDIRECT_HINT,
        )
    if status == 401:
        raise ToolError(
            message="Nextcloud rejected the app password.",
            hint=(
                "Generate a new app password in Nextcloud under Settings, Security, "
                "Devices and sessions, then restart the MCP server."
            ),
        )
    if status == 403:
        raise ToolError(
            message=f"No permission to read {what}.",
            hint="Ask the owner of that address book for read permission in Nextcloud.",
            # Why the identifier sits at the status branches only: see the docstring of
            # ``_status_error`` in ``ocs.py`` (D-17).
            reason=REASON_PERMISSION_DENIED,
        )
    if status == 404:
        raise ToolError(
            message=f"Nextcloud does not know {what}.",
            hint="Call contacts_search without an address book to see the ones this account has.",
            reason=REASON_UNKNOWN_ID,
        )
    if status == 429:
        raise ToolError(
            message="Nextcloud is rate limiting this server.",
            hint="Wait about a minute before the next call; do not repeat it immediately.",
        )
    if status >= 500:
        raise ToolError(
            message=f"Nextcloud reported a server error ({status}) for {what}.",
            hint="This is a problem on the Nextcloud side. Retry later or check its log.",
        )
    raise ToolError(
        message=f"Nextcloud answered with an unexpected status {status} for {what}.",
        hint="Retry once; if it persists, check the Nextcloud log for that request.",
    )

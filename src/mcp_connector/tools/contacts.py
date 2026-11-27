"""Contacts tools: searching the user's address books and adding one new card (D-07, TOOL-05).

Three properties of these tools are contract, not implementation detail.

**One way in, nothing else.** :func:`create` adds exactly one new card per call; there is
no path here to change or remove a card. The one write of the contacts family lives in
the client, ``carddav.put_new_card``, with ``If-None-Match: *`` on a fresh UUID; this
module sends nothing itself (threat T-36-01, which replaced T-01-57 in phase 36). Where
the card goes follows a rule of the owner, see :func:`_pick_target`: a book other people
see is a target only when the caller names it.

**All address books are asked at once.** A person can live in the private book, in a
shared team book or in both. Each request has its own timeout, and a book that fails is
listed under ``degraded`` instead of quietly shrinking the result (threat T-01-58).

**An account without an address book is not an empty result.** The client turns that case
into an error with a way out, and this tool lets it through unchanged: a user created with
``occ user:add`` has no address book at all, and "no book" answered as "no contacts" is
the kind of lie a model repeats with confidence (pitfall 3).

Deliberately absent: a capabilities check. CardDAV is part of the core ``dav`` app and the
Contacts app is only its web interface, so requiring the app would refuse to work on
instances where the tool works perfectly well. The honest precondition is "does a
collection exist", and the discovery answers exactly that.

Also deliberately absent: the raw vCard. The answer carries ``full_name``, ``emails``,
``phones``, ``organization``, ``addressbook`` and ``uid``, and empty fields are left out
entirely, because every key is paid for in every hit of every answer.
"""

import asyncio
import uuid
from collections.abc import Sequence
from typing import Any

import httpx

from ..errors import REASON_GUARD_TRIPPED, ToolError
from ..nextcloud import NcClients
from ..nextcloud.clients import carddav
from . import calendar

DEFAULT_LIMIT = 25
MAX_LIMIT = 100

#: Wall clock budget for one address book. A single slow collection must not hold the
#: answer hostage; it becomes a named degradation instead.
PER_ADDRESSBOOK_TIMEOUT = 20.0

#: Fields that are only reported when they carry something.
_OPTIONAL = ("emails", "phones", "organization", "uid")

_TERM_HINT = "Give at least one word, for example a last name or a part of a mail address."

#: The default address book Nextcloud creates for an account. Without a named book a new
#: card goes there when it is an own writable book nobody else sees (ENTSCHEID q-36-01).
DEFAULT_ADDRESSBOOK_URI = "contacts"

#: Caps of the create path (36-RULES.md section 10). They live here and not in the
#: schema: a schema cap costs bytes in every listing and fails as a validation error
#: instead of a sentence the model can act on.
MAX_TEXT_CHARS = 120
#: Nextcloud cuts indexed card values at 254 bytes (pitfall 7 of 36-RESEARCH.md).
MAX_TEXT_BYTES = 254
MAX_ENTRIES = 10
MIN_EMAIL_CHARS = 3
MAX_EMAIL_CHARS = 254
MAX_PHONE_CHARS = 64
MAX_ADDRESSBOOK_CHARS = 255

_NO_BOOK_WAY_OUT = carddav._NO_ADDRESSBOOK[1]
_SHARED_MARKER = carddav._SHARED_MARKER
_SHARED_LABEL = "a shared address book"


async def search(clients: NcClients, query: str, limit: int = DEFAULT_LIMIT) -> dict[str, Any]:
    """Search every address book of the user by name and mail address."""
    term = (query or "").strip()
    if not term:
        raise ToolError(message="The search term is empty.", hint=_TERM_HINT)

    # A limit outside the range is capped instead of refused: the model asked a legitimate
    # question with an unhelpful number, and an error would only cost a second round trip.
    capped = min(max(limit, 1), MAX_LIMIT)

    books = await carddav.discover_addressbooks(clients.client, clients.creds)

    results = await asyncio.gather(
        *(_query_one(clients, book, term, capped) for book in books),
        return_exceptions=True,
    )

    contacts: list[dict[str, Any]] = []
    degraded: list[dict[str, str]] = []
    for book, outcome in zip(books, results, strict=True):
        if isinstance(outcome, BaseException):
            degraded.append({"addressbook": book.display_name, "reason": _reason(outcome)})
            continue
        contacts.extend(outcome)

    if degraded and not contacts and len(degraded) == len(books):
        # Every book failed. Reporting an empty result here would be the worst of both
        # worlds: no data and no error the caller could act on.
        raise ToolError(
            message="None of the address books could be read.",
            hint="; ".join(item["reason"] for item in degraded),
        )

    contacts.sort(key=_sort_key)
    truncated = len(contacts) > capped
    contacts = contacts[:capped]

    result: dict[str, Any] = {
        "query": term,
        "count": len(contacts),
        "contacts": [_as_output(contact) for contact in contacts],
    }
    if truncated:
        result["truncated"] = True
    if degraded:
        result["degraded"] = degraded
    return result


async def _query_one(
    clients: NcClients,
    book: carddav.AddressBookRef,
    term: str,
    limit: int,
) -> list[dict[str, Any]]:
    async with asyncio.timeout(PER_ADDRESSBOOK_TIMEOUT):
        return await carddav.query_contacts(
            clients.client,
            clients.creds,
            book.uri,
            term,
            limit,
            addressbook=book.display_name,
        )


def _reason(exc: BaseException) -> str:
    """One sentence per failed address book. Unknown failures are bugs and stay loud."""
    if isinstance(exc, ToolError):
        return exc.message
    if isinstance(exc, TimeoutError | httpx.TimeoutException):
        return f"The address book did not answer within {PER_ADDRESSBOOK_TIMEOUT:.0f} seconds."
    if isinstance(exc, httpx.RequestError):
        return "The address book could not be reached."
    raise exc


def _sort_key(contact: dict[str, Any]) -> tuple[str, str]:
    return (contact.get("full_name", "").casefold(), contact.get("addressbook", ""))


def _as_output(contact: dict[str, Any]) -> dict[str, Any]:
    """Project one contact onto the stable answer shape, without the empty fields."""
    result: dict[str, Any] = {
        "full_name": contact.get("full_name", ""),
        "addressbook": contact.get("addressbook", ""),
    }
    for field in _OPTIONAL:
        value = contact.get(field)
        if value:
            result[field] = value
    return result


# --------------------------------------------------------------------------------------
# Adding one new card (CONT-01, CONT-02, CONT-04, CONT-05)
# --------------------------------------------------------------------------------------


async def create(
    clients: NcClients,
    *,
    full_name: str,
    emails: list[str] | None = None,
    phones: list[str] | None = None,
    organization: str | None = None,
    addressbook: str | None = None,
) -> dict[str, Any]:
    """Create one new contact card, where the rule or the caller says, or nowhere.

    Every input is checked before the first request; a value that does not fit is refused,
    not changed (D-31-08, 36-RULES.md section 10). The target is resolved against the
    discovery of this account only (:func:`_pick_target`). The card gets a fresh UUID as
    UID and object name and goes out through ``carddav.put_new_card``, then it is read back
    once. ``confirmed`` is true only when exactly one card with that UID came back; a read
    back that fails does not turn the write into a failure, or the model would create the
    contact a second time.
    """
    name, addresses, numbers, org, wanted = _validated(
        full_name, emails, phones, organization, addressbook
    )

    targets = await carddav.discover_write_targets(clients.client, clients.creds)
    target = _pick_target(targets, wanted)
    label = _shown(target)

    uid = str(uuid.uuid4())
    object_name = f"{uid}.vcf"
    vcard = carddav.build_vcard(
        uid=uid,
        full_name=name,
        emails=addresses,
        phones=numbers,
        organization=org,
        prodid=calendar.PRODID,
    )
    await carddav.put_new_card(
        clients.client, clients.creds, target.uri, object_name, vcard, label=label
    )

    stored = await _read_back(clients, target, object_name, uid)
    contact = stored or {
        "full_name": name,
        "emails": addresses,
        "phones": numbers,
        "organization": org or "",
        "addressbook": label,
        "uid": uid,
    }
    result = _as_output(contact)
    result["created"] = True
    result["confirmed"] = stored is not None
    return result


def _refused(message: str, hint: str) -> ToolError:
    """A refusal by a check of this server, before the request it would have hit."""
    return ToolError(message=message, hint=hint, reason=REASON_GUARD_TRIPPED)


def _validated(
    full_name: str,
    emails: Sequence[str] | None,
    phones: Sequence[str] | None,
    organization: str | None,
    addressbook: str | None,
) -> tuple[str, list[str], list[str], str | None, str | None]:
    """Every input against the caps, in one place, before any request."""
    _check_text(full_name, "full_name")
    addresses = _checked_emails(emails)
    numbers = _checked_phones(phones)
    if organization is not None:
        _check_text(organization, "organization")
    wanted: str | None = None
    if addressbook is not None:
        wanted = _checked_addressbook(addressbook)
    return full_name, addresses, numbers, organization, wanted


def _check_text(value: str, field: str) -> None:
    if not value.strip():
        raise _refused(f"{field} is empty.", f"Give a value for {field}, or leave it out.")
    _check_chars(value, field)
    if len(value) > MAX_TEXT_CHARS or len(value.encode("utf-8")) > MAX_TEXT_BYTES:
        raise _refused(
            f"{field} is longer than {MAX_TEXT_CHARS} characters or {MAX_TEXT_BYTES} bytes.",
            f"Shorten {field}; Nextcloud cuts longer values in its search index.",
        )


def _check_chars(value: str, field: str) -> None:
    if carddav.has_forbidden_char(value):
        raise _refused(
            f"{field} contains a control character or a line separator.",
            f"Remove line breaks, tabs and other control characters from {field}.",
        )


def _check_count(values: Sequence[str], field: str) -> None:
    if len(values) > MAX_ENTRIES:
        raise _refused(
            f"{field} has {len(values)} entries; at most {MAX_ENTRIES} are allowed.",
            f"Give at most {MAX_ENTRIES} entries in {field}.",
        )


def _checked_emails(emails: Sequence[str] | None) -> list[str]:
    values = list(emails or ())
    _check_count(values, "emails")
    seen: set[str] = set()
    for position, address in enumerate(values, start=1):
        field = f"emails entry {position}"
        if not address.strip():
            raise _refused(f"{field} is empty.", "Leave empty entries out of emails.")
        _check_chars(address, field)
        local, at, domain = address.partition("@")
        if (
            any(char.isspace() for char in address)
            or not MIN_EMAIL_CHARS <= len(address) <= MAX_EMAIL_CHARS
            or not at
            or not local
            or not domain
            or "@" in domain
        ):
            raise _refused(
                f"{field} is not a mail address.",
                "Give each address as name@domain, without spaces.",
            )
        key = address.casefold()
        if key in seen:
            raise _refused(f"{field} repeats an earlier address.", "Give each address once.")
        seen.add(key)
    return values


def _checked_phones(phones: Sequence[str] | None) -> list[str]:
    values = list(phones or ())
    _check_count(values, "phones")
    seen: set[str] = set()
    for position, number in enumerate(values, start=1):
        field = f"phones entry {position}"
        if not number.strip():
            raise _refused(f"{field} is empty.", "Leave empty entries out of phones.")
        _check_chars(number, field)
        if len(number) > MAX_PHONE_CHARS or not any(char.isdigit() for char in number):
            raise _refused(
                f"{field} is not a phone number.",
                f"Give each number with at least one digit and at most {MAX_PHONE_CHARS} "
                "characters, for example '+49 40 123456'.",
            )
        if number in seen:
            raise _refused(f"{field} repeats an earlier number.", "Give each number once.")
        seen.add(number)
    return values


def _checked_addressbook(addressbook: str) -> str:
    wanted = addressbook.strip()
    if not wanted:
        raise _refused(
            "addressbook is empty.",
            "Name an address book as contacts_search reports it, or leave addressbook out.",
        )
    _check_chars(addressbook, "addressbook")
    if len(addressbook) > MAX_ADDRESSBOOK_CHARS:
        raise _refused(
            f"addressbook is longer than {MAX_ADDRESSBOOK_CHARS} characters.",
            "Name an address book as contacts_search reports it.",
        )
    if wanted.casefold().startswith(carddav.GENERATED_PREFIXES):
        raise _refused(
            "That address book is generated by Nextcloud and does not take new contacts.",
            "Name one of your own address books, or leave addressbook out.",
        )
    return wanted


def _pick_target(targets: list[carddav.WriteTarget], wanted: str | None) -> carddav.WriteTarget:
    """The one book a new card goes to, after ENTSCHEID q-36-01 (option b); not positional.

    A named book wins, resolved against the discovery only (:func:`_resolve`); it must not
    be generated and must allow writing, else it is refused before the request. An own book
    this account shares with others is fine when it is named.

    Without a name: ``contacts`` when it is an own, writable, not generated book that this
    account does not share with others; else exactly one own, writable, not generated book,
    and only when nobody else sees it; else an error with the names to choose from. A book
    shared into the account is only written to when it is named, and two own books stay
    "more than one" even when only one of them is private, because a choice that depends on
    the share state of the others would be unforeseeable. There is no fallback on "the
    only book at all" and none on the order of the multistatus (WR-04).
    """
    if wanted is not None:
        target = _resolve(targets, wanted)
        if target.generated:
            raise _refused(
                f"The address book {_quoted_label(target)} is generated by Nextcloud and "
                "does not take new contacts.",
                _writable_hint(targets),
            )
        if not target.writable:
            hint = _writable_hint(targets)
            if not target.own:
                hint = (
                    "It is shared with this account read only; ask its owner for write "
                    f"permission, or name another address book. {hint}"
                )
            raise _refused(
                f"The address book {_quoted_label(target)} does not allow writing for this "
                "account.",
                hint,
            )
        return target

    own = [entry for entry in targets if entry.own and entry.writable and not entry.generated]
    for entry in own:
        if entry.uri == DEFAULT_ADDRESSBOOK_URI and not entry.shared_out:
            return entry
    if len(own) == 1 and own[0].shared_out:
        raise _refused(
            f"The only own address book to write to, {_quoted_label(own[0])}, is shared with "
            "others, and an address book others can see is only written to when it is named.",
            f"To create the contact there, name it with addressbook={_quoted_label(own[0])}.",
        )
    if len(own) == 1:
        return own[0]
    raise _no_default_target(targets, own)


def _resolve(targets: list[carddav.WriteTarget], wanted: str) -> carddav.WriteTarget:
    """One book by its name, or an own book by its URI; casefolded, stripped.

    A shared book answers to the name its owner gave it (:func:`_shown`) and to its full
    display name as contacts_search reports it. Only against the discovery, never as a URL.
    The URI of a shared book carries the account id of its owner, so it does not resolve
    and no message carries it.
    """
    needle = wanted.strip().casefold()
    matches = [entry for entry in targets if needle in _names(entry)]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise ToolError(
            message=f"This account has no address book called {_quoted(wanted)}.",
            hint=_writable_hint(targets),
        )
    candidates = ", ".join(sorted(_candidate(entry) for entry in matches))
    raise ToolError(
        message=f"{_quoted(wanted)} matches more than one address book.",
        hint=(
            f"Matching address books: {candidates}. Name an own one by its uri, or rename "
            "one of them in the Contacts app."
        ),
    )


def _no_default_target(
    targets: list[carddav.WriteTarget], own: list[carddav.WriteTarget]
) -> ToolError:
    if own:
        message = (
            "This account has more than one own address book to write to, so addressbook "
            "has to be named."
        )
    elif any(entry.writable and not entry.generated for entry in targets):
        message = (
            "This account has no own address book to write to, and a shared address book "
            "is only written to when it is named."
        )
    else:
        return ToolError(
            message="This account has no own address book to write to.",
            hint=_NO_BOOK_WAY_OUT,
        )
    return ToolError(message=message, hint=_writable_hint(targets))


def _writable_hint(targets: list[carddav.WriteTarget]) -> str:
    names = sorted(
        _shown(entry) if entry.own else f"{_shown(entry)} (shared)"
        for entry in targets
        if entry.writable and not entry.generated
    )
    if not names:
        return _NO_BOOK_WAY_OUT
    return (
        "Name the address book with addressbook=<name>. Writable address books: "
        f"{', '.join(names)}."
    )


def _candidate(entry: carddav.WriteTarget) -> str:
    if entry.own:
        return f"{_shown(entry)} (uri {entry.uri})"
    return f"{_shown(entry)} (shared)"


def _names(entry: carddav.WriteTarget) -> set[str]:
    """The casefolded names a book answers to; never the URI of a shared book."""
    names: set[str] = set()
    if entry.own:
        names.update((entry.display_name.casefold(), entry.uri.casefold()))
    elif _SHARED_MARKER not in entry.display_name:
        names.add(entry.display_name.casefold())
    shown = _shown(entry)
    if shown != _SHARED_LABEL:
        names.add(shown.casefold())
    return names


def _shown(entry: carddav.WriteTarget) -> str:
    """The name of a book for answers and messages, without the owner of a shared book.

    Nextcloud shows a book shared into the account as "<name> (<owner display name>)";
    the trailing group in parentheses is the owner and is cut off, on shared books only.
    A book without a display name falls back to its URI in the discovery; on a shared book
    that would carry the account id of its owner. Both, and a shared name that is empty
    without the owner, are shown generically instead.
    """
    name = entry.display_name
    if _SHARED_MARKER in name:
        return _SHARED_LABEL
    if entry.own or not name.endswith(")"):
        return name
    start = _group_start(name)
    if start is not None and (start == 0 or name[start - 1] == " "):
        name = name[:start].strip()
    return name or _SHARED_LABEL


def _group_start(name: str) -> int | None:
    """Where the group in parentheses that ends ``name`` opens, nested groups included."""
    depth = 0
    for index in range(len(name) - 1, -1, -1):
        if name[index] == ")":
            depth += 1
        elif name[index] == "(":
            depth -= 1
            if depth == 0:
                return index
    return None


def _quoted_label(entry: carddav.WriteTarget) -> str:
    return repr(_shown(entry))


def _quoted(value: str) -> str:
    """Echo a name the caller sent, unless it carries the account id of a book owner."""
    if _SHARED_MARKER in value:
        return "that name"
    return repr(value.strip())


async def _read_back(
    clients: NcClients, target: carddav.WriteTarget, object_name: str, uid: str
) -> dict[str, Any] | None:
    """Read the new card once; the contact only when exactly one card with ``uid`` came back."""
    try:
        text = await carddav.get_card(clients.client, clients.creds, target.uri, object_name)
        cards = carddav.parse_vcard(text, addressbook=_shown(target))
    except (ToolError, TimeoutError, httpx.TimeoutException, httpx.RequestError):
        return None
    if len(cards) != 1 or cards[0].get("uid") != uid:
        return None
    return cards[0]

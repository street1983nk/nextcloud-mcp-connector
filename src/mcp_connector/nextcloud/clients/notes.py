"""Notes REST v1 client: read, create and the settings, and nothing else.

The API lives at ``/index.php/apps/notes/api/v1`` and is an ordinary app route, not an OCS
route: the answer is the bare object and a failure is ``{"status": 4xx, "message": "..."}``,
which is why every response here goes through :func:`ocs.parse_app_json` and never through
the OCS envelope parser (pitfall 9).

``OCS-APIRequest: true`` goes out anyway, although the Notes documentation only asks for
``Accept: application/json``. It costs one header and it turns the browser login page that
an unauthenticated call would otherwise receive into a plain 401, which is the difference
between an actionable message and a parser guessing at HTML.

There is deliberately no update and no delete function. The server promise is that it
cannot overwrite or remove anything, and the cheapest way to keep a promise like that is to
never write the code that could break it (TOOL-09, threat T-01-41).
"""

from typing import Any

import httpx

from ... import ids
from ...errors import (
    REASON_PERMISSION_DENIED,
    REASON_TIMEOUT,
    REASON_UNREACHABLE,
    ConflictError,
    ToolError,
)
from ..credentials import Credentials
from . import dav, ocs

#: Base path of the Notes REST API. The ``index.php`` is not optional on every instance.
NOTES_API_PREFIX = "/index.php/apps/notes/api/v1"

#: Web route of a single note, used for the ``url`` field of every answer.
NOTES_WEB_PREFIX = "/index.php/apps/notes/note"

#: The API generation this client speaks. Notes has published 1.0 up to 1.4 within it.
SUPPORTED_API_GENERATION = "1"

_HEADERS = {"OCS-APIRequest": "true", "Accept": "application/json"}


def api_url(creds: Credentials, path: str = "") -> str:
    """Build a Notes API URL; ``path`` is empty or starts with a slash."""
    if path and not path.startswith("/"):
        raise ValueError(f"a Notes path must start with a slash (got {path!r})")
    return f"{creds.base_url}{NOTES_API_PREFIX}{path}"


def web_url(creds: Credentials, note_id: str) -> str:
    """The link a human can open. Always built from the configured base URL."""
    return f"{creds.base_url}{NOTES_WEB_PREFIX}/{_path_id(note_id)}"


def check_api_version(versions: tuple[str, ...]) -> None:
    """Fail early when the instance no longer speaks the v1 API (assumption A5).

    An empty tuple is accepted: some Notes releases report no ``api_version`` at all, and
    refusing to work over a missing capability field would be a false negative.
    """
    if not versions:
        return
    if any(version.split(".", 1)[0] == SUPPORTED_API_GENERATION for version in versions):
        return
    listed = ", ".join(versions)
    raise ToolError(
        message=f"This Nextcloud offers the Notes API versions {listed}, not version 1.",
        hint=(
            "This server speaks the Notes API v1. Update the connector, or ask an "
            "administrator for a Notes version that still offers v1."
        ),
    )


async def get_note(client: httpx.AsyncClient, creds: Credentials, note_id: str) -> dict[str, Any]:
    """Read one note including its content."""
    note_id = _path_id(note_id)
    response = await client.get(
        api_url(creds, f"/notes/{note_id}"),
        headers=dict(_HEADERS),
        auth=creds.auth(),
    )
    return _as_note(ocs.parse_app_json(response, what=f"the note {note_id}"))


async def get_settings(client: httpx.AsyncClient, creds: Credentials) -> dict[str, Any]:
    """Read the Notes settings of this user; ``notesPath`` and ``fileSuffix`` matter here.

    Measured against Notes 6.1.0 on Nextcloud 35 (raw/27-04-notes-settings.txt):
    ``{"notesPath": "Notes", "fileSuffix": ".md", ...}``, the path relative to the home.
    """
    response = await client.get(
        api_url(creds, "/settings"),
        headers=dict(_HEADERS),
        auth=creds.auth(),
    )
    payload = ocs.parse_app_json(response, what="the Notes settings")
    if not isinstance(payload, dict):
        raise ToolError(
            message="Nextcloud answered with something that is not the Notes settings.",
            hint="Check that the Notes app is enabled and up to date on that instance.",
        )
    return payload


async def create_note(
    client: httpx.AsyncClient,
    creds: Credentials,
    *,
    title: str,
    content: str,
    category: str | None = None,
) -> dict[str, Any]:
    """Create a note and return the object the server stored, titles included."""
    body: dict[str, Any] = {"title": title, "content": content}
    if category:
        body["category"] = category

    response = await client.post(
        api_url(creds, "/notes"),
        json=body,
        headers={**_HEADERS, "Content-Type": "application/json"},
        auth=creds.auth(),
    )
    return _as_note(ocs.parse_app_json(response, what="the new note"))


async def update_note(
    client: httpx.AsyncClient,
    creds: Credentials,
    note_id: str,
    *,
    content: str,
    etag: str,
) -> dict[str, Any]:
    """Replace the text of one note, only while its validator still matches ``etag``.

    ``content`` is the only field this function writes. A PUT that names a title or a
    category makes the Notes app relocate the file, take its attachment folder along and
    remove the old category folder once it is empty (measured, ``NOTES-KATEGORIE`` in
    docs/spike-notes-move.md, M-N6), and no gate of this project can see that.

    ``etag`` goes through ``dav.normalize_etag`` before anything leaves this process: Notes
    compares the quoted form only, and without the header it checks nothing and overwrites.
    One request and no second attempt, whatever the answer. The returned note carries its
    new validator quoted, read from the body because Notes sets no ETag header on a PUT.

    Notes hashes the content into its validator, so two changes within one second got two
    validators in 53 of 53 measured pairs (``BEFUND A3``). A check for the same second on
    top of ``If-Match`` is therefore an additional precaution, not a necessity.
    """
    note_id = _path_id(note_id)
    etag = dav.normalize_etag(etag)
    try:
        response = await client.put(
            api_url(creds, f"/notes/{note_id}"),
            json={"content": content},
            # Spelled out, not spread from _HEADERS: the contract gate reads the literal.
            headers={
                "OCS-APIRequest": "true",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "If-Match": etag,
            },
            auth=creds.auth(),
        )
    except httpx.ConnectError:
        raise  # The connection never opened, so nothing about the outcome is open.
    except httpx.TimeoutException:
        raise ToolError(
            message=_unanswered(note_id), hint=_READ_AGAIN, reason=REASON_TIMEOUT
        ) from None
    except httpx.RequestError:
        raise ToolError(
            message=_unanswered(note_id), hint=_READ_AGAIN, reason=REASON_UNREACHABLE
        ) from None
    _check_change(response, note_id)
    return _changed_note(response, note_id)


#: The hint after every answer that leaves the stored note unknown or stale. The one way
#: forward is a new read, which also brings the ETag the next attempt needs.
_READ_AGAIN = (
    "Nothing was retried: read the note again with notes_read, then decide with its new etag."
)


def change_refused(note_id: str) -> ConflictError:
    """The one sentence for every conflict of a note change.

    It names the lock next to the change because Notes answers a running upload of the same
    file with 412 as well, on Nextcloud 33 and 35 alike (``BEFUND A9-NOTES-33``), so a 412
    does not prove that somebody edited the note. An unknown note gets the same sentence:
    otherwise the answer would tell which ids exist.
    """
    return ConflictError(
        message=(
            f"The note {note_id} is locked or has changed since it was read; nothing was written."
        ),
        hint=(
            "Read the note again with notes_read, then decide with its new etag. If the etag "
            "is still the same, the note is locked: try again in a moment."
        ),
    )


def _unanswered(note_id: str) -> str:
    """A write without an answer may still land, so it is never reported as a failure.

    Measured on Nextcloud 33 and 35 (``BEFUND VORBEDINGUNG-C``): a PUT this side gave up
    after one second wrote its text anyway once the lock on the note was released, in 6 of 6
    rounds on each. Only a new read can tell, so nothing is repeated here.
    """
    return f"Outcome unknown: Nextcloud did not answer the change of the note {note_id}."


def _check_change(response: httpx.Response, note_id: str) -> None:
    """Only a 200 is a change. Everything else is decided by the status alone.

    This runs before anything parses the answer, and it does not live in
    ``ocs._status_error`` for two reasons. ``ocs.parse_app_json`` opens the body first, and
    the body of a 412 is the complete stored note, content included. And a 412 branch in
    there would change the answers of every other app client of this package.

    The 423 was measured on Nextcloud 33 and 35 under a lock of the files_lock app, after
    about 4.5 seconds; the longest answer under any lock took 7.9 seconds, well inside the
    read timeout of 30 seconds, which is why the write has no timeout of its own
    (``BEFUND A9-NOTES-33``).
    """
    status = response.status_code
    if status == 200:
        return
    if status in (404, 412):
        raise change_refused(note_id)
    if status == 403:
        raise ToolError(
            message=f"No permission to change the note {note_id}.",
            hint="Ask the owner of the note for write permission in Nextcloud.",
            reason=REASON_PERMISSION_DENIED,
        )
    if status == 423:
        raise ToolError(
            message=f"The note {note_id} is locked in Nextcloud; nothing was written.",
            hint=(
                "Trying again only helps once the lock is released. Read the note again with "
                "notes_read then, and use its new etag."
            ),
        )
    if status == 507:
        raise ToolError(
            message=f"Not enough space in Nextcloud to change the note {note_id}.",
            hint="Free up quota in Nextcloud and try again.",
        )
    if 300 <= status < 400 or status in (401, 429):
        # These three have one sentence in this package, and it is raised off the status
        # line, before the body is opened.
        ocs.parse_app_json(response, what=f"the change of the note {note_id}")
    if status >= 500:
        raise ToolError(
            message=(
                f"Nextcloud reported a server error ({status}) for the change of the note "
                f"{note_id}; the outcome is unknown."
            ),
            hint=_READ_AGAIN,
        )
    raise ToolError(
        message=(
            f"Nextcloud answered the change of the note {note_id} with an unexpected status "
            f"{status}."
        ),
        hint=_READ_AGAIN,
    )


def _changed_note(response: httpx.Response, note_id: str) -> dict[str, Any]:
    """The note a 200 carries, with its validator quoted, or an open outcome.

    Only the note that was asked for, with a usable validator, proves the change. Any other
    body under a 200 may come from something in between, and the write may have landed all
    the same, so it is neither a success nor a failure. Notes sends the id as a number and
    the validator as a bare hash, on Nextcloud 33 and 35 alike.
    """
    try:
        note = _as_note(ocs.parse_app_json(response, what=f"the change of the note {note_id}"))
        etag = note.get("etag")
        if str(note.get("id")) == note_id.lstrip("0") and isinstance(etag, str):
            return {**note, "etag": dav.normalize_etag(etag)}
    except ToolError:
        pass  # Its text may quote the answer, and the answer is not repeated here.
    raise ToolError(
        message=(
            f"Outcome unknown: Nextcloud answered the change of the note {note_id} "
            "without the changed note."
        ),
        hint=_READ_AGAIN,
    )


def _path_id(value: str | int, what: str = "note id") -> str:
    """Ids are numeric in Notes; anything else is a bug or an attempt (T-01-63, IN-05).

    The tool layer checks this as well, but this is the one place in the client package
    where an identifier goes into a URL path, and a future second caller would not
    inherit the tool layer's check. Same guard as the Deck client keeps for its ids.
    """
    text = str(value).strip()
    if not text.isdigit():
        shown = ids.shown_value(value)
        raise ToolError(
            message=(
                f"{shown} is not a numeric {what}."
                if shown is not None
                else f"The given {what} is not numeric."
            ),
            hint="Use an id from notes_search; Notes addresses notes by number.",
        )
    return text


def _as_note(payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ToolError(
            message="Nextcloud answered with something that is not a note.",
            hint="Check that the Notes app is enabled and up to date on that instance.",
        )
    return payload

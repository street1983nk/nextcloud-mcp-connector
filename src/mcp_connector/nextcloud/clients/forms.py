"""Forms client: API v3 of the Forms app, its reads and its one create.

One app, one API generation, everything below ``/ocs/v2.php/apps/forms/api/v3/forms``. Both
mandatory OCS headers are set by :func:`ocs.ocs_get` and :func:`ocs.ocs_post`, and copied by
the one PATCH below, so this module has no header constant.

Three facts measured against Forms 5.4.5 on Nextcloud 34 decide how the answers are read:

*   a missing right answers 403 with an OCS envelope and an **empty** message, so the shared
    status mapping reports "no permission" without a quoted detail;
*   an unknown form id answers 404 with an **empty body** and ``Content-Type: text/html``.
    There is no envelope to parse, and the shared transport check explains such a 4xx by its
    status alone, so the answer is an unknown id and never the login page;
*   the owned list is the route without a ``type`` parameter, the shared list is
    ``type=shared``.

Four more measured facts decide how a form is created, and each one is a trap in the app:

*   ``POST /forms`` creates an **empty** form and answers its id; the title and the
    description are set by a PATCH on the new form;
*   ``newOption`` inserts its options one by one and **silently skips** one whose insert
    fails, so the answer is counted against the request and a difference stops the call;
*   a PATCH with empty ``keyValuePairs`` answers 403 on the form and 400 on a question, so
    :func:`_patch_created` is called with pairs that apply and with no empty set;
*   ``optionType`` goes out with every options request, because Forms 5.3.x without it
    stored the options untyped and did not show them.

The only PATCH of this whole code base is :func:`_patch_created`, called from
:func:`create_form` alone and only with paths built from ids that the POSTs of the same call
returned (issue 61). It carries only the keys of :data:`FORM_PATCH_KEYS` (title,
description) on a form and of :data:`QUESTION_PATCH_KEYS` (isRequired, name) on a question,
and refuses anything else before a request, ``ownerId`` and ``access`` above all. Nothing is
retried and nothing is removed: a create that stops leaves its form behind and names it,
together with how far it got.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import httpx

from ... import ids
from ...errors import REASON_PERMISSION_DENIED, ToolError
from ..credentials import Credentials
from . import ocs

__all__ = [
    "FORMS_PREFIX",
    "QuestionSpec",
    "create_form",
    "get_form",
    "list_forms",
    "list_submissions",
]

#: Forms API generation 3. The version is part of the route, so a change is a deliberate edit.
FORMS_PREFIX = "/apps/forms/api/v3/forms"

_SHAPE_HINT = "Check that the Forms app is enabled and up to date on that instance."

#: The keys the one PATCH may write into a form this call created (issue 61). Forms lets a
#: form PATCH open the form to all users through ``access`` and hand it to another account
#: through ``ownerId``; this server only names and describes what it just made.
FORM_PATCH_KEYS = frozenset({"title", "description"})

#: The keys the one PATCH may write into a question this call created (issue 61).
QUESTION_PATCH_KEYS = frozenset({"isRequired", "name"})


async def list_forms(
    client: httpx.AsyncClient,
    creds: Credentials,
    *,
    shared: bool,
) -> list[dict[str, Any]]:
    """List the forms this account owns, or the ones shared with it.

    ``shared`` is a keyword without a default so the caller decides visibly. The owned list
    sends no ``type`` at all; the shared one sends ``type=shared``.
    """
    params = {"type": "shared"} if shared else None
    response = await ocs.ocs_get(client, creds, FORMS_PREFIX, params=params)
    kind = "shared" if shared else "owned"
    return _as_list(ocs.parse_ocs(response, what=f"the list of {kind} forms"), what=f"{kind} forms")


async def get_form(
    client: httpx.AsyncClient,
    creds: Credentials,
    form_id: int,
) -> dict[str, Any]:
    """Read one form with its questions and options."""
    form = int(form_id)
    response = await ocs.ocs_get(client, creds, f"{FORMS_PREFIX}/{form}")
    return _as_dict(ocs.parse_ocs(response, what=f"the form {form}"), what="a form")


async def list_submissions(
    client: httpx.AsyncClient,
    creds: Credentials,
    form_id: int,
    *,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    """Read one window of the submissions of a form: ``{submissions, questions, ...}``.

    Only ``limit`` and ``offset`` are sent. The export formats and the text filter of the
    app are other routes and other questions.
    """
    form = int(form_id)
    response = await ocs.ocs_get(
        client,
        creds,
        f"{FORMS_PREFIX}/{form}/submissions",
        params={"limit": int(limit), "offset": int(offset)},
    )
    payload = ocs.parse_ocs(response, what=f"the submissions of the form {form}")
    return _as_dict(payload, what="a window of submissions")


@dataclass(frozen=True)
class QuestionSpec:
    """One question as the caller wants it, before any request for it is built.

    A container and nothing more: lengths, types and counts are the tool layer's question,
    not this one's (issue 61). The client trusts these five fields and the Forms app answers
    400 for what it does not accept.
    """

    type: str
    text: str
    required: bool
    options: tuple[str, ...]
    name: str


async def create_form(
    client: httpx.AsyncClient,
    creds: Credentials,
    *,
    title: str,
    description: str,
    questions: Sequence[QuestionSpec],
) -> dict[str, Any]:
    """Create one form with its questions and options, and read the finished form back.

    The sequence runs once and in this order: ``POST /forms`` creates the empty form and
    answers its id, one PATCH sets the title (and the description when there is one), every
    question is a POST of ``{type, text}`` followed by its PATCH when it is required or has a
    name and by its options request when it has options, and one final GET reads back what
    is there now. That read back is accepted only when it describes the form (integer id,
    title, question objects, empty ``shares``, closed ``access``): anything else is one more
    failure of the guarded block below and not a shape error for the caller to name (issue
    61).

    The 403 of the first POST leaves nothing behind to name: that is the administrator's
    switch on form creation. A deformed answer and a transport timeout are the other half —
    the request reached the server, an empty form may exist now and the call cannot name it,
    so both raise the one unknown-outcome error that says to look with ``forms_browse``
    before trying again. A server error on that first POST is the same unknown outcome: any
    HTTP status of 500 and above, or an OCS ``statuscode`` of 500 and above behind any
    status, 507 included, since Forms documents no 507 for this route and the shared 507
    advice ("free up quota, then try again") is the retry this error exists to prevent. 400,
    401, 403 and 429 keep their own answers. One attempt: a second one could place a second
    empty form in the account.

    Everything after that first POST is one guarded block. Any failure, a timeout and a
    deformed answer included, stops the call at once and raises one error that names the form
    left behind, its intended title and how many questions are stored completely (a question
    counts when its POST, its PATCH if any and its options if any all landed). The form is
    not removed again: this server holds no DELETE at all, so the hint points at the Forms
    app and at ``forms_browse`` instead.
    """
    try:
        response = await ocs.ocs_post(client, creds, FORMS_PREFIX, {})
        if _server_side(response):
            # A server error is no proof that the row was not inserted, and the shared
            # mapping would answer "Retry later" (5xx) or "then try again" (507): exactly the
            # retry that can place a second empty form. 507 is included on purpose, because
            # Forms documents no 507 for POST /forms, so one here comes from a layer in front
            # of or around the app and says nothing about the row (issue 61).
            raise _create_outcome_unknown() from None
        created = ocs.parse_ocs(response, what="the new form")
    except ToolError as exc:
        if exc.reason == REASON_PERMISSION_DENIED:
            raise _no_creation_right() from None
        raise
    except httpx.HTTPError as exc:
        # A transport timeout of the first POST is a write whose outcome is unknown, and a
        # bare timeout would read as "retry" in the common wrapper: the retry is exactly
        # what could place a second empty form in the account (issue 61).
        raise _create_outcome_unknown() from exc
    # A deformed answer is not "nothing left behind": the POST reached the server and the
    # empty form may exist, with no id in this answer to name it by (issue 61).
    try:
        form_id = _created_id(_as_dict(created, what="a form"), what="the new form")
    except ToolError as exc:
        raise _create_outcome_unknown() from exc

    form_path = f"{FORMS_PREFIX}/{form_id}"
    stored = 0
    try:
        pairs: dict[str, Any] = {"title": title}
        if description:
            pairs["description"] = description
        await _patch_created(client, creds, form_path, pairs, allowed=FORM_PATCH_KEYS)

        for spec in questions:
            response = await ocs.ocs_post(
                client, creds, f"{form_path}/questions", {"type": spec.type, "text": spec.text}
            )
            question = _as_dict(ocs.parse_ocs(response, what="the new question"), what="a question")
            question_id = _created_id(question, what="the new question")
            question_path = f"{form_path}/questions/{question_id}"
            updates: dict[str, Any] = {}
            if spec.required:
                updates["isRequired"] = True
            if spec.name:
                updates["name"] = spec.name
            if updates:
                await _patch_created(
                    client, creds, question_path, updates, allowed=QUESTION_PATCH_KEYS
                )
            if spec.options:
                await _post_options(client, creds, question_path, spec.options)
            stored += 1

        response = await ocs.ocs_get(client, creds, form_path)
        form = _as_dict(ocs.parse_ocs(response, what=f"the form {form_id}"), what="a form")
        # The read back is only a read back when it describes the form: an answer that lacks
        # one of its five truths is a deformed answer of this same guarded block and takes
        # the same way out, instead of a success answer carrying nulls (issue 61).
        _checked_read_back(form)
        return form
    except (ToolError, httpx.HTTPError) as exc:
        raise _unfinished_form(form_id, title, stored, len(questions)) from exc


async def _patch_created(
    client: httpx.AsyncClient,
    creds: Credentials,
    path: str,
    pairs: Mapping[str, Any],
    *,
    allowed: frozenset[str],
) -> None:
    """Write ``pairs`` into an object that this very call created a moment ago.

    The only PATCH of this code base, and a deliberate one (issue 61): it is called from
    :func:`create_form` alone and only with paths built from ids that the POSTs of the same
    call returned, so no path here can reach anything older than this call. The pairs are
    never empty either, because an empty ``keyValuePairs`` answers 403 on a form and 400 on a
    question: the caller sends the title always, the description only when it is not empty,
    and a question PATCH only for the keys that apply.

    ``allowed`` is the key set of the object kind, :data:`FORM_PATCH_KEYS` or
    :data:`QUESTION_PATCH_KEYS`, and the helper holds it itself: empty pairs or a key outside
    the set are refused before any request, so neither ``ownerId`` nor ``access`` can ever
    reach a form through here.

    The answer is the id of the updated object and is not used. The ids this call works with
    come from the POSTs.
    """
    rejected = sorted(set(pairs) - allowed)
    if not pairs or rejected:
        raise ToolError(
            message=(
                f"The update of {path} was refused before it was sent: "
                + (f"keys {', '.join(rejected)} are not allowed." if rejected else "no keys.")
            ),
            hint=(
                "This server only sets the title and description of a form, and isRequired "
                "and name of a question, that it has just created."
            ),
        )
    response = await client.patch(
        ocs.ocs_url(creds, path),
        json={"keyValuePairs": dict(pairs)},
        headers={**ocs.OCS_HEADERS, "Content-Type": "application/json"},
        auth=creds.auth(),
    )
    ocs.parse_ocs(response, what=f"the update of {path}")


async def _post_options(
    client: httpx.AsyncClient,
    creds: Credentials,
    question_path: str,
    option_texts: tuple[str, ...],
) -> None:
    """Add all options of one question in one request, and count what came back.

    ``newOption`` inserts the options one by one and silently skips an insert that fails, so
    the answer can carry fewer options than were sent behind a success status. A difference
    is a half-done question and stops the whole call. ``optionType`` is always sent, because
    Forms 5.3.x without it stored the options untyped and did not show them.
    """
    response = await ocs.ocs_post(
        client,
        creds,
        f"{question_path}/options",
        {"optionTexts": list(option_texts), "optionType": "choice"},
    )
    added = _as_list(ocs.parse_ocs(response, what="the new options"), what="new options")
    if len(added) != len(option_texts):
        raise ToolError(
            message=f"Nextcloud stored {len(added)} of the {len(option_texts)} options sent.",
            hint="The question is half finished; the call stops here.",
        )


def _server_side(response: httpx.Response) -> bool:
    """Whether the answer of the first POST is a server error, by status line or envelope.

    No HTTP here, only the answer already received. A body that is not JSON, or JSON
    without an integer ``ocs.meta.statuscode``, is decided by the status line alone and
    otherwise falls through to the shared parser.
    """
    if response.status_code >= 500:
        return True
    try:
        payload = json.loads(response.text)
    except ValueError:
        return False
    envelope = payload.get("ocs") if isinstance(payload, dict) else None
    meta = envelope.get("meta") if isinstance(envelope, dict) else None
    status = meta.get("statuscode") if isinstance(meta, dict) else None
    return isinstance(status, int) and not isinstance(status, bool) and status >= 500


def _created_id(payload: dict[str, Any], what: str) -> int:
    """The id of an object this call just created, from an answer that carries it.

    Only a positive integer counts: ``True`` is an int in Python, and Forms ids start at 1,
    so a bool, a zero or a negative number would build a path to nothing this call created.
    """
    value = payload.get("id")
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ToolError(
            message=f"Nextcloud answered {what} without a valid id.",
            hint=_SHAPE_HINT,
        )
    return value


def _checked_read_back(form: dict[str, Any]) -> None:
    """The finished form as the caller needs it, checked field by field (issue 61).

    Measured on the read-back of Forms 5.4.5: the form carries its integer id, its title,
    its questions as objects, an empty ``shares`` list and an ``access`` object whose
    ``permitAllUsers`` and ``showToAllUsers`` are both exactly ``False`` (identity, so a
    missing value, ``None`` or ``0`` fails too): five truths. Anything else cannot be
    described to the caller, and the create has already happened, so it is one more failure
    of the guarded block: the named error about the form left behind, instead of a success
    answer carrying nulls.
    """
    identity = form.get("id")
    if isinstance(identity, bool) or not isinstance(identity, int):
        raise ToolError(
            message="Nextcloud answered the finished form without an integer id.",
            hint=_SHAPE_HINT,
        )
    if not isinstance(form.get("title"), str):
        raise ToolError(
            message="Nextcloud answered the finished form without its title.",
            hint=_SHAPE_HINT,
        )
    _as_list(form.get("questions"), what="questions of the finished form")
    shares = form.get("shares")
    if not isinstance(shares, list) or shares:
        raise ToolError(
            message="Nextcloud answered the finished form without its empty shares list.",
            hint=_SHAPE_HINT,
        )
    access = form.get("access")
    if (
        not isinstance(access, dict)
        or access.get("permitAllUsers") is not False
        or access.get("showToAllUsers") is not False
    ):
        raise ToolError(
            message="Nextcloud answered the finished form without its closed access settings.",
            hint=_SHAPE_HINT,
        )


def _unfinished_form(form_id: int, title: str, stored: int, total: int) -> ToolError:
    """The one error of a create that stopped with the form already in place.

    The form cannot be removed from here (this server holds no DELETE at all), so the message
    names what is left behind and the hint says who can finish or clear it.

    The title is the caller's own text, so it goes through the echo rule (ids.shown_plain,
    T-36.1-F-04): a title naming a share would otherwise carry the owner's account id into
    this message. Without it the form is still named by its id, which is what the reader
    needs to find it.
    """
    shown_title = ids.shown_plain(title)
    return ToolError(
        message=(
            f'Creating the form {form_id} ("{shown_title}") stopped with '
            f"{stored} of {total} questions stored completely."
            if shown_title is not None
            else (
                f"Creating the form {form_id} stopped with "
                f"{stored} of {total} questions stored completely."
            )
        ),
        hint=(
            "Open the Forms app in Nextcloud to finish or remove the form by hand; "
            "forms_browse shows what is there now."
        ),
    )


def _no_creation_right() -> ToolError:
    """The 403 of the create POST is the administrator's switch on creating forms."""
    return ToolError(
        message="This account may not create forms in Nextcloud.",
        hint=(
            "The administrator can restrict form creation to groups; ask them to grant this "
            "account access."
        ),
        reason=REASON_PERMISSION_DENIED,
    )


def _create_outcome_unknown() -> ToolError:
    """The first POST ended without the id of the new form: the outcome is unknown.

    The request reached the server (it answered, or the answer never came), so the empty
    form may exist now and nothing names it. A blind retry is the dangerous half of this
    error: it would place a second empty form in the account, so the hint points at
    ``forms_browse`` first (issue 61).
    """
    return ToolError(
        message=(
            "The create did not hand back the id of the new form, so the outcome is "
            "unknown; one attempt was made."
        ),
        hint=(
            "Look at the form list with forms_browse before calling create again, so a retry "
            "does not make a second form."
        ),
    )


def _as_list(payload: Any, what: str) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        raise ToolError(
            message=f"Nextcloud answered with something that is not a list of {what}.",
            hint=_SHAPE_HINT,
        )
    items: list[dict[str, Any]] = []
    for item in payload:
        if not isinstance(item, dict):
            raise ToolError(
                message=(
                    f"Nextcloud answered a list of {what} with a member that is not an object."
                ),
                hint=_SHAPE_HINT,
            )
        items.append(item)
    return items


def _as_dict(payload: Any, what: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ToolError(
            message=f"Nextcloud answered with something that is not {what}.",
            hint=_SHAPE_HINT,
        )
    return payload

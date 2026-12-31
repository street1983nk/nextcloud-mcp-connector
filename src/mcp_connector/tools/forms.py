"""Forms tools: one browse with three levels, and one create that validates everything first.

**One tool, three levels.** ``forms_browse`` answers the list of this account's forms, one
form with its questions, or one window of the submissions of one form. The cheap refusal of
this family sits before all of them: submissions without a form id are refused before any
request at all, capabilities included, because a level that cannot be reached is a mistake
that costs nothing to name.

**The list merges two answers into one.** The owned list and the shared list are read in two
calls and joined by id without duplicates; an id that stands in both lists counts as owned,
so the owned record is the one that is answered. The merged list is sorted by
``lastUpdated`` descending before anything else happens to it: a merge that sorts the two
lists separately answers an order nobody asked for.

**The words and the timestamps are chosen here.** Forms sends the state as an integer (0
open, 1 closed, 2 archived) and the answer is the word; an unknown integer is answered as
the string of that integer rather than as an error, and a missing state is answered as
``null``. ``expires`` is a unix timestamp where 0
means no expiry and is answered as ``null``, and ``submitted`` is the submission timestamp.
Both go out as ISO 8601 in UTC, the same format the other tools of this server produce.

**One screen, on the answers of a ``file`` question.** A ``file`` question stores the name
of the uploaded file as its answer text and the id of that file beside it; the content of
the file never flows through this server, the name does. ``kein-ki`` therefore decides about
that name through the file behind the id, exactly as it decides a link cell of Tables
(D-28-14): a withheld answer text is answered as ``null``, which is what an unanswered
question is anyway, so a withheld answer and an empty one cannot be told apart. A check that
cannot be answered withholds every file answer of the window and says so once in
``degraded``. The file id itself reaches no answer, before or after the screen.

**Nothing is filtered, added or reordered beyond the projections below.** Who may see which
submission is decided by Forms, and an answer row whose question was deleted later stays
under its own id instead of breaking the page. Several rows of one question (checkboxes)
become one list of answer texts in the order received. A submission keeps the display name
Forms sent it with — an anonymous one included — and falls back to the user id only when
that name is missing.

**The create validates everything before its first request.** The capabilities check stands
first and is not a request of the creation; below it, the title, the description, the number
of questions and every single question are checked against the bounds of the Forms API v3
data structure, and every refusal names its place and says what is allowed. Texts reach the
client unchanged: no normalisation, no escaping, no trimming of the content that is sent;
control characters other than line break and tab are refused instead.
The answer carries the edit link built from the configured base URL and one next step, and
the sentence of that step is part of the contract of this tool.

Deliberately absent: editing a form, deleting one, reading one submission by id, exporting
submissions, publishing a form and every route the Forms app offers for shares. The Forms
client (:mod:`mcp_connector.nextcloud.clients.forms`) has no code for any of it.
"""

import unicodedata
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import httpx

from .. import ids
from ..errors import ToolError
from ..nextcloud import NcClients, capabilities
from ..nextcloud.clients import dav
from ..nextcloud.clients import forms as forms_client
from ..nextcloud.clients.forms import QuestionSpec
from . import withhold

APP = "forms"

#: The eight question types the Forms app stores (issue 61), in the order its documentation
#: lists them. A ninth type is a refusal and not a request Forms would answer with 400.
TYPES = (
    "short",
    "long",
    "multiple",
    "multiple_unique",
    "dropdown",
    "date",
    "linearscale",
    "file",
)

#: The types whose answers come from a list of options, so at least one is required.
OPTION_TYPES = frozenset({"multiple", "multiple_unique", "dropdown"})

#: The types that carry their text only. A question of one of these with options is refused
#: rather than sent: what Forms does with options on these types is not measured, so the
#: tool refuses them as a precaution instead of storing something nobody checked.
PLAIN_TYPES = frozenset({"short", "long", "date", "linearscale", "file"})

#: The bounds, in characters, of the Forms API v3 data structure (title max. 256, description
#: max. 8192, question text max. 2048, option text max. 1024). Lengths are counted in
#: characters, not bytes. The technical name has no measured bound in Forms (names up to
#: 131,072 characters were stored whole on Forms 5.4.5, Task 6); this tool caps it at
#: :data:`MAX_NAME`, the bound of an option text, so requests and answers stay bounded (see
#: :func:`_name`).
MAX_TITLE = 256
MAX_DESCRIPTION = 8192
MAX_TEXT = 2048
MAX_OPTIONS = 500
MAX_OPTION = 1024
MAX_NAME = 1024

#: The two control characters a text may carry: line break and tab. Every other character of
#: Unicode category ``Cc`` (NUL, ESC, CR, DEL, the C1 block) is refused, not stripped; format
#: marks of category ``Cf`` such as the right-to-left mark of Arabic text stay allowed.
_ALLOWED_CONTROLS = frozenset({"\n", "\t"})

#: The number of questions one form takes.
MIN_QUESTIONS = 1
MAX_QUESTIONS = 50

#: Forms sends the state of a form as an integer; the answer is the word. An integer outside
#: this mapping is answered as its own string and not as an error (issue 61).
_STATE_WORDS = {0: "open", 1: "closed", 2: "archived"}

#: The one next step of a created form. Fixed wording on purpose: it is part of the answer
#: shape of this tool.
CREATE_NEXT = "The user reviews and publishes the form in Nextcloud Forms."

_TYPES_HINT = f"Use one of: {', '.join(TYPES)}."

#: The same way out the client gives for a deformed answer of the Forms API.
_SHAPE_HINT = "Check that the Forms app is enabled and up to date on that instance."

_SUBMISSIONS_HINT = (
    "Call forms_browse with a form id first; the form list carries the id of every form."
)


async def browse(
    clients: NcClients,
    *,
    form_id: int | None,
    submissions: bool,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    """Answer the form list, one form, or one window of the submissions of one form.

    ``limit`` and ``offset`` are only used for submissions; the list is small and the form is
    one object, so paging them would be a parameter that looks applied and is not.

    The submissions refusal is the one check before the capabilities request. It is the
    cheapest mistake of this family and costs no request at all to name (the same order the
    Talk and Mail browses use for their cheapest refusals).
    """
    if submissions and form_id is None:
        raise ToolError(
            message="Reading submissions needs the id of one form.",
            hint=_SUBMISSIONS_HINT,
        )

    await capabilities.require_app(clients, APP)

    if form_id is None:
        return await _form_list(clients)
    if submissions:
        return await _submissions(clients, int(form_id), limit=limit, offset=offset)
    form = await forms_client.get_form(clients.client, clients.creds, int(form_id))
    return {"form": _form(form)}


async def create(
    clients: NcClients,
    *,
    title: str,
    description: str,
    questions: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Create one form with its questions and answer with the form and the way to edit it.

    Everything is validated before the first request of the creation: the capabilities check
    stands first and is not a request of the creation, and below it the title, the
    description, the number of questions and every single question are checked before a
    single POST goes out. Every refusal names its place and says what is allowed.

    The texts reach the client unchanged. Control characters other than line break and
    tab are refused, not stripped. A title or question text that is blank after a
    strip is refused, and the upper bounds count the raw string, because what is validated
    is exactly what Forms receives; nothing is trimmed, escaped or
    normalised on the way out: Arabic, quotes, commas and line breaks arrive as given.

    The answer is built from the form the client's final GET read back, so ``question_count``
    is what is stored and not what was asked for. The edit link is built from the configured
    base URL, the same place every web link of this server comes from.
    """
    await capabilities.require_app(clients, APP)

    _checked_title(title)
    _checked_description(description)
    specs = _specs(questions)

    form = await forms_client.create_form(
        clients.client, clients.creds, title=title, description=description, questions=specs
    )
    question_count = len(_form_questions(form))
    edit_hash = form.get("hash")
    if not isinstance(edit_hash, str) or not edit_hash:
        # The title is the caller's own text, so it goes through the echo rule
        # (ids.shown_plain, T-36.1-F-04): a title naming a share would otherwise carry the
        # owner's account id into this message.
        shown_title = ids.shown_plain(title)
        raise ToolError(
            message=(
                f'The form {form.get("id")} ("{shown_title}") is created, but Nextcloud '
                "reported no hash for its edit link."
                if shown_title is not None
                else (
                    f"The form {form.get('id')} is created, but Nextcloud reported no hash "
                    "for its edit link."
                )
            ),
            hint="The user finds the new form in the Forms app; forms_browse lists it.",
        )
    return {
        "created": True,
        "form": {
            "id": form.get("id"),
            "title": form.get("title"),
            "question_count": question_count,
        },
        "edit_url": f"{clients.creds.base_url}/index.php/apps/forms/{edit_hash}/edit",
        "shared": False,
        "next": CREATE_NEXT,
    }


async def _form_list(clients: NcClients) -> dict[str, Any]:
    """The owned and the shared forms in one list: one entry per id, newest change first.

    Both lists are read in two calls and joined here, because the API answers them
    separately and no parameter of it merges them. An id that stands in both lists counts as
    owned: the owned record is kept whole (its ``permissions`` differ from the shared one),
    and the shared duplicate is dropped. The sort runs after the merge and on
    ``lastUpdated``, so the order is the order of the changes and not of either answer.
    """
    owned = await forms_client.list_forms(clients.client, clients.creds, shared=False)
    shared = await forms_client.list_forms(clients.client, clients.creds, shared=True)

    merged: list[tuple[dict[str, Any], bool]] = []
    seen: set[Any] = set()
    for entry, is_owned in [(item, True) for item in owned] + [(item, False) for item in shared]:
        identity = entry.get("id")
        # An id-less row is a deformed member and not a row that collapses onto every other
        # id-less row in the merge (issue 61).
        if not isinstance(identity, (int, str)):
            raise _shape_error("Nextcloud answered the form list with a row without a usable id.")
        if identity in seen:
            continue
        seen.add(identity)
        merged.append((entry, is_owned))
    merged.sort(key=lambda pair: _int(pair[0].get("lastUpdated")), reverse=True)

    forms = [_list_entry(entry, is_owned) for entry, is_owned in merged]
    return {"forms": forms, "count": len(forms)}


def _list_entry(entry: dict[str, Any], owned: bool) -> dict[str, Any]:
    """Project one list row onto the fields a model needs to pick a form and read its state."""
    return {
        "id": entry.get("id"),
        "title": entry.get("title"),
        "owned": owned,
        "permissions": entry.get("permissions"),
        "state": _state(entry.get("state")),
        "expires": _iso(entry.get("expires")),
    }


def _form(form: dict[str, Any]) -> dict[str, Any]:
    """Project one form with its questions and options, both levels in their ``order``."""
    questions = _form_questions(form)
    questions.sort(key=lambda question: _int(question.get("order")))
    return {
        "id": form.get("id"),
        "title": form.get("title"),
        "description": form.get("description"),
        "state": _state(form.get("state")),
        "permissions": form.get("permissions"),
        "submission_count": form.get("submissionCount"),
        "anonymous": bool(form.get("isAnonymous")),
        "questions": [_question(question) for question in questions],
    }


def _form_questions(form: dict[str, Any]) -> list[dict[str, Any]]:
    """The question list of a form answer, or a shape error when it is not a list.

    The silent-empty pattern this family refuses: a form answered without its questions is
    not a form with zero questions, and the two readings end in different next steps. A
    member that is not an object is the same refusal (issue 61).
    """
    raw = form.get("questions")
    if not isinstance(raw, list):
        raise _shape_error("Nextcloud answered the form without its list of questions.")
    return _members(raw, "questions")


def _members(items: list[Any], what: str) -> list[dict[str, Any]]:
    """Every member of an answer list is an object; a member that is not raises.

    Silent dropping is the pattern this plan refuses everywhere: one deformed row is named
    instead of disappearing from the answer (issue 61).
    """
    members: list[dict[str, Any]] = []
    for item in items:
        if not isinstance(item, dict):
            raise _shape_error(
                f"Nextcloud answered a list of {what} with a member that is not an object."
            )
        members.append(item)
    return members


def _question(question: dict[str, Any]) -> dict[str, Any]:
    """One question: its text and its options, with the option texts in their ``order``."""
    options = _members(question.get("options") or [], "options")
    options.sort(key=lambda option: _int(option.get("order")))
    return {
        "id": question.get("id"),
        "type": question.get("type"),
        "text": question.get("text"),
        "name": question.get("name") or "",
        "required": bool(question.get("isRequired")),
        "options": [option.get("text") for option in options],
    }


async def _submissions(
    clients: NcClients, form_id: int, *, limit: int, offset: int
) -> dict[str, Any]:
    """One window of submissions with the questions they answer.

    ``total`` is ``filteredSubmissionsCount``, the only total the API reports, and
    ``next_offset`` is the offset after this page while the page is not empty and that is
    below the total; an empty page answers ``null``, so a cursor cannot repeat the window it
    just read. A window without its ``submissions``, its ``questions`` or its counted total
    is a shape error and not a zero with two empty lists. The questions of the answer are
    the ones this window carries: the ones a deleted question left behind in an answer row
    are not here, and such a row is answered under its own id all the same (nothing raises).
    """
    payload = await forms_client.list_submissions(
        clients.client, clients.creds, form_id, limit=limit, offset=offset
    )
    listed = payload.get("submissions")
    if not isinstance(listed, list):
        raise _shape_error(
            "Nextcloud answered the submissions window without its list of submissions."
        )
    carried = payload.get("questions")
    if not isinstance(carried, list):
        raise _shape_error(
            "Nextcloud answered the submissions window without its list of questions."
        )
    counted = payload.get("filteredSubmissionsCount")
    if isinstance(counted, bool) or not isinstance(counted, int):
        raise _shape_error(
            "Nextcloud answered the submissions window without an integer filteredSubmissionsCount."
        )
    raw_submissions = _members(listed, "submissions")
    questions = _members(carried, "questions")
    screened = await screen_file_answers(clients, raw_submissions, questions)
    raw_submissions = screened.submissions
    end = offset + len(raw_submissions)
    answer: dict[str, Any] = {
        "form_id": form_id,
        "total": counted,
        "offset": offset,
        "next_offset": end if raw_submissions and end < counted else None,
        "questions": [
            {
                "id": question.get("id"),
                "text": question.get("text"),
                "name": question.get("name") or "",
            }
            for question in questions
        ],
        "submissions": [_submission(item) for item in raw_submissions],
    }
    if screened.unavailable:
        answer["degraded"] = [withhold.degraded_entry("source")]
    return answer


#: The question type whose answer text is the name of an uploaded file.
_FILE_TYPE = "file"


@dataclass(frozen=True, slots=True)
class FileAnswerScreenResult:
    """The submissions of one window after the ``kein-ki`` screen, decided once.

    ``submissions`` are the raw rows with the text of every withheld file answer set to
    ``None``, which is what an unanswered question carries anyway, so a withheld answer and
    an empty one cannot be told apart. ``unavailable`` says that the check could not be
    answered and every file answer was withheld for that reason, so the caller adds its one
    ``degraded`` entry.
    """

    submissions: list[dict[str, Any]]
    unavailable: bool


async def screen_file_answers(
    clients: NcClients,
    submissions: list[dict[str, Any]],
    questions: list[dict[str, Any]],
) -> FileAnswerScreenResult:
    """Withhold every answer of a ``file`` question whose file is tagged ``kein-ki``.

    A ``file`` question carries the name of the uploaded file in its answer text and the id
    of that file in ``fileId``; the content of the file never flows through this server. The
    tag therefore decides about the name through the file behind the id, the same way a
    link cell of Tables is decided (``tables.screen_links``, D-28-14), in the same order of
    states:

    *   no answer of a ``file`` question in the window: nothing is asked, not one request;
    *   ``untagged``: every answer stays as it came;
    *   ``unverifiable``: every file answer is withheld, and ``unavailable`` is set;
    *   ``active`` without a tagged folder or mount: the file id alone decides;
    *   ``active`` with a tagged folder or mount: the readable ids are resolved into paths with one
        ``dav.paths_of_fileids`` call. An id that does not resolve is withheld, and a
        failing lookup withholds every file answer like ``unverifiable`` does;
    *   an id that is not a positive whole number cannot be read and is withheld while
        anything is tagged (fail-closed, D-28-21).

    The type of the question is the only reliable word on whether a row is a file answer,
    so a row is file-bearing when its ``questionId`` belongs to a question of type
    ``file`` in this very window.
    """
    file_questions = {
        str(question.get("id"))
        for question in questions
        if _usable_id(question.get("id")) and str(question.get("type") or "").strip() == _FILE_TYPE
    }
    found: dict[tuple[int, int], str] = {}
    for index, submission in enumerate(submissions):
        rows = submission.get("answers")
        if not isinstance(rows, list):
            continue
        for row_index, row in enumerate(rows):
            if not isinstance(row, dict):
                continue
            question = row.get("questionId")
            if not _usable_id(question) or str(question) not in file_questions:
                continue
            found[(index, row_index)] = _answer_fileid(row.get("fileId"))
    if not found:
        return FileAnswerScreenResult(submissions, unavailable=False)

    scope = await clients.exclusion.scope(clients)
    if scope.state == "untagged":
        return FileAnswerScreenResult(submissions, unavailable=False)
    if scope.state == "unverifiable":
        return FileAnswerScreenResult(_blank_answers(submissions, found), unavailable=True)

    resolved: dict[str, str] = {}
    if scope.needs_paths:
        ask = sorted({fileid for fileid in found.values() if fileid})
        if ask:
            try:
                resolved = await dav.paths_of_fileids(clients.client, clients.creds, ask)
            except (ToolError, httpx.HTTPError, ValueError):
                return FileAnswerScreenResult(_blank_answers(submissions, found), unavailable=True)

    hidden: set[tuple[int, int]] = set()
    for position, fileid in found.items():
        if not fileid:
            hidden.add(position)
            continue
        path: str | None = None
        if scope.needs_paths:
            path = resolved.get(fileid)
            if path is None:
                hidden.add(position)
                continue
        if scope.excludes(path=path, fileid=fileid):
            hidden.add(position)
    return FileAnswerScreenResult(_blank_answers(submissions, hidden), unavailable=False)


def _usable_id(value: Any) -> bool:
    """Whether an id of this API can stand for a question at all: a number or a string."""
    return not isinstance(value, bool) and isinstance(value, (int, str))


def _answer_fileid(value: Any) -> str:
    """The file id of a file answer as a string of digits, ``""`` when it cannot be read.

    Forms sends the id as a whole number and ``null`` for an answer without a file. Anything
    that is not a positive whole number (``null``, ``0``, a negative, a bool, a word) cannot
    be read, and the caller withholds such an answer rather than passing it.
    """
    if isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return str(value) if value > 0 else ""
    if isinstance(value, str):
        text = value.strip()
        if text.isascii() and text.isdigit() and int(text) > 0:
            return str(int(text))
    return ""


def _blank_answers(
    submissions: list[dict[str, Any]], positions: Collection[tuple[int, int]]
) -> list[dict[str, Any]]:
    """The submissions with the answer text at ``positions`` (submission, row) set to ``None``."""
    if not positions:
        return submissions
    hide: dict[int, set[int]] = {}
    for index, row_index in positions:
        hide.setdefault(index, set()).add(row_index)
    blanked: list[dict[str, Any]] = []
    for index, submission in enumerate(submissions):
        rows_hidden = hide.get(index)
        if not rows_hidden:
            blanked.append(submission)
            continue
        rows = submission.get("answers")
        copied = dict(submission)
        copied["answers"] = [
            {**row, "text": None} if row_index in rows_hidden and isinstance(row, dict) else row
            for row_index, row in enumerate(rows if isinstance(rows, list) else [])
        ]
        blanked.append(copied)
    return blanked


def _submission(raw: dict[str, Any]) -> dict[str, Any]:
    """One submission: when, by whom, and the answer texts grouped under their question id.

    Several rows of one question (checkboxes) become one list in the order received, and a
    row whose question was deleted later is kept under its own id rather than dropped. A
    row that is not an object is a deformed member and raises, like every other collection
    of this family, and so does a row that names no question (``questionId`` missing,
    ``None`` or a bool), instead of being grouped under the key "None" (issue 61). The
    user is the display name Forms sent, whatever it put there for an anonymous submission;
    the user id is only the fallback when that name is missing.
    """
    answers: dict[str, list[Any]] = {}
    for row in _members(raw.get("answers") or [], "answers"):
        question = row.get("questionId")
        if question is None or isinstance(question, bool):
            raise _shape_error(
                "Nextcloud answered a submission with an answer that names no question."
            )
        answers.setdefault(str(question), []).append(row.get("text"))
    display = raw.get("userDisplayName")
    return {
        "id": raw.get("id"),
        "submitted": _iso(raw.get("timestamp")),
        "user": display if isinstance(display, str) else raw.get("userId"),
        "answers": answers,
    }


def _checked_title(title: str) -> None:
    """The title is non-blank after a strip and at most :data:`MAX_TITLE` characters raw.

    The upper bound counts the raw string and not the stripped one: the title reaches Forms
    unchanged, so the bound has to hold for exactly what is sent (the plan amendment of the
    final review). A 256 character title with a trailing space is therefore too long.
    """
    if not title.strip():
        raise ToolError(
            message=f"The form needs a title of 1 to {MAX_TITLE} characters.",
            hint="Give the form the title the respondent reads.",
        )
    _checked_plain(title, "The title")
    if len(title) > MAX_TITLE:
        raise ToolError(
            message=(f"The title is {len(title)} characters long, and the maximum is {MAX_TITLE}."),
            hint="Shorten the title to the maximum.",
        )


def _checked_description(description: str) -> None:
    """The description is at most :data:`MAX_DESCRIPTION` characters, and may be empty."""
    _checked_plain(description, "The description")
    if len(description) > MAX_DESCRIPTION:
        raise ToolError(
            message=(
                f"The description is {len(description)} characters long, and the maximum is "
                f"{MAX_DESCRIPTION}."
            ),
            hint="Shorten the description.",
        )


def _specs(questions: Sequence[Mapping[str, Any]]) -> list[QuestionSpec]:
    """Every question checked and turned into a :class:`QuestionSpec`, in the given order.

    The count is checked first, then each question on its own: every refusal names the
    offending question by its 1-based position and says what is allowed. The name of a
    question must be unique within this call (Forms itself does not enforce it), and the
    default name "" is shared freely: it means "no name" and not "one name".
    """
    if isinstance(questions, (str, bytes)) or not isinstance(questions, Sequence):
        raise ToolError(
            message="questions must be a list of question mappings.",
            hint=f"A form needs {MIN_QUESTIONS} to {MAX_QUESTIONS} questions.",
        )
    items = list(questions)
    if not MIN_QUESTIONS <= len(items) <= MAX_QUESTIONS:
        raise ToolError(
            message=f"A form needs {MIN_QUESTIONS} to {MAX_QUESTIONS} questions.",
            hint="Split the questions over several forms, or add the one question.",
        )

    specs: list[QuestionSpec] = []
    by_name: dict[Any, int] = {}
    for position, item in enumerate(items, start=1):
        spec = _spec(item, position)
        if spec.name:
            if spec.name in by_name:
                # The name is the caller's own text and goes through the echo rule
                # (T-36.1-F-04), like every other value this family quotes.
                shown_name = ids.shown_value(spec.name)
                first = by_name[spec.name]
                raise ToolError(
                    message=(
                        f"Question {position} repeats the name {shown_name} of question {first}."
                        if shown_name is not None
                        else f"Question {position} repeats the name of question {first}."
                    ),
                    hint="Give each question a name of its own, or leave name out.",
                )
            by_name[spec.name] = position
        specs.append(spec)
    return specs


def _spec(item: Any, position: int) -> QuestionSpec:
    """One question checked: its type, its text, its options and its name."""
    where = f"Question {position}"
    if not isinstance(item, Mapping):
        raise ToolError(
            message=f"{where} is not a mapping.",
            hint=(
                "Every question carries type and text; required, options and name are "
                f"optional. {_TYPES_HINT}"
            ),
        )
    kind = item.get("type")
    if not isinstance(kind, str) or kind not in TYPES:
        # The one value of this function that reaches a message straight from the caller, so
        # it goes through the echo rule (ids.shown_value, T-36.1-F-04): a type that names a
        # share would otherwise carry the owner's account id back into the refusal.
        shown = ids.shown_value(kind)
        raise ToolError(
            message=(
                f"{where} has the type {shown}, which is not one of the eight."
                if shown is not None
                else f"{where} has a type that is not one of the eight."
            ),
            hint=_TYPES_HINT,
        )
    text = item.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ToolError(
            message=f"{where} needs text of 1 to {MAX_TEXT} characters.",
            hint="Give the question the text the respondent reads.",
        )
    _checked_plain(text, f"{where} text")
    if len(text) > MAX_TEXT:
        raise ToolError(
            message=(
                f"{where} text is {len(text)} characters long, and the maximum is {MAX_TEXT}."
            ),
            hint="Shorten the question text to the maximum.",
        )
    return QuestionSpec(
        type=kind,
        text=text,
        required=bool(item.get("required", False)),
        options=_options(item.get("options", ()), position, kind),
        name=_name(item.get("name", ""), position),
    )


def _options(value: Any, position: int, kind: str) -> tuple[str, ...]:
    """The options of one question, checked against what its type allows."""
    where = f"Question {position}"
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise ToolError(
            message=f"{where} has options that are not a list.",
            hint="Options are a list of texts.",
        )
    items = list(value)
    if kind in OPTION_TYPES and not items:
        raise ToolError(
            message=f"{where} ({kind}) needs at least one option.",
            hint=(
                "multiple, multiple_unique and dropdown questions take 1 to "
                f"{MAX_OPTIONS} options; the other types take none."
            ),
        )
    if kind in PLAIN_TYPES and items:
        raise ToolError(
            message=f"{where} ({kind}) takes no options.",
            hint="short, long, date, linearscale and file questions carry their text only.",
        )
    if len(items) > MAX_OPTIONS:
        raise ToolError(
            message=f"{where} carries {len(items)} options, and the maximum is {MAX_OPTIONS}.",
            hint="Split the question into several questions.",
        )
    texts: list[str] = []
    for index, option in enumerate(items, start=1):
        if not isinstance(option, str) or not option.strip() or len(option) > MAX_OPTION:
            raise ToolError(
                message=(
                    f"{where} has an option ({index}) that is empty or longer than "
                    f"{MAX_OPTION} characters."
                ),
                hint=f"Every option is text of 1 to {MAX_OPTION} characters.",
            )
        _checked_plain(option, f"{where} option {index}")
        texts.append(option)
    return tuple(texts)


def _name(value: Any, position: int) -> str:
    """The name of one question: "" for none, otherwise non-blank, at most :data:`MAX_NAME`.

    Measured on Forms 5.4.5 (Task 6, .local/mediciones_t6.txt): names of 255, 256, 512,
    1024, 65,536 and 131,072 characters were all accepted and stored whole, so the Forms
    column has no measured bound and the 255 this tool once assumed is gone. This tool caps
    the name at 1024 characters, like an option text, to keep requests and answers bounded
    (issue 61). Beside the cap: the name is not blank, carries no control character, and no
    two questions of one call share one (the uniqueness check lives in :func:`_specs`).
    """
    if not isinstance(value, str):
        raise ToolError(
            message=f"Question {position} has a name that is not text.",
            hint="Give the question a name with text in it, or leave name out.",
        )
    if not value:
        return ""
    if not value.strip():
        raise ToolError(
            message=f"Question {position} has a name that is blank.",
            hint="Give the question a name with text in it, or leave name out.",
        )
    _checked_plain(value, f"Question {position} name")
    if len(value) > MAX_NAME:
        raise ToolError(
            message=(
                f"Question {position} has a name of {len(value)} characters, and the maximum "
                f"is {MAX_NAME}."
            ),
            hint=f"Shorten the name to at most {MAX_NAME} characters.",
        )
    return value


def _checked_plain(value: str, place: str) -> None:
    """Refuse the first control character of ``value`` other than line break and tab.

    The refusal names the place and the code point as ``U+XXXX``, never the raw character,
    which could itself break the answer it stands in (issue 61).
    """
    for character in value:
        if unicodedata.category(character) == "Cc" and character not in _ALLOWED_CONTROLS:
            raise ToolError(
                message=f"{place} contains the control character U+{ord(character):04X}.",
                hint="Remove control characters; line breaks (\\n) and tabs are allowed.",
            )


def _state(value: Any) -> str | None:
    """The word for a state integer; an unknown integer answers as its own string.

    A missing state answers as ``null`` and not as the string "None": the contract of the
    answer is ``open|closed|archived`` plus the string of an integer nobody mapped, and
    "None" is none of them.
    """
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        return str(value)
    return _STATE_WORDS.get(value, str(value))


def _iso(value: Any) -> str | None:
    """A unix timestamp as ISO 8601 in UTC; 0 (no expiry) and non-numbers are ``None``.

    The format is the one the other tools of this server produce
    (:func:`mcp_connector.tools.mail` and :func:`mcp_connector.tools.chatgpt` build their
    timestamps the same way), so a model meets one shape everywhere. A timestamp outside
    the platform range is answered as ``null``: one absurd value may not take the whole
    projection with it (issue 61).
    """
    if isinstance(value, bool) or not isinstance(value, int) or value == 0:
        return None
    try:
        return datetime.fromtimestamp(value, tz=UTC).isoformat()
    except (OSError, OverflowError, ValueError):
        return None


def _shape_error(message: str) -> ToolError:
    """A deformed answer of the Forms API: what was missing, plus the client's way out."""
    return ToolError(message=message, hint=_SHAPE_HINT)


def _int(value: Any) -> int:
    """A sort key of the app as a number, and 0 for anything that is not one."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value

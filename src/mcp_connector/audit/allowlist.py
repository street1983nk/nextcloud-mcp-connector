"""The parameter names an audit entry may carry, one frozen set per tool.

This file names names and never values: it says which argument *names* of a tool call may
appear in an entry, and nothing here can say what was in one of them (D-06, T-18-01). It is
data only, and that is the second half of its job: no line reads a value, no function takes
an argument out of a request, because there is no function here at all. The boundary itself
is held by ``tests/contract/test_audit_surface.py``, which measures this list against the
live tool surface rather than trusting that both were kept in step by hand.
"""

from collections.abc import Mapping

#: The names whose bare mention already carries content, and which therefore never enter a
#: set above. ``content`` and ``content_base64`` on ``files_upload``, ``content`` on
#: ``notes_create`` and ``message`` on
#: ``talk_send`` are the clear three (18-RESEARCH.md:428-433): that a body was handed along
#: is trivially true for a write tool, so the name carries no information at all and would
#: stand in the entry for one reason only, to grow a value next to it one day by accident.
#: ``description``, ``location``, ``summary``, ``title`` and ``values`` join for exactly the
#: same reason: they are the payload fields of ``calendar_create_event``, ``deck_create_card``,
#: ``notes_create`` and ``tables_create_row``, the text a person typed, and the presence of
#: the payload is already said by the tool name. ``full_name``, ``emails``, ``phones`` and
#: ``organization`` are the payload of ``contacts_create``: data about a third person, so
#: not even the fact that one of them was given goes into an entry (CONT-05).
FORBIDDEN_PARAMS: frozenset[str] = frozenset(
    {
        "content",
        "content_base64",
        "description",
        "emails",
        "full_name",
        "location",
        "message",
        "organization",
        "phones",
        "summary",
        "title",
        "values",
    }
)

#: Every registered tool with the argument names that may be recorded as *set*, in
#: alphabetical order, taken from the measured surface of 2026-08-29 minus
#: :data:`FORBIDDEN_PARAMS`. A tool without an entry here is a failure of the contract test
#: and not a silently empty set, because an empty set would look like a decision.
#:
#: ``profile_fields_browse`` (0.9.0) is narrower than its schema on purpose: ``level``,
#: ``limit`` and ``offset`` only. ``user_uid``, ``field_keys``, ``field_key`` and ``value``
#: stay out, because they exist to name an account or a profile value, and ``level`` already
#: says which kind of read it was.
#:
#: ``forms_browse`` (issue 61) records the four shape names of its read and nothing else.
#: ``forms_create`` records no parameter name at all: ``title``, ``description`` and
#: ``questions`` are content, and content never enters an entry (D-06). An explicit empty
#: set and not a missing entry, because the empty set is the decision.
#:
#: ``notes_update`` (issue 58) records ``etag`` and ``note_id``, which say which note was
#: addressed in which state, and not ``content``, which is the text a person wrote.
#:
#: The name has to be spelled in capitals, and that is not taste:
#: ``tests/contract/test_no_destructive_calls.py:635`` takes ``target.id.isupper()`` as the
#: only exemption from the ban on module level mutable state (D-20), so a lowercase
#: ``_param_allowlist`` on module level would turn that gate red.
PARAM_ALLOWLIST: Mapping[str, frozenset[str]] = {
    "calendar_create_event": frozenset({"all_day", "calendar", "end", "start", "timezone"}),
    "calendar_list_events": frozenset({"calendar", "end", "limit", "start", "timezone"}),
    "contacts_create": frozenset({"addressbook"}),
    "contacts_search": frozenset({"limit", "query"}),
    "deck_browse": frozenset({"board_id", "level", "limit", "stack_id"}),
    "deck_create_card": frozenset({"board_id", "duedate", "stack_id"}),
    "fetch": frozenset({"id"}),
    "files_create_folder": frozenset({"parents", "path"}),
    "files_download": frozenset({"chunk_bytes", "offset", "path"}),
    "files_list": frozenset({"cursor", "limit", "path"}),
    "files_move": frozenset({"etag", "folder", "path"}),
    "files_read": frozenset({"offset", "path"}),
    "files_read_as_markdown": frozenset({"offset", "path"}),
    "files_search": frozenset({"cursor", "folder", "limit", "query"}),
    "files_upload": frozenset(
        {"chunk_index", "content_type", "final", "path", "total_bytes", "upload_id"}
    ),
    "forms_browse": frozenset({"form_id", "submissions", "limit", "offset"}),
    "forms_create": frozenset(),
    "mail_browse": frozenset({"account_id", "cursor", "filter", "level", "limit", "mailbox_id"}),
    "notes_create": frozenset({"category"}),
    "notes_read": frozenset({"note_id"}),
    "notes_search": frozenset({"limit", "query"}),
    "notes_update": frozenset({"etag", "note_id"}),
    "prepare_context": frozenset({"detail", "query"}),
    "profile_fields_browse": frozenset({"level", "limit", "offset"}),
    "search": frozenset({"query"}),
    "tables_browse": frozenset({"cursor", "level", "limit", "table_id"}),
    "tables_create_row": frozenset({"table_id"}),
    "tasks_complete": frozenset({"completed", "etag", "task_id"}),
    "tasks_create": frozenset({"due", "list", "parent", "priority", "start", "tags", "timezone"}),
    "tasks_move": frozenset({"etag", "list", "task_id"}),
    "tasks_read": frozenset({"task_id"}),
    "tasks_search": frozenset({"cursor", "due_by", "list", "query", "status"}),
    "tasks_update": frozenset({"due", "etag", "parent", "priority", "start", "tags", "task_id"}),
    "talk_browse": frozenset({"cursor", "level", "limit", "token"}),
    "talk_send": frozenset({"token"}),
    "unified_search": frozenset({"limit", "providers", "query"}),
}

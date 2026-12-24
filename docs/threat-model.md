<!--
  - SPDX-FileCopyrightText: 2026 street1983nk
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Threat model

**Scope:** the connector as shipped, in both deployments (ExApp behind
AppAPI/HaRP, and `nc-mcp-oauth` standalone), against the attackers an
operator should actually expect. For every threat this page names the
mitigation **and the place that holds it**, a contract test, an occ command
or a documented switch, because a mitigation nothing checks is a sentence,
not a property. Where the answer is "this stays a risk", the page says so;
the residual risks stand in their own section at the end instead of being
spread out thin.

This page is the map. The deep dives it points into:
[privacy.md](privacy.md) for the data inventory and the lethal trifecta in
full, [exclusion.md](exclusion.md) for the `kein-ki` limits,
[hardening.md](hardening.md) for the order in which an operator applies the
boundaries, and SECURITY.md at the repository root for how to report what
this page missed.

## Assets

1. **User content in Nextcloud**: files, mail, calendar entries, tasks (in
   the user's own task lists and in lists other accounts share with the
   user), notes, Deck cards, contacts, Tables rows, Talk history, form
   submissions. The connector stores none of it; it reads per request and the
   asset stays where it was.
2. **Credentials**: per-connection Nextcloud app passwords (AES-GCM
   encrypted at rest, key held in Nextcloud's app configuration, outside the
   database file), OAuth refresh and access tokens and client secrets
   (stored as hashes only).
3. **The audit record**: once an operator switches it on, its integrity is
   itself worth attacking, because it is what an investigation will read.
4. **The instance's availability**: the connector must not be the cheapest
   way to fill a disk or hog the PHP workers.

## Trust boundaries

- **Assistant and MCP client ↔ connector.** Everything arriving here is
  untrusted, including well-formed OAuth requests: clients self-register
  (RFC 7591) and anyone can be one.
- **Connector ↔ Nextcloud.** The connector acts as the signed-in user and
  never holds rights of its own. Nextcloud's permission checks are the
  authorization decision; the connector deliberately has no second one.
- **Content authors ↔ the model.** A mail is written by somebody with no
  account on the instance, a Talk message by any co-user, a shared document
  by its collaborators, a task in a shared list by the accounts that share
  it, a form submission by whoever answered the form. Whatever they wrote is
  handed to a language model
  that does not reliably separate data from instructions.
- **Identity provider ↔ connector** (token exchange path, off in the
  factory state): tokens presented here are untrusted until the signature,
  issuer, audience and claims have passed.

## Attackers, in rising order of position

| | Who | Position |
|---|-----|----------|
| A1 | An outsider who can send the user a mail | no account anywhere, puts text in front of the model through `mail_browse` |
| A2 | A co-user of the instance | can send Talk messages, share folders and task lists into the account, and set or unset collaborative tags |
| A3 | A malicious or compromised MCP client | holds a real OAuth grant a user once approved |
| A4 | The model itself, following injected instructions | holds whatever tools and rights the connection has |
| A5 | Whoever holds a stolen token or database copy | offline position, no live session |

**Out of scope, named instead of hidden:** root on the host (reads every
volume of every app, Nextcloud's own included), a compromised Nextcloud
server (the connector trusts its permission checks, there is no second
line behind them), and the assistant's provider (what the user's chosen
assistant reads legitimately leaves the instance; that is a data-protection
decision for the operator, see privacy.md, not a vulnerability).

## The threats and what stands against them

### Spoofing: who is calling?

- OAuth 2.1 with PKCE S256, audience-bound tokens, refresh rotation with
  reuse detection and immediate revocation. A replayed refresh token kills
  the chain it came from.
- Client secrets and all tokens are stored as hashes; a copy of
  `oauth.sqlite3` contains nothing replayable, and the app passwords in it
  are AES-GCM encrypted with a key that lives outside the file.
- In the standalone deployment no AppAPI header names the account, so the
  consent decision is confirmed by the OIDC single sign-on Nextcloud
  already trusts rather than by anything this app invents.
- Token exchange: a presented token is rejected before any lookup unless
  signature, issuer, audience and claims pass, and a rejected token
  contributes **no stored text**, because every value in an unverified
  token is text somebody chose freely (privacy.md spells this out).

### Tampering: can the record or the answers be bent?

- Every audit entry is hash chained to the one before it;
  `occ mcp_connector:audit:verify` walks the chains and names the first
  broken link. Deletions the app itself makes leave counted gap markers,
  so an explained gap and a manipulation stay distinguishable.
- Foreign values that end up in audit lines or output pass a printable
  filter with length limits, so a crafted actor name or client name cannot
  smuggle line breaks or direction-override characters in front of whoever
  reads the log.
- The markers this server writes into its own answers are stripped from
  foreign text, so a stranger cannot frame their text as this server's
  commentary.
- Held by: `tests/contract/test_audit_surface.py` and the audit tests, plus
  `occ mcp_connector:audit:verify` at run time.
- Contacts: `contacts_create` adds one new card and has no path to change or
  remove one. The contacts client has exactly one write, the PUT of
  `put_new_card`, sent with `If-None-Match: *` to a name made from a fresh
  UUID that is also the card's UID, so a card that already has the name
  answers 412 instead of being replaced. A 412 and a taken UID are reported
  as a conflict, and the write is not repeated. Before the card is built,
  every value with a control character (TAB, CR and LF included), U+007F, a
  C1 control, U+2028, U+2029 or a lone surrogate is refused, not cleaned,
  and vobject escapes and folds the rest, so a value cannot start a second
  property or a second card. The tests read the built card with a line
  reader of their own, not with vobject. Held by:
  `test_the_module_has_exactly_one_create_only_write` in
  `tests/unit/test_carddav_client.py` and `test_contact_writes_are_create_only`
  with `EXPECTED_PUT_CALLS` in `tests/contract/test_no_destructive_calls.py`
  (threat T-36-01, which in phase 36 replaced T-01-57, the earlier pin that
  the contacts client wrote nothing at all), and
  `tests/unit/test_carddav_vcard_builder.py`.

### Repudiation: can anyone deny what happened?

- With the audit log on, every tool call is recorded with account, tool,
  time, calling client and outcome, never a parameter value or result.
  For `contacts_create` that is the parameter name `addressbook` at most;
  the name, mail addresses, phone numbers and organization of the person
  are on the block list of `src/mcp_connector/audit/allowlist.py`.
  `occ mcp_connector:purge` deliberately does **not** empty the record,
  because the first command a cover-up reaches for must not be the one
  that works.

### Information disclosure: can the assistant see too much?

- The load-bearing wall: every request runs as the signed-in user against
  Nextcloud's own APIs. The integration test
  `tests/integration/test_content_hit_fidelity.py` measures that search
  hits respect exactly those rights.
- `kein-ki` removes tagged content from every tool, with its limits
  measured and documented in exclusion.md, and
  `occ mcp_connector:exclusion:check` verifies a live setup.
- `NC_MCP_FILES_ROOT` pins the file tools into one directory; parents stop
  existing for them.
- A refused call is answered with a fixed reason identifier, never with
  the text of an upstream error or a claim of a foreign token;
  `tests/contract/test_no_claim_leak.py` holds that against the source.
- What is deliberately **not** a disclosure boundary:
  `NC_MCP_DISABLED_TOOLS` hides tools, and `search`, `fetch` and
  `prepare_context` still reach the content of a hidden bundle. The README
  and hardening.md both carry that sentence so nobody buys a boundary that
  was never sold.
- Profile Fields: `profile_fields_browse` is off by default and registers
  only with `NC_MCP_PROFILE_FIELDS_READ=on` (deploy variable or admin
  setting). It reads the connected account's own values, and for an
  administrator account the definitions and the values of other accounts,
  read only and with the permissions the app enforces. That switch is
  **not** a disclosure boundary either: the search provider of the app is
  asked by `unified_search`, `search` and `prepare_context` with or without
  it, and an administrator account finds private values of other accounts
  there. `tests/integration/test_profile_fields_live.py` measures both
  against a running Nextcloud 34, in CI only; hardening.md section 10 has
  the operator's side.
- Contacts: a new card does not land unasked in an address book other
  people see. Without `addressbook`, `contacts_create` writes to the account's own
  book `contacts` when it allows writing, is not generated and is not
  shared by the account; otherwise to the one writable book of its own when there
  is exactly one and nobody else sees it; otherwise it refuses and lists the
  writable books. A book shared into the account, and a book of its own that the
  account shares with others, are written to only when they are named. The
  books Nextcloud generates (the directory of all accounts and the recently
  contacted collection) and a named book that does not allow writing are
  refused before any write. In answers and messages of `contacts_create` a
  shared book appears under its display name without the owner Nextcloud
  appends to it, never under its URI, which carries the owner's account id.
  Held by `tests/unit/test_contacts_create.py` and the live cases of
  `tests/integration/test_contacts_create_live.py`.
- `contacts_search` names a shared address book the same way, in its hits,
  in `degraded` and in the reason of a failed book: the display name without
  the owner Nextcloud appends to it, and "a shared address book" when that
  cannot be cut safely (see the next entry), never the URI with the owner's
  account id. Until 0.9.1 the search showed the owner in parentheses. Held by
  `tests/unit/test_contacts_search_shared_names.py` and
  `tests/unit/test_contacts_owner_display.py`.
- Owner of shared calendars and task lists: address books, calendars and
  task lists shared into the account are named by one helper,
  `public_name` in `src/mcp_connector/nextcloud/clients/shared_names.py`.
  The name Nextcloud reports loses exactly " (<owner display name>)" at its
  end, where the owner display name is the `owner-displayname` that the
  discovery of each family asks for. Without it, with a different one, or
  with nothing left in front of it, an address book is "a shared address
  book" and a calendar "a shared calendar"; a task list falls back to the
  part of its URI in front of `_shared_by_`, or to its key, as it did before.
  A rule over parentheses cannot do this: an owner named `x) (y` makes a book
  "Team" look exactly like a book "Team (x)" of an owner `y` (threat
  T-36-F-07). The URI of a shared calendar, which carries the owner's account
  id after `_shared_by_`, reaches no answer: event ids carry a key (`s` and 16
  hex characters) instead, `fetch` resolves the key and the old form against
  the calendar list of the signed-in account only, messages and candidate
  lists name the calendar by its public name and key, and a search hit whose
  link carries the marker, raw, percent encoded or inside a base64 segment,
  links the start page of the Calendar app (a task, the start page of the
  Tasks app) and keeps no subline with the owner. Held by
  `tests/unit/test_shared_names.py`, `tests/unit/test_calendar_shared_names.py`,
  `tests/unit/test_tasks_shared_names.py`,
  `tests/unit/test_shared_calendar_hits.py` and
  `tests/unit/test_shared_names_users.py`, and on Nextcloud 34 and 35 by
  `tests/integration/test_calendar_shared_live.py` and the cases added to
  `tests/integration/test_tasks_live.py` and
  `tests/integration/test_contacts_create_live.py`.
- Forms: `forms_browse` and `forms_create` are off by default and register
  only with `NC_MCP_FORMS=on` (deploy variable or admin setting). The read
  half reaches the forms of the connected account and, where the account
  holds the right to see the results of a form, its submissions: answers
  other people wrote, personal data of the respondents. Who may see a
  submission is decided by Forms with the permissions of the connected
  account; the connector adds no rule of its own, and `fetch` resolves no
  form id. hardening.md section 11 has the operator's side.
  Forms throttles every 403 and 404 of its own permission check per
  source IP (`ThrottleFormAccessMiddleware`), and `forms_browse` sends
  exactly one request per read level and never repeats it, so a guessed
  form id costs one attempt and neither refusal hint suggests a retry: a
  403 points at the missing permission, a 404 at looking the form up first.
  The answer of a `file` question carries the name of the uploaded file,
  and it is withheld when the file behind it is tagged `kein-ki`, checked
  the way a link cell of Tables is checked; when that check cannot be
  answered, the tool withholds every file answer of the window and says
  so in its `degraded` entry.

### Denial of service: can this app be used to exhaust the instance?

- The pre-authentication refusal path of the token exchange writes at most
  one audit row per rejection group per 5 minutes per worker; without that
  brake the size of the record would be decided from outside.
- The audit record stops growing at 100 MB and rows expire after the
  retention window, so an unread record cannot fill the volume.
- Downloads and uploads move in bounded chunks, `prepare_context` gives
  each source its own time budget, and a stalling provider is reported
  under `degraded` instead of stalling the answer.

### Elevation of privilege: can a grant become more than it was?

- There is no admin surface: the connector acts as one user, and a
  connection made by a restricted account stays restricted.
- No tool deletes anything, and that includes tasks: deleting a task is
  deliberately not offered. No tool renames, re-shares or changes
  permissions, and nothing moves except `tasks_move`, which relocates one
  task with its subtasks into another own or writable shared list, and
  `files_move`, which relocates one file under its own name into a folder
  that exists already and never over an existing file.
  `files_upload` remains create-only, and so does `contacts_create`, which
  only adds new cards. The Forms tools add one create and one
  read: `forms_create` starts its form unshared; that family offers no
  sharing, no export and no deleting, and edits no existing form, question
  or submission (its writes go through the one PATCH site in the code
  base, into the form and the questions it has just created).
- Every tool that changes something existing sits behind a switch that
  ships off and needs the ETag read just before. With
  `NC_MCP_FILES_UPDATE` on, `files_update` can replace an existing UTF-8
  text file, and with `NC_MCP_FILES_UPDATE_ATTACHMENT` on as well a file of a
  known type from a ChatGPT attachment of that type, whose structure is checked as the
  README describes. With
  `NC_MCP_TASKS_UPDATE` on, `tasks_complete` completes or
  reopens one task (its subtasks first), `tasks_update` edits named fields
  of one task, and `tasks_move` relocates one. A stale ETag, a read-only
  list, a recurring task and a Deck board are refused before any write.
  One limit is measured, not designed: Nextcloud keeps the ETag of a file
  when a second write lands in the same second, even one of another size,
  and nothing else it reports tells the two writes apart. `files_update`
  therefore refuses, on the text and the attachment path, while the file's
  last change falls into the server's current second (compared with the
  Date of the same answer), with the same conflict sentence as a stale
  ETag. Such stale writes, measured on Nextcloud 34 and 35, were refused in
  158 of 158 cases, and the file kept the other writer's content. What remains: an
  update that arrives in a later second, with an ETag read in the same
  second as another write, still passes, because nothing in Nextcloud
  marks it. Updates at least one second after the last write were never
  refused (80 of 80); an update right after the assistant's own write in
  the same second is refused (80 of 80) and passes after a re-read a
  second later.
  `tests/contract/test_no_destructive_calls.py` allows exactly these
  exceptions plus the private chunk assembly of uploads, and `tests/contract/test_tool_classes.py` keeps every tool
  classified.
- A ChatGPT attachment arrives as a URL the model hands over, and the
  connector downloads it only over https on port 443, without
  following a redirect, from `*.oaiusercontent.com` and three exactly named
  Azure Blob accounts of OpenAI (`oaisdmntprdenmarkeast`,
  `oaisdmntpreastus2`, `oaisdmntpreastus3` under `.blob.core.windows.net`),
  plus the exact hosts of the admin list `attachment_hosts` or
  `NC_MCP_ATTACHMENT_HOSTS`, which ships empty. The list takes at most 20
  ASCII host names with at least two labels, no wildcard, scheme, port,
  path, user or percent sign, and no IPv4 address in any spelling (the last
  label must start with a letter); an entry outside ASCII is refused before
  lower-casing, and one invalid entry makes the whole value ignored.
- Mail is strictly read only, asserted the same way: the family that adds
  the widest untrusted input adds no capability in return.
- `contacts_create` takes no account parameter. The card URL is built from
  the account id of the connection, each path segment is checked as one
  segment, and a named book is looked up only in the address book list of
  that account. Nextcloud's permission check stays the last word: measured
  on Nextcloud 34.0.3 and 35.0.0, a PUT into a book shared read only, into
  the directory of all accounts and onto the path of another account
  answers 404 and creates no card.

### Prompt injection, the one that spans all of the above

A1 through A4 meet here: untrusted content carries an instruction, the
model follows it, and the question is only what the instruction can reach.
No known method prevents the injection itself. This project bounds
the blast radius instead: the user's own rights as ceiling, no tool that
deletes anything (tasks included), no tool for renaming or re-sharing, no
move except `tasks_move` for a single task and `files_move` for a single
file, optional `files_update` replacements, file moves and task changes
that need a fresh ETag and a switch that ships off, the one direct outgoing channel (`talk_send`) switchable off
instance-wide, mail with deliberately no outgoing channel, and provenance
returned as structured fields. The full chain, including the honest
remainder about writes into shared containers and conditional changes, is
in privacy.md; the operator's checklist against it is hardening.md.

**Text from shared task lists.** The title, description and tags of a task
in a list another account shares with the user are untrusted input, just
like a mail: an A2 co-user wrote them. With `NC_MCP_TASKS_UPDATE` on, an
instruction planted there can make the model complete, edit or move a task
in any list the user can write to, a list shared with write permission
included. It cannot delete one. The ETag check does not stop such a
change, since the model can read the task first; it stops a change from
overwriting what somebody else wrote in between. What bounds it is the
switch, which ships off, the refusal of read-only lists, recurring tasks
and Deck boards, and the audit log, which records every call with its
parameter names and outcome, never a value. The `kein-ki` tag does not help
here: it marks files and folders, not task lists. The live findings for
the three tools are in
[tasks-evidence.md](tasks-evidence.md#modifying-tools-on-nextcloud-35-and-32).

**Form submissions.** The answers in a form are written by whoever filled
it in, and with `NC_MCP_FORMS` on they reach the model through
`forms_browse`, like a mail. What an instruction planted there can reach is
bounded by the family: `forms_create` can create one form with its
questions, that form starts unshared and reaches nobody until its owner
publishes it in the Forms app, and the family offers no sharing, no
deleting and no export and edits no existing form, question or submission
(its writes go through the one PATCH site in the code base, into the form
and the questions it has just created).

## Residual risks, in plain sentences

1. **Prompt injection is reduced, not removed.** A model with a live grant
   can still misuse read tools and create-only writes within the user's
   rights. When `NC_MCP_FILES_UPDATE` is enabled, it can also request
   ETag-protected replacement of existing UTF-8 text files, and with
   `NC_MCP_FILES_UPDATE_ATTACHMENT` also of files of a known type from a
   ChatGPT attachment. When `NC_MCP_FILES_MOVE` is enabled, it can move one
   file at a time into another folder, which may be a shared one. When
   `NC_MCP_TASKS_UPDATE` is enabled, it can
   complete, reopen, edit or move
   one task at a time, with its subtasks, in every list the user can write
   to. It cannot delete anything.
2. **Writes into shared containers can expose content.** Created files,
   tasks and contacts, conditionally replaced file content, moved files and
   changed tasks may be visible to other people with access. A new contact reaches
   a shared address book only when the call names it. Review which folders,
   boards, tables, task lists and address books the connected accounts
   share, and leave
   `NC_MCP_FILES_UPDATE`, `NC_MCP_FILES_MOVE` and `NC_MCP_TASKS_UPDATE` off
   when the assistant does not need them.
3. **A tag above a share root does not protect the recipient's view.**
   Measured, documented, and testable per instance, but it stays the
   deployment mistake this design permits.
4. **The host is trusted.** Disk encryption and backup policy are the
   operator's layer; this app cannot add one below itself.
5. **An administrator account reaches private profile values.** Where the
   Profile Fields app is installed, the search hands an administrator
   account private values of other accounts, with
   `NC_MCP_PROFILE_FIELDS_READ` on or off. The connector does not filter
   them; connect no administrator account to an assistant.
6. **Form submissions are other people's data.** With `NC_MCP_FORMS` on,
   the connected assistant can read the submissions of every form whose
   results the account may see. Those are the answers of the people who
   filled the form in; keep the switch off where the assistant should not
   see them.
7. **An administrator can point attachment downloads at an internal
   host.** The admin list `attachment_hosts` (`NC_MCP_ATTACHMENT_HOSTS`)
   checks the name, not the address it resolves to. IP addresses and
   single-label names are refused, but an internal DNS name entered on
   purpose is accepted, and the connector then downloads from that host
   when a model hands it such a URL. The admin right is the trust boundary
   here; leave the list empty unless an upload was refused for a host you
   trust.
8. **No independent audit has verified any of this yet.** The tests named
   above are the project's own. The scans that run on every push (CodeQL,
   pip-audit, OpenSSF Scorecard) are external tools but not an audit.
   SECURITY.md is the channel for whoever proves a sentence of this page
   wrong.

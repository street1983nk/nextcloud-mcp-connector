English | [Deutsch](hardening.de.md) | [Français](hardening.fr.md)

# Running the connector on confidential data

Every boundary this server offers, on one page, in the order an administrator
should apply them. Each section names the mechanism, what it protects against,
and, where it matters, what it does **not** protect against. The detailed
documents are linked at the end of each section.

## 1. The boundary that counts: Nextcloud permissions

Every request runs with the rights of the signed-in user, against Nextcloud's
own APIs, so the assistant can never see more than the person who connected
it. There is no second permission model in this server that could drift. This
is the load-bearing wall: everything below narrows the surface further, but
nothing below replaces it.

Practical consequence: for an automation (n8n and the like), connect an
account that holds only the rights the job needs, not a personal account and
never an admin account.

## 2. Exclude what the assistant must never see: the kein-ki tag

Tag a folder or file with the collaborative tag `kein-ki` and the assistant no
longer sees it or anything below it, in every tool, search and context bundle.

- Verify the setup before trusting it:
  `php occ mcp_connector:exclusion:check --admin=<uid>`
- The most important limit: a tag **above the root of a share** does not
  protect the shared folder for the recipient. Tag the folder you share.
- All limits, with the findings they rest on: [exclusion.md](exclusion.md).

## 3. Narrow the file surface: NC_MCP_FILES_ROOT

With `NC_MCP_FILES_ROOT=/Documents/AI`, that directory becomes `/` for the
file tools and no file tool can reach its parent folders. Use it when the
assistant only needs one working area; everything else stops being reachable
through the file tools at all.

## 4. Close the outgoing channel: NC_MCP_TALK_SEND

This server holds private data, takes in untrusted content, and has exactly
one outgoing channel, `talk_send`. Those three together are the lethal
trifecta, and removing one ingredient is the strongest move available:
switching `talk_send` off for the whole instance (Settings, Administration,
Security) closes the channel while reading stays untouched. Mail is read-only
by design and adds no way out of its own.

If the assistant does not need to post into Talk, switch it off and this
whole class of exfiltration ends at the instance boundary.

## 5. What switching bundles off does NOT do

`NC_MCP_DISABLED_TOOLS` hides tools so that clients with small models or hard
tool limits see fewer of them. It is **not an access control**: `search`,
`fetch` and `prepare_context` still reach the content of a switched-off
bundle. This includes the `tasks` bundle: with `tasks` switched off, `fetch`
still reads a `task:` id and `search` still finds tasks through the Nextcloud
search provider. The boundary is and stays section 1, 2 and 3. This is
stated in the README as well, and it is worth repeating because it is the
single most tempting misreading of this server's configuration.

## 6. Prompt injection: the honest remainder

A mail or a Talk message is written by somebody else, a document or a task in
a shared list may be too, and a language model does not reliably separate data
from instructions. There is no known complete defence. What this server does
instead is bound the damage:

- no tool deletes anything, tasks included, and none renames or changes
  shares or permissions; nothing moves except `tasks_move`, which relocates
  one task with its subtasks, and `files_move`, which relocates one file into
  an existing folder and never over an existing file; `files_upload` remains create-only, and so
  does `contacts_create`, which only adds new contacts and writes into an
  address book others can see only when the call names it,
- every change to something existing sits behind a switch that ships off and
  needs the ETag read just before: `NC_MCP_FILES_UPDATE` for `files_update`
  (existing UTF-8 text files), `NC_MCP_FILES_MOVE` for `files_move`,
  `NC_MCP_TASKS_UPDATE` for `tasks_complete`, `tasks_update` and `tasks_move`.
  Leave them off unless the assistant needs them; a contract test fails on any other destructive call. Nextcloud keeps the ETag of a file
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
  second later,
- replacing a binary file is a switch of its own: `NC_MCP_FILES_UPDATE_ATTACHMENT`
  ships off and has an effect only together with `NC_MCP_FILES_UPDATE`, so an
  administrator can allow text edits without allowing Word, Excel or PDF files to
  be replaced. With it on, the ChatGPT attachment must be of the same type as the
  existing file before anything is written, whatever type it declares: an Office
  or OpenDocument file is opened and its structure is checked (the directory of
  the ZIP file within limits and without two members of the same name,
  `[Content_Types].xml` or `manifest.xml`, the first element of the main part, and
  the main part inflated in full from its own bytes, at most 64 MiB, inflated in blocks, and with the
  size and checksum the ZIP file declares; and the ZIP file, from its first byte to its last, what its
  central directory describes: entries contiguous from byte 0, the directory and the end record
  closing the file, each local header matching its entry, and member names that read one way only,
  with no NUL byte and no Unicode Path field), a PDF or an image is compared on its
  first bytes only, and the older doc, xls and ppt files cannot be replaced,
- a ChatGPT attachment (`files_upload`, and `files_update` with the attachment
  switch on) is downloaded only over https on port 443, without following a
  redirect, from `*.oaiusercontent.com` and three exactly named Azure Blob
  accounts of OpenAI: `oaisdmntprdenmarkeast`, `oaisdmntpreastus2` and
  `oaisdmntpreastus3`, each under `.blob.core.windows.net`. Further exact hosts
  come only from the admin list `attachment_hosts` (form field "Extra hosts for
  ChatGPT attachments" under Administration settings, Security, MCP Connector) or `NC_MCP_ATTACHMENT_HOSTS`, which ships empty. The
  list takes host names and nothing else: at most 20 entries separated by
  commas, ASCII only (an entry with any other character is refused before it
  is lower-cased), at least two labels, letters, digits and hyphens only (no
  wildcard, scheme, port, path, user or percent sign), and the last label must
  start with a letter, which refuses an IPv4 address in every spelling, dotted
  decimal as well as octal, hex and short forms such as `127.0x1`. One invalid
  entry makes the whole value ignored and logs the rule that failed, so no
  extra host is trusted. What remains: the list checks the name, not the
  address it resolves to. An administrator who enters an internal DNS name on
  purpose lets the connector download from that host; the admin right is the
  trust boundary here, so leave the list empty unless an upload was refused
  for a host you trust,
- content is returned with its origin as structured fields, so the client can
  tell where text came from,
- the outgoing channel can be closed instance-wide (section 4).

What remains, with every countermeasure spelled out: [privacy.md](privacy.md).
On the client side, keep the assistant's write confirmations switched on if
the client offers them.

## 7. Switch the audit log on

Off by default, one switch in the admin settings of this app. With it on,
every tool call is written down with the account, the tool, the time, the
calling app and the outcome, and never a parameter value or any part of a
result. Entries are hash chained; `occ mcp_connector:audit:read` reads them
and `occ mcp_connector:audit:verify` names the first broken link if anything
was tampered with. On confidential data this is the difference between
"we think nothing happened" and "we can show what happened".

## 8. Local does not mean the model is local

Nothing is indexed, cached or copied by this server, and no content leaves
the machines you operate **except** to the assistant that asked. A cloud
assistant receives the excerpts its tools fetch. If that is not acceptable
for your data, run a local model; the connector cannot make a remote model
local.

One exception, and it holds no content: the connector remembers for 60
seconds, per account, which apps and features your Nextcloud reports, so
that a short burst of tool calls does not ask the same question again. This
becomes visible right after an administrator installs an app: a tool called
within that minute can still answer that the app is not installed. Waiting a
minute is enough. The snapshot is kept deliberately even when an optional app
is missing from it, because retrying would hide an app that is genuinely
absent.

## 9. Before production: try to break in

Run these once, as a second user and as the connected user, and keep the
results with your deployment notes:

1. `php occ mcp_connector:exclusion:check --admin=<uid>` reports no finding.
2. A `kein-ki`-tagged file is not reachable through `files_search`,
   `unified_search`, `search`, `fetch` or `prepare_context`.
3. A file shared **into** the account from a folder whose tag sits above the
   share root: confirm it is reachable, then tag the shared folder itself if
   it must not be (section 2).
4. A file the connected user cannot read in Nextcloud is not reachable
   through any tool.
5. With `NC_MCP_TALK_SEND` off, `talk_send` refuses instance-wide.

Section 2's share case is the one real deployments get wrong; test it with
your own folder structure, not just on paper.

## 10. Profile Fields: an opt-in tool, and a search that does not wait for it

`profile_fields_browse` reads the fields of the Profile Fields app. It is off
by default and registers only with `NC_MCP_PROFILE_FIELDS_READ=on`, set as a
deploy variable or with the box "Allow reading Profile Fields" under
Administration settings, Security, MCP Connector. A change takes effect after the app was disabled and
enabled again.

- What it reads: the connected account's own values; for an
  administrator account also the field definitions, selected values of one
  other account by its UID, and an exact search for one field value. It
  sends OCS GET requests only and changes nothing.
- Whose rules apply: the ones of the app. The connector hands the
  permissions of the connected account through and adds no rule of its own;
  an account without administrator rights is refused by the app on the
  administrator routes.
- The switch is **not an access control**. The app registers a search
  provider of its own, and `unified_search`, `search` and `prepare_context`
  ask it with or without the switch. That search follows the permissions of
  the app: an administrator account finds private values of other accounts,
  every other account finds only values the app shows it.
- Consequence: section 1 applies in full. Do not connect an administrator
  account to an assistant. With one connected, private profile values are
  within reach of the search whatever this switch says. To keep a value out
  of the search, use the visibility settings of the app.
- The audit log (section 7) records at most the names `level`, `limit` and
  `offset` of such a call, never a UID, a field key or a value.

Held by `tests/unit/test_profile_fields_tools.py` and
`tests/contract/test_audit_surface.py`. The behaviour against a running
Nextcloud (34, Profile Fields 4.0.0), the search included, is measured by
`tests/integration/test_profile_fields_live.py`, which runs in CI only. Not
measured on Nextcloud 35.

## 11. Forms: two opt-in tools, and submissions as personal data

`forms_browse` and `forms_create` work on the Forms app. Both are off by
default and register only with `NC_MCP_FORMS=on`, set as a deploy variable or
with the box "Allow reading and creating forms" under Administration settings,
Security, MCP Connector. A change takes effect after the app was disabled and
enabled again.

- What they reach: `forms_browse` lists the forms of the connected account
  (its own and the shared ones), reads one form with its questions and
  options, or pages through the submissions of one form; reading submissions
  needs the right to see the results of the form. `forms_create` creates one
  form with its questions. Both run with the permissions of the connected
  account and add no rule of their own.
- What they leave alone: no sharing, no export, no publishing, and no
  editing or deleting of an existing form, question or submission; a create
  writes through the one PATCH site in the code base, into the form and the
  questions it has just created. A created form starts unshared; its owner
  reviews and publishes it in the Forms app.
- Whose data moves here: a submission is the answer of the person who filled
  the form in, personal data and untrusted text at the same time. With the
  switch on it reaches the assistant like any other read result, and from a
  hosted assistant it leaves for that assistant's provider (privacy.md spells
  this out).
- The audit log (section 7) records at most the parameter names `form_id`,
  `submissions`, `limit` and `offset` of a `forms_browse` call, and no
  parameter of a `forms_create` call: everything the create takes is content.

Held by `tests/unit/test_forms_tools.py` and
`tests/contract/test_audit_surface.py`. The behaviour against a running
Nextcloud (34, Forms 5.4.5) is measured by
`tests/integration/test_forms_live.py`, which runs in CI only.

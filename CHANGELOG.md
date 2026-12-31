<!--
  - SPDX-FileCopyrightText: 2026 street1983nk
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Changelog

All notable changes to this app are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- `files_move` moves one file into another folder that exists already, under the same name and
  only with the ETag of an earlier read. A file that changed since, a name already taken in
  the target folder and a missing folder are refused, and an existing file is never
  overwritten (issue 52).
- The switch "Allow moving existing files" (`NC_MCP_FILES_MOVE`) is off by default and
  independent of `NC_MCP_FILES_UPDATE`. A change takes effect after you disable and enable
  this app again. While it is on, `files_download` and `files_read_as_markdown` also hand
  back the ETag of the file with its first part, so a PDF or an Office file can be moved too.

### Fixed

- A wrong or revoked app password is named again. The tools ask for the `kein-ki` tag first,
  and a sign-in refused there was read as "the tag check could not be answered": `files_search`
  and `files_list` returned an empty list, and other tools advised to retry in a minute. Every
  tool that makes this check now answers "Nextcloud rejected the app password" with the way to
  a new one.

- `files_read_as_markdown` reads a workbook in which a number cell holds no number, for example
  `NaN` or `#N/A`. The cell shows the text it holds. Until now one such cell made the whole
  workbook unreadable.

## [0.10.2] - 2026-12-31

### Security

- The `kein-ki` tag now also covers a tagged file, folder or note when its path or note id
  arrives in another spelling. Before, an assistant could read tagged content that way and
  create new files and notes in a tagged folder, or edit a tagged file where the admin allows
  changing files, always within the rights of the signed-in user. Versions 0.4.0 to 0.10.1 are
  affected. If you use the tag, please update.
- On external storage such as SMB or NTFS, this includes upper and lower case and the short
  names that Windows and Samba give to long names. Measured on 0.10.1.
- Hits of the unified search, the notes search, Talk, Tables and Forms carry a file id only.
  Their paths are now checked as well, as soon as a tagged file lies on external storage, in a
  share or in a group folder, or a folder is tagged.
- `notes_create` now checks the tag and `NC_MCP_FILES_ROOT` against the folder in which Notes
  actually stores the note. Until now it checked the category as the assistant wrote it.

### Changed

- The tag now also withholds an untagged folder whose name differs from a tagged one only in
  case, on every storage.
- It also withholds names in the short form, such as `photo~2.jpg`, in every folder that holds
  or leads to a tagged entry, the home included. See "External storage and names in another
  spelling" in `docs/exclusion.md`, which names the remaining limits too.
- Checking the paths of such hits costs one more request to Nextcloud per 50 file ids.

### Removed

- The donation links in the app store and in the three READMEs.

## [0.10.1] - 2026-12-17

### Added

- `files_update` can replace an existing file of a known type (docx, xlsx, pptx, OpenDocument,
  PDF, PNG, JPEG, GIF, WebP, UTF-8 text) with a ChatGPT attachment (`file`), under the same
  ETag condition as for text (`content`). The ETag and the exclusion tag are checked before
  the attachment is downloaded and again right before the write.
- The switch "Allow replacing existing files with an attachment"
  (`NC_MCP_FILES_UPDATE_ATTACHMENT`) is off by default and has an effect only together with
  `NC_MCP_FILES_UPDATE`, so an administrator can allow text edits without allowing binary
  replacements. It is in Administration settings, Security, MCP Connector and declared as an
  environment variable. A change takes effect after you disable and enable this app again.
  With it off, `files_update` in the tool list is the one of 0.9.0.
- The attachment is checked against the type of the existing file, not against the type it
  declares. A docx, xlsx, pptx or OpenDocument file is opened and its structure checked. The
  ZIP file must have at most 10,000 entries and a central directory of at most 16 MiB, counted
  from the directory itself before it is opened, and no ZIP64 records. No two members may
  share a name, also when the names differ only in upper and lower case. An Office file must
  have a `[Content_Types].xml` that declares its main part (`word/document.xml`,
  `xl/workbook.xml`, `ppt/presentation.xml`) as a document, workbook or presentation (a template
  or a macro type is another type), by an Override or, without one, by the Default of its
  extension, with no second entry for either, and the first element of that main part, looked
  for in its first 64 KiB, must be the root element of that type; the part is not parsed
  whole. An OpenDocument file must have `mimetype` physically first, stored, without extra
  field and with exactly that type, a `META-INF/manifest.xml` whose root element is `manifest`
  and whose root entry names the same type, and a `content.xml` or `styles.xml`. The main
  part, and `content.xml` of an OpenDocument file, is inflated in full from its own bytes,
  whatever size the ZIP file declares: it must be stored or deflated, at most 64 MiB
  uncompressed, no longer compressed than zlib's bound for that size, and have the size and
  checksum the ZIP file declares. It is inflated in blocks of 1 MiB. The ZIP file, from its first
  byte to its last, must be what its central directory describes (entries contiguous from byte 0,
  the directory and the end record closing the file); every local header must match its entry
  (name, method, flags, CRC, sizes and data descriptor); and member names must read one way only
  (no NUL byte, no Unicode Path field). `[Content_Types].xml` and
  `manifest.xml` are read up to 4 MiB. The XML is read with a parser that refuses any DTD or
  entity declaration. A PDF or an image is compared on its first bytes only (`%PDF-`, PNG,
  JPEG, GIF, WebP) and is not analysed whole, so a truncated one passes. A text file must be
  UTF-8 without a NUL byte and must not start like a binary format. The older doc, xls and ppt
  files share one signature and cannot be told apart by their first bytes, so they cannot be
  replaced. An existing file of a type without a known signature is refused before the
  download, with the list of types that can be replaced.
- With the switch on, `files_download` returns the ETag of the file in the first chunk, so a
  binary file has a handle for `files_update`. A later chunk does not carry it, and with the
  switch off the answer of `files_download` is unchanged.
- Administrators can name further exact hosts that ChatGPT attachments may be downloaded
  from, in the field "Extra hosts for ChatGPT attachments" (Administration settings,
  Security, MCP Connector; config key `attachment_hosts`) or in the environment variable
  `NC_MCP_ATTACHMENT_HOSTS` (issues 88 and 89). Both are empty by default. Entries are
  separated by commas, at most 20; each is an ASCII host name with at least two labels,
  without wildcard, scheme, port, path, user or percent sign, and never an IP address in any
  spelling, also not a hex, octal or short form such as `127.0x1`. An entry with a character
  outside ASCII is refused before it is lower-cased, so a sign such as the Kelvin sign cannot
  turn into an ASCII letter. Reading stops at the 21st distinct entry, before any label is
  checked, so a long value costs linear time. One invalid entry makes the whole value
  ignored, so no extra host is trusted; the log names the rule, never the value. A change in
  the form takes effect after you disable and enable this app again.

### Changed

- Breaking: `files_read`, `files_read_as_markdown` and `notes_read` now return the text they
  read under `text` instead of `content`, the key `fetch` already uses (issue 59). A client
  that reads `content` from these three answers has to read `text` instead. `files_download`
  is unchanged, and so is the `content` input of `files_update`, `files_upload` and
  `notes_create`.
- The server instructions say right after their first sentence that the assistant works on
  this Nextcloud only through these tools, tells the user what is missing and stops when a
  request needs something the tools do not offer, and opens the Nextcloud web interface in a
  browser only when the user explicitly asks for it, because opening a file there can modify
  it (issue 84). The sentence ends within the first 512 characters in every combination of
  switches, and the tool list is unchanged.
- Error and follow-up hints no longer tell the assistant to open Nextcloud, one of its apps
  or a browser. They address the user instead, for example "Ask the user to check the file in
  Nextcloud", and keep their diagnosis word for word; a contract test holds this.
- The descriptions of `files_upload` and `files_update` state the attachment mode:
  `files_upload` with a ChatGPT attachment takes only `path` and `file`, and the type comes
  from the attachment; `files_update` with an attachment (with
  `NC_MCP_FILES_UPDATE_ATTACHMENT` on) takes only `path`, `etag` and `file`.

### Fixed

- `files_update` no longer accepts a stale ETag from the same second. Nextcloud keeps a
  file's ETag when a second write lands in the same second, even one of another size, so the
  update now refuses, on the text and the attachment path, while the file's last change falls
  into the server's current second, with the usual conflict sentence; re-read the file and
  retry a second later. An update that arrives in a later second with an ETag read in the
  same second as another write still passes (docs/threat-model.md).
- ChatGPT attachments from two more Azure Blob accounts of OpenAI are accepted,
  `oaisdmntpreastus2.blob.core.windows.net` (issue 88) and
  `oaisdmntpreastus3.blob.core.windows.net` (issue 89); until now an attachment from them was
  refused. They are named exactly, next to `oaisdmntprdenmarkeast.blob.core.windows.net` and
  `*.oaiusercontent.com`; there is still no rule for other accounts under
  `blob.core.windows.net`, which anyone can register.
- When the download of a ChatGPT attachment fails on the way to its source (TLS, the
  connection, or a source that does not answer in time), `files_upload` and `files_update`
  now say that the attachment could not be downloaded and ask the user to attach the file
  again, instead of reporting that Nextcloud could not be reached. The message names neither
  the host nor the link of the attachment.
- The description of the field "Public address of this connector" in the admin form no longer
  runs out of the content area below 480 px: it gives the example address in two parts that
  wrap, the address of the Nextcloud and the app path `/exapps/mcp_connector`. Measured on
  Nextcloud 34 at 320, 360 and 480 px.
- With a static bearer token (`NC_MCP_STATIC_BEARER`), the server no longer causes an
  `MCPDeprecationWarning` about `validate_token_resource` at start. The setting is now
  explicitly off, which is how it behaved before, so the static token keeps working when the
  MCP SDK changes the default in 3.0.

## [0.10.0] - 2026-12-11

### Added

- `contacts_create` (bundle `contacts`): create one new contact with full name, mail
  addresses, phone numbers and organisation. It writes a new card with a new UID and
  refuses to replace an existing one. Without `addressbook` it writes into the account's
  own address book `contacts`, else into the only address book of its own if nobody else sees it;
  into a shared address book only when it is named, into a generated one never. 28 tools by
  default. Thanks to Excauboi for the request in #62.
- `forms_browse` and `forms_create`: two optional tools for the Nextcloud app Forms, off by
  default behind one switch. `forms_browse` lists the forms of the connected account, reads
  one form with its questions and options, or pages through the submissions of one form;
  reading submissions needs the right to see the results of the form. `forms_create` creates
  one form with 1 to 50 questions in the eight question types of the app and answers with
  the edit link of the form. 28 tools by default, 30 with the switch on. Thanks to
  Excauboi for the request in #61 and the pull request #65.
- The switch "Allow reading and creating forms" (`NC_MCP_FORMS`) is in Administration
  settings, Security, MCP Connector and declared as an environment variable, so an
  installation from the app store can switch the two tools on. A change takes effect after
  you disable and enable this app again.
- The two tools share, export or publish no form and edit or delete no existing form,
  question or submission; `forms_create` writes through the one PATCH site of the code
  base, into the form and the questions it has just created. A created form starts
  unshared; its owner reviews and
  publishes it in the Forms app. A timeout of `forms_create` does not mean nothing was
  created: `forms_browse` lists what is there before the call is repeated.
- Submissions are personal data of the people who answered the form. Who may see them is
  decided by Forms with the permissions of the connected account. The audit log records the
  parameter names `form_id`, `submissions`, `limit` and `offset` of a `forms_browse` call
  and no parameter of a `forms_create` call (#61).
- CI installs Forms from the app store and proves the two tools live through the tool layer
  in the job `integration`: the eight question types in their order, a dropdown of
  196 options in one request, Arabic text with quotes, a comma and a line break coming back
  unchanged, and one clean permission error for an account without the right to see results.
- If the Forms app is missing, the two tools say so and name the step that fixes it.
- A server error on the first request of `forms_create` (507 included) says the outcome is
  unknown; `forms_browse` shows whether the form exists before the call is repeated (#61).
- `forms_create` only sets the title and description of the form and `isRequired` and
  `name` of its questions, and checks that the new form is neither open to all users nor
  shown to them (#61).
- Control characters other than line break and tab are refused; a question name has at
  most 1024 characters (#61).
- The Forms tools need Forms with API v3; an answer row without its question is reported
  as an error (#61).

### Changed

- Address books, calendars and task lists that another account shared into this one are
  named without their owner and without the owner's user ID: in answers, errors, hints,
  candidate lists and `degraded` of `contacts_search`, `contacts_create`,
  `calendar_list_events`, `calendar_create_event`, `fetch`, `search`, `unified_search` and
  `prepare_context`. Nextcloud appends the owner's display name to the name of such a
  collection and, measured on Nextcloud 34 and 35, also reports that display name on its
  own; the name is shortened only when it ends with exactly " (<that display name>)".
  Otherwise an address book is "a shared address book" and a calendar "a shared calendar".
  Task lists have been named without their owner since 0.8.0 and now use the same rule.
- The id of an event in a shared calendar carries a neutral key (`s` and 16 hex characters)
  instead of the calendar's URI, which contains the owner's user ID. `fetch` also accepts
  event ids of the old form. The `calendar` parameter of `calendar_list_events` and
  `calendar_create_event` accepts the key, and when a calendar has to be picked, a shared
  one is listed as "<name> (key <key>)".
- A search hit whose link names a shared calendar or task list, raw, percent encoded or
  inside a base64 segment, links the start page of the Calendar app instead (a task, as
  before, the start page of the Tasks app), any other link of this kind the start page of
  the instance. Such hits lose their subline, which repeated the calendar's name with its
  owner; task hits get theirs back without the owner, as before.
- The store description in English, German and French has a line "New in 0.10.0" for
  creating contacts and the two Forms tools, and names Forms as optional among the areas.

## [0.9.2] - 2026-12-06

### Fixed

- The OAuth sign in no longer stops at "Sign in to continue". After Nextcloud said the
  window could be closed, the connection only finished if the user found the "Check now"
  button; the handover page carried no refresh and the waiting page polled in one branch
  only. The sign in link now lives on the waiting page, that page polls on every load, and
  the same trap is gone from all three flows: the consent of an app, the browser onboarding
  and the standalone token exchange. A page load is still exactly one request to Nextcloud,
  and an abandoned window slows itself down after the first minute (#66).

### Changed

- Dependency updates of the locked set and of the CI actions (#63, #64).

## [0.9.1] - 2026-11-26

### Fixed

- With an LDAP/AD account whose login name differs from its Nextcloud user ID, files,
  search, versions, uploads, calendars, tasks, contacts and the kein-ki exclusion work
  again over OAuth; before, every request answered 404. The connector signs in with the
  login name and addresses the account by its user ID. With a login by email address, the
  file search finds files again (#60).

## [0.9.0] - 2026-11-20

### Added

- `profile_fields_browse`: an optional read-only tool for the Nextcloud app Profile Fields,
  off by default. 27 tools by default, 28 with the switch on. Thanks to Vitor Mattos
  (@vitormattos) for #49.
- The switch "Allow reading Profile Fields" (`NC_MCP_PROFILE_FIELDS_READ`) is in
  Administration settings, Security, MCP Connector and declared as an environment variable,
  so an installation from the app store can switch the tool on. A change takes effect after
  you disable and enable this app again.
- Levels: `me` for the account's own visible fields; `definitions`, `values` and `search` use routes
  the app reserves for administrators. Only OCS GET requests with the permissions of the
  connected account; nothing is created, changed or deleted. A UID of `.` or `..` is
  refused before any request is sent.
- The switch steers this tool only. The search (`unified_search`, `search`,
  `prepare_context`) reaches the search provider of the app with or without it and follows
  the permissions of the app: an administrator finds private values, every other account
  only values the app shows it.
- CI installs Profile Fields from the app store and proves the tool live through a real MCP
  client in the job `integration`: 27 tools without the switch, 28 with it, no foreign value
  for an account without administrator rights.
- If the app Profile Fields is missing, disabled or not enabled for any of the account's
  groups, the tool says so and explains how to fix it.
- Measured on Nextcloud 34 with Profile Fields 4.0.0. On Nextcloud 35 Profile Fields is
  only available as a nightly; there the tool reports that the app is missing.

### Changed

- Tool descriptions and error hints state preconditions and errors instead of assurances, so
  an approval check such as the one in ChatGPT Business does not read them as an attempt to
  lower the risk rating (issue #53, reported by Excauboi). Behaviour is unchanged, and the
  guarantees stay in the README and the docs.
- The store description is short now and links to the README of its language for the
  details.

## [0.8.0] - 2026-11-14

### Added

- `files_create_folder` in the `files` bundle: creates one folder, or with `parents=true`
  the missing parent folders as well, at most 10 new folders per call; an existing folder
  answers `created` false.
- The answer carries the path, `created` and the file id (`file:<n>`), with `parents=true`
  also the list of the folders actually created. A stop midway names what was already
  created and leaves it in place.
- Every boundary of `files_upload` applies: the `kein-ki` exclusion (refused like a missing
  parent folder; nothing is written while the check cannot be answered), the
  `NC_MCP_FILES_ROOT` sandbox (the root is never created), and no permission check of its
  own (Nextcloud decides; a missing permission gets its own message).
- A network failure inside a chain of folders names the folders already created and says
  that the state of the folder being written at that moment is unknown.
- A folder name with whitespace at its start or end is refused before anything is written.
- A name such as `x.part` is not reported as an existing file.
- On Nextcloud 35 a name Nextcloud does not accept, inside a chain with `parents=true`,
  gets the message of a refused name instead of a server error.
- Measured on Nextcloud 32 and 35 under AppAPI impersonation, see
  `docs/folder-evidence.md`.
- Three tools in the new bundle `tasks`, the tenth app family, switchable off through
  `NC_MCP_DISABLED_TOOLS`: `tasks_search`, `tasks_read` and `tasks_create`.
- `tasks_search` searches own and shared task lists, open tasks by default; `status`
  takes open, completed or all; 25 hits per page.
- A shared list is shown without the name or the id of the person who shared it.
- `tasks_read` returns one task with its direct subtasks.
- `tasks_create` is create-only: without `list` only when there is exactly one own list
  and nobody else can see it, never into a list others can see unless it is named (a list
  shared with the account, or an own list shared with others or published by link), and
  never into a Deck calendar.
- A due date without a time stays on exactly that day.
- `fetch` reads `task:` ids, and a hit of the Nextcloud search provider `tasks` resolves
  to the same id; for a task from a shared list, `fetch` links only the start page of the
  Tasks app. Like `tasks_read`, `fetch` marks a cut description and a time without a zone.
- Measured on Nextcloud 32 and 35 under AppAPI impersonation, see
  `docs/tasks-evidence.md`.
- Three tools that change existing tasks, behind the new admin switch
  `NC_MCP_TASKS_UPDATE` ("Allow changing existing tasks"), off by default:
  `tasks_complete` completes or reopens a task, `tasks_update` changes its fields,
  `tasks_move` moves it with its subtasks into another list. All three belong to the
  `tasks` bundle.
- `tasks_read` returns the task's ETag, and each of the three works only with it; a stale
  ETag is refused. Recurring tasks are refused.

### Changed

- The server instruction adds the sentence "Tasks are never deleted."
- The documentation says exactly what changes existing content: `files_update` and the
  three task tools, each only behind its admin switch; nothing deletes, not even a task,
  and nothing moves except `tasks_move`. The admin guide (`docs/exapp-install.md`)
  explains both write switches and that on a running installation a switch is changed
  with `occ app_api:app:config:set ... --update-only`; without that option occ refuses
  to change a value that is already set.
- The App Store description in English, German and French names folders, tasks, the
  delete limit and the switch for changing tasks.

### Fixed

- `unified_search` and `search` no longer show the name of the person who shared a task
  list in a hit of the Nextcloud search provider `tasks` from that list; where the name
  cannot be removed safely, the line is left out.

## [0.7.3] - 2026-11-13

### Security

- opentelemetry-api raised from 1.45.1 to 1.45.2, which fixes CVE-2026-126360
  (GHSA-mf5v-w3w3-f6cg, low): a slow regular expression when parsing the
  `traceparent` header of incoming requests, reached through the MCP SDK.
  pip-audit over the shipped set is clean again.

## [0.7.2] - 2026-11-06

### Fixed

- The ten `NC_MCP_EXCHANGE_*` variables are declared in `appinfo/info.xml`. Before,
  the deploy daemon dropped them without a word, so an installation from the app store
  could not arm the token exchange path: `occ app_api:app:register --env` accepted them
  and the container never saw them (#42). A test now holds the declarations equal to the
  list the code reads them from.

## [0.7.1] - 2026-11-02

### Security

- pypdf raised from 6.21.2 to 6.21.4, which fixes CVE-2026-119203 to
  CVE-2026-119209 in the PDF text extraction. pip-audit over the shipped set is
  clean again.
- Further patch updates over the lock file: pydantic 2.14.2, tzdata 2026.6, and
  setup-uv 10.3.3 in the CI workflows.

## [0.7.0] - 2026-10-28

### Added

- Native ChatGPT file attachments in `files_upload` (`openai/fileParams`): trusted
  OpenAI download hosts, bounded temporary staging, and create-only WebDAV PUT.
  Validation completes before the destination write, preventing truncated source
  streams from creating partial files. Text/base64 modes remain compatible.
  Thanks to @ivankhokhryakov (#17).

### Security

- Dependency bumps over the lock file: ruff 0.17.2 and the pinned GitHub
  Actions raised to their current patch releases. pip-audit over the shipped
  set is clean.

## [0.6.2] - 2026-10-22

### Fixed

- Saving the admin settings works again on Nextcloud 34.0.3 and later. The
  settings page sends the form id without the app prefix, so
  `mcp_connector_admin` arrived as `admin`, matched no form, and nothing was
  stored although the page reported success. The form now has the id
  `admin_values`; the old registration is removed on enable, and values
  saved before are kept. Thanks to @cms-77 (#34).
- After an update, the stored admin settings are in force again. The new
  container starts while the app is still disabled, so it could not read
  them and ran with the deploy environment, including OAuth and audit
  switches, until the next disable and enable. The enable that follows an
  update now reads them again and restarts the app once when they differ.
  Thanks to @cms-77 (#33).

## [0.6.1] - 2026-10-22

### Fixed

- In the ExApp, the "Allow editing existing text files" admin setting now
  decides whether `files_update` is offered. Before, only the deploy variable
  `NC_MCP_FILES_UPDATE` did: a ticked box left the tool missing, and an
  unticked box left it on when the variable said on. Disable and enable the
  app once after changing the setting. Thanks to @cms-77 (#31).
- The conflict hint of a create-only upload says that uploads never overwrite,
  instead of claiming it for the whole server, which files_update made untrue.

### Security

- Dependencies with published advisories raised in the lock file: pillow
  13.0.0 (used by the PPTX conversion), pypdf 6.21.2, opentelemetry-api
  1.45.1 and certifi 2026.10.19. pip-audit over the shipped set is clean.

## [0.6.0] - 2026-10-18

### Added

- `files_update`: replaces one existing UTF-8 text file, whole, and only when
  the ETag from `files_read` (which now returns it) still matches; `*`, empty
  values, weak validators and lists are refused before any request. Off by
  default (`NC_MCP_FILES_UPDATE`). `versioned` is true when the version
  listing grew, null when it cannot be read. Invisible, tagged and deleted
  targets share one conflict sentence. Thanks to @Saket7002 (#9, #26) and
  @DaniW42 for the live-tested review.

- SECURITY.md with the two private reporting channels, CONTRIBUTING.md, issue
  and pull request templates, and THIRD-PARTY.md with the licences of the
  shipped dependencies.
- CI security scans: CodeQL over the source and pip-audit over the locked
  dependency set, weekly on top of every push.
- Dependabot for the three dependency surfaces (actions, docker, uv).
- docs/hardening.md (with German and French editions): every boundary this
  server offers on one page, in the order to apply them on confidential
  data, closing with a break-in drill to run before production.
- A weekly OpenSSF Scorecard run that publishes its result; the README
  carries the badge.
- docs/threat-model.md: assets, trust boundaries, attackers, every threat
  with the contract test or switch that holds its mitigation, and the
  residual risks in plain sentences.
- An injection corpus in the test suite: one poisoned value per content
  family (a file name, a calendar summary, a mail subject and preview, a
  chat message), each held to arrive character for character as data in
  its content field and to leak into no other field of the answer.
- Every GitHub release from 0.3.1 on carries a `.sig` asset beside the
  tarball it signs: the same sha512 signature the store receives,
  verifiable against the published app certificate.

### Changed

- The base image of both Dockerfile stages is pinned by its multi-arch
  digest instead of the moving `3.13-slim` tag; dependabot's docker pass
  moves the digest deliberately.
- `main` is protected against force pushes and deletion by a repository
  ruleset.
- Every workflow action is pinned to a commit SHA instead of a tag.
- `info.xml` declares the licence as `AGPL-3.0-or-later`, the same spelling
  as `pyproject.toml` and the repository licence file.
- Dependency lift after a pip-audit pass: httpx2 2.13.1 (PYSEC-2026-3846,
  -3848, -3849) and PyJWT 2.15.1 (PYSEC-2026-4141, -4183).
- Dependency lift after a pip-audit pass: mcp 2.3.0 (CVE-2026-59951, session
  accumulation in the stateful Streamable HTTP transport; this server runs the
  stateless leg, so the lift closes the audit finding rather than a live
  exposure). The SDK now surfaces only its own `ToolError` to the model and
  masks every other exception as a generic crash, so the graceful wrapper
  raises that type; the one honest sentence per error reaches the model
  unchanged.

### Fixed

- Sign in polls the endpoint Nextcloud announces in the login flow start answer
  instead of a fixed path, so instances that serve it under `index.php` or a
  subpath connect. When Nextcloud announces its public origin while the connector
  reaches it internally (split horizon, such as `http://caddy` in ExApp mode), the
  announced path and query move to the configured origin; a foreign host is never
  contacted. Sign ins started before the update have to be started again.
  Thanks to @slobinger (#18).

## [0.5.1] - 2026-10-08

### Changed

- The tool schemas no longer carry the `title` keys pydantic derives from every parameter
  name. They spelled each name a second time ("upload_id" carried `"title": "Upload Id"`),
  so no client loses information, and `tools/list` shrinks from 17763 to 15440 bytes, paid
  by every client in every session.

### Fixed

- The App Store shows the current screenshots again. The store mirror keeps the first
  version it ever fetched of a URL and never refetches, so the overview image of the
  first submission was served forever, and browsers that saw the mirror outage of
  early October cached empty bodies until 2038. Both files were renamed
  (`connections-v2.png`, `connections-page-v2.png`) and the manifest points there,
  which gives the mirror fresh entries and every browser an uncached URL.

## [0.5.0] - 2026-10-05

### Added

- `NC_MCP_DISABLED_TOOLS` switches whole tool bundles off, for example `mail,calendar`, so
  smaller models do not confuse them with the tools of a second MCP server. Every bundle
  is on unless set. An unknown name or every name at once refuses to start. It hides
  tools and is not an access control: `search`, `fetch` and `prepare_context` still reach
  the content of a hidden bundle. Declared for ExApp installations, and the start logs
  which bundles are off (#15).

### Changed

- Fetching a single Talk message now returns the complete message within the fetched-text budget, or an explicit error when that budget is exceeded. The previous `metadata.truncated` field is no longer returned for message fetches; bounded `talk_browse` previews are unchanged.

## [0.4.0] - 2026-10-01

### Added

- Files and folders that carry the collaborative system tag `kein-ki` (any casing, every variant
  with the same name) no longer appear in any tool answer: not as a hit, content, snippet, digest
  or file name. A tagged item answers exactly like a missing one. When the tag cannot be checked,
  the affected answer fails closed with one `degraded` entry. This covers files, unified search
  and fetch, notes, Talk, Tables, `prepare_context` and the Findling, Notes and comments hits.
  Limits and evidence: docs/exclusion.md (EXCL-01..07).
- `occ mcp_connector:exclusion:check [--admin <uid>] [--json]` reports in seven read-only steps
  whether the exclusion tag is set up so the connector can enforce it. It never writes (OPS-01).
- `files_read_as_markdown` reads DOCX, XLSX, PPTX and PDF files as Markdown, in slices with a
  next offset like `files_read`. The parsers ship as the optional extra `documents`; the ExApp
  image carries it. An Office file is checked against its own directory listing before anything
  is inflated, with at most 50 MiB declared in total. A PDF above 500 pages and a workbook above
  50 sheets are refused. A sheet or a Word table gives at most 256 columns and 10000 rows, and the
  Markdown of one file stops at 8388608 characters with a note. A PDF with only an owner password
  opens; a PDF that needs a user password is refused. Each conversion runs in its own worker
  process with a 512 MiB address-space limit and a 30 second wall clock, at most two at once;
  a PDF stream above 4 MiB decoded is refused before it is parsed. The tool asks the `kein-ki`
  guard alongside the stat, as `files_read` does (TOOL-14).

### Fixed

- `occ mcp_connector:exchange:check` is registered again. Its description was 325 characters,
  AppAPI stores a command description in a column of 255, and MariaDB refuses the row where
  SQLite truncates it, so on a MariaDB instance the command never appeared in `occ list`. The
  description now fits, and a test holds every command to that limit.

### Changed

- The "This link has expired" page now also says to open the link in the browser where you
  are signed in to Nextcloud. The page answers every refused authorization decision, and the
  most common one that is no expiry is an assistant app that shows the consent screen in its
  own window while the sign-in happened in another browser
  ([#11](https://github.com/street1983nk/nextcloud-mcp-connector/issues/11)).

## [0.3.2] - 2026-09-29

### Fixed

- A checkbox unticked in the admin settings now stays off. AppAPI stores an unticked
  checkbox as an empty string, and the app read that as "not set", so after the next start
  (for example a disable and enable) the default came back. That hit the three switches that
  ship on: self registration of clients, client ID metadata documents and sending Talk
  messages. An administrator who closed one of them in the form had it open again without
  any sign of it. A checkbox nobody touched still leaves the decision to the deploy variable
  and the default in code
  ([#10](https://github.com/street1983nk/nextcloud-mcp-connector/issues/10)).

## [0.3.1] - 2026-09-29

### Fixed

- `NC_MCP_FILES_ROOT` now reaches an ExApp installation. 0.3.0 did not declare it in
  `appinfo/info.xml`, so `occ app_api:app:register --env NC_MCP_FILES_ROOT=...` was accepted
  and the variable was dropped without a warning: the file tools kept the whole files area of
  every account. The standalone modes were not affected. A value passed before 0.3.1 never
  arrived, so set the variable again after the update, and check the log line below
  ([#12](https://github.com/street1983nk/nextcloud-mcp-connector/issues/12)).

### Added

- The ExApp logs at start which directory binds the file tools, or that none does, so an
  administrator can see whether the sandbox took effect.

## [0.3.0] - 2026-09-26

### Added

- Optional `files_update`, disabled by default and registered only when
  `NC_MCP_FILES_UPDATE` is enabled by an administrator. It replaces existing UTF-8 text files
  using mandatory `If-Match` ETag checks and rejects stale or deleted files without retrying.
  Each successful update records the path and old/new ETags in a dedicated audit table.
  Previous-version retention depends on the Nextcloud storage backend.

- `files_download` returns Nextcloud files as embedded MCP binary resources. It applies the
  caller's existing Nextcloud permissions, refuses folders and supports files of any total
  size through bounded 8 MiB chunks linked by `next_offset`.

- `files_upload` accepts base64 chunks for PDFs and other binary files. Nextcloud assembles
  the chunks server-side, with an 8 MiB per-call bound and `Overwrite: F` on the final step,
  so an existing destination is still refused.

- `NC_MCP_FILES_ROOT` can bind every file tool to one Nextcloud directory. Inside the sandbox,
  `/` is the configured directory and paths are resolved below it; the default remains the
  whole files area.

- File transfers now stream range responses with bounded memory, validate advertised byte
  ranges, filter DAV and unified-search metadata against the directory binding, isolate
  temporary uploads by destination and root, and reject inconsistent upload sizes and
  replacement responses. DAV result paths now support Nextcloud installed under a URL
  subpath. Documented the client-side PDF assembly and Mathpix upload-ticket handoff.

- The token exchange path can be configured, through the variables of the
  `NC_MCP_EXCHANGE_` namespace. It is off in the factory state and stays off until
  `NC_MCP_EXCHANGE_ENABLED` arms it, so an installation that sets none of these variables
  behaves exactly as before. Armed, the path requires `NC_MCP_EXCHANGE_ISSUER` and
  `NC_MCP_EXCHANGE_AZP`, and neither has a default: the first decides whose signatures are
  trusted, the second decides who may act. `NC_MCP_EXCHANGE_AUDIENCE` defaults to the
  resource URL of this instance and never to a generic name, so a token minted for one
  installation does not hold at another. That default is derived from `NC_MCP_PUBLIC_URL`,
  and an armed path that names neither of the two refuses the start instead of falling back
  to the documented loopback address: derived from that, the audience would be the same
  value on every installation and would bind a token to none of them.
  `NC_MCP_EXCHANGE_ACCOUNT_CLAIM` defaults to `sub`,
  the one claim every exchanged token carries. `NC_MCP_EXCHANGE_JWKS_URI` defaults to the
  key set path of the configured realm, `NC_MCP_EXCHANGE_JWKS_ORIGIN` to nothing, and
  `NC_MCP_EXCHANGE_ALGORITHMS` to RS256 alone. A half configuration refuses the start in
  both directions: armed without its required values, and configured without the switch
  that arms it. Nothing verifies an exchanged token yet; this release adds the
  configuration surface and the refusals around it.
- The public URL is derived when nobody set one: an installation without a stored form
  value and without `NC_MCP_PUBLIC_URL` now calls itself
  `<NEXTCLOUD_URL>/exapps/mcp_connector`, the address a HaRP ExApp is reachable under
  anyway. On Nextcloud AIO with a custom domain that removes the last manual step of a
  one click installation, asked for in the closing comment of
  [#4](https://github.com/street1983nk/nextcloud-mcp-connector/issues/4): AIO hands the
  container its public custom domain as `NEXTCLOUD_URL`, and the 421 fix of 0.1.13
  already derives the allowed hosts from the same variable. The derived candidate runs
  through the same validation as a value entered in the admin form (https, or loopback
  for a local topology), so an internal or http `NEXTCLOUD_URL` derives nothing and the
  fail-closed behavior stays exactly as it was: documented loopback default, an error
  line naming all three sources, and the setup state on the connections page. A stored
  form value and the deploy variable both win over the derivation, and split-domain
  deployments keep setting the override.
- An exchanged token acts under an existing Nextcloud account in the ExApp deployment.
  The mapping from the checked claim set to the account runs over the configured profile
  (`NC_MCP_EXCHANGE_MAPPING`), no account is ever created on this way, and an account that
  cannot be found, or whose existence cannot be determined, is refused: uncertainty about
  the account list is a refusal here, deliberately the opposite of the audit sweep, which
  keeps every chain on the same uncertainty. For such a call the container reaches
  Nextcloud through AppAPI impersonation in the name of the mapped account, without
  anything ever being provisioned for it, and the permission boundary stays with
  Nextcloud: the call sees exactly what that account may see, never more. The account list
  is cached inside the process for a minute, concurrent calls share one lookup, and after
  a failed lookup a grace period refuses without asking again.
- Repeated refusals of the token exchange path are bounded before anybody is
  authenticated. An armed path checks a signature and, when a key is unknown, fetches a key
  set, so a stranger repeating a rejected assertion is answered with 429 and a `Retry-After`
  once a source has collected too many refusals in five minutes. The deliberate exception of
  the MCP route holds unchanged for the tokens this app issues itself: a call carrying one of
  those is never counted and never refused by this bound, not even while a flood of foreign
  ones is running. With the exchange path off, nothing of this hangs at the route at all.
- In the standalone deployment a user grants, sees and withdraws the permission behind an
  exchanged token, on one browser page at `/exchange`. An exchanged token without such a
  granted permission is refused, so nobody gets a standing pass in a user's name without
  that user having granted it once. The page appears only while the exchange path is armed;
  in the factory state the address does not exist. Granting demands the same independent
  single sign-on as a consent decision, so the browser confirming the permission is proven
  to be the browser that just signed in to Nextcloud, and the permission is written only
  after that proof. The page then shows the permission with the day it was granted and the
  service that may act, and it carries the action that withdraws it. A withdrawal runs over
  the same revocation path as every other one in this app: the app password goes back to
  Nextcloud, and the immediately following call with the same exchanged token is refused,
  without a restart and without anything being emptied by hand. Every refusal of the page is
  one answer, so it says nothing about which permission exists.

### Changed

- The Findling sentence of the three store descriptions speaks plain language and no
  longer carries the acronym; a unit gate holds the rule, and the store page shows the
  new wording with the next release.

## [0.2.1] - 2026-09-18

Text only, and it needs its own release because the store reads the manifest at upload
time: the description of 0.2.0 still said that signing in through your own identity
provider was planned, one release after it shipped.

### Fixed

- The store description and all three readme files said group policies and identity
  provider sign-in were planned and not available yet. The sign-in arrived with 0.2.0, in
  the deployment without AppAPI, where the consent decision is confirmed by the OIDC single
  sign-on Nextcloud already trusts. Group policies are still planned, and now say so alone.
  The installation sections name the deployment without AppAPI as the second way to run the
  server, with a link to its setup. Nothing about the app itself changes with this release.

## [0.2.0] - 2026-09-18

Two reasons for a minor release rather than a patch. Accounts whose login name differs
from their user id could not connect at all, which is a total outage for every LDAP
instance that uses one, and the app can now be run without AppAPI. Both arrived through
issue #5, reported and built by @DaniW42.

### Added

- The consent screen and the result page name the account by its Nextcloud display name
  instead of its login name, when the instance has one. The display name is read from the
  same `cloud/user` answer that already resolves the account id, so it costs no extra
  request, and it is stored beside the connection because those pages render long after
  that answer. It is a label only: nothing is compared, owned or revoked by it. An instance
  without a display name, and every connection made before this version, reads exactly as
  before.

- A standalone OAuth deployment without AppAPI: the console script `nc-mcp-oauth` serves the
  same `/mcp` endpoint, authorization server and consent screen for a Nextcloud it reaches
  over HTTPS. Because there is no AppAPI header naming the account behind a browser, the
  consent decision is additionally confirmed by the organization's OIDC single sign-on that
  Nextcloud already trusts through `user_oidc`. Configuration, secrets and operation are
  described in `docs/standalone-oauth.md`. The ExApp is not affected.

### Changed

- A finished Nextcloud sign in now asks Nextcloud once more for the canonical account id
  (OCS `cloud/user`) before the connection is stored. That call has no retry: if it fails,
  the sign in is discarded and its app password is handed back, so a short network hiccup
  at that moment means starting the connection again. Connections are compared and paused
  by that account id from now on; connections stored before keep their login name.

### Fixed

- Accounts whose login name differs from their user id, for example with LDAP or
  alternative login names, can now approve a connection. The consent decision compared the
  user id AppAPI reports with the login name of the sign in, so for these accounts every
  approval was refused. No existing connection is affected, because none could be created.

## [0.1.15] - 2026-09-17

A text correction, and the reason it is its own release: the store reads the manifest
at upload time, so the description of 0.1.14 still named the old version range.

### Fixed

- The requirements of the app description said "Nextcloud 32 to 34" while the app
  already installs on 35. On the store page that contradicted the release table right
  above it, which listed 0.1.14 for Nextcloud 35. All three language descriptions and
  the installation paragraph of all three readme files now say 32 to 35. Nothing about
  the app itself changes with this release; 0.1.14 installs and runs on Nextcloud 35
  exactly as this one does.

## [0.1.14] - 2026-09-17

Nextcloud 35 refused to install this app, and that is what this release is for.

### Added

- The app installs on Nextcloud 35 ("Hub 26 Summer", released 2026-09-15). The declared
  window was `32` to `34`, and Nextcloud 35 refused the app outright with "not compatible
  with this version of the server", which also hit people who merely upgraded their server.
  The window now ends at 35. It was raised against a running 35.0.0 instance rather than
  against the release notes: the manifest is refused at 34 and accepted at 35, AppAPI 35.0.0
  ships and enables, and the three headers and two OCS routes this app depends on exist
  unchanged. The end-to-end run through HaRP followed on 2026-09-17: the app registers,
  enables and answers over the whole chain on a 35.0.0 instance, the OAuth flow check
  passes with its refusal cases, all 21 tools answer, and the integration suite runs
  against that instance. `docs/nc35-evidence.md` records every command.

### Fixed

- One consent handed out exactly one authorization code, which is what an authorization code
  promises. Two approvals of the same connection that arrived at the same moment both passed
  the check that the connection was still waiting for a decision, and both wrote a code: the
  write was an insert followed by a delete of the pending flow, so neither of them could see
  the other. The two are one database transaction now, the deletion of the pending flow is the
  claim, and the code is written only for the request that made the claim. The second request
  gets the page it already got when it arrived a moment later, and a refusal that loses the
  same race no longer takes back a connection the approval had just granted. Nothing about
  this changes what a client sends or receives, and no code that was ever handed out could
  reach further than the single connection it belonged to.
- A connection that was paused while its consent screen stood open followed the same rule.
  Pausing MCP access refuses a decision that arrives afterwards and hands the app password of
  that sign in back, and that refusal made its claim on the pending connection the way the two
  buttons already did. Before, a pause that arrived while an approval of the same connection
  was underway could take back what the approval had just granted, leaving an authorization
  code behind that pointed at nothing. Such a code was refused when it was exchanged, so
  nothing was ever granted that should not have been, and the paused refusal itself is
  unchanged: the app password goes back, the connection ends, and the page names the setting.

## [0.1.13] - 2026-09-11

One fix, and it is the reason this release exists so soon after 0.1.12: on Nextcloud AIO with
a custom domain, this app could not answer a single request.

### Fixed

- Nextcloud AIO with a custom domain answered every `/mcp` request with `421 Misdirected
  Request` and the body `Invalid Host header`, reported as
  [#4](https://github.com/street1983nk/nextcloud-mcp-connector/issues/4). The host allow
  list of the transport layer knew localhost and nothing else unless an operator set
  `NC_MCP_ALLOWED_HOSTS`, and an installation from the app store gets no environment
  variable to set it with. It now always carries the addresses this deployment answers to:
  the host of `NEXTCLOUD_URL`, which AIO sets to the public custom domain, and the host of
  the public address of this app when one is configured. The installation looked green
  while this happened, because the lifecycle routes sit in front of the check.
  The protection itself stays armed and every other host name is still refused with the
  same 421; nothing about this widens the check beyond the deployment's own names.
- The download of 0.1.12 carries the same fix from 2026-09-11 on, because its release asset
  was rebuilt that day. Whoever installed 0.1.12 before is not served by that and gets the
  fix with this release, which is why 0.1.13 exists.

## [0.1.12] - 2026-09-08

The record of tool calls that 0.1.11 announced is usable now: an
administrator switches it on in the admin settings and reads it with an occ command, and every
sentence this app publishes about storage, about the purge and about what is planned says what
the code does. An installed instance sees none of it before the next release, because the store
reads the manifest at upload time and an installed app keeps the code it was installed with.

### Added

- The content hit permission fidelity test: alice uploads a document whose unique marker exists
  only in the content, alice finds it over `unified_search` through the full ExApp chain, bob
  never does, and the file name provably carries no marker. It runs in CI against a real
  Nextcloud with Findling installed from the store, and it is the measurement the synergy
  banner of the READMEs points at.
- An occ command that reads the record: `occ mcp_connector:audit:read` prints the entries of one
  account or of the instance, newest first, one line per entry, and never a parameter value.
  `--user` takes an account name, or the word `instance` for the chain that belongs to no
  account; `--since` takes whole days; `--limit` takes a count; `--json` gives the same entries as
  one machine readable document, in the order the hash chain has them. Without `--limit` the
  output stops at 200 entries and says in its first line that it did, and a count above 5000 is
  brought back to 5000. The command reaches this app the way `occ mcp_connector:audit:verify`
  does, so the manifest declares no route for it and the surface reachable from outside is the
  one 0.1.11 published.
- The three environment variables of the record are declared in the manifest:
  `NC_MCP_AUDIT_LOG`, `NC_MCP_AUDIT_RETENTION_DAYS` and `NC_MCP_AUDIT_MAX_BYTES`. They are a
  convenience for an installation set up by hand; the admin settings of this app stay the way an
  administrator switches the record on, and nothing needs an environment variable.
- A fifth check in [docs/uninstall.md](docs/uninstall.md) reads the number of rows in
  `audit.sqlite3` out of the data volume, so what stays behind after a removal is a number an
  administrator can see rather than a sentence on a page.

### Changed

- The store description is a short fact list now, owner directive of 2026-09-07: what the
  connector does, what it will never do, the audit line, and the requirements, in all three
  languages. It carries one new paragraph: together with Findling this connector forms the
  retrieval layer for your own RAG, search hits include document contents with exactly the
  rights of the asking user. The measurement behind that sentence is
  tests/integration/test_content_hit_fidelity.py.
- The note of a `unified_search` answer describes the answer instead of the installation: with a
  content provider answering it says that file contents were searched and by whom, without one it
  keeps the old sentence, and the tool description points at the note instead of claiming
  anything. Before this, an instance with Findling told every client in the same payload that
  contents are not indexed while handing over content hits.
- The wording of the audit switch in the admin settings names the three things the short version
  left out: the names of the parameters, never their values, a fixed identifier of the reason
  where a call was refused, and how long a call took. It also says what a later check of the
  record does not show, that a record which ties calls to named accounts can come under the
  codetermination of a works council in Germany and in Austria, and how long rows are kept: 180
  days by default, the record stops growing at 100 MB where the oldest rows give way, and an
  account removed in Nextcloud takes its own rows with it.
- [docs/privacy.md](docs/privacy.md), [docs/uninstall.md](docs/uninstall.md) and
  [docs/faq.md](docs/faq.md) describe two databases instead of one. `occ mcp_connector:purge`
  empties the seven tables of the OAuth database and leaves the record standing, because a record
  that one command removes records nothing. All three automatic deletions are named with their
  numbers, the retention window of 180 days by default, the ceiling of 100 MB, and the removal of
  an account in Nextcloud, and deleting the data volume of this app stays the one way that takes
  the whole record with it.
- The enterprise paragraph of the store description and of all three READMEs no longer calls the
  record of tool calls planned. It is part of this app, in the open, and planned now means two
  things: policies per group, and sign in through the identity provider an organisation already
  runs.
- An installation that already runs this app sees neither the new command nor the new wording
  until an administrator has it disable and enable once, because both registrations happen on the
  path that enables the app.

### Fixed

- The three separate cleaners for names that come from outside are one rule. A name that carries
  a formatting character, such as U+202E, can no longer turn the reading direction of a line of
  output around: a character that cannot be printed becomes a space instead of falling away, so
  two parts of a name do not melt into one word.
- A `content-length` header carrying a digit that is not an ASCII digit no longer ends in a server
  error, and neither does a run of digits no integer can hold. The check command answers such a
  call the way it answers any other.

## [0.1.11] - 2026-08-28

A release without a code change. The same twenty one tools answer the same questions they
answered in 0.1.10, and an instance that updates keeps every behaviour it had. What changed is
text in the manifest, and text is the one kind of change that only a release carries to the
people who read the store page, because the store reads the manifest at upload time and at no
other moment.

### Changed

- The paragraph about reading text written by strangers, in all three store descriptions, is
  three short sentences instead of four nested ones. It still names the same four things: that
  an assistant reads foreign text next to your data, that a Talk message is the only direct way
  out, that an administrator can switch that way off, and that newly created files, cards or
  rows send nothing to anyone but can land somewhere the account shares. The last of those four
  is one general phrase now, anywhere the account shares, where the longer version listed a
  folder, a board and a table one by one.
- The author contact in the manifest moved from k.cherif@outlook.de to admin@infranode.dev, so
  the private address leaves the public store entry. The enterprise contact inside the
  description already moved with 0.1.10; this is the `authors` field the store shows next to it.

## [0.1.10] - 2026-08-28

A release without a code change. The same twenty one tools answer the same questions they
answered in 0.1.9, and an instance that updates keeps every behaviour it had. What changed is
text, and text is the one kind of change that only a release carries to the people who read it.

### Changed

- The enterprise section of the store description and of all three READMEs is a few sentences
  now instead of a page, and the contact address in it moved from k.cherif@outlook.de to
  admin@infranode.dev. The three things that section names, an audit log over every tool call,
  policies per group, and sign in through the identity provider an organisation already runs,
  exist in this version in no form and behind no setting: the section describes a plan and not
  a feature. The short wording carries that in one word, planned, where the long one spelled it
  out in a sentence of its own. The texts travel
  with this release because the store reads the manifest only at upload time, so a corrected
  text in the repository reaches nobody until the next release; 0.1.5, 0.1.6 and 0.1.9 were
  all releases for exactly that reason.

### Fixed

- Three wordings in the translated READMEs. The main heading of README.fr.md is French now and
  no longer English. The invented word "confidemment", which is not a French word, is replaced
  at both of its places in README.fr.md by a real formulation carrying the meaning the English
  text has at the same two places. README.de.md writes the product term the way the German
  store summary writes it. These are word corrections in the reading versions; no tool, no
  answer and no setting behaves differently because of them.

## [0.1.9] - 2026-08-25

A maintenance release, and not a new family of tools. The same twenty one tools 0.1.8
published answer the same questions, and an instance that updates keeps the behaviour it
had. What changed is one key of one answer that carried two meanings, and one example in
the documentation that named a provider which never existed.

### Added

- The READMEs and the store description now name a commercial add-on that is planned and
  does not exist: an audit log over every tool call, policies per group, and sign in through
  the identity provider an organisation already runs. Not one of the three is implemented in
  this release, and each of the four texts says so in a sentence of its own; the description
  travels with this release because the store reads the manifest only at upload time, so a
  corrected text in the repository reaches nobody until the next release; 0.1.5 and 0.1.6
  were both releases for exactly that reason.

### Changed

- A change of the answer format, named here because a reader of the old key has to be
  updated: in an answer of `talk_browse` on the message level, the key `truncated` of a
  single entry is now called `message_truncated`. The same word meant two things in the
  same answer, and only one of them was about the entry: on the answer level `truncated`
  says that the window of messages was cut and that there may be a next one, on a single
  entry it says that the text of that message was cut and that there is no next one for it.
  The answer level keeps `truncated` unchanged, the conversation level keeps it as well,
  and no other tool is affected. A client that stores the tool list of a connection reads
  the new description only after its next refresh, so the first answer after the update can
  arrive before the description that explains it.

### Fixed

- The `unified_search` example in the READMEs named `spreed`, which was never a provider
  id; it now names `talk-conversations`. What the example shows was right all along, an
  unknown provider answering with a URL that nothing resolves further, and only the name in
  it was wrong.

## [0.1.8] - 2026-08-25

Mail is the newest family an assistant can reach, and it is the first one that only reads.
An assistant looks through the mail of the account and reads a single message, and there is
no way in this app to send one, so the family adds reach and deliberately no second way out.
Around it, this release is about one call and one id: the bundle that answers a question in
a single round trip now also says what is waiting in Talk and how much unread mail there is,
without a subject and without a line of mail content, and a Talk message or a table found by
a search can be read where it was found.

### Added

- `prepare_context` now also carries what is waiting in Talk: at most three conversations
  with something unread or a mention, each with a preview of the last message cut at 200
  bytes. The Talk part has its own time budget and its own `degraded` entry, so a slow Talk
  or an instance without it shortens the bundle by one sentence and never delays the answer.

- `prepare_context` now also carries the unread mail counts, for at most three accounts and
  the inbox of each, and nothing else about the mail. That restriction is the point of it:
  the standard bundle contains no subject and no line of message content, only numbers. A
  count the instance does not report stays a missing field plus one sentence, never a zero.
  Measured against a running instance: the bundle answers in under two seconds with all four
  sources present, and it costs one extra pair of requests for the mail counts.

- `fetch` resolves two more kinds of id, so a search hit can be read where it was found. The
  id `message:<token>:<messageId>` is one single Talk message, read over the same context
  route that leaves no trace, and a message that cannot be read in that conversation is a
  refusal and never a neighbouring message. The id `table:<tableId>` is the title of a table,
  the number of rows it really holds and the first of them. A view is not a table, so a view
  stays a URL, and a mail search hit stays a URL as well: resolving its deep link to the id
  the full text route needs is untested, and an id that is right most of the time is an
  answer about somebody else's mail the rest of the time.

- An assistant can walk Mail on three levels, with one tool called `mail_browse`: the mail
  accounts of the account, the mailboxes of one account with their unread count, and the
  message envelopes of one mailbox, newest first. Neither the account nor the mailbox is
  ever guessed, because a right looking answer about somebody's mail is worse than a
  question.

- The envelopes can be filtered by the state of a message, by sender, by subject, by tag and
  by a time window in Unix seconds. A filter condition this connector does not know is
  refused with the list of the ones that work, instead of being dropped in silence the way
  the Mail app itself would drop it, which would answer with the unfiltered list and look
  exactly like a correct result.

- The full text of a single message travels through the existing fetch entry point, with
  the id mail:<databaseId> that every envelope carries. The body is always converted to
  text, it is cut at 32 KiB with a marker that promises no continuation, and what Nextcloud
  itself knows about the sender travels beside the text and never inside it: whether the
  sender is trusted, the DKIM and signature verdicts, and any phishing checks that fired.

- All three families degrade in one sentence on an instance without the Mail app, the same
  way Notes, Deck, Tables and Talk have done since they were added.

### Changed

- A change of the answer format, named here because a reader of the old key has to be
  updated: in an answer of `mail_browse` on the message level, the key `truncated` of a
  single entry is now called `preview_truncated`. The same word meant two things in the same
  answer, and only one of them was about the entry: on the answer level `truncated` says that
  the page of messages was cut and that there may be a next one, on a single entry it says
  that the preview text of that message was cut. The answer level keeps `truncated`
  unchanged, and no other tool is affected.

- The descriptions an assistant reads when it connects are 157 bytes shorter for exactly the
  same information, and the limit that guards them stands on a measurement of this release
  for the first time: 15612 bytes across 21 tools, so the gate came down from 18500 to 18000
  instead of up. Every byte of that surface is context an assistant does not spend on the
  question it was asked.

- The PayPal donation button of the store page points at a paypal.me address now. It carried
  a mail address in plain text on a public page before, which is a harvesting target and not
  a payment detail anybody needs. Same recipient, same account, and the store reads the
  manifest at upload time, which is why the correction becomes visible with this release.

### Security

- Mail is read only. There is no way in this app to send a mail, to create a draft, to move,
  flag or delete a message, and no attachment is downloaded, and a contract test asserts it
  against the source of the two mail modules on every run. That matters because reading mail
  completes a combination: private data, text written by strangers, and one channel out. The
  documentation names it and names the countermeasure with it, the administration switch
  NC_MCP_TALK_SEND, which closes the outgoing Talk channel for the whole instance while
  reading stays untouched. See [docs/privacy.md](docs/privacy.md).

## [0.1.7] - 2026-08-22

Another release about being found, and again not a line of the server changed. The app was
in one category and reachable under one spelling of its own subject, which is why people
looking for the thing it is did not find it.

### Changed

- The app is now in the AI and Tools categories as well, not only in Integration. Anyone
  browsing the AI category could not see it before.
- The summary now names what the app is, an MCP server, and the assistants it connects,
  because that is what people type into the search field. Measured on 2026-08-22 against
  the store search: a search for "mcp" found this app first, a search for "mcp server"
  did not find it at all, and neither did a search for "chatgpt". All three describe this
  app, and all three are now in its text.

## [0.1.6] - 2026-08-22

A release about the app store page and nothing else. No line of the server changed, the
tool set is the same twenty tools 0.1.4 published, and an instance that updates gets the
same behaviour it had before.

### Changed

- The store description is now a short list of what an assistant can do, one line per
  family, next to what it deliberately cannot do and what an account controls itself. The
  long form lives in [docs/faq.md](docs/faq.md) and
  [docs/privacy.md](docs/privacy.md), which the description links.

### Added

- The store page now carries a homepage link and both documentation links, the client setup
  for a user and the installation guide for an administrator, so a reader does not have to
  find the repository first.

## [0.1.5] - 2026-08-22

The release that put the current store page in place, and the first of two about it. No line
of the server changed here either. The second one, 0.1.6, carried the same change again
because it was not visible on the store page one minute after the upload, and that was a
mistake and not a failed release: the store serves the app page, the catalogue and the search
index from caches that refresh minutes apart. The note that says so is in
[docs/store-submission.md](docs/store-submission.md), so it does not have to be learned a
third time.

### Changed

- The store description became what it is today: one line of what this app is, one line per
  family of what an assistant can do, then what it deliberately cannot do and who holds the
  switch. The store page carries the homepage link, both documentation links and both
  donation buttons since this release. Measured on the store page on 2026-08-22 at 11:00Z,
  the proof row is in [docs/store-submission.md](docs/store-submission.md).

## [0.1.4] - 2026-08-21

The Tables app and Talk are now part of what an assistant can reach: the tables of the
account can be looked through and a row can be added to one of them, and conversations can
be read and one message can be sent into one of them. Talk is the first family in which an
assistant can put something in front of other people, so it is also the first one an
administrator can close for the whole instance with a single switch, and reading a
conversation deliberately leaves no trace in the account.

### Added

- An assistant can look through Tables on three levels: the tables the account may see,
  the columns of one table with their types and limits, and the rows themselves. A row read
  never returns a whole table. It answers with 25 rows unless a larger window is asked for,
  at most 200, and it says how many rows the table really holds, that the answer was cut
  and where the next page starts.

- A row can be added by naming the column titles, not the internal column numbers nobody
  sees in the app. A title the table does not have, a title that exists twice, a missing
  mandatory column and a table the account may read but not write to are all refused before
  anything is written, each with the next step to take. Existing rows are never changed and
  never removed, here as everywhere else in this app.

- An assistant can read the conversations of the account and the history of one of them, and
  that reading leaves no trace in the account: no read marker is moved, no notification is
  acknowledged and the online status stays as it was. The history answers the newest messages
  first, says when it was cut, and offers the way further into the past.

- An assistant can send one message into a conversation. It is addressed only by a token the
  read tool reported, so a made up address never reaches Nextcloud, and a conversation the
  account may not write in is refused before anything is sent. A sent message is never edited
  and never removed, and a message that mentions everybody, a whole group or a whole team at
  once is not sent at all: each of those turns one tool call into a notification for every
  participant or every member. A mention of a single account, of a guest or of a federated
  user is sent as written.

- An administrator can switch the sending of Talk messages off for the whole instance, in the
  settings of this app, whatever an account is allowed to do in Talk itself. Reading
  conversations and their history is not affected by that switch.

### Fixed

- Asking for something that does not exist now says so. When Nextcloud answers such a
  request with a bare error page instead of a message, the assistant used to be told that
  its app password might be wrong, which sent it looking in the wrong place. It is now told
  that the id is unknown to this instance, so it can search for the right one.

## [0.1.3] - 2026-08-21

This release adds a second way for an assistant to identify itself: by a metadata
document it publishes, instead of registering with this app first. That is the way the
current specification prefers, it is the way Claude Code connects, and an administrator
can switch it off. Next to it, a locally running assistant may now come back on the
port it actually got, which is the other half of what kept Claude Code out, and the
page a refused desktop app lands on now names the way that works for it.

### Fixed

- The version this app names in the MCP handshake is now the version that is installed.
  It was a fixed string that stayed at the first release, so a connected assistant was
  told 0.1.0 whatever version answered. The handshake now derives it from the package
  version, the single string every release raises.

- The switch for the way an app identifies itself by its own published document can now be
  set in the administration settings of this app, next to the switch for self registration.
  It was only ever a deploy variable, and an installation from the app store never receives
  one, so on exactly that kind of installation the switch could not be reached at all. Both
  switch descriptions now say what they do to each other: with self registration off, both
  ways are closed whatever the second switch says, while switching the second one off leaves
  self registration exactly as it is.

### Changed

- The page a user sees when an assistant app asks to be returned to an address it did not
  register now names the way in that works for such apps: an app password from the Nextcloud
  security settings. Nothing is shared in that case, as before, and the page still says
  nothing about which check refused the request or which address was asked for. This closes
  what was left open for apps of that shape: the sign in stays refused, and the reader is no
  longer left with a refusal and no way forward. The documentation for Cursor and the OAuth
  setup carries the same way out and the reason behind it.

- The documentation now says what a real Claude Code does with this server, because it was
  measured against Claude Code 2.1.233: it connects without registering, by publishing its
  own metadata document, and it calls tools with the account that signed in. The port it
  comes back on was measured too, over four runs, and it was a different one every time,
  which is why this app no longer compares that port. What is not new: an administrator who
  switches client registration off closes this way with it, and an administrator who keeps a
  list of allowed clients keeps it for this way as well. Both were measured on a running
  instance, and with registration off the app makes no outbound request at all.

- The documentation now says what a real Cursor does with this server, because it was
  measured against Cursor 3.2.16: the registration goes through since 0.1.2, and the sign
  in is still refused, because Cursor asks to be returned to its `cursor://` address, which
  this app does not register. Nothing is shared in that case and no password page is shown.
  Cursor users are pointed at the app password path, and the earlier reading that a client
  of this shape is no longer kept out is corrected to what it really is: the attempt now
  fails at the sign in instead of at the registration.

- The documentation now says what Nextcloud 34.0.3 really does with an external app,
  because it was measured there: the apps management lists it with its deploy daemon, its
  install button reads "Deploy and enable", and "Remove" appears in the row actions once
  the app is disabled. On 34.0.2 and earlier the apps management lists no external app at
  all, and the occ commands stay the path that works on every version. No promise of a one
  click install without the version it was measured on.
- A locally running assistant may now come back on the port it actually got. A native
  client publishes a return address without a port and takes whatever free port the
  operating system hands it at the moment of the request, and the app used to refuse
  that as a mismatch. Scheme, host, path and query are still compared exactly and only
  loopback addresses are affected, so `localhost` still does not stand in for
  `127.0.0.1` and a hosted connector gains no freedom at all. This is what kept Claude
  Code out.

### Added

- An assistant can now connect by publishing its own metadata document instead of
  registering with this app first. The address of that document is the name the client
  goes by, the app reads it once and keeps the answer for as long as the answer asks for
  and at least five minutes. It reads the document again when that window is over, and it
  does so while a connection is being made and at no other moment: a running connection,
  a token exchange and every single tool call use the information as it was read, so an
  app you connected keeps working while the site that publishes its document is
  unreachable, and nothing your assistant does can make this app wait on that site. The
  other side of that trade, said plainly: a document that was withdrawn or changed does
  not reach a connection that already exists. Ending access is a disconnect on the
  connections page of this app, or an administrator who removes the app, and both take
  effect on the very next request. Everything that holds for a registration holds here
  too: only `https` return addresses and loopback ones, an inadmissible address is dropped
  and the rest kept, the client list of an administrator decides in exactly the same
  place, and a client of this kind never holds a shared secret. The app reads such a document from public addresses only, never
  from an address inside a network, never more than five kilobytes of it, never longer than
  five seconds, never after a redirect and never an image out of it, and a failed read is
  not remembered. This is the way the current specification prefers, and it is the way
  Claude Code identifies itself.
- The approval page now names the host of the address a client goes by, and it carries a
  second warning when the app can only be reached on the computer you are using. The
  reason for the warning is worth reading once: an address of that kind says who publishes
  the information about an app, and it does not say which program on your own computer
  answers on that port. So the page says both of those things, and it does not claim that
  anybody confirmed the app.
- A new administrator switch, `NC_MCP_OAUTH_CIMD`, for the way a client identifies
  itself by the address of its own published metadata document instead of registering.
  It is on unless it is switched off, and switching off client registration switches
  this off with it: a closed door cannot be walked around through the other spelling.
- A runbook for showing this app to other people, `docs/conference-demo.md`: the one time
  setup, four stations with every command to copy and what has to be visible at each of
  them, a checklist for the ten minutes before, the things it deliberately does not show,
  and a recovery table. It was walked once end to end and it carries the measured time of
  every step, including the two answers a paused and a disconnected account really get.
  Next to it, `docs/conference-talk.md`, a five minute talk draft whose every claim names
  the measurement it comes from.

## [0.1.2] - 2026-08-20

A maintenance release with no new feature. It opens the app to clients that register a
return address of their own scheme, which is what kept Cursor out, and it tightens four
places where the app trusted what a request said about itself instead of what it sent.

### Changed

- A client that registers several return addresses at once is no longer refused
  because one of them is inadmissible. The inadmissible entries are dropped and the
  registration keeps the allowed ones, and the answer names the addresses that were
  actually registered. This is what kept Cursor out: it registers a `cursor://` scheme
  next to two acceptable addresses. The rule itself is unchanged, `https` on any host
  and `http` on loopback only, a dropped address is never a redirect target, and a
  registration whose every address is inadmissible is still refused.
- An excerpt of a document now reads only what it keeps. The bundling tool keeps two
  kilobytes per hit and used to fetch up to 512 kilobytes to do it, so one call with
  three excerpts could move one and a half megabytes through the instance. The answer
  is the same one as before, the transfer behind it is a fraction of it.
- A pause that has nothing behind it is cleaned up after 90 days. The switch a user
  sets for their own account was stored forever, also for accounts that no longer
  exist, and on setups that reuse account names a new account could inherit the pause
  of an old one and start switched off without anybody having done that. A pause with
  a connection behind it is untouched, whatever its age.
- The app's database does less work per request. The table setup ran on every single
  open of the file, including the account switch check that sits on every request of a
  connected assistant, and it now runs when a process opens the file for the first
  time. A store file that is removed while the app runs is still recreated.
- The public address is stored in one spelling. An address typed with capital letters
  in the administration settings became the name this app publishes about itself, and a
  client that was given the same address in lower case failed a comparison nothing
  explained. The scheme and the host name are levelled now, which changes nothing about
  the address itself; a path is left exactly as it was typed, because there capital
  letters do mean something.
- The administration form of a fresh installation links to the documentation instead of
  to a page that cannot exist. Before an address is set, the app does not know where it
  can be reached, and the link of the form pointed at the administrator's own machine.
- The log line an administrator gets when no usable public address is set now says
  which of the two cases it is: none is stored, or one is stored and was refused. The
  line that reports a refused address names both places it can be corrected, the deploy
  variable and the form, and which of the two wins. Neither line ever contains the
  address itself.

### Fixed

- A paused account no longer sees a consent screen it cannot use. If the access switch
  was pulled in another tab while a consent screen stood open, a reload still showed
  approve and deny. Nothing could be granted, the click was already refused, but the
  page said the opposite of the switch. It now shows the same note as everywhere else.

### Security

- The uninstall command reads only as much of a request as it is willing to read. Its
  size limit trusted the length a request announced, and a request that announces none
  was read into memory whole. The path is an internal one and needs the app's own
  credentials, so nothing was reachable from outside; the limit now counts what actually
  arrives, and the command behaves exactly as before.
- The connections page has the same limit on the same terms. Its size check also read the
  length a request announced, so a submission that announced none was read whole and
  carried out, although the page says it refuses a body larger than its four short fields
  unread. The check now counts what arrives, both places share one implementation, and an
  ordinary submission is answered exactly as before.
- The hidden value that protects the consent screen and the connections page against
  forged form submissions now expires. It used to be the same value for an account for
  the whole lifetime of the installation, and the only way to change it would have been
  to replace the data key, which makes every stored connection unreadable. It is bound
  to a one hour window now, and the previous window is accepted as well, so a page that
  was open across a full hour still submits. A page older than that is refused the way a
  forged one is: it shows itself again, and the action has to be repeated.
- A document can no longer imitate the note this app writes into a text. When a file is
  too large to be read at once, or when a document is shortened to a short excerpt, the
  answer says so in the text itself, so an assistant that reads only the text can tell a
  whole document from the beginning of one. A document that contained that exact
  sentence could pretend the excerpt of the server ended there and that what followed
  was a message of the system, or claim to be complete where it was cut. The sentence is
  now removed from the content of a document before the app writes its own, so it can
  only come from the app. What an assistant receives is otherwise unchanged.

## [0.1.1] - 2026-08-19

A maintenance release that makes the listed version installable with one click, and
removable without a leftover. Everything the store listed as 0.1.0 needed an
environment variable an administrator had no place to set.

### Added

- Administrator settings in Nextcloud for the public address of this app and for the
  three OAuth switches (client self registration, allowlist only, allowed clients).
  Administration settings, Security, MCP Connector, no environment variable and no
  shell.
- A new administrator command `occ mcp_connector:purge --force` ends every MCP
  connection of the instance: it hands every Nextcloud app password this app created
  back to Nextcloud, empties its database and deletes its data key. Run it before
  removing the app, see [docs/uninstall.md](docs/uninstall.md).
- Setup guides for Open WebUI and MUCGPT, in
  [docs/client-setup.md](docs/client-setup.md).
- Frequently asked questions, including how a user switches the app off for their own
  account and how an administrator removes it together with its data, in
  [docs/faq.md](docs/faq.md).

### Changed

- An installation whose public address is not set yet now starts and reports its setup
  state instead of stopping with an error. Before this release, a one click install
  from the store ended in a container that restarted forever, because that address can
  only be set after the install.
- The per account switch now also prevents new connections from being created. Before,
  it stopped requests of existing connections but a paused account could still connect
  another assistant.
- The store description now answers, in all three languages, the one question users
  ask: whether they can switch the app off for themselves without their administrator.
- The tool count in the readme is now correct: 16 tools, not 15, and a contract test
  reads it from the live tool registry instead of trusting the text.

### Fixed

- The `--force` option of the purge command is now accepted by the command wrapper, so
  the command can actually be run.
- Deleting the data key now passes its key name in the shape AppAPI expects, so a purge
  leaves no key behind.

## [0.1.0] - 2026-08-17

First release, submitted to the Nextcloud App Store.

### Added

- MCP server for Nextcloud, deployed as an AppAPI External App behind HaRP.
- A curated, read first set of tools for files, calendar, notes, deck and
  contacts, plus `prepare_context`, which bundles a search and the coming week
  into a single call.
- OAuth 2.1 sign in, so a hosted assistant such as Claude.ai or ChatGPT connects
  through a Nextcloud browser sign in instead of a pasted app password. Dynamic
  client registration, PKCE, and an administrator allowlist for clients.
- App password sign in for clients that cannot do OAuth.
- A per account switch and a connections page: every user pauses or resumes their
  own access and disconnects any connected assistant, on the app's own
  `/connections` page.
- Every request runs under the identity of the signed in user, so an assistant
  never sees more than that user sees in the web interface.
- A privacy and data flow description, see [docs/privacy.md](docs/privacy.md).

[Unreleased]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.2...HEAD
[0.10.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.2...v0.10.0
[0.9.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.3...v0.8.0
[0.7.3]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.2...v0.7.3
[0.7.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.3.2...v0.4.0
[0.3.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.3.1...v0.3.2
[0.3.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.2.1...v0.3.0
[0.2.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.15...v0.2.0
[0.1.15]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.14...v0.1.15
[0.1.14]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.13...v0.1.14
[0.1.13]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.12...v0.1.13
[0.1.12]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.11...v0.1.12
[0.1.11]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.10...v0.1.11
[0.1.10]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.9...v0.1.10
[0.1.9]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.8...v0.1.9
[0.1.8]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.7...v0.1.8
[0.1.7]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.6...v0.1.7
[0.1.6]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.3...v0.1.4
[0.1.3]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.2...v0.1.3
[0.1.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/street1983nk/nextcloud-mcp-connector/releases/tag/v0.1.0

**English** | [Deutsch](README.de.md) | [Français](README.fr.md)

# MCP Connector for Nextcloud

[![CI](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/ci.yml/badge.svg)](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/ci.yml)
[![Security scans](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/security.yml/badge.svg)](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/security.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/street1983nk/nextcloud-mcp-connector/badge)](https://scorecard.dev/viewer/?uri=github.com/street1983nk/nextcloud-mcp-connector)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/15326/badge)](https://www.bestpractices.dev/projects/15326)
[![Nextcloud App Store](https://img.shields.io/badge/App_Store-mcp__connector-0082c9)](https://apps.nextcloud.com/apps/mcp_connector)
[![Licence](https://img.shields.io/badge/Licence-AGPL--3.0--or--later-blue)](LICENSE)

A curated MCP server that connects your Nextcloud (files and folders, calendar, tasks, notes,
Deck, contacts, Tables, Talk and Mail) to AI assistants such as Claude, Cursor, ChatGPT or your own agents.
Installed as a Nextcloud ExApp, it is its own OAuth 2.1 authorization server as well.

**Findling + Nextcloud MCP Connector = the retrieval layer for your own RAG.**
[Findling](https://apps.nextcloud.com/apps/findling) makes the content of your documents
searchable, scans included. The connector hands those hits to any MCP client, with exactly
the rights of the asking user; measured in
[tests/integration/test_content_hit_fidelity.py](tests/integration/test_content_hit_fidelity.py).
You bring the model, and no content leaves your server.

## What it does

- 28 tools across ten app families: files, calendar, tasks, notes, Deck, contacts, Tables,
  Talk, Mail and cloud wide search; 34 when the admin enables the optional write tools
  (`files_update`, `files_move`, `tasks_complete`, `tasks_update`, `tasks_move`,
  `notes_update`)
- OAuth 2.1 to the MCP authorization specification: dynamic client registration, PKCE S256,
  audience bound tokens, refresh rotation with reuse detection and immediate revocation.
  Claude.ai and ChatGPT are given one URL and never see a password or an app password
- Every request runs with the rights of the signed in user, so Nextcloud permissions apply
  unchanged and the assistant never sees more than you do
- Per user management: every account pauses or resumes its own access and disconnects a single
  assistant, on this app's connections page under Settings, Security, MCP Connector
- `prepare_context` bundles a search, the coming week of events, the waiting Talk conversations
  and the unread mail counts into one call, each source with its own time budget
- A deliberately small tool set, so this server fits next to your other MCP servers even in
  clients with a hard tool limit
- No cron, no indexing, no telemetry, no copy of your data, and no credential is ever logged

## What this server cannot do

- No deleting: no tool deletes files, events, tasks, notes, cards or contacts; deleting a task
  is deliberately not offered
- No unconditional overwriting: `files_upload` refuses existing paths. If the admin enables
  `NC_MCP_FILES_UPDATE`, `files_update` can replace an existing UTF-8 text file (as `content`)
  only when its ETag matches the value read earlier; stale or deleted files are rejected.
  Version history depends on the Nextcloud storage backend. A second switch,
  `NC_MCP_FILES_UPDATE_ATTACHMENT` (off by default, and effective only together with
  `NC_MCP_FILES_UPDATE`), lets `files_update` also replace a file such as a Word, Excel or PDF
  file with a ChatGPT attachment. The attachment must be of the same type as the existing
  file, whatever type it declares. An Office or OpenDocument file is opened and its structure
  is checked (the directory of the ZIP file within limits and without two members of the same
  name, `[Content_Types].xml` or `manifest.xml`, the first element of the main part, the main
  part at most 64 MiB once inflated); a PDF or an image is compared on its first bytes only,
  and the older doc, xls and ppt files cannot be replaced. The ETag is checked again right
  before the write. `files_upload` also creates a new file from a ChatGPT attachment (then
  only `path` and `file`, and the type comes from the attachment). Both tools download an
  attachment over https only from `*.oaiusercontent.com` and three Azure Blob accounts of
  OpenAI, named exactly (`oaisdmntprdenmarkeast`, `oaisdmntpreastus2` and
  `oaisdmntpreastus3` under `blob.core.windows.net`). An administrator can add further exact
  host names in the field "Extra hosts for ChatGPT attachments" under Administration
  settings, Security, MCP Connector, or in `NC_MCP_ATTACHMENT_HOSTS`; both are empty by
  default. The rules: [docs/client-setup.md](docs/client-setup.md#host-allow-list).
- Existing tasks stay unchanged unless the admin turns on the switch
  "Allow changing existing tasks" (`NC_MCP_TASKS_UPDATE`): Off by default. When on, assistants
  can change one task at a time, and only with the ETag returned by `tasks_read`:
  `tasks_complete` completes it (its subtasks first) or reopens it, `tasks_update` changes its
  title, description, due date, start date, priority, tags or parent task, and `tasks_move`
  moves it with its subtasks into another own or writable shared task list. Recurring tasks
  and Deck boards are refused. On a running installation the admin changes the switch with
  `occ app_api:app:config:set mcp_connector tasks_update --value on --update-only`, see
  [docs/exapp-install.md](docs/exapp-install.md#write-switches). A change of the switch
  takes effect after you disable and enable this app again.
- Existing notes stay unchanged unless the admin turns on `NC_MCP_NOTES_UPDATE`
  ("Allow editing existing notes", off by default). When on, `notes_update` replaces the whole
  text of one note at a time, only with the ETag returned by `notes_read`; a note that changed
  since then is refused. Title, category and location stay unchanged
- No moving or renaming of files, folders or other objects, with two exceptions that ship off:
  `tasks_move` for a single task when `NC_MCP_TASKS_UPDATE` is on, and `files_move` for a
  single file when `NC_MCP_FILES_MOVE` ("Allow moving existing files") is on, only with the
  ETag read before, only into an existing folder, under the same name and never over an
  existing file. No share changes and no permission changes; binary uploads use Nextcloud's
  private chunk assembly and still refuse an existing destination
- Mail is strictly read only: no sending, no draft, no move, no flag, no delete, and no
  attachment download
- Forms stay where their owner put them: the Forms tools share or export no form, edit or
  delete no existing form, question or submission (a create writes through the one PATCH
  site in the code base, into the form and the questions it has just created), and a
  created form starts unshared: its owner reviews and publishes it in the Forms app
  (`NC_MCP_FORMS`, off by default)
- No admin access: the server acts as one user and inherits exactly that user's permissions
- No full text search inside file contents unless a search app such as Findling is installed

That is a design constraint and not a promise of good behaviour: a contract test reads the
modules, allows exactly the named exceptions (`files_update`, `files_move`, `notes_update` and
the three task tools, each only with an ETag, the MOVE of the private chunk assembly and one MOVE
each in `move_todo` and `move_file`) and fails on any other destructive call,
[tests/contract/test_no_destructive_calls.py](tests/contract/test_no_destructive_calls.py).

## Tools

**read** means the tool only reads, **create-only** means it can create new objects but never
modifies or removes existing ones, **conditional-update** means it replaces or moves an existing
object only when its ETag still matches, and **modify** means it changes an existing task, only with
the ETag from `tasks_read` and only when the admin enables it. The table is not maintained by
hand: a contract test reads the live registry and fails if a name or a level disagrees with it.

| Tool | Permission | What it does |
|------|------------|--------------|
| `files_search` | read | Files and folders by name via WebDAV search; contents are not indexed |
| `files_list` | read | The direct children of a folder, with size and modification time |
| `files_read` | read | The content of one file |
| `files_download` | read | Any-size file as bounded embedded-resource chunks |
| `files_read_as_markdown` | read | A DOCX, XLSX, PPTX or PDF file converted to Markdown, in slices |
| `files_upload` | create-only | A new text file, an any-size binary upload in base64 chunks or a new file from a ChatGPT attachment; an existing path is refused, never overwritten |
| `files_create_folder` | create-only | A new folder, optionally with its missing parents (at most 10 per call); an existing folder answers created false, nothing is overwritten |
| `files_update` | conditional-update | Replaces an existing UTF-8 text file only with its previously read ETag, and with `NC_MCP_FILES_UPDATE_ATTACHMENT` also a file of a known type from a ChatGPT attachment; available only when the admin enables `NC_MCP_FILES_UPDATE` |
| `files_move` | conditional-update | Moves one file into another existing folder under the same name, only with its previously read ETag; a changed file or a name already taken there is refused, never overwritten; available only when the admin enables `NC_MCP_FILES_MOVE` |
| `calendar_list_events` | read | Events in an explicit time range, with an explicit time zone |
| `calendar_create_event` | create-only | A new event; existing events are never changed |
| `tasks_search` | read | Open tasks by default, from own and shared task lists; 25 per page |
| `tasks_read` | read | One task with its description (capped) and its direct subtasks |
| `tasks_create` | create-only | A new task; without list only when there is exactly one own list and nobody else can see it, never into a list others can see unless it is named |
| `tasks_complete` | modify | Completes or reopens one task, only with the ETag from `tasks_read`; completing also completes its subtasks first, recurring tasks are refused; available only when the admin enables `NC_MCP_TASKS_UPDATE` |
| `tasks_update` | modify | Changes or clears the named fields of one task (title, description, due, start, priority, tags, parent), only with the ETag from `tasks_read`; every other line of the task stays as it is, recurring tasks are refused; available only when the admin enables `NC_MCP_TASKS_UPDATE` |
| `tasks_move` | modify | Moves one task with its subtasks into a named writable list, only with the ETag from `tasks_read`; the subtasks move first, a taken name or UID in the target list is never overwritten, Deck boards are never a target, recurring tasks are refused; available only when the admin enables `NC_MCP_TASKS_UPDATE` |
| `notes_search` | read | Notes by title and content, via the Nextcloud notes search provider |
| `notes_read` | read | One note |
| `notes_create` | create-only | A new note; existing notes are never changed |
| `notes_update` | conditional-update | Replaces the whole text of one existing note, only with the ETag from `notes_read`; title, category and location stay unchanged; available only when the admin enables `NC_MCP_NOTES_UPDATE` |
| `deck_browse` | read | Deck boards, stacks and cards |
| `deck_create_card` | create-only | A new card in a stack; existing cards are never changed |
| `tables_browse` | read | Tables: the tables, the columns of one, or its rows |
| `tables_create_row` | create-only | A row addressed by column titles; existing rows are never changed |
| `talk_browse` | read | Talk conversations and the history of one; reading leaves no trace |
| `talk_send` | create-only | One message into a conversation; never edited or deleted, switchable off instance wide |
| `mail_browse` | read | Mail accounts, their mailboxes and message envelopes; strictly read only |
| `contacts_search` | read | Address book contacts |
| `contacts_create` | create-only | A new contact; existing contacts are never changed |
| `profile_fields_browse` | read | Fields of the Profile Fields app: own values, and for administrators definitions, values of one account and an exact search; available only when the admin enables `NC_MCP_PROFILE_FIELDS_READ` |
| `forms_browse` | read | The forms of this account (its own and the shared ones), one form with its questions and options, or one window of its submissions with the answers grouped under their questions; reading submissions needs the right to see the results of the form; available only when the admin enables `NC_MCP_FORMS` |
| `forms_create` | create-only | A new form with its questions (1 to 50, in the eight question types of the Forms app); the form starts unshared: its owner reviews and publishes it in the Forms app; available only when the admin enables `NC_MCP_FORMS` |
| `unified_search` | read | The Nextcloud unified search across providers, permission aware |
| `prepare_context` | read | Files, notes, cards, the next week of events, waiting Talk conversations and unread mail counts in one call |
| `search` | read | OpenAI compatible search entry point, delegates to unified search |
| `fetch` | read | OpenAI compatible fetch, resolves an id to a file, note, card, event, mail, Talk message, table or task |

How the folder and task tools answered on real Nextcloud 32 and 35, and what stayed
unmeasured, for example a new folder on read-only external storage:
[docs/folder-evidence.md](docs/folder-evidence.md) and
[docs/tasks-evidence.md](docs/tasks-evidence.md).

`search` and `fetch` exist because the ChatGPT connector profile requires exactly these two
names and schemas. They are thin wrappers over the tools above, not a second implementation.

An answer of `unified_search`, with both honest cases in it: a hit whose id the read tools
resolve, and a provider whose entries stay a URL instead of an invented id. A provider that
fails or stalls is named under `degraded`, so a partial answer is visibly partial. Notes,
Deck, Tables, Talk and Mail are optional apps; the tool list stays the same everywhere and a
missing app is answered in one sentence, never with an empty result.

```json
{"query":"budget","count":2,"results":[{"id":"file:4711","title":"Budget 2026.md","url":"https://cloud.example.org/index.php/f/4711","provider":"files","kind":"file"},{"id":"url:https://cloud.example.org/index.php/call/abc123","title":"Khaled","url":"https://cloud.example.org/index.php/call/abc123","provider":"talk-conversations","kind":"url","resolvable":false}]}
```

### Optional Profile Fields integration

- `profile_fields_browse`: one read-only tool for the Nextcloud app Profile Fields, off by
  default (opt-in). 28 tools by default, 29 with the switch on.
- Needs the Profile Fields app, installed and enabled.
- Switch: "Allow reading Profile Fields" (`NC_MCP_PROFILE_FIELDS_READ`), read at start. A
  missing, off or unrecognized value leaves the tool off.
  - Installed from the app store: tick the box under Administration settings, Security, MCP
    Connector, or run `occ app_api:app:config:set mcp_connector profile_fields_read --value on` (with
    `--update-only` once the key exists). A change takes effect after you disable and enable
    this app again.
  - Every other mode: set `NC_MCP_PROFILE_FIELDS_READ=on` in the environment of the server
    and restart it.
- Levels: `me` returns the fields the connected account may see of itself; `definitions`,
  `values` (selected keys of one exact UID) and `search` (exact match, paginated) use routes
  the app reserves for administrators.
- Only authenticated OCS GET requests with the permissions of the connected account. It
  cannot create, change or delete anything and cannot change the visibility of a field.
- The switch steers this tool only and is not an access control. The app registers a search
  provider of its own (`profile_fields.directory`), and `unified_search`, `search` and
  `prepare_context` ask it with or without the switch. The search follows the permissions of
  the app: an administrator finds every value, private ones included; every other account
  finds only values the app shows it (visibility `users` or `public`) and never a private
  one. To keep profile values out of the search, use the visibility settings of the app.
- `profile_fields` is not a bundle name: `NC_MCP_DISABLED_TOOLS` does not switch this tool,
  and naming it there stops the server at start like any unknown name.
- Measured in CI on Nextcloud 34 against the store release of the app (4.0.0),
  [tests/integration/test_profile_fields_live.py](tests/integration/test_profile_fields_live.py).
  Not measured on Nextcloud 35: the app store carries only a nightly of the app for 35.

### Optional Forms integration

- `forms_browse` and `forms_create`: one read-only and one create-only tool for the
  Nextcloud app Forms, off by default (opt-in). 28 tools by default, 30 with the switch on.
- Needs the Forms app, installed and enabled.
- Switch: "Allow reading and creating forms" (`NC_MCP_FORMS`), read at start. A missing, off
  or unrecognized value leaves the tools off.
  - Installed from the app store: tick the box under Administration settings, Security, MCP
    Connector, or run `occ app_api:app:config:set mcp_connector forms --value on` (with
    `--update-only` once the key exists). A change takes effect after you disable and enable
    this app again.
  - Every other mode: set `NC_MCP_FORMS=on` in the environment of the server and restart it.
- What they do: `forms_browse` lists the forms of this account (its own and the shared ones,
  newest change first), reads one form with its questions and options, or pages through the
  submissions of one form; reading submissions needs the right to see the results of the
  form. `forms_create` creates one form with 1 to 50 questions in the eight question types
  of the app and answers with the edit link of the form.
- What they do not do: no sharing, no export, no publishing, and no editing or deleting of an
  existing form, question or submission; a create writes through the one PATCH site in the
  code base, into the form and the questions it has just created. A created form starts
  unshared: its owner reviews and publishes
  it in the Forms app. A timeout of `forms_create` does not mean nothing was created:
  `forms_browse` lists what is there before the call is repeated.
- Submissions are personal data of the people who answered the form. Who may see them is
  decided by Forms with the permissions of the connected account; the connector adds no rule
  of its own ([docs/privacy.md](docs/privacy.md)).
- The audit log records the parameter names `form_id`, `submissions`, `limit` and `offset`
  of a `forms_browse` call and no parameter of a `forms_create` call: everything the create
  takes is content.
- `forms` is not a bundle name: `NC_MCP_DISABLED_TOOLS` does not switch these tools, and
  naming it there stops the server at start like any unknown name.
- Measured on Nextcloud 34 with Forms 5.4.5; CI proves both tools live through the tool
  layer, [tests/integration/test_forms_live.py](tests/integration/test_forms_live.py).

## Switching tool bundles off

- Variable: `NC_MCP_DISABLED_TOOLS`, comma separated bundle names, read at start.
- Where to set it: as a deploy environment variable of the ExApp, either in the deploy
  options of the install/update dialog, or on the command line:
  `occ app_api:app:register mcp_connector --env "NC_MCP_DISABLED_TOOLS=mail,calendar"`
  (unregister first on an existing installation; user connections survive, the container
  is recreated). The start log names the bundles that are off.
- Default: unset, every bundle is on.
- Example: `export NC_MCP_DISABLED_TOOLS=mail,calendar`, useful when a second MCP server
  already offers mail and calendar and a smaller model confuses the two.
- Bundles and their tools:
  - `calendar`: `calendar_list_events`, `calendar_create_event`
  - `chatgpt`: `search`, `fetch`
  - `contacts`: `contacts_search`, `contacts_create`
  - `context`: `prepare_context`
  - `deck`: `deck_browse`, `deck_create_card`
  - `files`: `files_search`, `files_list`, `files_read`, `files_download`,
    `files_read_as_markdown`, `files_upload`, `files_create_folder`, `files_update` and `files_move`
    (only when enabled)
  - `mail`: `mail_browse`
  - `notes`: `notes_search`, `notes_read`, `notes_create`, and `notes_update` (only when enabled)
  - `search`: `unified_search`
  - `tables`: `tables_browse`, `tables_create_row`
  - `talk`: `talk_browse`, `talk_send`
  - `tasks`: `tasks_search`, `tasks_read`, `tasks_create`, and `tasks_complete`,
    `tasks_update`, `tasks_move` (only when enabled)
- An unknown name, or every name at once, stops the server at start with a message that
  lists the valid names.
- Not an access control: `search`, `fetch` and `prepare_context` still reach the content
  of a switched off bundle. Use Nextcloud permissions, the `kein-ki` tag or
  `NC_MCP_FILES_ROOT` to keep content away from the assistant.
- ChatGPT connectors expect the `chatgpt` bundle (`search`, `fetch`).
- The ExApp declares the variable and logs at start which bundles are switched off.

## Excluding folders: the kein-ki tag

Tag a folder or file with the collaborative tag `kein-ki` and the assistant no longer sees it or anything below it.
Check the setup with `php occ mcp_connector:exclusion:check --admin=<uid>`.
Most important limit: a tag above the root of a share does not protect the shared folder for the recipient, so tag the folder you share.
Setup, all limits and the findings they rest on: [docs/exclusion.md](docs/exclusion.md).

## Architecture

One container, one app: the connector is a Nextcloud ExApp built on FastAPI
and the official MCP SDK, serving Streamable HTTP and stdio from the same
server, and it is its own OAuth 2.1 authorization server bridging into the
Nextcloud login. Every tool call is an HTTP request against Nextcloud's own
APIs (WebDAV, CalDAV, CardDAV, OCS and app REST APIs) made as the signed-in
user, so permissions apply unchanged, and nothing is indexed or copied.

## Security

This server holds **private data**, it takes in **untrusted content** (a mail or a Talk message
is written by somebody else, and for a mail that somebody needs no account on your instance),
and it has an **outgoing channel**, `talk_send`. Those three together are what Simon Willison
calls the [lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/), and a
language model does not reliably separate data from instructions. So `talk_send` sits behind
the administration switch `NC_MCP_TALK_SEND`, which closes the outgoing channel for the whole
instance while reading stays untouched, and Mail adds reach with deliberately no way out of its
own. Neither makes prompt injection impossible. The long form, with every countermeasure and
the honest remainder, is in [docs/privacy.md](docs/privacy.md). Every boundary this server
offers on one page, in the order to apply them on confidential data:
[docs/hardening.md](docs/hardening.md). The systematic version, assets, attackers and every
threat with the test that holds its mitigation: [docs/threat-model.md](docs/threat-model.md).
The switches sit under Settings, Administration, Security:

![Admin settings of the MCP Connector](docs/screenshots/admin-settings-0.10.1.png)

## Installation

Listed in the Nextcloud App Store as
[MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) and installed as an ExApp:
enable AppAPI, register a deploy daemon, then deploy and enable the app. Nextcloud 32 to 35.
On 34.0.3 the apps management interface does this for you, on earlier versions occ is the
reliable path. The walkthrough with the exact commands and the pitfalls that actually happen:
[docs/exapp-install.md](docs/exapp-install.md).

Since 0.2.0 the server also runs without AppAPI. `nc-mcp-oauth` serves the same endpoint,
authorization server and consent screen for a Nextcloud it reaches over HTTPS, and because
no AppAPI header names the account behind a browser there, the consent decision is confirmed
by the OIDC single sign-on Nextcloud already trusts. Setup, secrets and operation:
[docs/standalone-oauth.md](docs/standalone-oauth.md).

[![MCP Connector in the Nextcloud App Store](docs/screenshots/app-store.png)](https://apps.nextcloud.com/apps/mcp_connector)

## Clients

Claude.ai and ChatGPT connect over OAuth with one URL. Claude Desktop, Claude Code, Cursor and
other local clients run the same server over stdio, with a Nextcloud app password:

```bash
uv tool install nextcloud-mcp-connector

export NC_MCP_URL=https://cloud.example.com
export NC_MCP_USER=alice
export NC_MCP_APP_PASSWORD=xxxxx-xxxxx-xxxxx-xxxxx-xxxxx
# Optional: expose only this Nextcloud directory to file tools
export NC_MCP_FILES_ROOT=/Documents/AI

nc-mcp
```

The same server speaks Streamable HTTP for remote clients, on `POST /mcp`, where
`NC_MCP_ALLOWED_HOSTS` is required in practice. Setup step by step, every environment variable
and the three errors that actually happen: [docs/client-setup.md](docs/client-setup.md). OAuth
for administrators: [docs/oauth-setup.md](docs/oauth-setup.md). Automation platforms are
clients too, with one OAuth connection per person: [docs/n8n-setup.md](docs/n8n-setup.md).

When `NC_MCP_FILES_ROOT` is set, `/` becomes that directory for the file tools. For example,
`/scan.pdf` is resolved under `/Documents/AI`, and no file tool can reach its parent folders.

![Connections page with two connected assistants](docs/screenshots/connections-page-v2.png)

## Privacy

Every call goes to your Nextcloud and returns: nothing runs in the background, no result is
cached, no index is kept. In the HTTP modes the credentials travel per request and are never
stored. Questions users ask: [docs/faq.md](docs/faq.md).

## Enterprise

The audit log is part of this app and not of an add-on. With it on, every tool call is written
down with the account it ran for, the tool, the time, the calling app and the outcome, and
never a parameter value or any part of a result. It is off by default, an administrator
switches it on in the admin settings of this app, and the entries are read with
`occ mcp_connector:audit:read`. Every entry is hash chained to the one before it, and
`occ mcp_connector:audit:verify` walks the chains and names the first place one of them is
broken.

Sign in through the identity provider your organisation already runs arrived with 0.2.0, in
the deployment without AppAPI: the consent decision is confirmed by the OIDC single sign-on
Nextcloud already trusts through `user_oidc`. A service of the organisation can also act in a
user's name with a token it exchanged at that provider, and the setup, the measured limits of
the route and what is still open about it are in
[docs/token-exchange.md](docs/token-exchange.md). Still planned on that road are group
policies.

Request a quote: admin@infranode.dev

## Development

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

`uv run pytest` starts nothing and needs nothing. `uv run pytest -m matrix` starts the HTTP
server as a subprocess, `uv run pytest -m integration` needs the local test Nextcloud from
`compose.test.yml`.

App id, package names and repository name are frozen, see
[docs/app-id-freeze.md](docs/app-id-freeze.md).

## Licence

AGPL-3.0-or-later, see [LICENSE](LICENSE). Donations: [PayPal](https://www.paypal.com/paypalme/KhaledCherifDev)
and [Stripe](https://buy.stripe.com/3cI14n2ke6AbdTPfG22VG00).

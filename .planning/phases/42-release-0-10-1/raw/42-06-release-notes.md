## MCP Connector 0.10.1

### Breaking change

- `files_read`, `files_read_as_markdown` and `notes_read` now return the text they read under `text` instead of `content`, the key `fetch` already uses (#59). A client that reads `content` from these three answers has to read `text` instead.
- Unchanged: `files_download`, and the `content` input of `files_update`, `files_upload` and `notes_create`.

### New

- `files_update` can replace an existing file of a known type (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, UTF-8 text) with a ChatGPT attachment (`file`), under the same ETag condition as a text edit. Contributed by Excauboi in #54.
- New switch "Allow replacing existing files with an attachment" (`NC_MCP_FILES_UPDATE_ATTACHMENT`): off by default, effective only together with `NC_MCP_FILES_UPDATE`, so text edits can be allowed without binary replacements. With it off, `files_update` is unchanged.
- The attachment must match the type of the existing file, whatever type it declares. Office and OpenDocument files are opened and their ZIP structure, content types and main part are checked; PDF and images are compared on their first bytes only. The older doc, xls and ppt files cannot be replaced.
- With that switch on, `files_download` returns the ETag of the file in its first chunk, so a binary file has a handle for `files_update`.
- New admin list of extra hosts for ChatGPT attachments: field "Extra hosts for ChatGPT attachments" (config key `attachment_hosts`) or `NC_MCP_ATTACHMENT_HOSTS`, empty by default (#88, #89). Exact ASCII host names only, at most 20, no wildcard, scheme, port, path or IP address. If one entry is invalid, the whole value is ignored and no extra host is trusted.

### Fixed

- ChatGPT attachments from `oaisdmntpreastus2.blob.core.windows.net` (#88) and `oaisdmntpreastus3.blob.core.windows.net` (#89) are accepted. Both are named exactly; other accounts under `blob.core.windows.net` are still refused.
- `files_update` no longer accepts a stale ETag from the same second: Nextcloud keeps a file's ETag when a second write lands in the same second, so the update is refused while the file's last change falls into the server's current second. Re-read the file and retry a second later.
- Admin form: the description of "Public address of this connector" no longer runs out of the content area below 480 px.
- With a static bearer token (`NC_MCP_STATIC_BEARER`), the server no longer causes an `MCPDeprecationWarning` about `validate_token_resource` at start.
- When a ChatGPT attachment cannot be downloaded from its source (TLS, connection or no answer in time), `files_upload` and `files_update` say so and ask the user to attach the file again, instead of reporting that Nextcloud could not be reached. The message names neither the host nor the link.

### Changed

- Server instructions: right after the first sentence, the assistant works on this Nextcloud only through the connector's tools, tells the user what is missing and stops, and opens the Nextcloud web interface in a browser only when the user explicitly asks for it (#84). The tool list is unchanged.
- Error and follow-up hints address the user instead of telling the assistant to open Nextcloud, one of its apps or a browser. Their diagnosis is unchanged.
- The descriptions of `files_upload` and `files_update` state the attachment mode: `files_upload` with a ChatGPT attachment takes only `path` and `file`, and the type comes from the attachment; `files_update` with an attachment takes only `path`, `etag` and `file`.

### Hardening

- The host list refuses an IP address in every spelling, including hex, octal and short forms such as `127.0x1`.
- An entry with a character outside ASCII is refused before it is lower-cased, so a sign such as the Kelvin sign cannot turn into an ASCII letter.
- Reading stops at the 21st distinct entry, before any label is checked, so a long value costs linear time.
- The log names the rule an entry failed, never the value.

### Admin note

- The attachment switch and the host field are in Administration settings, Security, MCP Connector. A change takes effect after you disable and enable the app again.
- 28 tools by default, 35 with every switch on (unchanged from 0.10.0).
- The app store description is unchanged from 0.10.0; this list and the CHANGELOG name what is new.

### Tested

- [Filled in from the full tests of plans 42-07 (Nextcloud 34) and 42-08 (Nextcloud 35) before the release is published.]

### Requirements

- Nextcloud 32 to 35 with AppAPI.
- Image `ghcr.io/street1983nk/mcp_connector:0.10.1` for linux/amd64 and linux/arm64.

### Credits

- Attachment replacement by Excauboi in #54.
- The server instruction sentence, measured and proposed by Excauboi in #84; the `content` key report by Excauboi in #59.
- The East US hosts reported by tylers-username in #88 and jlipworth in #89.

Full list: CHANGELOG.md

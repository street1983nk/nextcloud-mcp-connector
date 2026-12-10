## MCP Connector 0.10.0

### New

- `contacts_create` (bundle `contacts`): create one new contact with full name, mail addresses, phone numbers and organisation.
- `forms_browse` and `forms_create`: two optional tools for the Nextcloud app Forms, off by default behind one switch. `forms_browse` lists forms, reads one form with its questions and options, or pages through its submissions. `forms_create` creates one form with 1 to 50 questions in the eight question types of the app and answers with its edit link.
- Address books, calendars and task lists that another account shared into this one are named without their owner and without the owner's user ID, in answers, errors, hints and search results.
- The id of an event in a shared calendar carries a neutral key instead of the calendar's URI; `fetch` still accepts the old form.

### Limits

- `contacts_create` only creates: a new card with a new UID, an existing contact is never replaced, changed or deleted. Without `addressbook` it writes into the account's own address book `contacts`, else into its only own address book if nobody else sees it; into a shared address book only when it is named, into a generated one never.
- Forms: the two tools share, export or publish no form and edit or delete no existing form, question or submission. A created form starts unshared, with no share and no public link; its owner reviews and publishes it in the Forms app.
- Submissions are read only with the right to see the results of the form, as decided by Forms for the connected account.
- A timeout or a server error on the first request of `forms_create` means the outcome is unknown: check with `forms_browse` before repeating the call.
- The audit log records no contact content and no parameter of a `forms_create` call.

### Admin note

- Switch "Allow reading and creating forms" (`NC_MCP_FORMS`) in Administration settings, Security, MCP Connector. A change takes effect after you disable and enable the app again.
- `contacts_create` needs no switch and belongs to the bundle `contacts`, which `NC_MCP_DISABLED_TOOLS` can turn off. `forms` is not a bundle name.
- 28 tools by default, 30 with `NC_MCP_FORMS`, 35 with every switch on.

### Tested

- Full test of the installed app on Nextcloud 34.0.3 (Contacts 8.10.1, Forms 5.4.5, Profile Fields 4.0.0) and on Nextcloud 35.0.0 (Contacts 8.10.1, Forms 5.4.5): on both, 28 tools by default, 29 to 31 with one switch, 30 with `NC_MCP_FORMS` and 35 with every switch on; `contacts_create` and both Forms tools validated live, with refusals for a generated, a read-only shared and a foreign address book and for a used UID, and 36 of 36 Forms role cells equal to what Forms grants; every tool answered over stdio with the switches on and off. On Nextcloud 35 Profile Fields is only available as a nightly, so there `profile_fields_browse` was checked for its message that the app is missing.
- CI installs Forms from the app store and proves both Forms tools live in the job `integration`.

### Changed

- The store description in English, German and French has a line "New in 0.10.0" and names Forms as optional.

### Requirements

- Nextcloud 32 to 35 with AppAPI.
- The Contacts app for `contacts_create`.
- The Forms app with API v3 for `forms_browse` and `forms_create`.
- Image `ghcr.io/street1983nk/mcp_connector:0.10.0` for linux/amd64 and linux/arm64.

### Credits

- Forms support by Excauboi in #65, from the request in #61; the request for `contacts_create` by Excauboi in #62.

Full list: CHANGELOG.md

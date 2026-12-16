Title: Release 0.10.1

Base: main
Head: plan/release-0101

---

Release 0.10.1: replacing a file with a ChatGPT attachment from #54 by Excauboi, the admin list of extra attachment hosts with the East US 2 and East US 3 hosts built in (#88, #89), the `text` key for the three read tools (#59), and the server instruction sentence from #84.

- Breaking: `files_read`, `files_read_as_markdown` and `notes_read` return their text under `text` instead of `content`.
- Version 0.10.1 in `pyproject.toml`, `src/mcp_connector/__init__.py`, `appinfo/info.xml` (`<version>` and `<image-tag>`) and `uv.lock`.
- Changelog 0.10.1 in English, German and French, cut from [Unreleased], with the compare links.
- Store texts unchanged from 0.10.0 (owner decision); the store text pin is unchanged.
- Hints under `src/` address the user instead of telling the assistant to open Nextcloud, an app or a browser; a contract test holds this.
- Attachment host list: IP addresses refused in every spelling, non-ASCII refused before lower-casing, reading stops at the 21st distinct entry.
- Docs, READMEs and changelogs checked against the code and the registry in three languages, language review before the release.
- Planning notes of the release.

Tool count: 28 by default, 35 with every switch on (`scripts/check_tool_budget.py`, `tests/contract/test_tool_surface.py`), unchanged from 0.10.0.

Open before the merge:

- [ ] Full test on Nextcloud 34 (plan 42-07)
- [ ] Full test on Nextcloud 35 and joint visual check with the owner (plan 42-08)
- [ ] Security contract of phase 42 and secure-phase, `threats_open: 0` (plan 42-09)
- [ ] CI green on this branch, including `canary-nc35`

Draft until the owner merges by fast-forward.

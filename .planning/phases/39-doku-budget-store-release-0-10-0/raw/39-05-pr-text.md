Title: Release 0.10.0: contacts_create and Forms

Base: main
Head: plan/release-0100

---

Release 0.10.0, which ships `contacts_create` (request #62) and the two optional Forms tools `forms_browse` and `forms_create` from #65 by Excauboi (request #61).

- Version 0.10.0 in `pyproject.toml`, `src/mcp_connector/__init__.py`, `appinfo/info.xml` (`<version>` and `<image-tag>`) and `uv.lock` (project entry only).
- Changelog 0.10.0 in English, German and French, cut from [Unreleased], with the compare links.
- Store texts in English, German and French with a line "New in 0.10.0" and Forms as optional, approved by the owner; the SHA-256 pin of the store texts renewed.
- Tool budget re-anchored on the 0.10.0 end state: 30000 bytes (measurement with every switch on plus 15 percent, rounded up to 500); the cap of 1400 bytes per tool is unchanged.
- Fact check of the READMEs and docs in three languages against the registry and the code.
- Planning notes of the release.

Tool count: 28 by default, 30 with `NC_MCP_FORMS`, 35 with every switch on (`scripts/check_tool_budget.py`, `tests/contract/test_tool_surface.py`).

Draft until the owner merges by fast-forward.

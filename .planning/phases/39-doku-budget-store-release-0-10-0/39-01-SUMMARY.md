---
phase: 39-doku-budget-store-release-0-10-0
plan: 01
subsystem: release
tags: [release, eingangstor, umfang, budget, baseline]
requires: []
provides:
  - Worktree release-0100 auf Branch plan/release-0100, angelegt von main 28cb32f2
  - raw/39-01-tor.txt (VORAUS, ENTSCHEID, TOR, BASIS, UMFANG, GATE, BUDGET, WERKZEUG, SWITCHES, GRENZE, VERGLEICH)
  - raw/39-freigaben.txt mit FREIGABE umfang als erster Zeile
affects: [39-02, 39-03, 39-04, 39-05, 39-06, 39-07, 39-08, 39-09, 39-10, 39-11, 39-12]
tech-stack:
  added: []
  patterns: [Werkzeug-Bytes über measure und sizes aus scripts/check_tool_budget.py, Bundle aus dem registrierenden Modul]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-01-tor.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
  modified: []
decisions:
  - "Umfang 0.10.0 laut Owner (2026-12-10, Antwort ohne-pr54): contacts=ja forms=ja pr54=nein"
  - "Planungsanker der Positivkontrolle ist 1e928b00 statt 87f9a303 (Owner-Entscheid 2026-12-10: 87f9a303 kam nur per Squash auf main und ist kein Vorfahr)"
  - "Umgebung mit uv sync --frozen --extra documents (CI-Form), wie in 35-01, 36-01 und 37-01; uv.lock unverändert"
metrics:
  duration: ca. 35 min (Task 2 und 3; Task 1 durch den Vorgänger-Agenten)
  completed: 2026-12-10
---

# Phase 39 Plan 01: Eingangstor und Ausgangsstand von Release 0.10.0 Summary

Tor offen (36, 36.1 und 37 vollständig und gesichert, 38 vom Owner zurückgestellt), Umfang vom Owner als "ohne-pr54" bestätigt, Worktree release-0100 auf Basis 28cb32f2 angelegt, alle sechs Gates grün, Ausgangsmessung 35 Werkzeuge / 25899 Bytes mit allen Schaltern und 28 / 19549 im Standard, größtes Werkzeug files_upload mit 1377 Bytes, keines über 1400.

## Tasks

| Task | Inhalt | Commit |
|------|--------|--------|
| 1 | Eingangstor, nur lesend (Vorgänger-Agent, Scratchpad 39-01-tor-vorab.txt) | (kein Commit, Zeilen mit Task 3) |
| 2 | Owner-Umfang: `FREIGABE umfang forms=ja pr54=nein antwort=ohne-pr54 datum=2026-12-10` | (kein Commit, Zeilen mit Task 3) |
| 3 | Worktree, Protokolle, Gates, Messung | 8a9f9d2b docs(39-01): entry gate and baseline of release 0.10.0 |

## Kernzeilen aus raw/39-01-tor.txt

- `TOR ergebnis=offen grund=36,36.1,37-vollstaendig;38-ausserhalb-umfang(E-v1.9-05-option-c);...`
- `BASIS 28cb32f2a060e087873ed4cc06650f3abfa90532`
- `ENTSCHEID planungsanker=1e928b003cbaef6b4ddd29626d427e9dd4aa7a8f grund=87f9a303-kein-vorfahr-nach-squash quelle=Owner-Entscheid 2026-12-10`
- `UMFANG contacts=ja forms=ja pr54=nein quelle=raw/39-freigaben.txt:FREIGABE umfang`
- `BUDGET standard=28 bytes_standard=19549 alle=35 bytes_alle=25899 groesstes=files_upload:1377`
- `SWITCHES (NC_MCP_FILES_UPDATE, NC_MCP_TASKS_UPDATE, NC_MCP_PROFILE_FIELDS_READ, NC_MCP_FORMS) pr54_schalter=nein passt_zu_umfang=ja`
- `GRENZE max_tool=1400 ueber=0`
- `VERGLEICH ausgang=22938/32 18611/27 jetzt=25899/35 19549/28 schaetzung_req=26300-27200/35 21500-22400/30`
- 35 `WERKZEUG`-Zeilen (Bytes, Bundle, Schalter)

## Gates (39-RULES Abschnitt 3), Ausgangsstand auf der Basis

- pytest unit+contract: exit 0, 9694 passed, 35 skipped (321 s)
- check_tool_budget: exit 0, alle Schalter 35 Werkzeuge 25899 Bytes, Standard 28 Werkzeuge 19549 Bytes, Budget 26000
- ruff check: exit 0; ruff format --check: exit 0, 459 Dateien
- pyright (latest): exit 0, 0 errors, 0 warnings
- vulture: exit 0, 0 Funde

## Deviations from Plan

1. [Rule 3 - Blockierend] `uv sync --frozen` ohne Extra ließ 4 Testmodule (docx, pypdf, pptx, openpyxl) und pyright (19 Importfehler) scheitern. Zweiter Sync in der CI-Form `uv sync --frozen --extra documents` (ci.yml:26), genau wie in 35-01, 36-01 und 37-01; `uv.lock` und `pyproject.toml` unverändert. 39-RULES Abschnitt 1 nennt wörtlich nur einen Sync: bitte bestätigen. Protokolliert als Zeilen `UVSYNC` und `VOR-EXTRA`.
2. [Owner-Entscheid] Positivkontrolle mit Planungsanker 1e928b00 statt Planungscommit 87f9a303 (kein Vorfahr nach Squash-Merge); beide Ergebnisse stehen in der Zeile `POSITIVKONTROLLE`.
3. `SWITCHES` steht in scripts/check_tool_budget.py inzwischen in den Zeilen 24 bis 29 (vier Schalter, NC_MCP_FORMS kam mit Phase 37), nicht mehr in Zeile 24 wie im interfaces-Block.
4. Commit ohne `-c user.name/-c user.email` (Repo-Konfiguration ist bereits street1983nk, ein Hook sperrt Identitäts-Übersteuerung), ohne Trailer; Autor und Committer geprüft: street1983nk.
5. Task 2 lief nicht als Dialog in dieser Sitzung: die Owner-Antwort "ohne-pr54" wurde vom Orchestrator wörtlich übergeben und unverändert eingetragen.

## Hinweise für die Folgepläne (nicht geändert)

- Budget: 25899 Bytes liegen nur 101 Bytes unter `BUDGET_BYTES` 26000; Neuverankerung nach E1 ist Sache von 39-03 (Q-39-01).
- Forms: `forms_browse` und `forms_create` registrieren über `server/opt_forms.py` hinter dem Admin-Schalter `NC_MCP_FORMS` (ab Werk aus), nicht über ein Bundle forms. Abweichung von E-v1.9-04 in die strengere Richtung, bekannt aus 37-07-SUMMARY.md und 37-SECURITY; Texte in 39-02 müssen dem Code folgen.
- `src/mcp_connector/server/__init__.py:280` und `:283` sprechen von der "frozen 27-tool default registry"; gemessen und per Test gehalten sind 28 (tests/contract/test_tool_surface.py:625). Faktencheck 39-02, Änderung an src nur nach 39-RULES Abschnitt 4.
- Zur Information: der Owner hat für Phase 36 einen eigenen, unabhängigen secure-phase-Lauf vor dem Tag v0.10.0 entschieden; die Hauptsitzung plant ihn.
- main steht 5 Commits vor origin/main (gewollt ungepusht), origin_vor_main=0.

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche. T-39-01-01 (VORAUS je Vorphase mit SECURITY und threats_open=0), T-39-01-02 (FREIGABE umfang wörtlich, kein Widerspruch zum Messstand), T-39-01-03 (BASIS mit Positivkontrolle, Anker laut Owner, origin_vor_main=0) und T-39-01-04 (35 WERKZEUG-Zeilen, GRENZE ueber=0) umgesetzt.

## Self-Check: PASSED

- raw/39-01-tor.txt und raw/39-freigaben.txt vorhanden, Commit 8a9f9d2b im Log des Branches plan/release-0100; Plan-Verify von Task 2 und Task 3 grün.

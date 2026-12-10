---
phase: 39-doku-budget-store-release-0-10-0
plan: 05
subsystem: release
tags: [release, version, changelog, EXAPP-17, EXAPP-18]
requires:
  - raw/39-01-tor.txt (UMFANG contacts=ja forms=ja pr54=nein, BASIS, BUDGET)
  - 39-02 Faktencheck ([Unreleased] 14 Punkte je Sprache, keine README-Statuszeile)
  - 39-04 Store-Texte Variante N mit Pin
provides:
  - Version 0.10.0 an allen gekoppelten Stellen plus uv.lock-Projekteintrag
  - CHANGELOG-Block 0.10.0 EN/DE/FR (15 Punkte je Sprache) mit Linkzeilen
  - Release-Notiz, PR-Text, Antwortentwürfe #61, #62, PR #54
affects: [39-06, 39-07, 39-08, 39-09, 39-10, 39-12]
tech-stack:
  added: []
  patterns: [byte-genaue CRLF-Ersetzung mit Eindeutigkeitsprüfung, uv.lock nur Projektzeile plus uv lock --check]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-abschluss.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-release-notes.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-pr-text.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-antwort-61.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-antwort-62.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-antwort-pr54.md
  modified:
    - pyproject.toml
    - src/mcp_connector/__init__.py
    - appinfo/info.xml
    - uv.lock
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
decisions:
  - "CHANGELOG-Linkzeile [0.10.0]: compare/v0.9.2...v0.10.0 statt v0.9.1 wie im Plan: v0.9.2 ist das letzte Release (aus v0.9.1 geschnitten, Block [0.9.2] steht auf main)"
  - "uv.lock nur in der Projektzeile geändert (uv 0.11.7 setzt revision 5 auf 3 zurück und ändert einen Marker); uv lock --check exit 0, wie 35-03"
  - "Neue Budget-Referenz ab 39-05: bytes_alle=25900, bytes_standard=19550 (+1 Byte je durch serverInfo.version in tools/list _meta)"
  - "Antwortentwurf PR #54 ersetzt den noch nicht geposteten Phase-38-Entwurf; der Owner postet genau eine Nachricht nach dem Store-Release"
  - "Release-Notiz nennt kein Bundle forms (Code: Schalter NC_MCP_FORMS, forms ist kein Bundle-Name), abweichend vom Planwortlaut"
metrics:
  duration: ca. 45 min
  completed: 2026-12-10
---

# Phase 39 Plan 05: Version 0.10.0, CHANGELOG-Block und Entwürfe Summary

Version 0.10.0 steht an allen vier gekoppelten Stellen und im uv.lock-Projekteintrag, der CHANGELOG-Block 0.10.0 (15 Punkte je Sprache, Datum 2026-12-10) ist in EN/DE/FR aus [Unreleased] geschnitten, alle Gates und die volle Suite sind grün; Release-Notiz, PR-Text und die drei Antwortentwürfe liegen als Dateien vor, nichts ist gepostet.

## Tasks

| Task | Name | Commit | Ergebnis |
|------|------|--------|----------|
| 1 | Version 0.10.0 und Changelog-Block in drei Sprachen | 240f8c14 | `release: 0.10.0`, 8 Dateien, Protokoll raw/39-05-abschluss.txt |
| 2 | Release-Notiz, PR-Text, Antwortentwürfe | 02e9436e | `docs(39-05): release notes, PR text and reply drafts for 0.10.0`, 5 Dateien |

## Versionsstellen

| Stelle | alt | neu |
|--------|-----|-----|
| pyproject.toml:3 `version` | 0.9.1 | 0.10.0 |
| src/mcp_connector/__init__.py:7 `__version__` | 0.9.1 | 0.10.0 |
| appinfo/info.xml:116 `<version>` | 0.9.1 | 0.10.0 |
| appinfo/info.xml:196 `<image-tag>` | 0.9.1 | 0.10.0 |
| uv.lock:613 Projekteintrag | 0.9.1 | 0.10.0 |
| README-Statuszeile | keine vorhanden | unverändert |

`UVLOCK geaendert=1 nur_projekt=ja`, CRLF überall erhalten.

## Gates

| Gate | Ergebnis |
|------|----------|
| pytest tests/unit tests/contract (-p no:xdist) | 9694 passed, 35 skipped, Exit 0 (323 s) |
| pytest -q -p no:xdist (ganze Suite, Runbook) | 9694 passed, 35 skipped, 0 failed, Exit 0 (299 s) |
| check_tool_budget.py | Exit 0; 25900 Bytes, 35 Werkzeuge, Budget 30000; Standard 19550 Bytes, 28 Werkzeuge; größtes files_upload 1377 |
| ruff check . | Exit 0 |
| ruff format --check . | Exit 0, 459 Dateien |
| pyright (latest) | 0 errors, 0 warnings |
| vulture | Exit 0 |
| Archiv | dist/mcp_connector-0.10.0.tar.gz, 6 Dateien unter mcp_connector/, info.xml 0.10.0, keine README-Statuszeile; nicht committet |
| Sprache | UMLAUT CHANGELOG.de.md geprueft=35 fehler=0; FRANZ CHANGELOG.fr.md geprueft=14 fehler=0; DASH 0; Schließwort 0 |
| Diff src/ gegen BASIS | nur `__init__.py` |

## Deviations from Plan

1. **[Rule 1, Plan-Fakt] Linkzeilen mit v0.9.2 statt v0.9.1.** Der Plan (Stand 27.11.) kannte 0.9.2 nicht. `git tag` und die vorhandene Linkzeile zeigen v0.9.2 (Bugfix-Release vom 06.12., aus v0.9.1 auf `release/0.9.2` geschnitten, Inhalt per Cherry-Pick auf main). Darum `[0.10.0]: compare/v0.9.2...v0.10.0` und `[Unreleased]: compare/v0.10.0...HEAD`; der Verify-Grep wurde mit v0.9.2 ausgeführt.
2. **[Rule 3] uv.lock per Bytes statt per Ausgabe von `uv lock`.** `uv lock` (uv 0.11.7) änderte zusätzlich `revision` 5 auf 3, einen pycparser-Marker und schrieb LF. Verworfen, nur die Projektzeile ersetzt, `uv lock --check` Exit 0; Vorbild 35-03.
3. **Befund Budget-Bytes +1.** 25899 auf 25900 und 19549 auf 19550 gegen die BUDGET-Zeile von 39-01. Gemessene Ursache: `_meta.io.modelcontextprotocol/serverInfo.version` in tools/list, "0.10.0" ist ein Zeichen länger als "0.9.1". Werkzeugzahlen und alle Werkzeuggrößen unverändert. 39-RULES Abschnitt 3 sagt bei geänderter Zahl "anhalten"; nicht angehalten, weil die Änderung zwingend aus dem vom Plan verlangten Versionssprung folgt und die Werkzeugfläche gleich ist. **Zur Kenntnis der Hauptsitzung:** neue Referenz für 39-06 bis 39-12 ist 25900/19550.
4. **Release-Notiz ohne "Bundle forms".** Plan sprach von einem neuen Bundle forms; der Code hat den Schalter `NC_MCP_FORMS`, `forms` ist kein Bundle-Name (39-02 FAKT README.md:201). Die Notiz folgt dem Code.
5. **Antwortentwurf PR #54.** Bei pr54=nein steht die Pflichtzeile "Entfällt: PR #54 reist nicht mit 0.10.0 (FREIGABE umfang)" oben. Darunter, wie von der Hauptsitzung verlangt, ein Text für nach dem Release, der den noch nicht geposteten Entwurf `.planning/phases/38-anhang-ersatz-aus-pr-54/raw/38-antwort-entwurf-en.txt` ersetzt (gleiche Aussagen: Ziel 0.10.1, Rebase plus die vier Review-Punkte, Workflow-Läufe nach dem Rebase, Beschreibung bleibt), damit der Owner nur eine Nachricht postet.
6. Commits mit `git commit` ohne `-c`-Identität (Hook sperrt das Übersteuern; Konfiguration street1983nk <k.cherif@outlook.de> geprüft, Autor und Committer stimmen), ohne Trailer. Der erste Commit wurde lokal einmal per `--amend` in der Nachricht berichtigt (Punktzahl), nichts gepusht.
7. Schritte state.advance-plan, roadmap.update-plan-progress und requirements.mark-complete übersprungen (39-RULES Abschnitt 4).

## Known Stubs

- raw/39-05-release-notes.md, Abschnitt Tested: Zeile `TODO-39-08: Full test on Nextcloud 34 and 35: <values from 39-06 and 39-08>`, gewollt; 39-08 füllt sie mit den Messwerten, vor dem Push geprüft (39-09).

## Threat Flags

Keine neue Angriffsfläche. T-39-05-01 (Manifest-Gate grün, version = image-tag = Paketversion), T-39-05-02 (uv.lock ein Zeilenpaar), T-39-05-03 (Schließwort-Grep über CHANGELOGs und alle fünf Entwürfe: 0), T-39-05-04 (nur Dateien, kein gh-Schreibaufruf, Vermerk "durch den Owner"), T-39-05-05 (Notiz nur aus dem CHANGELOG-Block, Tested als TODO-39-08) gemindert.

## Self-Check: PASSED

- Dateien vorhanden: raw/39-05-abschluss.txt, raw/39-05-release-notes.md, raw/39-05-pr-text.md, raw/39-05-antwort-61.md, raw/39-05-antwort-62.md, raw/39-05-antwort-pr54.md
- Commits 240f8c14 und 02e9436e im Log

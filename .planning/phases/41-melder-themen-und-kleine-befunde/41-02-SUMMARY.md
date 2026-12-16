---
phase: 41-melder-themen-und-kleine-befunde
plan: 02
subsystem: tools (files, notes, chatgpt fetch), integration tests, acceptance run, changelog
tags: [issue-59, readk-01, breaking-change, text-key]
requires:
  - phase: 40 (PR #54 gemergt, squash d8fc506d)
  - phase: 41-01 (derselbe Arbeitsbaum auf main, seriell)
provides:
  - files_read, files_read_as_markdown und notes_read antworten am Draht unter text statt content, wie fetch
  - Integrationstests und scripts/acceptance_all_tools.py lesen bei den drei Werkzeugen text
  - Breaking-Change-Hinweis im Abschnitt Unreleased der drei CHANGELOGs
  - Drahtmessprogramm measure_text_key.py mit Positivkontrolle
affects: [41-03 (Live-Beleg der drei Werkzeuge in Task 1), 42 (REL-01 Doku, Volltest, REL-03 Antwort an den Melder von Issue 59)]
tech-stack:
  added: []
  patterns:
    - "Schlüssel am Draht messen: In-Memory-Client gegen den registrierten Server, respx mit eigenen Antworten, Top-Level-Schlüssel des JSON-Textblocks"
    - "RED-Gegenprobe ohne Checkout: src aus HEAD per git archive in den Scratch, PYTHONPATH darauf"
key-files:
  created:
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-02-text-key.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-02-measure_text_key.py.txt
  modified:
    - src/mcp_connector/tools/chatgpt.py
    - src/mcp_connector/tools/files.py
    - src/mcp_connector/tools/notes.py
    - tests/unit/test_excerpt_batch.py
    - tests/unit/test_file_transfer_review.py
    - tests/unit/test_files_read.py
    - tests/unit/test_files_read_as_markdown.py
    - tests/unit/test_notes_exclusion.py
    - tests/unit/test_notes_tools.py
    - tests/integration/test_exclusion_live.py
    - tests/integration/test_files_read_as_markdown.py
    - tests/integration/test_files_roundtrip.py
    - tests/integration/test_http_tool_call.py
    - tests/integration/test_notes_roundtrip.py
    - tests/integration/test_permission_parity_share.py
    - scripts/acceptance_all_tools.py
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-ablauf.txt
key-decisions:
  - "Übernahme per git cherry-pick --no-commit f5006912: 0 Konflikte, Diff wie im Quellcommit (9 Dateien, +17 -17); Commit-Text neu, ohne Trailer, Herkunft als Satz im Rumpf"
  - "Kein von PR #54 neu hinzugefügter Leseweg; die einzigen Leser der drei Ergebnisse in src sind die zwei fetch-Leser aus dem Quellcommit"
  - "test_canary_world.py bleibt unverändert: Zeile 178 liest die rohe Notes-REST-Antwort (harness.notes), nicht notes_read"
  - "docs/exchange-evidence.md zeigt in vier Zeilen aufgezeichnete files_read-Antworten mit content; als Befund für Phase 42 gelistet, nicht geändert"
requirements-completed: [READK-01]
duration: 27min
completed: 2026-12-16
---

# Phase 41 Plan 02: text statt content in den drei Lesetools (Issue 59) Summary

**files_read, files_read_as_markdown und notes_read antworten jetzt mit dem Schlüssel `text` statt `content`, wie fetch. Am Draht vorher `content` bei 3 von 3, nachher `text` bei 3 von 3; files_download und fetch in den Schlüsseln gleich, tools/list SHA-gleich. Alle Konsumenten im Repo nachgezogen, der Bruch in drei CHANGELOGs angekündigt.**

## Performance

- **Dauer:** etwa 27 min (Planstart 07:33 Ortszeit, Ende 08:00)
- **Abgeschlossen:** 2026-12-16
- **Tasks:** 2 von 2
- **Geänderte Dateien:** 19 Produkt-, Test- und Doku-Dateien, 3 Protokolldateien

## Accomplishments

- Eingangs-Gate grün: `GATE-EINGANG 41-02 attachment=0 betreff=0 summary=0 ancestor=0 kontrolle_v0100=128`, `PLAN 41-02 start main=fab02cdd... pr54=gemergt`.
- Drahtmessung (In-Memory-Client, gemockte Nextcloud mit eigenen Antworten): vorher `READK text=0 content=3`, nachher `READK nachher text=3 content=0 download_gleich=ja`. Der JSON-Vergleich vorher/nachher zeigt genau drei Änderungen (je `content` raus, `text` rein). Positivkontrolle: ein gepflanztes `{"content": ...}` wird als `READK verletzt` gemeldet, auch im structuredContent und wenn beide Schlüssel stehen.
- RED belegt: die sechs übernommenen Unit-Testdateien gegen den src-Stand vor der Übernahme: 11 failed, 199 passed; nachher 210 passed. Auswahl `-k "read or notes or excerpt or transfer or fetch"`: 1220 passed, 18 skipped.
- tools/list unverändert: SHA-256 Standard c800b234... und alle Schalter 9f5a57d9... vorher und nachher gleich; Budget 28/35 Werkzeuge, 19550/26372 Bytes, files_update 1386 Bytes, gleich. Beschreibungen und Eingabeschemas damit unverändert.
- Konsumenten: 25 Grep-Treffer einzeln eingeordnet, 17 Zugriffe umgestellt (6 Integrationsdateien, Abnahmeprogramm), 8 bleiben (files_download, Notes-REST-Antwort, Eingabe von notes_create). Gegenprobe nach der Änderung: 8 Resttreffer, alle mit `aktion=bleibt` in der Liste. Zusätzlich jeder Aufruf der drei Werkzeuge in tests/integration, tests/contract und scripts gelesen, auch ohne content-Treffer.
- CHANGELOG: Abschnitt `### Changed` / `### Geändert` / `### Modifié` im Unreleased-Teil mit `Breaking:` / `Inkompatible Änderung:` / `Changement incompatible :`; CRLF erhalten, breiteste neue Zeile 92 Zeichen, keine Versionsnummer 0.10.1 gesetzt. Umlaut-Audit 35 Wörter, 0 Fehler; Dash-Prüfung mit Positivkontrolle über 20 Dateien, 0 Treffer.

## Task Commits

1. **Task 1: Übernahme von f5006912** - `34622974` (fix)
2. **Task 2a: Integrationstests und Abnahmeprogramm** - `9b632775` (test)
3. **Task 2b: CHANGELOG-Hinweis DE/EN/FR** - `91d9da73` (docs)
4. **Task 2c: Protokolle, Messprogramm, Gates** - `5eec4088` (docs)

## Gates (alle Exit 0)

- pytest unit+contract: 9997 passed, 35 skipped, 0 failed
- Budget: 28 Standard, 35 alle, 26372 von 30000 Bytes, größtes Werkzeug files_update mit 1386 Bytes
- ruff check, ruff format (463 Dateien), pyright latest (0 Fehler), vulture: grün
- Gesamtlauf: 9997 passed, 35 skipped, gegengeprüft mit --collect-only (10032)
- Warnungen: nur die zwei bekannten (anyio CallSpec2; MCPDeprecationWarning validate_token_resource, bis 41-04)
- Diff-Beweis: 19 Pfade seit fab02cdd, alle in files_modified, `fremd=0`
- Plan-`<verify>` beider Tasks per Skript grün (V1_OK, V2_OK)

## Deviations from Plan

Keine inhaltlichen. Präzisierungen:

1. **Draht ist ein JSON-Textblock, kein structuredContent.** Der Plan spricht von structuredContent; die drei Lesetools und files_download sind mit `structured_output=False` registriert. Gemessen wurden die Top-Level-Schlüssel des JSON im ersten Textblock, dazu structuredContent, wo es existiert (nur fetch). Das Urteil prüft beides.
2. **fetch nur über eine Notiz gemessen** (`note:77`), weil der Dateiweg von fetch eine Suche über die fileid braucht. Der Dateileser von fetch ist durch die Unit-Tests aus f5006912 gedeckt (test_excerpt_batch.py, test_chatgpt_fetch.py grün).
3. **REST-Kategorie `nextcloud-quelle`** zusätzlich zu den Plan-Kategorien: notes.py:208 liest das Feld `content` der Notes-REST-Antwort; der Antwortschlüssel davor ist `text`.
4. **Zwei Fehlbedienungen ohne Wirkung auf das Repo:** ein versehentlicher Aufruf `uv run --no-sync python -I -c 1` (No-op) und ein missratener Heredoc mit `python -`, der leer auf stdin wartete und von mir beendet wurde. Beides verstößt gegen die Hausregel "nie python -/-c"; es wurde nichts ausgeführt oder geschrieben.
5. Schritte state.advance-plan, roadmap.update-plan-progress und requirements.mark-complete übersprungen (41-RULES B); STATE, ROADMAP und REQUIREMENTS pflegt die Hauptsitzung.

## Grenzen

- Die umgestellten Integrationstests und scripts/acceptance_all_tools.py sind nur gesammelt (355 Tests, 0 Fehler) und mit ruff geprüft. Live laufen sie erst im Volltest der Phase 42; der Live-Beleg der drei Werkzeuge gegen echte Nextcloud folgt in 41-03 Task 1.
- Der Melder von Issue 59 hat den Testbuild nicht bestätigt; die Antwort im Issue ist Phase 42 (REL-03).

## Befunde für Phase 42 (nicht geändert)

- **docs/exchange-evidence.md:109, 111, 188, 197** zeigen aufgezeichnete files_read-Antworten mit `content` (datierter Mitschnitt). Phase 42 REL-01 entscheidet: als historischen Beleg stehen lassen oder einen Hinweis auf den neuen Schlüssel ergänzen.
- READMEs: kein Satz nennt den Antwortschlüssel der drei Werkzeuge; `content` erscheint dort nur als Eingabe von files_update (README.md:46, README.de.md:54, README.fr.md:55) und als Prosa (README.md:99). Keine Werkzeugzahl geändert (28/35 gemessen).

## Threat Model

- T-41-06: cherry-pick --no-commit, 0 Konflikte; REST-Liste aller verbleibenden `"content"`-Stellen in src eingeordnet, keine übersehen.
- T-41-07: CHANGELOG-Hinweis dreisprachig; Abnahmeprogramm und Integrationstests umgestellt.
- T-41-08: nur Umbenennung; test_notes_exclusion.py grün, gleiche Ausschlussprüfungen.
- T-41-09: files_download am Draht gleich vorher; tools/list-SHA in beiden Zuständen gleich.
- Keine neue Angriffsfläche.

## Übergabe

- Nichts gepusht, keine GitHub-Posts, kein Docker. Lokal ungepusht kommen dazu: 34622974, 9b632775, 91d9da73, 5eec4088 und der SUMMARY-Commit.
- Branch test/261211-issue59-text-key und Worktree issue59 nur gelesen, unverändert; nach dem Push kann die Hauptsitzung sie aufräumen.
- Protokoll: raw/41-02-text-key.txt; Messprogramm: raw/41-02-measure_text_key.py.txt.

## Self-Check: PASSED

- Dateien vorhanden: alle 19 geänderten Pfade, raw/41-02-text-key.txt, raw/41-02-measure_text_key.py.txt, raw/41-ablauf.txt
- Commits vorhanden: 34622974, 9b632775, 91d9da73, 5eec4088
- Plan-`<verify>` beider Tasks grün

---
phase: 41-melder-themen-und-kleine-befunde
plan: 01
subsystem: server-instructions, documents, registry
tags: [issue-84, instructions, hints, tool-count]
requires:
  - phase: 40 (PR #54 gemergt, squash d8fc506d; Anhang-Schalter NC_MCP_FILES_UPDATE_ATTACHMENT)
provides:
  - Werkzeuggrenze aus Issue 84 in den Server-Instructions, am Draht in 32 Schalterkombinationen gemessen
  - Vertragstest test_the_tool_boundary_sentence_ends_within_the_first_512_characters
  - zwei documents-Hinweise an den Nutzer gerichtet
  - Registrierungskommentar mit gemessener Standardzahl 28
affects: [41-02, 41-03, 41-04, 42 (REL-01 Doku- und Zahlencheck, REL-03 Antwort an den Melder)]
tech-stack:
  added: []
  patterns:
    - "Instructions am Draht messen: frischer Interpreter, In-Memory-Client, client.instructions aus der initialize-Antwort"
key-files:
  created:
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-01-instructions.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-01-measure_instructions.py.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-freigaben.txt
  modified:
    - src/mcp_connector/server/__init__.py
    - tests/contract/test_tool_surface.py
    - src/mcp_connector/documents/__init__.py
    - src/mcp_connector/documents/zipguard.py
    - tests/unit/test_documents_convert.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-ablauf.txt
key-decisions:
  - "Satz aus Issue 84 wörtlich übernommen, kein Wort geändert; er steht vor allen Schalterzweigen und endet in jeder der 32 Kombinationen bei Zeichen 360"
  - "Nur die zwei documents-Hinweise umformuliert; 11 weitere Hinweise im Modell-Imperativ nur als Befund für den Owner (Umfang nicht ausweiten)"
  - "docs/n8n-setup.md nennt 23 Werkzeuge im Präsens (heute 28); außerhalb files_modified, als Befund für Phase 42 REL-01"
requirements-completed: [INST-01, INST-02, FIX-01]
duration: 26min
completed: 2026-12-16
---

# Phase 41 Plan 01: Werkzeuggrenze aus Issue 84, Hinweise an den Nutzer, Kommentar 28 Summary

**Der gemessene Satz des Melders steht wörtlich direkt nach dem ersten Satz der Server-Instructions und endet in allen 32 Schalterkombinationen bei Zeichen 360 (Grenze 512, am Draht gemessen); die zwei documents-Hinweise beginnen mit "Ask the user"; der Kommentar nennt die gemessenen 28 Werkzeuge statt "frozen 27-tool".**

## Performance

- **Dauer:** etwa 26 min (Planstart 07:07 Ortszeit nach dem Gate-Halt, Ende 07:33)
- **Abgeschlossen:** 2026-12-16
- **Tasks:** 3 von 3
- **Geänderte Dateien:** 5 Produkt- und Testdateien, 4 Protokolldateien

## Accomplishments

- INST-01: Instructions mit dem Satz aus Issue 84. Vorher 32 von 32 Kombinationen `satz=fehlt` (Länge 149 bis 495), nachher 32 von 32 `urteil=ok`, `satz_start=53`, `satz_ende=360`, Länge 457 bis 803. Positivkontrolle: ein gepflanztes Satzende bei 513 wird als `verletzt` gemeldet, ein Text ohne Satz als `fehlt`.
- tools/list unverändert: SHA-256 im Standard (c800b234...) und mit allen Schaltern (9f5a57d9...) vorher und nachher gleich; Budget 28/35 Werkzeuge, 19550/26372 Bytes, gleich.
- Faktencheck: kein Werkzeug der 35 bietet Freigabe-Details oder Dateiversionen an; die Beispiele im Satz stimmen.
- INST-02: zipguard.py und documents/__init__.py sagen "Ask the user to check the file in Nextcloud; it may be damaged or renamed" bzw. "... mislabelled"; Diagnose wörtlich erhalten.
- FIX-01: Standardzahl auf zwei Wegen gemessen (Budget-Kontrollzeile 28, In-Memory-Client 28); 146 Grep-Treffer vor der Änderung einzeln eingeordnet (2 berichtigt, 83 aktuell richtig, 58 historisch, 3 Befunde).

## Task Commits

1. **Task 1: Satz aus Issue 84 und 512-Zeichen-Vertragstest** - `4bbdbf6d` (feat; RED 39 Fehlschläge, GREEN 135 passed in test_tool_surface.py)
2. **Task 2: documents-Hinweise an den Nutzer** - `ccf69724` (fix; RED 2 Fehlschläge, dann GREEN)
3. **Task 3: Kommentar mit gemessener Zahl** - `8179aa69` (docs)
4. **Protokolle, Messprogramm, Gates** - `82fbdc98` (docs)

Davor in diesem Plan: `209386f7` (Gate-Halt am 2026-12-16, weil 40-05-SUMMARY.md fehlte; von der Hauptsitzung mit `fa9b0d38` behoben).

## Gates (alle Exit 0)

- pytest unit+contract: 9997 passed, 35 skipped, 0 failed
- Budget: 28 Standard, 35 alle, 26372 von 30000 Bytes, größtes Werkzeug files_update mit 1386 Bytes
- ruff check, ruff format (463 Dateien), pyright latest (0 Fehler), vulture: grün
- Gesamtlauf: 9997 passed, 35 skipped, gegengeprüft mit --collect-only (10032)
- Warnungen: nur die zwei bekannten (anyio CallSpec2; MCPDeprecationWarning validate_token_resource, bis 41-04)

## Deviations from Plan

None. Plan wie geschrieben ausgeführt, mit diesen Präzisierungen:

- Test 3 aus Task 2 (Diagnose erhalten) ist ein Bewahrungstest und war mit dem alten Text schon grün; RED galt für die zwei anderen Tests. Er prüft das Verhalten über `convert_sync` statt über die private Konstante `_DAMAGED_HINT`.
- Satzende 360 statt Melderwert 361: dieselbe Stelle, hier als Index nach dem letzten Zeichen gezählt. Gesamtlänge 803 statt 689 kommt vom längeren Anhang-Satz aus PR #54.
- Schritte state.advance-plan, roadmap.update-plan-progress und requirements.mark-complete übersprungen (41-RULES B); STATE, ROADMAP und REQUIREMENTS pflegt die Hauptsitzung.

## Befunde für den Owner (nicht geändert, Umfang nicht ausgeweitet)

- **docs/n8n-setup.md:36, 203, 258** sagen im Präsens "23 tools", heute sind es 28 (Phase 42, REL-01). Die drei READMEs DE/EN/FR sind richtig (28/29/30).
- **docs/exapp-install.md:341** beschreibt den Instructions-Stand seit 0.8.0 ohne die neue Werkzeuggrenze; Vorschlag: einen Satz ergänzen (Phase 42, REL-01). Kein README zitiert die Instructions.
- **11 weitere Hinweise im Modell-Imperativ** (caldav.py:63, carddav.py:78, dav.py:226/313/771, clients/forms.py:413, mail.py:254, chatgpt.py:288/926, tools/forms.py:119/214), je mit Vorschlag im Protokoll (`BEFUND hinweis ...`). Owner-Entscheid, ob sie in 0.10.1 oder später an den Nutzer gerichtet werden.

## Threat Model

- T-41-01: Zusagen "Files are never deleted ..." und "Tasks are never deleted." byte-gleich erhalten (Test A vergleicht exakt), 512-Vertragstest aktiv.
- T-41-02: beide Hinweise beginnen mit "Ask the user", Diagnose erhalten.
- T-41-04: Faktencheck `beispiele_wahr=ja`.
- T-41-05: Budget und tools/list-SHA unverändert.
- Keine neue Angriffsfläche.

## Übergabe

- Nichts gepusht, keine GitHub-Posts. Lokal ungepusht: 91ac7930, 209386f7, fa9b0d38 (Hauptsitzung), 4bbdbf6d, ccf69724, 8179aa69, 82fbdc98 und der SUMMARY-Commit.
- Phase 42 REL-03: Antwort an den Melder von Issue 84 mit Bitte um Nachmessung nach dem Release.
- Messprotokoll: raw/41-01-instructions.txt; Messprogramm: raw/41-01-measure_instructions.py.txt.

## Self-Check: PASSED

- Dateien vorhanden: server/__init__.py, test_tool_surface.py, documents/__init__.py, zipguard.py, test_documents_convert.py, raw/41-01-instructions.txt, raw/41-01-measure_instructions.py.txt, raw/41-ablauf.txt, raw/41-freigaben.txt
- Commits vorhanden: 4bbdbf6d, ccf69724, 8179aa69, 82fbdc98
- Plan-`<verify>` aller drei Tasks per Skript grün (V1_OK, V2_OK, V3_OK)

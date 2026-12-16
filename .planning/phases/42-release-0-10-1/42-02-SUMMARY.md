---
phase: 42-release-0-10-1
plan: 02
subsystem: Fehler- und Folgehinweise (nextcloud/clients caldav, carddav, dav, forms, mail; tools chatgpt, forms), Vertragstest gegen Öffnen-Imperative
tags: [fixl-01, l-41-01, hints, issue-84, tdd, vertragstest]
requires:
  - phase: 42-01 (Referenzzeilen BUDGET und TOOLS, raw/42-01-tools_sha.py.txt)
  - phase: 42 Planung (D-42-01, Q-42-01; FREIGABE 42-02-umfang vom 16.12.2026)
provides:
  - 18 Hinweise an den Nutzer gerichtet (15 Öffnen-Imperative plus 3 Grenzfälle "share permissions"), Diagnose wörtlich erhalten
  - Vertragstest tests/contract/test_hints_address_the_user.py (AST, benannte Ausnahmen, Positivkontrollen)
  - Mess- und Gegenprobenprogramme als Textkopie (raw/42-02-hint_scan.py.txt, raw/42-02-wire_check.py.txt)
affects: [42-04 (CHANGELOG FIXL-01), 42-07/42-08 (Volltest sieht die neuen Hinweise), 42-09 (42-SECURITY.md, L-41-01 CLOSED mit Beleg aus raw/42-02-hinweise.txt)]
tech-stack:
  added: []
  patterns:
    - "Hinweis an den Nutzer: 'Ask the user to ...' bzw. 'The user ...' statt Imperativ an das Modell"
    - "Vertragstest über den Syntaxbaum mit Ausnahmeliste samt Begründung und Prüfung auf veraltete Ausnahmen"
key-files:
  created:
    - tests/contract/test_hints_address_the_user.py
    - .planning/phases/42-release-0-10-1/raw/42-02-hinweise.txt
    - .planning/phases/42-release-0-10-1/raw/42-02-hint_scan.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-02-wire_check.py.txt
  modified:
    - src/mcp_connector/nextcloud/clients/caldav.py
    - src/mcp_connector/nextcloud/clients/carddav.py
    - src/mcp_connector/nextcloud/clients/dav.py
    - src/mcp_connector/nextcloud/clients/forms.py
    - src/mcp_connector/nextcloud/clients/mail.py
    - src/mcp_connector/tools/chatgpt.py
    - src/mcp_connector/tools/forms.py
    - tests/unit/test_forms_tools.py
    - tests/unit/test_shared_calendar_hits.py
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "Grenzfälle dav.py:994/1283/1339 mitgenommen (FREIGABE 42-02-umfang), im Protokoll als 'FREIGABE q42-01 antwort=mitnehmen' mit Quellverweis geführt"
  - "Vertragstest hält auch die Grenzfälle: Satzanfang 'Check' mit 'in (the) Nextcloud' wird gemeldet, 'Check the Nextcloud log' und 'Check that the X app is enabled' nicht"
  - "Regel 'Open' auf Wortgrenze, weil 'OpenDocument text (odt)' in tools/attachment_type.py ein Typname ist"
  - "chatgpt.py:288 wird 'Give the user this link to read it: {link}' (Vorschlag der Planung), CREATE_NEXT 'The user reviews and publishes the form in Nextcloud Forms.'"
requirements-completed: [FIXL-01]
duration: ca. 85 min (davon ca. 30 min Gates und Wiederholungslauf)
completed: 2026-12-16
---

# Phase 42 Plan 02: Fehlerhinweise sprechen über den Nutzer, nicht zum Modell

**Kein Hinweis unter src/ fordert das Modell mehr auf, Nextcloud, eine App oder einen Browser zu öffnen: 18 Stellen in 7 Dateien umformuliert, Diagnose wörtlich erhalten, ein AST-Vertragstest mit Positivkontrollen hält den Zustand; tools/list SHA-gleich zu 42-01.**

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=a1b1ed3b, origin/main=2d3f5564, 21 ungepusht.
- Zählung vorher: Muster A (grep) 15, Muster B (AST) oeffnen=15 admin=30 grenzfall=3; beide Muster Datei:Zeile-gleich. Die Planung nannte für Muster B 50 Treffer, hier 48; der Unterschied liegt nur bei admin-pruefung (engeres Bezugsmuster), keine Öffnen-Stelle fehlt oder kommt hinzu.
- RED: 18 Treffer (15 + 3 Grenzfälle), exit=1. Erster Lauf meldete zusätzlich 4 Fehltreffer "OpenDocument ..." in tools/attachment_type.py; Regel auf Wortgrenze geschärft, "OpenDocument" als Negativkontrolle aufgenommen.
- GREEN: Vertrag + test_forms_tools 78 passed; Familien (-k caldav/carddav/dav/forms/mail/chatgpt/fetch) 1148 passed, exit=0.
- Zählung nachher: grep 0, AST oeffnen=0 admin=30 grenzfall=0.
- Draht-Gegenprobe (In-Memory-Client, respx, Wächter aktiv): files_read mit leerem 207 und fetch eines kaputten Kalenderobjekts liefern "Ask the user to ..."; Positivkontrolle gegen den Stand a1b1ed3b (git archive, nur lesend) meldet die alten Texte.
- REFERENZ ende gleich=ja: BUDGET 28/35 Werkzeuge, 19571/26394 Bytes; TOOLS-SHA Standard und alle Schalter identisch zu 42-01. Keine der 18 Stellen fließt in eine Werkzeugbeschreibung, READMEs nicht betroffen.
- Gates: unit/contract 10232 passed 35 skipped, budget exit 0, ruff, format (467 Dateien), pyright 0/0/0, vulture, Gesamtlauf 10232 passed 35 skipped = 10267 gesammelt. Warnungen neu=0. DIFFBEWEIS fremd=0.

## Geänderte Stellen je Datei (Summe 18)

| Datei | Stellen | Art |
|-------|---------|-----|
| nextcloud/clients/caldav.py | 2 | kein Kalender (:63), Kalenderobjekt unlesbar (:550) |
| nextcloud/clients/carddav.py | 2 | kein Adressbuch (:78), Kontakt unlesbar (:839) |
| nextcloud/clients/dav.py | 6 | Pfad prüfen (:226/:315/:773), Grenzfälle Freigaberechte (:994/:1283/:1339) |
| nextcloud/clients/forms.py | 1 | Formular fertigstellen oder entfernen (:413) |
| nextcloud/clients/mail.py | 1 | Mailkonto prüfen (:254) |
| tools/chatgpt.py | 4 | Link (:288), verschlüsselt (:686), nur Anhänge (:701), Talk-Nachricht zu lang (:926) |
| tools/forms.py | 2 | CREATE_NEXT (:119), neues Formular finden (:214) |

Alt- und Neutext je Stelle: raw/42-02-hinweise.txt (Zeilen AENDERUNG).

## Task-Commits

1. Task 1 Eingang und Zählung vorher: `6d2bfcc4` docs(42-02)
2. Task 2 Hinweise umformuliert: `98dd58d5` fix(42-02)
3. Task 2 Vertragstest: `5095d8d9` test(42-02)
4. Task 3 Zählung nachher, Draht, Gates: `3e92e554` docs(42-02)
5. Abschluss (SUMMARY, Ablauf-Ende): docs(42-02)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fehltreffer "OpenDocument" im Vertragstest**
- **Found during:** Task 2 (RED)
- **Issue:** Die Regel "Satz beginnt mit Open" traf die Typnamen "OpenDocument text (odt)" usw. in tools/attachment_type.py:230-233.
- **Fix:** Regel auf Wortgrenze `^Open\b`, "OpenDocument" als Negativkontrolle im Test.
- **Commit:** 5095d8d9

**2. Commit-Reihenfolge fix vor test**
- **Found during:** Task 2
- **Issue:** Der Plan nennt test vor fix; 42-RULES B verbietet einen roten Commit (strengere Regel gilt).
- **Fix:** RED mit echtem Exit-Code protokolliert (RED 42-02 treffer=18), dann fix-Commit und test-Commit, beide grün.

**3. Umfang 18 statt 15, Vertragstest hält die Grenzfälle**
- **Grund:** FREIGABE 42-02-umfang (Owner 16.12.). Die Plan-Prüfung "FREIGABE q42-01" steht als Verweiszeile in raw/42-02-hinweise.txt, raw/42-freigaben.txt bleibt unverändert.

**4. Zusätzliche Datei raw/42-02-wire_check.py.txt**
- Textkopie des Messprogramms nach 42-RULES B, nicht in files_modified genannt.

### Gate-Nachläufe (keine Lockerung)

- Erster unit-Gate-Lauf: 1 failed, test_documents_docx.py::test_twenty_thousand_paragraphs_convert_quickly mit 2,33 s gegen 2 s, lief parallel zur Draht-Gegenprobe unter Last; Datei einzeln 8 passed, voller Wiederholungslauf grün; Test unverändert.
- Erster format-Lauf: caldav.py:551 von Hand umbrochen, ruff format zog die Zeile zusammen; vor dem fix-Commit behoben.

## Befunde außerhalb des Umfangs

- Vorhandene U+2014 in src/mcp_connector/nextcloud/clients/forms.py:160 und src/mcp_connector/tools/forms.py:35 (beide schon im Stand a1b1ed3b, Kommentar bzw. Docstring); 42-02 fügt keinen Strich hinzu. Nicht behoben (Umfang nicht ausweiten), zur Entscheidung durch die Hauptsitzung.

## Threat-Register

- T-42-02-01 mitigate: 18 Hinweise an den Nutzer gerichtet, Vertragstest mit Positivkontrolle, Draht-Gegenprobe mit Kontrolle gegen den alten Stand.
- T-42-02-02 mitigate: AENDERUNG-Zeilen alt/neu je Stelle, Rest des Satzes wörtlich, Familientests grün.
- T-42-02-03 mitigate: TOOLS-SHA Standard und alle Schalter gleich zu 42-01.
- T-42-02-04: durch die Freigabe nicht mehr accept, sondern mitgenommen und im Vertragstest gehalten.

## Known Stubs

Keine.

## Self-Check: PASSED

Dateien vorhanden (Vertragstest, raw/42-02-hinweise.txt, raw/42-02-hint_scan.py.txt, raw/42-02-wire_check.py.txt); Commits 6d2bfcc4, 98dd58d5, 5095d8d9, 3e92e554 im Log.

---
phase: 39-doku-budget-store-release-0-10-0
plan: 03
subsystem: release
tags: [release, budget, tools-list, BUDG-01, E-v1.9-03]
requires:
  - raw/39-01-tor.txt (BUDGET, UMFANG, BASIS)
  - Owner-Antwort Q-39-01 ("verankern: 30000", 2026-12-10)
provides:
  - raw/39-03-budget.txt (MESSUNG, ABGLEICH, GRENZE, NEU, SWITCHES, BUDGET-JETZT, RECHNUNG, GEGENPROBE, TESTS-HALTEN, KOPF, GATES, NACHHER)
  - raw/39-freigaben.txt mit FREIGABE budget antwort=verankern wert=30000 und ANTWORT-Zeile
  - scripts/check_tool_budget.py mit Messpaar 2026-12-10 und BUDGET_BYTES = 30_000
affects: [39-04, 39-05, 39-09]
tech-stack:
  added: []
  patterns: [CRLF-treue Ersetzung per Bytes mit Eindeutigkeitsprüfung, Gegenprobe über die importierte Prüffunktion findings ohne Dateiänderung]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-03-budget.txt
  modified:
    - scripts/check_tool_budget.py
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
decisions:
  - "Budget nach Hausregel E1 am Endstand von 0.10.0 verankert: 25899 + 15 Prozent = 29783.85, aufgerundet 30000 (Owner-Antwort 2026-12-10)"
  - "MAX_TOOL_BYTES bleibt 1400, SWITCHES unverändert (pr54=nein, kein NC_MCP_FILES_UPDATE_ATTACHMENT)"
  - "Alte Kopfzeilen (2026-11-29 mit forms_create 1282, 2026-12-06) bleiben als Geschichte; die neue Messzeile nennt 1305"
metrics:
  duration: ca. 25 min (Tasks 2 und 3, Fortsetzung)
  completed: 2026-12-10
---

# Phase 39 Plan 03: Budget von tools/list am Endstand von 0.10.0 Summary

Das Budget von `tools/list` ist nach Owner-Bestätigung von Q-39-01 nach Hausregel E1 am gemessenen Endstand verankert: 25899 Bytes mit allen Schaltern (35 Werkzeuge), Budget 30000 statt 26000, Rest 4101 Bytes. Die Decke je Werkzeug bleibt 1400 (größtes Werkzeug files_upload mit 1377), das Gate ist per Gegenprobe scharf.

## Tasks

| Task | Name | Commit | Ergebnis |
|------|------|--------|----------|
| 1 | Messung am Endstand und Rechnung nach E1 | (ohne Commit laut Plan) | MESSUNG 25899/35 alle, 19549/28 Standard; ABGLEICH gleich=ja; GRENZE ueber=0; RECHNUNG 25899 -> 29783.85 -> 30000; GEGENPROBE e1 ok |
| 2 | Owner beantwortet Q-39-01 | in aa70bd49 | `FREIGABE budget antwort=verankern wert=30000 datum=2026-12-10`, `ANTWORT wortlaut="verankern: 30000"` |
| 3 | Messzeile und Budget, Gates, Commit | aa70bd49 | Kopf ergänzt, BUDGET_BYTES = 30_000, Gegenproben ja, Gates grün |

## Neuer Kopf in scripts/check_tool_budget.py

```
#   Measurement 2026-12-10, end state of 0.10.0: 25899 bytes with every switch on, 35 tools;
#               standard state 19549 bytes, 28 tools. contacts_create is 937 bytes,
#               forms_browse 716 and forms_create 1305 (the line of 2026-11-29 read 1282),
#               all below the per tool ceiling, which stays where it is; the biggest tool
#               is files_upload at 1377 bytes.
#   Budget      25899 + 15 percent = 29783.85, rounded up to the next 500 = 30000 bytes,
#               anchored by the house rule on the measured end state of 0.10.0 (E-v1.9-03,
#               BUDG-01), confirmed by the owner on 2026-12-10.
BUDGET_BYTES = 30_000
```

ASCII, CRLF wie der Rest der Datei, längste Zeile 92 Zeichen, kein Gedankenstrich; `git diff --numstat` 10 hinzugefügt, 1 entfernt.

## Gegenproben

- `GEGENPROBE decke 1401 gemeldet=ja`: Hilfsprogramm importiert das Gate, nimmt die echte Messung und pflanzt ein Werkzeug mit 1401 Bytes in die Liste für `findings`.
- `GEGENPROBE budget 30001 gemeldet=ja`: `findings` mit Gesamtsumme 30001; Kontrolle mit 30000 meldet nichts, die echte Messung 25899 ergibt 0 Befunde.
- Beides ohne Dateiänderung, über dieselbe Prüffunktion wie der echte Lauf.

## Gates (39-RULES Abschnitt 3)

| Gate | Ergebnis |
|------|----------|
| pytest tests/unit tests/contract (-p no:xdist) | 9694 passed, 35 skipped, exit 0 |
| check_tool_budget.py | 25899 Bytes, 35 Werkzeuge, Budget 30000; Standard 19549 Bytes, 28 Werkzeuge; exit 0 |
| ruff check . | exit 0 |
| ruff format --check . | 459 Dateien, exit 0 |
| pyright (latest) | 0 errors, exit 0 |
| vulture src scripts vulture_whitelist.py | exit 0 |
| Strichprüfung (mit Positivkontrolle) | 0 Funde |
| src-Diff gegen BASIS | leer |

`NACHHER budget=30000 bytes_alle=25899 rest=4101 exit=0`

## Deviations from Plan

Keine inhaltliche Abweichung. Commit mit einfachem `git commit` statt `git -c user.name=... -c user.email=...` (39-RULES Abschnitt 2), weil ein Hook die `-c`-Übersteuerung sperrt; die Identität ist dieselbe (`git config` liefert street1983nk / k.cherif@outlook.de, Autor und Committer geprüft). Kein Test hielt den Wert 26000 fest, daher kein Test nachgezogen.

## Known Stubs

Keine.

## Self-Check: PASSED

- scripts/check_tool_budget.py, raw/39-03-budget.txt, raw/39-freigaben.txt vorhanden und in aa70bd49
- Commit aa70bd49 vorhanden, ohne Trailer, Autor und Committer street1983nk

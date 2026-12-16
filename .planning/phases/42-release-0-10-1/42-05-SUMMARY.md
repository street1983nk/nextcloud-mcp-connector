---
phase: 42-release-0-10-1
plan: 05
subsystem: Store-Texte (appinfo/info.xml), Werkzeug-Budget
tags: [rel-01, store-text, budget, pin, checkpoint]
status: checkpoint
checkpoint: Task 2 (checkpoint:decision, FREIGABE store-text), Owner-Antwort offen
requires:
  - phase: 42-01 (BUDGET- und TOOLS-Referenz)
  - phase: 42-04 (CHANGELOG Unreleased mit 13 Einträgen, README-Fakten)
provides:
  - raw/42-05-budget.txt mit MESSUNG, ABGLEICH referenz_42-01 gleich=ja, GRENZE, BUDGET-JETZT, Gates
  - raw/42-05-store-entwurf.md mit Variante N (empfohlen) und Variante K, vollständig in EN/DE/FR, Belege, Prüfungen, Antwortform
affects: [42-05 Task 3 (info.xml und Pin nur nach FREIGABE store-text), 42-06 (Release-Notiz nennt den Breaking Change in jedem Fall)]
tech-stack:
  added: []
  patterns:
    - "Store-Entwurf auf einer git-archive-Kopie mit den echten Tests geprüft, Repo-info.xml nur gelesen"
    - "Volltexte des Entwurfs gegen die XML-Elemente abgeglichen (eigenes Skript, Positivkontrolle)"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-05-budget.txt
    - .planning/phases/42-release-0-10-1/raw/42-05-store-entwurf.md
    - .planning/phases/42-release-0-10-1/raw/42-05-store_draft.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-05-pin_sha.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-05-draft_vs_xml.py.txt
  modified:
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "Entwurf empfiehlt Variante N, weil text statt content die einzige Änderung ist, die einen bestehenden Client bricht; Entscheidung beim Owner"
  - "Variante N übernimmt die 0.10.0-Zeile Wort für Wort als 'Contacts and Forms:' / 'Kontakte und Forms:' / 'Contacts et Forms :', damit keine freigegebene Aussage verloren geht"
  - "Die neue Zeile nennt die Typliste genau wie SUPPORTED (attachment_type.py:243), nicht 'Office' pauschal, weil doc/xls/ppt nicht ersetzbar sind"
requirements-completed: []
duration: ca. 75 min (davon ca. 30 min Testläufe)
completed: offen (Checkpoint)
---

# Phase 42 Plan 05: Budget am Endstand und Store-Text-Entwurf 0.10.1 (Halt am Owner-Checkpoint)

Budget am Stand 9477cc5c gleich der Referenz aus 42-01 (28/35 Werkzeuge, 19571/26394 Bytes, größtes files_upload 1398, tools/list-SHA Standard und alle Schalter gleich); Store-Text-Entwurf in zwei Varianten fertig, geprüft und belegt. info.xml und Pin sind unverändert; Task 2 wartet auf die Owner-Antwort, Task 3 läuft erst danach.

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=9477cc5c, 37 ungepusht.
- Task 1: Budget (check_tool_budget.py und raw/42-01-tools_sha.py.txt, Kontrolle erkennt gepflanzte Änderung), Entwurf, Prüfungen, Commit 9b852cb6.
- Task 2: Checkpoint erreicht, nicht entschieden, nichts eingereicht.
- Task 3: offen.

## Prüfungen

- MESSUNG standard=28 bytes_standard=19571 alle=35 bytes_alle=26394 groesstes=files_upload:1398; ABGLEICH referenz_42-01 gleich=ja; GRENZE max_tool=1400 ueber=0; BUDGET-JETZT 30000 rest=3606; BUDGET_BYTES und MAX_TOOL_BYTES seit ae60f624 unverändert.
- Store-Texte heute: SHA ec397832 auf Tag v0.10.0, main und im Pin gleich.
- Probe auf git-archive-Kopie: Variante K 763 passed in den neun Beschreibungs- und Wahrheitsdateien; Variante N 762 passed, 1 failed, nur der Pin; Gesamtlauf unit+contract mit N 10231 passed, 35 skipped, 1 failed (nur der Pin).
- Entwurfstexte N.1 bis K.3 gleich den XML-Elementen, Kontrolle gleich=nein.
- Dash 0 (Kontrolle erkannt), UMLAUT geprüft=5 fehler=0, FRANZ geprüft=8 fehler=0, Schließwort 0, keine Emojis.
- Gates im Repo: unit/contract 10232 passed, 35 skipped; Budget exit 0; ruff, format (467), pyright 0/0, vulture grün; Gesamtlauf 10232 passed, 35 skipped = 10267 gesammelt; Warnungen nur anyio CallSpec2.
- DIFFBEWEIS 42-05 fremd=0 außer den drei Pflicht-Textkopien der Messprogramme (wie 42-03/42-04) und dieser SUMMARY.

## Deviations from Plan

- Zusätzliche Dateien außerhalb von files_modified: drei Textkopien der Messprogramme (Pflicht nach 42-RULES B) und diese SUMMARY.
- Gesamtlauf-Summe über Fortschrittszeichen gezählt (Skript aus 42-04), weil das doppelte -q die Summenzeile unterdrückt.
- Sonst keine.

## Nach der Owner-Antwort (Task 2 und 3)

1. Antwort wörtlich in raw/42-freigaben.txt: `FREIGABE store-text antwort=<freigabe variante=N|freigabe variante=K|aendern: ...|nicht-freigegeben> datum=<...>` plus `ANTWORT wortlaut="..."`.
2. variante=K: Zeile `STORE-TEXT unveraendert pin=ec397832` in raw/42-05-budget.txt, Commit `docs(42-05): owner answer on the store text`.
3. variante=N: die beiden Zeilen je Sprache byte-genau mit CRLF in appinfo/info.xml (Skript raw/42-05-store_draft.py.txt gegen das echte info.xml), `PIN alt_gegen_neu exit=1`, neuer Hash mit _store_texts, FROZEN_AT "release 0.10.1", Docstring-Satz mit Freigabedatum, `PIN neu=<8> exit_test=0`, Gates 42-RULES C, Commit `docs(42-05): store texts for 0.10.1 as approved by the owner`, dann Protokoll-Commit.
4. aendern: Entwurf nachziehen, Prüfungen erneut, erneut fragen.

## Threat-Register

- T-42-05-01 mitigate: Belege je Aussage (Abschnitt 4 des Entwurfs), test_write_promise_truth und test_exapp_env_setup auf beiden Varianten grün ohne Lockern.
- T-42-05-02 mitigate: info.xml unverändert bis zur FREIGABE; Pin-Rot-Gegenprobe für N vorbereitet (auf der Kopie schon belegt).
- T-42-05-03 mitigate: MESSUNG gleich Referenz, kein Werkzeug über 1400.

## Known Stubs

Keine.

## Self-Check: PASSED

Commit 9b852cb6 vorhanden; raw/42-05-budget.txt, raw/42-05-store-entwurf.md und drei Skriptkopien vorhanden.

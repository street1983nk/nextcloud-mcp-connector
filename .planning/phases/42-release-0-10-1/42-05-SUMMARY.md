---
phase: 42-release-0-10-1
plan: 05
subsystem: Store-Texte (appinfo/info.xml), Werkzeug-Budget
tags: [rel-01, store-text, budget, pin]
status: complete
acceptance: FREIGABE store-text antwort=K am 2026-12-16 (Owner: "Store Text soll nach wievor minimalistisch bleiben und auf GitHub Doku verweisen"), Store-Text und Pin unverändert
requires:
  - phase: 42-01 (BUDGET- und TOOLS-Referenz)
  - phase: 42-04 (CHANGELOG Unreleased mit 13 Einträgen, README-Fakten)
provides:
  - raw/42-05-budget.txt mit MESSUNG, ABGLEICH referenz_42-01 gleich=ja, GRENZE, BUDGET-JETZT, Gates
  - raw/42-05-store-entwurf.md mit Variante N (empfohlen) und Variante K, vollständig in EN/DE/FR, Belege, Prüfungen, Antwortform
affects: [42-06 (Release-Notiz, README und CHANGELOG tragen den Breaking Change allein, weil der Store-Text ihn nicht nennt)]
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
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
key-decisions:
  - "Owner entscheidet Variante K: Store-Text bleibt minimalistisch und verweist auf die GitHub-Doku; info.xml und Pin ec397832 bleiben (FREIGABE store-text antwort=K)"
  - "Entwurf hatte Variante N empfohlen (Breaking text statt content im Store); vom Owner nicht gewählt"
  - "Variante N übernimmt die 0.10.0-Zeile Wort für Wort als 'Contacts and Forms:' / 'Kontakte und Forms:' / 'Contacts et Forms :', damit keine freigegebene Aussage verloren geht"
  - "Die neue Zeile nennt die Typliste genau wie SUPPORTED (attachment_type.py:243), nicht 'Office' pauschal, weil doc/xls/ppt nicht ersetzbar sind"
requirements-completed: []
duration: ca. 90 min (davon ca. 35 min Testläufe)
completed: 2026-12-16
---

# Phase 42 Plan 05: Budget am Endstand und Store-Text 0.10.1 (Owner: Variante K, unverändert)

Budget am Stand 9477cc5c gleich der Referenz aus 42-01 (28/35 Werkzeuge, 19571/26394 Bytes, größtes files_upload 1398, tools/list-SHA Standard und alle Schalter gleich); Store-Text-Entwurf in zwei Varianten fertig, geprüft und belegt. Der Owner hat Variante K gewählt (Store-Text bleibt minimalistisch mit Link auf die GitHub-Doku); info.xml und Pin ec397832 bleiben unverändert.

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=9477cc5c, 37 ungepusht.
- Task 1: Budget (check_tool_budget.py und raw/42-01-tools_sha.py.txt, Kontrolle erkennt gepflanzte Änderung), Entwurf, Prüfungen, Commit 9b852cb6.
- Task 2: Checkpoint, Owner-Antwort über die Hauptsitzung: "Store Text soll nach wievor minimalistisch bleiben und auf GitHub Doku verweisen" = Variante K; FREIGABE-Zeile, Commit bd6ba341.
- Task 3 (K-Pfad): STORE-TEXT unveraendert pin=ec397832; Verify 189 passed (test_store_texts_frozen, test_exapp_env_setup); schnelle Gates erneut grün; Abschluss-Commit.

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

## Offene Punkte für 42-06

- Store-Text bleibt bei "New in 0.10.0": der Breaking Change text statt content, das Ersetzen per Anhang und die Admin-Liste attachment_hosts stehen nur in README, CHANGELOG und der GitHub-Release-Notiz; die Release-Notiz (englische Faktenliste) muss den Breaking Change deutlich zuerst nennen.
- Version 0.10.1 an allen Stellen; info.xml bekommt nur die Versionsnummer, keine Store-Text-Änderung (Pin bleibt grün, da version kein Store-Text ist).
- CHANGELOG-Block 0.10.1 aus Unreleased (13 Einträge je Sprache).
- BEFUND 42-04-01 (Admin-Screenshot veraltet) weiter offen für 42-07/42-08.

## Threat-Register

- T-42-05-01 mitigate: Belege je Aussage (Abschnitt 4 des Entwurfs), test_write_promise_truth und test_exapp_env_setup auf beiden Varianten grün ohne Lockern.
- T-42-05-02 mitigate: FREIGABE store-text wörtlich festgehalten; info.xml und Pin unverändert, Pin-Test grün.
- T-42-05-03 mitigate: MESSUNG gleich Referenz, kein Werkzeug über 1400.

## Known Stubs

Keine.

## Self-Check: PASSED

Commits 9b852cb6, 7cbbc362, bd6ba341 vorhanden; raw/42-05-budget.txt, raw/42-05-store-entwurf.md und drei Skriptkopien vorhanden.

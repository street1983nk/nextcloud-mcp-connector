---
phase: 39-doku-budget-store-release-0-10-0
plan: 04
subsystem: release
tags: [release, store-text, pin, EXAPP-16, D-39-07]
requires:
  - raw/39-01-tor.txt (UMFANG contacts=ja forms=ja pr54=nein, BUDGET, BASIS)
  - raw/39-04-store-entwurf.md (Variante N, Belege je Aussage)
  - Owner-Antwort store-text ("Freigabe Variante N", 2026-12-10)
provides:
  - appinfo/info.xml mit "New in 0.10.0" / "Neu in 0.10.0" / "Nouveau en 0.10.0" und "Forms (optional)" in der Bereichsliste
  - tests/unit/test_store_texts_frozen.py mit Pin auf release 0.10.0
  - raw/39-freigaben.txt mit FREIGABE store-text und ANTWORT-Zeile
affects: [39-05, 39-07, 39-08, 39-11]
tech-stack:
  added: []
  patterns: [CRLF-treue Ersetzung per Bytes mit Eindeutigkeitsprüfung, Pin-Hash über das importierte _store_texts des Tests]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-04-store-entwurf.md
  modified:
    - appinfo/info.xml
    - tests/unit/test_store_texts_frozen.py
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
decisions:
  - "Store-Text 0.10.0 als Variante N: je Sprache eine neue Zeile New in 0.10.0 (Kontakte anlegen ohne Überschreiben, Forms lesen mit Ergebnisrecht, Forms neu anlegen ungeteilt ohne öffentlichen Link, Forms ab Werk aus) und Forms (optional) in der Bereichsliste; Owner-Freigabe 2026-12-10"
  - "Es gab keine Zeile New in 0.9.0 zum Ersetzen (0.9.0 ging mit der kurzen Variante ohne Versionszeile in den Store); die Zeile wird eingefügt, Profile Fields stand schon in der Bereichsliste"
  - "Pin: FROZEN_AT release 0.10.0, EXPECTED_SHA256 ec3978326e8fe7e19d25c59be979a17d26a8307c720ac1d3da653367ecf2cd51, EXPECTED_COUNT 6"
metrics:
  duration: ca. 20 min (Tasks 2 und 3, Fortsetzung)
  completed: 2026-12-10
---

# Phase 39 Plan 04: Store-Texte für 0.10.0 Summary

Die sechs Store-Texte tragen jetzt die vom Owner freigegebene Variante N: je Sprache eine Zeile "New in 0.10.0" / "Neu in 0.10.0" / "Nouveau en 0.10.0" mit den Grenzen von contacts_create und Forms, dazu "Forms (optional)" bzw. "Forms (facultatif)" in der Bereichsliste; der SHA-256-Pin ist nach roter Gegenprobe auf release 0.10.0 erneuert, alle Gates grün.

## Tasks

| Task | Name | Commit | Ergebnis |
|------|------|--------|----------|
| 1 | Entwurf der sechs Store-Texte | 1761074d | raw/39-04-store-entwurf.md mit Varianten N und K, Diffs, Belegen, Probelauf auf Kopie (nur der Pin rot) |
| 2 | Owner gibt den Store-Text frei | in 6d089dc7 | `FREIGABE store-text antwort=freigabe variante=N datum=2026-12-10`, `ANTWORT wortlaut="Freigabe Variante N" datum=2026-12-10` |
| 3 | Store-Texte schreiben und Pin erneuern | 6d089dc7 | info.xml 6 Zeilen geändert/eingefügt, Pin erneuert, Gates grün |

## Eingesetzter Text (byte-genau)

- Einsetzen mit dem Hilfsprogramm aus Task 1 (Bytes, CRLF, jede alte Zeile genau einmal); Ergebnis byte-gleich mit dem Probe-info.xml des Entwurfs (`cmp` ohne Unterschied).
- Vergleich der sechs markierten Zeilen des Entwurfs ([NEU], [GEÄNDERT]) gegen info.xml: `VERGLEICH zeilen=6 gefunden=6 lf_ohne_cr=0`.
- `git diff --numstat -- appinfo/info.xml`: 6 hinzugefügt, 3 entfernt (drei Bereichslisten geändert, drei Zeilen neu); Kommentare und CDATA unberührt; Datei weiter CRLF.
- Zeichenzahl: summary EN 124, DE 126, FR 126 (unverändert); description EN 1167 auf 1486, DE 1282 auf 1635, FR 1423 auf 1802.
- Keine 0.9.0-Neuzeile in info.xml (es gab keine; Befund Abschnitt 0 des Entwurfs).
- UMLAUT appinfo/info.xml geprueft=3 fehler=0 ("neue" zweimal, "Ergebnisse": echt).
- FRANZ appinfo/info.xml geprueft=2 fehler=0 (Leerzeichen vor jedem ":" und ";", 0 typografische Apostrophe, wie im übrigen info.xml).
- Dash-Prüfung mit Positivkontrolle (info.xml, Testdatei, Freigaben): 0 Treffer.

## Pin

PIN rot_vor_erneuerung=ja

- Gegenprobe gegen das geänderte info.xml mit altem Pin: 1 failed, 1 passed; `assert 'ec3978326e8f...53367ecf2cd51' == '812b1b03d753...bb9dc6a43b410'` in test_store_texts_are_unchanged_since_the_frozen_commit.
- Neuberechnung im Scratchpad (pin_hash.py importiert `_store_texts` aus tests/unit/test_store_texts_frozen.py): `PIN count=6 sha256=ec3978326e8fe7e19d25c59be979a17d26a8307c720ac1d3da653367ecf2cd51`, gleich dem Ist-Wert der roten Gegenprobe.
- Gesetzt: `FROZEN_AT = "release 0.10.0"`, neuer `EXPECTED_SHA256`, `EXPECTED_COUNT = 6` unverändert; Docstring um "release 0.10.0 renewed it with the owner's decision of 2026-12-10 (...)" ergänzt. CRLF erhalten, numstat 7/3.

## Gates (39-RULES Abschnitt 3)

| Gate | Ergebnis |
|------|----------|
| pytest tests/unit tests/contract (-p no:xdist) | 9694 passed, 35 skipped, Exit 0 (291 s) |
| Einzellauf Pin, test_exapp_env_setup, test_write_promise_truth | 211 passed |
| scripts/check_tool_budget.py | Exit 0; 25899 Bytes, 35 Werkzeuge, Budget 30000; Standard 19549 Bytes, 28 Werkzeuge; größtes files_upload 1377 (gleich BUDGET-Zeile aus 39-01) |
| ruff check . | All checks passed |
| ruff format --check . | 459 files already formatted |
| pyright (latest) | 0 errors, 0 warnings |
| vulture | Exit 0 |

Kein Test gelockert. `git diff --stat "$B" -- src/` ohne Einträge außerhalb der erlaubten Stellen (Basis-Positivkontrolle ok).

## Deviations from Plan

- Plan und 39-RULES Abschnitt 7 sahen vor, die Zeile "New in 0.9.0" zu ersetzen und Profile Fields in die Liste zu verschieben. Diese Zeile gab es nicht (0.9.0 ging in der kurzen Variante in den Store, Profile Fields stand schon in der Bereichsliste). Der Entwurf hat das offengelegt und Variante N (Zeile einfügen) und K (ohne Versionszeile) zur Wahl gestellt; der Owner hat N freigegeben. Die Abnahmekriterien (Neuzeile in drei Sprachen, keine 0.9.0-Neuzeile, Profile Fields, Ordner, Aufgaben weiter genannt) sind erfüllt.
- Commits mit `git commit` ohne `-c`-Identität (der pre-commit-Hook sperrt das Übersteuern); vorher geprüft: user.name street1983nk, user.email k.cherif@outlook.de; Autor und Committer von 6d089dc7 entsprechend. Ohne Trailer.
- Schritte state.advance-plan, roadmap.update-plan-progress und requirements.mark-complete übersprungen (39-RULES Abschnitt 4).

## Threat Flags

Keine neue Angriffsfläche; T-39-04-01 bis -03 durch Belege, Freigabe vor dem Schreiben, unveränderte Gates und grünes test_write_promise_truth gemindert.

## Self-Check: PASSED

- appinfo/info.xml, tests/unit/test_store_texts_frozen.py, raw/39-freigaben.txt, raw/39-04-store-entwurf.md vorhanden
- Commits 1761074d und 6d089dc7 im Log

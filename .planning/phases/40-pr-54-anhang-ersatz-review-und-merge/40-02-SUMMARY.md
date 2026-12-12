---
phase: 40-pr-54-anhang-ersatz-review-und-merge
plan: 02
subsystem: review
status: complete
completed: 2026-12-12
tasks: 2
files: 5
requirements: [FUPD-01, FUPD-02]
key-files:
  created:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-02-schema.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-02-verhalten.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-02-surface_dump.py.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-02-verhalten_probe.py.txt
  modified:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-ablauf.txt
decisions:
  - "Schalter aus ist byte-gleich zu v0.10.0 (S0 bis S5, Schema, Werkzeugliste, Instruktion, Laufzeitfaelle a bis f)"
  - "Alttests: Quelltext-Pruefungen brauchen alt0100/src; mit den Bytes von e774fae belegt (Rule 3)"
  - "Echo-Guard-Alttest (4 Stellen target in tools/files.py) per Owner-Entscheid 2026-12-12 als erwartet-sanktionsliste eingeordnet: dieselbe erlaubte Pfadklasse wie in 0.10.0, eine Stelle nur verschoben; ALTTESTS erwartet=11 befund=0"
---

# Phase 40 Plan 02: Schema-Gleichheit gegen v0.10.0 und Verhalten mit Schalter aus Summary

Ein eigener Messlauf gegen git archive fd75afa2 zeigt, dass Schema, Werkzeugliste, Instruktion und Laufzeitverhalten mit dem neuen Schalter aus byte-gleich zu v0.10.0 sind (28/35 Werkzeuge, 26372 von 30000 Bytes, Decke eingehalten, 12 Felder und 7 Schalter). Die alten Tests laufen gegen den PR-Code mit 11 erwarteten Abweichungen und 0 Befunden.

## Messzahlen

- Staende S0 bis S5: cmp je Exit 0 gegen die Referenz (S0 20286 Bytes/28 Werkzeuge; S1/S2/S4 21293/29; S3 wie S0; S5 26868/35); Instruktion in allen Staenden gleich. S6: files_update 1386 Bytes, Eigenschaften content,etag,file,path, _meta openai/fileParams=["file"], 35 Werkzeuge.
- Positivkontrollen: Wiederholungslauf byte-gleich; FILES_UPDATE an weicht von S0 ab; Basis mit beiden Schaltern an bleibt gleich S1, PR-Stand weicht ab (erstes Byte 176); IMPORTPFAD in allen 37 Laeufen korrekt; Prompts/Ressourcen/Vorlagen beidseitig 0.
- Budget: Basis 25900, PR 26372 von 30000; files_update groesstes Werkzeug (1386 von 1400); BUDGET_BYTES und MAX_TOOL_BYTES unveraendert. Schalter in allen drei Listen (check_tool_budget.py:28, optional_surface.py:56, acceptance_all_tools.py:131). Formular 12 Felder/7 Schalter, drei Formular-Tests 209 passed; Audit-Probe set_parameter_names fuer files_update mit file = [], Gegenprobe files_download = ["offset","path"].
- Verhalten Schalter aus: sechs Faelle a bis f byte-gleich gegen beide Codestaende; Positivkontrolle: mit Schalter an liefert nur der PR-Stand ein etag in Fall a.
- Alttests (Lauf 2 mit alt0100/src aus e774fae-Bytes): 9684 passed, 11 failed, 35 skipped; alle 11 eingeordnet (6 Formular, 2 Schalterliste, 2 Doku-Zahl, 1 Sanktionsliste per Owner-Entscheid), befund=0.
- AUS-WIRKUNG: 8 Stellen, alle gemessen; der Umbau _stage_attachment zu _staged_attachment wirkt auch mit Schalter aus und ist ueber die 33 Alttests von test_files_upload.py gruen.

## Abweichungen

1. Alttests in zwei Laeufen: Lauf 1 ohne alt0100/src erzeugte 133 Artefakt-Fehler (Quelltext-Pruefungen lesen ROOT/src); Lauf 2 mit alt0100/src aus git archive e774fae src (138 Dateien sha256-gleich zum Worktree) ist massgeblich.
2. surface_dump.py um --form und --audit erweitert; alle Staende mit der Endfassung neu gemessen, byte-gleich zum ersten Lauf.
3. Diff-Beweis ohne .planning/STATE.md (Hauptsitzungs-Commits 22abb931).
4. Ablauf: PLAN 40-02 angehalten (alttest-befund) bleibt als Verlauf stehen; nach dem Owner-Entscheid FREIGABE-EINGANG und PLAN 40-02 ende.
5. Quellenangaben der Echo-Guard-Zeile auf eigene Felder aufgeteilt (Verify-Regex verlangt einzelne Zeilennummer in quelle_test=): quelle_test_bereich, quelle_code_weitere, referenz_0100, alttest_zeile, freigabe.

## Self-Check: PASSED

Commits: 80cfe389 (Messlauf), 55d697a1 (Owner-Entscheid, Verify gruen). Verify Task 1 und Task 2 je Exit 0.

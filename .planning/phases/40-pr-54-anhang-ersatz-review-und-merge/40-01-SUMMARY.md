---
phase: 40-pr-54-anhang-ersatz-review-und-merge
plan: 01
subsystem: review
completed: 2026-12-12
tasks: 3
files: 4
key-files:
  created:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-ablauf.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-freigaben.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-01-eingang.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-01-review.txt
decisions:
  - "Review PR #54 am Kopf e774fae: blockierend=0, Lesebefunde 4/4 behoben"
  - "Sekunden-ETag-Grenze gilt auch fuer den Anhang-Pfad, phase41-etag (R-02)"
---

# Phase 40 Plan 01: Eingang, statischer Review und Gates Summary

PR #54 (ein Commit e774fae auf 78042dc8, ohne Trailer) ist vollstaendig gelesen, die vier Lesebefunde aus Phase 38 sind mit Datei und Zeile als behoben belegt, kein Befund blockiert den Merge, und die acht Gates sind gruen.

## Messzahlen

- Kopf e774faec88124adb5dcebe19ed5446cb511eea72, Basis 78042dc8, Autor Excauboi; HERKUNFT trailer=0 closes_woerter=0 claude_zeilen=0 (Suchmuster mit gepflanzten Positivkontrollen).
- PR: MERGEABLE, OPEN, 9 von 9 Checks gruen.
- Worktree pr54 losgeloest auf refs/review/pr54/v2, ohne Branch; Branchzahl vorher/nachher 41; UVSYNC lock_unveraendert=ja.
- REVIEW ergebnis blockierend=0 befunde=9 lesebefunde_behoben=4/4 pruefpunkte=19.
  - R-02 (niedrig): Sekunden-ETag-Grenze auch im Anhang-Pfad, Einordnung phase41-etag (ETAG-01).
  - R-03 Restfenster Ausschluss-Tag vor PUT: grenze-akzeptiert. R-07 Langzeilen CHANGELOG/hardening: nacharbeit-eigen. Sechs weitere: kein-handlungsbedarf.
  - R-05 (Kompressionsgroesse von [Content_Types].xml/manifest.xml nur durch Archivgroesse begrenzt) und R-08 (Daten vor dem Archiv, Polyglot) sind fuer die Messung in 40-03 vorgemerkt.
  - PRUEFPUNKT tests-netz ergebnis=ok (subprocess-Muster existiert auf main; Netz nur respx). strings.py- und info.xml-Zusagen je mit haltender Codezeile belegt.
- Gates am Kopf: pytest unit+contract 9933 passed/35 skipped; Budget 26372 von 30000 (28 Standard, 35 alle Schalter, files_update 1386 von 1400); ruff check sauber; ruff format sauber (463 Dateien); pyright 0 errors; vulture 0; matrix 8 passed; Runbook-Lauf 9933/35. Summe 9968 per --collect-only gegengeprueft; WARNUNGEN neu=0 (nur anyio CallSpec2 und MCPDeprecationWarning, FIX-03).
- WORKTREE sauber=ja; DIFFBEWEIS hauptrepo_ausserhalb=0 src_tests_docs=0.

## Abweichungen

1. Extra documents nachsynchronisiert (uv sync --frozen --extra documents, wie ci.yml:26); erster pytest-Lauf brach mit 4 Sammelfehlern ab (docx, pypdf, pptx, openpyxl fehlten); Lock unveraendert, Gate danach vollstaendig neu gelaufen (UVSYNC-EXTRA).
2. REVIEW-Zeilen: 14 Dateien im Diff unter src/ statt der erwarteten 15/12; die 15. Zeile ist die gelesene, unveraenderte audit/allowlist.py (im_diff=nein, ANMERKUNG-Zeile).
3. Diff-Beweis ohne die Hauptsitzungsdatei .planning/STATE.md gefuehrt (Commit 22abb931 der Hauptsitzung; DIFFBEWEIS-ROH ausserhalb_phasenordner=1). VON DER HAUPTSITZUNG BESTAETIGT 2026-12-12: 22abb931 ist der STATE-Commit der Hauptsitzung, die Abweichung ist korrekt.
4. matrix- und Runbook-Zaehlung an Fortschrittszeichen plus --collect-only (9968), weil doppeltes -q die Summenzeile verschluckt.

## Self-Check: PASSED

Commit: e2803afa (docs(40-01): intake, static review and gates of pull request 54 at e774fae).

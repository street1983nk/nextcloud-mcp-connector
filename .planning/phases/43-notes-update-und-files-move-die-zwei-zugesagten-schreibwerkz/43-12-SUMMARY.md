---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 12
subsystem: Spike-Doku Teil B (Files, nachträglicher Beleg zu PR 95), Annahmen A1 bis A13, Abnahme durch den Owner
tags: [meas-01, fmov-01, fmov-02, d-43-10, d-43-11, pr95, nc33, nc35, teil-b, abnahme]
status: complete
requires:
  - phase: 43-22
    provides: Messung von files_move auf NC33 und NC35, Abbruchfunktion abort_files_move, Befunde 43-22-01 bis 43-22-08
  - phase: 43-29
    provides: Teil A abgenommen, Prüfprogramm für die Notes-Hälfte
provides:
  - "Teil B in docs/spike-notes-move.md mit M-F1 bis M-F10, Statusmatrix, zwei Abweichungen und Grenzen"
  - "Alle dreizehn Annahmen A1 bis A13 in einer Tabelle, je mit Urteil"
  - "raw/43-12-teil-b.txt: Vollständigkeit 18 von 18, Abbruchkriterium nicht ausgelöst, MEAS-01-Zeile"
  - "FREIGABE teil-b antwort=abgenommen vom 2026-12-30"
  - "deferred-items.md mit DI-43-01"
affects: [43-13, 43-20 (Werkzeug selbst und Produktionsweg), 43-24 (Texte), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Statusmatrix aus den MATRIX-Zeilen erzeugt statt abgeschrieben, Abbruch bei ungleichen Kanten"
    - "Vollständigkeitsprüfung verlangt je Rohzeile auch die Zeilennummer in der Doku"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-12-teil-b.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-12-teil-b-check.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-12-abbruch-files-gesamt.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/deferred-items.md
  modified:
    - docs/spike-notes-move.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-freigaben.txt
key-decisions:
  - "Owner 2026-12-30, übermittelt von der Hauptsitzung: Beleg zu files_move abgenommen, beide Abweichungen von RESEARCH 4.3 bleiben"
  - "A10 trägt nicht-messbar nach der Regel des ungünstigsten Teils: 507 auf 33 und 35 belegt, 32 und 34 nicht gemessen (D-43-11)"
metrics:
  duration: "30.12.2026, mit Halt am Checkpoint"
  completed: 2026-12-30
actuals:
  tokens: 19600
  tasks: 3
  commits: 4
plan_head_before: e8833eae5d4528930eddf59e3b5d36839a04b778
plan_head_after: 75367fcb7aee684656a22a8de9f189fcfc1579fc
---

# Phase 43 Plan 12: Teil B der Spike-Doku und Abnahme des Files-Belegs Summary

`files_move` aus PR 95 ist nachträglich belegt: Nextcloud 33 und 35 antworten unter beiden Anmeldewegen so, wie der gemergte Code es erwartet. Das Abbruchkriterium löst nicht aus, alle dreizehn Annahmen tragen ein Urteil, und der Owner hat den Beleg mit beiden Abweichungen abgenommen.

## Ergebnisse

- **Task 1** (55457643): Teil B in der Doku.
  - Die Zusage an budachst (issue 52) auf 33 und 35: aktueller ETag 201, veralteter 412, belegtes Ziel mit `Overwrite: F` 412, ohne den Kopf 204 und ersetzt.
  - Den einen Konfliktsatz erreichten gemessen 403, 409 und 412; in `dav.py` steht zusätzlich 404 als Vorsorge.
  - Statusmatrix aus den 82 Zeilen `MATRIX`, 21 Fälle, alle `gleich=ja`.
- **Task 2** (baeefb08): Vollständigkeit und Annahmen.
  - `VOLLSTAENDIG files erwartet=10 in_doku=10 gemessen=8 nicht_gemessen_mit_grund=2 fehlend=keine`, `gesamt erwartet=18 in_doku=18`, `kontrolle=erkannt`.
  - `ABBRUCH files_move=nein umfang=teil-b-gesamt`, `MEAS-01 notes=ja files=ja files_art=nachtraeglich ergebnis=beide-tragen`.
  - A6, A7, A8, A11, A12 und A13 belegt, A9 widerlegt (Notes-Hälfte; Files-Hälfte belegt, soweit gemessen), A10 nicht-messbar.
- **Halt am Checkpoint** (123980fa), Gates grün: pytest 10398 bestanden und 35 übersprungen, 10433 gesammelt; Werkzeugbudget 19571 und 26975 Bytes; ruff, pyright und vulture ohne Befund. `DIFFBEWEIS 43-12 fremd=0 produktcode=0`.
- **Task 3** (75367fcb): Antwort des Owners "Ok" vom 30.12.2026 festgehalten (`raw/43-freigaben.txt:61`), Doku auf "kept, owner decision 2026-12-30" gestellt, `deferred-items.md` angelegt.

## Deviations from Plan

1. **Berichtigung zum Auftrag:** Der Auftrag nannte zu BEFUND 43-22-08 das PROPFIND als abgelehnt. Nach den Rohzeilen antwortet PROPFIND auf 35 unter vollem Kontingent mit 207, nur das GET mit 503. In der Doku steht die Fassung der Rohzeilen (`HINWEIS 43-12 auftrag-gegen-rohdaten` in `raw/43-ablauf.txt`).
2. **Zusätzlicher Abschnitt in der Doku:** Verhalten der Werkzeuge bei vollem Kontingent, nur aus dem Quelltext gelesen. Der offene Punkt daraus steht als DI-43-01 in `deferred-items.md`.
3. **Annahmentabelle verschoben:** A1 bis A5 und A9 standen in Teil A und stehen jetzt in der einen Tabelle am Ende. A1 bis A5 sind wortgleich.
4. **Zwei Commits mehr als im Plan** (Halt und Freigabe).
5. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer, auch ohne die Zeile Claude-Session.
6. **Berichtigung einer eigenen Protokollzeile:** `VERIFY 43-12` nannte als Grund, die Gates nicht zu wiederholen, dass kein Test die Doku lese. Das stimmt nicht, `tests/contract/test_tool_surface.py` liest `docs/*.md`. Nachgeholt über den Endstand der Doku: `tests/contract` und `tests/unit/test_docs_*.py`, 594 bestanden, Exit 0. Die übrigen Gates sind vom Stand vor der Freigabe; danach änderten sich nur die Doku und Dateien unter `.planning`.

## Nicht gemessen

- Das Werkzeug `files_move` selbst und der Weg über den ExApp-Container: 43-20.
- Nextcloud 32 und 34 für Files (D-43-11), M-F5b, M-F8 und M-F9 (Gründe in der Doku).
- Die Sperre eines laufenden Uploads bei Files.
- Eine PROPFIND-Antwort ohne ETag. Dass Nextcloud dann ablehnt, ist nur aus dem Quelltext bekannt.
- Das Überschreiben einer vorhandenen Datei bei vollem Kontingent.

## Auth Gates

Keine.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche. T-43-26: nur Marker, Statuszahlen, Fallnamen und Pfade mit dem Testpräfix übernommen, der Scan war vor jedem Commit grün. T-43-27: Matrix aus den Rohzeilen erzeugt, beide Abweichungen mit Fundstelle benannt und vom Owner entschieden. T-43-SC: kein Paket installiert, pyproject.toml und uv.lock unverändert.

## Self-Check: PASSED

- Die Dateien unter key-files liegen vor.
- Die Commits 55457643, baeefb08, 123980fa und 75367fcb liegen in HEAD.
- verify von Task 1, 2 und 3 über den Endstand Exit 0.
- `git diff --quiet e8833eae -- src tests scripts appinfo pyproject.toml uv.lock` Exit 0.
- Kein Docker gestartet, keine Messung, kein Push.

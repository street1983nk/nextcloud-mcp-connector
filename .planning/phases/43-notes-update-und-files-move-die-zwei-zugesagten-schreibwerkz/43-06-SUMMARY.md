---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 06
subsystem: Spike-Doku Teil A (Notes), Abnahme durch den Owner
tags: [meas-01, d-43-11, teil-a, superseded, abnahme]
status: complete
superseded_by: "43-29"
requires:
  - phase: 43-25
    provides: Sperr- und Kontingentmessung auf NC32 und NC35, BEFUND A9-NOTES, Vorbedingungen 43-13 a bis c
provides:
  - "Teil A in docs/spike-notes-move.md (Task 1 und 2), später in 43-29 um die untere Kante Nextcloud 33 ergänzt"
  - "Abnahme FREIGABE teil-a antwort=abgenommen vom 2026-12-26 über 43-29"
affects: [43-13 (Tor zum Notes-Produktcode), 43-22, 43-12, Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Abnahme nie durch Weiterarbeiten ersetzt: Halt am Checkpoint, Nacharbeit in eigenen Plänen, erneute Vorlage"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-06-teil-a.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-06-teil-a-check.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-06-abbruch-gesamt.py.txt
  modified:
    - docs/spike-notes-move.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Owner 2026-12-25: nacharbeit:sperrmessung-nc33, Nextcloud 33 wird die Untergrenze (D-43-11)"
  - "Owner 2026-12-26: Teil A mit der unteren Kante 33 abgenommen, Vorbedingungen a umsetzen, b umsetzen, c notwendig, d 30 s bleibt, D-43-11 b unverändert"
metrics:
  duration: "25.12.2026 bis 26.12.2026, mit dem Umweg über 43-26 bis 43-29"
  completed: 2026-12-26
---

# Phase 43 Plan 06: Teil A der Spike-Doku und seine Abnahme Summary

Teil A (Notes REST API v1) ist geschrieben, auf Vollständigkeit geprüft und vom Owner abgenommen, mit Nextcloud 33 als unterer Kante. 43-06 trägt `status: superseded` mit `superseded_by: "43-29"`, damit Task 1 und 2 nicht ein zweites Mal laufen.

## Weg

- **Task 1** (fe443724): Teil A in `docs/spike-notes-move.md` aus den Rohzeilen von 43-01 bis 43-05 und 43-25, NC32 und NC35.
- **Task 2** (5fb82ff8): Vollständigkeitsprüfung mit Positivkontrolle, `abort_notes_if_match()` über den ganzen damaligen Rohbestand nicht ausgelöst, Urteile über A1 bis A9.
- **Halt am Checkpoint** (66b3670c): Gates grün, Vorlage an den Owner.
- **Antwort des Owners** (e557df39): `FREIGABE teil-a antwort=nacharbeit:sperrmessung-nc33 datum=2026-12-25`. Zusammen mit `FREIGABE untergrenze-nextcloud-33` wurde daraus D-43-11: Nextcloud 33 wird die Untergrenze, NC32 bleibt Altmessung.
- **Nacharbeit:**
  - 43-26: Regeln, Rahmen und Werkzeuge für nc33.
  - 43-27: Prüfung, Freigaben und Aufbau der NC33-Instanz, M-N8 auf 33.
  - 43-28: Messung auf 33 mit Gegenprobe auf 35, BEFUND A9-NOTES-33 und BEFUND VORBEDINGUNG-C.
  - 43-29: Teil A um die untere Kante ergänzt (5c16bdfb), erneut geprüft (e15c59a1), Halt (34767474).
- **Antwort aus Task 3 von 43-29** (35c5f9f4):
  - `FREIGABE teil-a antwort=abgenommen datum=2026-12-26 umfang=nc33-und-nc35`
  - `FREIGABE vorbedingungen-43-13 antwort=a-umsetzen,b-umsetzen,c-notwendig,d-30s-bleibt datum=2026-12-26`
  - `FREIGABE d-43-11-b antwort=bleibt-unveraendert datum=2026-12-26`

## Folge für 43-13

- a: Zeitüberschreitung meldet "Ergebnis unklar, Notiz neu laden", nie blind wiederholen.
- b: 412 als "gesperrt oder inzwischen geändert" erklären, für alle Versionen, ohne Versionszweig (D-43-11 b unverändert).
- c: ein abgebrochener PUT kann später noch schreiben, deshalb ist a notwendig.
- d: Timeout bleibt 30,0 s, längster PUT unter Sperre 7,9 s.

## Deviations from Plan

Task 3 lief nicht in 43-06, sondern über die Nacharbeit in 43-26 bis 43-28 und die erneute Vorlage in 43-29 (D-43-11 d). STATE, ROADMAP und REQUIREMENTS sind nach 43-RULES B nicht angefasst.

## Self-Check: PASSED

- Die Commits fe443724, 5fb82ff8, 66b3670c, e557df39, 5c16bdfb, e15c59a1, 34767474 und 35c5f9f4 liegen in HEAD.
- `raw/43-freigaben.txt` trägt die neue Zeile `FREIGABE teil-a antwort=abgenommen` nach der vom 25.12.2026.

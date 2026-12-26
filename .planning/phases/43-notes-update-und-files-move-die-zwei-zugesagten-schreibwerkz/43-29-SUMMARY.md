---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 29
subsystem: Spike-Doku Teil A mit der unteren Kante Nextcloud 33, Abnahme durch den Owner
tags: [meas-01, nupd-01, d-43-11, nc33, nc35, teil-a, abnahme, vorbedingungen-43-13]
status: complete
requires:
  - phase: 43-28
    provides: Messung auf NC33 und Gegenprobe auf NC35, BEFUND A9-NOTES-33, BEFUND VORBEDINGUNG-C
provides:
  - "Teil A in docs/spike-notes-move.md mit NC33 als unterer Kante, NC32 als Altmessung"
  - "Vollständigkeitsprüfung mit NC33 und Abbruchauswertung über den ganzen Rohbestand (raw/43-29-teil-a.txt)"
  - "FREIGABE teil-a antwort=abgenommen und FREIGABE vorbedingungen-43-13 vom 2026-12-26"
  - "43-06-SUMMARY.md"
affects: [43-13 (Vorbedingungen a bis d wörtlich), 43-22, 43-12, 43-24, Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Prüfprogramme aus 43-06 erweitert statt neu geschrieben, Positivkontrolle je neuer Prüfung"
    - "Zweites gepflanztes Gegenbeispiel nur auf der neuen Kante, damit sie selbst ausgewertet wird"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-29-teil-a.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-29-teil-a-check.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-29-abbruch-gesamt.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-06-SUMMARY.md
  modified:
    - docs/spike-notes-move.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Owner 2026-12-26: Teil A mit der unteren Kante 33 abgenommen (umfang=nc33-und-nc35)"
  - "Owner 2026-12-26: Vorbedingungen 43-13 a umsetzen, b umsetzen, c notwendig, d Timeout 30 s bleibt"
  - "Owner 2026-12-26: D-43-11 b bleibt unverändert, die Erklärung aus b gilt für alle Versionen ohne Versionszweig"
metrics:
  duration: "26.12.2026, mit Halt am Checkpoint und Wartezeit auf die Owner-Antwort"
  completed: 2026-12-26
actuals:
  tokens: 27600
  tasks: 3
  commits: 5
plan_head_before: 254d541213de41d1aeb547b29d55c9d4158e6541
plan_head_after: 570ff5261856f126517e820efe6c8863556979c8
---

# Phase 43 Plan 29: Teil A mit der unteren Kante Nextcloud 33 und Abnahme Summary

Teil A der Spike-Doku trägt jetzt Nextcloud 33 als untere Kante. Die vier Zahlen der Zusage an Harlekink (issue 58) halten auf 33 und 35, das Abbruchkriterium löst über den ganzen Rohbestand nicht aus, und der Owner hat Teil A abgenommen und die Vorbedingungen 43-13 a bis d entschieden.

## Ergebnisse

- **Task 1** (5c16bdfb):
  - Instanzen, Rahmen und Messzeitraum in der Doku nennen jetzt NC33.
  - M-N1 bis M-N8 je mit Rohzeile für NC33; M-N5 und M-N6 stehen als "not measured" mit Grund drin.
  - Statusmatrix, Zusage an issue 58 und Vorbedingungen a bis d mit gemessenem Stand.
  - NC32 ist als Altmessung markiert.
- **Task 2** (e15c59a1):
  - Vollständigkeit belegt: `VOLLSTAENDIG notes-33 erwartet=8 in_doku=8 nc33_rohzeile=6 nc33_grund=2 fehlend=keine`, `kontrolle-33=erkannt`.
  - Abbruchkriterium über 8 Rohdateien mit 2233 Zeilen und 6 Kanten nicht ausgelöst. Beide gepflanzten Gegenbeispiele wurden erkannt, auch das nur auf NC33.
  - A1 bis A5 und A9 neu beurteilt: A1 bis A5 belegt, A9 widerlegt (412 statt 423 unter transaktionaler Sperre auf 33 und 35).
  - Alle sieben Gates Exit 0, 10398 bestanden und 35 übersprungen. DIFFBEWEIS fremd=0 produktcode=0.
- **Halt am Checkpoint** (34767474), Owner-Antwort durch die Hauptsitzung (35c5f9f4).
- **Task 3** (570ff526): 43-06-SUMMARY.md geschrieben, Zeile `PLAN 43-29 ende`.

## Deviations from Plan

1. **ABWEICHUNG 43-29-01:** Das Eingangs-Gate lief ohne `git fetch`, weil die Hauptsitzung fetch ausgeschlossen hat. Geprüft wurde gegen den vorhandenen Stand von origin/main (c4607940).
2. **ABWEICHUNG 43-29-02 (eigener Fehler):** Einmal lief versehentlich `uv run python -`, also ein Lesen von der Standardeingabe. Der Prozess wartete nur, hat nichts ausgeführt und wurde beendet.
3. **Halt-Commit:** Die Zeile `PLAN 43-29 halt` steht in einem eigenen Commit (34767474). Damit sind es vier eigene Commits statt der drei aus dem Plan, dazu der Commit der Hauptsitzung mit den Freigaben.
4. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer, auch ohne die Zeile Claude-Session.

## Auth Gates

Keine.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche. T-43-70: Die Doku übernimmt nur Marker, Statuscodes, Dauern, Ja-Nein-Felder und Prüfsummen. Der Scan war vor jedem Commit grün. T-43-71: Der Vergleich 32, 33 und 35 und die Frage zu D-43-11 b standen in der Vorlage und sind einzeln entschieden. T-43-SC: kein Paket installiert, pyproject.toml und uv.lock unverändert.

## Self-Check: PASSED

- Die Dateien unter key-files liegen vor.
- Die Commits 5c16bdfb, e15c59a1, 34767474, 35c5f9f4 und 570ff526 liegen in HEAD.
- verify von Task 1, 2 und 3 Exit 0.
- Kein Docker gestartet.

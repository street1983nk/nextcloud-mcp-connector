---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 22
subsystem: Messung des gemergten files_move (PR 95) auf Nextcloud 33 und Nextcloud 35
tags: [meas-01, fmov-01, fmov-02, d-43-10, d-43-11, nc33, nc35, messrahmen-d6d54002, files_move-5, a9-files, pr95]
status: complete
requires:
  - phase: 43-27
    provides: NC33-Messinstanz
  - phase: 43-28
    provides: Rahmenfassung d6d54002
  - phase: 43-29
    provides: Abnahme von Teil A
provides:
  - "M-F1 bis M-F7 und M-F10 auf NC33 und NC35 unter AppAPI (direkter Weg) und App-Passwort, je Block GLEICH"
  - "abort_files_move() mit Gegenbeispielen, ABBRUCH files_move=nein, 82 MATRIX-Zeilen, alle gleich=ja"
  - "BEFUND 43-22 keiner pr95_haelt=ja, BEFUND A9-FILES auf beiden Kanten"
  - "BEFUND 43-22-05 und 43-22-08 art=server: Nextcloud 35 lehnt das Lesen unter vollem Kontingent mit 503 ab, Nextcloud 33 nicht"
affects: [43-12 (Doku Teil B, Serverbefunde), 43-20 (Produktionsweg live), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Warten auf die Serveruhr (Date und getlastmodified) statt fester Pause, wo ein neuer ETag gebraucht wird"
    - "Startskript, das Prüfbericht, Prüfsummen und Freigabe im HEAD verlangt, bevor eine Sperrmarke wegkommt"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-files-move.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-lauf-nc35-3.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-lauf-nc33-1.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-files-move.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-abbruch-files.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-22-review-5.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Produktionsweg nicht in 43-22, sondern live in 43-20 (Owner 26.12.2026)"
  - "Ein zweiter Aufruf ohne Overwrite auf nc35 (Owner 26.12.2026, für Fassung 5 bestätigt am 30.12.2026)"
  - "Fassung 5 des Messprogramms, ein Start auf nc35 und höchstens ein Aufruf ohne Overwrite auf nc33 (Owner 30.12.2026)"
metrics:
  duration: "26.12.2026 06:08 bis 30.12.2026, mit Pause bis 30.12. und Halts vor Prüfungen und Freigaben"
  completed: 2026-12-30
actuals:
  tasks: 3
  commits: 20
plan_head_before: 43caef304ed7e77bc67c2fe98fe3b9ef489e1b59
plan_head_after_measurement: 434e81b6
---

# Phase 43 Plan 22: files_move aus PR 95 auf dem Draht gemessen, Zusammenfassung

Der gemergte `files_move` hält auf Nextcloud 33 und 35, was PR 95 verspricht: unter App-Passwort und AppAPI-Impersonation (direkter Weg), in allen acht Blöcken. `ABBRUCH files_move=nein`, `BEFUND 43-22 keiner pr95_haelt=ja`. Der Produktionsweg über den ExApp-Container ist hier nicht gemessen und liegt bei 43-20.

## Messergebnisse, gleich auf nc33 und nc35 und unter beiden Anmeldewegen

| Fall | Status | Wirkung |
|---|---|---|
| Verschieben einer eigenen Datei | 201 | Quelle 404, Ziel 200, Inhalt, Datei-ID und ETag gleich |
| Veralteter ETag | 412 | nichts verschoben; mit frischem ETag 201 |
| Quelle gelöscht | 412 | Ziel leer |
| Belegtes Ziel mit `Overwrite: F` | 412 | beide Inhalte unverändert |
| Belegtes Ziel ohne `Overwrite`, je Messlauf einmal, nur App-Passwort | 204 | Ziel ersetzt, altes Ziel im Papierkorb |
| Zielordner fehlt | 409 | nichts verschoben; nach dem Anlegen 201 |
| Freigabe ohne Schreibrecht | 403 | nichts verschoben; mit Schreibrecht 201 |
| Sperre auf Quelle oder Ziel (files_lock) | 423 | nach 0,1 bis 0,2 s, nichts verschoben; Nachbardatei 201 |
| Kontingent erschöpft | 507 | nichts verschoben, Inhalt danach unverändert; ohne Grenze 201 |
| `Destination` voll, Pfad, fremder Host | 201 | Datei liegt am angegebenen Pfad der Instanz |
| Falsches `APP_SECRET` (nur AppAPI) | 401 | nichts verschoben |

- sabre 4.7.0 auf beiden Kanten, wie in 43-02 und 43-27.
- `BEFUND A9-FILES reicht=ja`: die Lesegrenze von 30 s reicht für eine files_lock-Sperre. Die Sperre eines laufenden Uploads ist hier nicht gemessen.
- Ein Ziel im nicht geteilten Ordner des anderen Kontos ist nicht messbar (`ziel-fremd`, Grund in der Zeile).
- 204 ohne `Overwrite` begründet, warum PR 95 nur 201 als Erfolg wertet.

## Läufe

| Lauf | Fassung | Exit | Aufruf ohne Overwrite | Folge |
|---|---|---|---|---|
| nc35-1 | 3 | 1 | 1 | nur kontingent unklar: Quelle per GET nicht lesbar (43-22-04) |
| nc35-2 | 4 | 2 | 0 | Halt vor dem Verschieben, zwei Schreibvorgänge vermutlich in einer Serversekunde (43-22-06) |
| nc35-3 | 5 | 0 | 1 | vollständig, L3-gesamt=ja |
| nc33-1 | 5 | 0 | 1 | vollständig, L3-gesamt=ja |

Nur nc35-3 und nc33-1 stehen in `raw/43-22-files-move.txt`. Kein Lauf ließ Ordner oder Freigaben zurück; Gelöschtes liegt im Papierkorb der Messkonten.

## Befunde

| Kennung | Inhalt |
|---|---|
| BEFUND 43-22 | keiner, pr95_haelt=ja |
| 43-22-01 bis 43-22-03 | Freigabe, Rahmen und verify deckten den Plan nicht; vor dem ersten Lauf geklärt |
| 43-22-04, 43-22-06 | Fehler des Messprogramms, behoben in Fassung 4 und 5 |
| 43-22-05, 43-22-08 | art=server: GET auf die eigene Datei unter vollem Kontingent antwortet auf 35 mit 503, auf 33 mit 200; geht in 43-12 |
| 43-22-07 | PROPFIND geht auf 35 unter vollem Kontingent |

## Deviations from Plan

1. **Produktionsweg:** auf nc35 nicht gemessen, weil der Rahmen MOVE nur auf dem direkten Weg zulässt (43-22-02).
2. **Zwei Aufrufe ohne Overwrite auf nc35 statt einem** (Läufe 1 und 3), mit Owner-Freigabe. T-43-18 verlangt einen je Instanz; je vollständigem Lauf ist es einer.
3. **Fünf Fassungen des Messprogramms**, jede vor ihrem Lauf unabhängig geprüft. Die Fassungen 1 und 2 sind nie gelaufen.
4. **Mehr Dateien unter `raw/` als in files_modified:** Prüfberichte, Kontrollen, Startskripte, Marken, Laufdateien. Dazu zwei Pläne, 43-22 und 43-23, nach Befund und Owner-Entscheid angepasst.
5. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer.

## Auth Gates

Keine.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche. T-43-16 und T-43-18: nur eigene Wegwerfdateien mit Präfix. T-43-23: Kontingent auf beiden Instanzen zurückgesetzt und gelesen. T-43-49: kein Produktcode geändert. T-43-SC: kein Paket installiert.

## Self-Check: PASSED

- Die Dateien unter key-files liegen vor.
- Die Commits 9145233a (nc35) und 434e81b6 (nc33) liegen in HEAD; Auswertung und Zusammenfassung folgen im Commit dieser Datei.
- verify von Task 1, 2 und 3 Exit 0, alle sieben Gates Exit 0, 10398 Tests bestanden, 35 übersprungen.
- `docker ps` ist am Ende leer.

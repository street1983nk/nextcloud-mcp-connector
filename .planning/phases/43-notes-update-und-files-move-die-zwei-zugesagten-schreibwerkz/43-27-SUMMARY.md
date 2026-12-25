---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 27
subsystem: Messinstanz Nextcloud 33 (Prüfung, Freigaben, Aufbau, AppAPI, Versionslage)
tags: [meas-01, d-43-11, d-43-12, nc33, messrahmen-8e4ea63d, nc33.sh-f6cbe6a4, appapi33-3d40d6cc, m-n8, files_lock]
status: complete
requires:
  - phase: 43-26
    provides: Rahmen 8e4ea63d mit Testdatei 8aab4f05, Aufbauskript nc33.sh 869aa110, AppAPI-Programm appapi33.py 3d40d6cc, compose.nc33.yml, Vorlage D-43-12
provides:
  - "NC33-Messinstanz: nc33-mcp-nc, nc33-mcp-harp, nc33-mcp-caddy auf 127.0.0.1:8084, Netz nc-mcp-nc33-net, gestoppt"
  - "Zwei Messkonten mit App-Passwörtern und die Verbindungsdatei der Instanz (fünf Namen plus drei Namen der App)"
  - "AppAPI auf dem direkten Weg: Daemon manual_install, ExApp eingetragen, Bremsen false nachgelesen"
  - "Versionslage: Server 33.0.12, Notes 6.1.2, AppAPI 33.0.0, files_lock 33.0.7 installiert und aus, sabre 4.7.0; M-N8 unter beiden Anmeldewegen erfüllt"
  - "Zeile NC33 bereit=ja für 43-28 und 43-22; VORGABE 43-27,43-28,43-22 mit skript f6cbe6a4"
affects: [43-28 (Messung auf 33, files-lock-an genau einmal mit f6cbe6a4), 43-22, Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Geheimnisprüfung ohne Lesen der Env-Datei als Positivliste der Ausgabeformen mit Längengrenzen, samt Positivkontrolle"
    - "Nachhol-Unterbefehl eines Aufbauskripts, der nur in genau dem Zustand des Befunds schreibt"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-27-appapi33-vorpruefung.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-27-appapi33-lauf.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-27-messung4327.py.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-27-instanzen.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "files-lock-an läuft in 43-28 genau einmal mit nc33.sh f6cbe6a4 (FREIGABE nachhol-lauf-nc33, neue VORGABE-Zeile)"
  - "Die Admin-Sprache wird auf nc33 nicht gesetzt: kein Plan gibt dafür einen schreibenden Befehl frei"
  - "Der erste scan dieses Laufs lief schon vor dem Commit von Task 2, damit die Zeilen gegen die Werte der neuen Env-Datei geprüft sind"
metrics:
  duration: "Fortsetzung etwa 55 min (18:12 bis 19:07), Plan gesamt über den 25.12.2026"
  completed: 2026-12-25
actuals:
  tokens: 49000
  tasks: 3
  commits: 6
plan_head_before: 22abac536c068dcca50c18f5d97b8ea5bad0fc37
plan_head_after: 07b3a6ffeec9d215928241b6dee6d31e21a2232c
---

# Phase 43 Plan 27: Messinstanz Nextcloud 33, AppAPI und Versionslage Summary

NC33 steht als eigene Messkante: einmal aufgebaut, die drei fehlenden Schritte nach BEFUND 43-27-01 mit genau einem Lauf von `nc33.sh nachholen` (f6cbe6a4) nachgeholt, AppAPI über `manual_install` eingetragen, M-N8 unter AppAPI und App-Passwort gleich und erfüllt.

## Ablauf

- **Task 1** (96f7be55): unabhängige Prüfung, fünf Freigaben, VORGABE mit Rahmen 8e4ea63d.
- **Task 2, erster Teil** (49aa588e): der eine Lauf ohne Argument endete mit exit=1 an `files-lock` (BEFUND 43-27-01: `(installed 33.0.7)` in `occ app:list`). Nacharbeit (9b8fd15f), Prüfung `raw/43-27-review-1.txt` mit URTEIL freigabe=ja und FREIGABE nachhol-lauf-nc33 (7c641e32).
- **Task 2, Fortsetzung** (cb75abb2), nach den Auflagen N1 bis N9:
  - N1: Arbeitskopie f6cbe6a4 gebaut, die alte 869aa110 nur umbenannt.
  - Eingangs-Gate grün, Docker-Gate leer, RAM 5733744 KiB.
  - N2: drei Container beendet vorgefunden, nur `docker start`, gesund in 12 s; `docker inspect` nur mit fester Formatangabe: Images und Projekt `nc-mcp-nc33` gleich Soll, `versionstring` 33.0.12; `VORPRUEFUNG 43-27 nachholen ... lauf=3 ergebnis=ok`.
  - N3: genau ein Lauf, exit=0, stderr leer, Endzeile `NC33 nachholen=fertig notes=6.1.2 files_lock=33.0.7 aktiv=nein`.
  - N4: files_lock in `disabled` weiter mit Zusatz, Antwort byte-gleich der Fixture.
  - N6: neue VORGABE-Zeile vor dem Lauf.
  - N8: `appapi33.py` erst mit `--nur-vorpruefung` (exit 0), dann einmal echt (exit 0, blockiert=0). Rohform der Listen geprüft, deckt sich.
  - N9: Instanz gestoppt, DOCKER zwischen eigene=0. Bestand vorher und nachher gleich: 15 Container, 64 Volumes, 14 Netze.
- **Task 3** (07b3a6ff):
  - Start und gesund.
  - `messung4327.py` auf Rahmen 8e4ea63d: `kontrolle_wege` erkannt, M-N8 erfüllt, NOTES-VERSION GLEICH appapi_basic=ja.
  - SCHALTER ende alle=aus, DOCKER ende eigene=0.
  - Alle sieben Gates Exit 0: 10398 passed, 35 skipped.
  - scan a und b grün, DASH 0, UMLAUT 0, DIFFBEWEIS fremd=0 produktcode=0.

## Deviations from Plan

Alle als ABWEICHUNG in `raw/43-ablauf.txt`:

1. **43-27-05 verify Task 2:** das Glied `LAUF 43-27 befehl=nc33.sh ... exit=0` ist im Wortlaut nicht erfüllbar. Der eine Lauf ohne Argument endete mit exit=1, an seine Stelle tritt `LAUF 43-27 befehl=nc33.sh-nachholen ... exit=0` (Auflage N3).
2. **43-27-06 scan vor kontrolle_wege:** scan lauf=a lief vor dem Commit von Task 2, kontrolle_wege unverändert in Task 3.
3. **43-27-07 Marke:** der Rahmen schreibt `KONTROLLE wege-43-07`, nicht `wege-43-26`. Alle verlangten Felder sind da, Prüfsumme 8e4ea63d.
4. **43-27-08 Admin-Sprache:** `nicht-gesetzt` statt `en`. Auf der frischen Instanz ist nichts gesetzt, auch keine `default_language`. Nichts geschrieben; `endzustand` endet deshalb mit exit=1.
5. **43-27-09 [Rule 1] Messprogramm:** die Anzeige der files_lock-Version mit Zusatz wäre `unlesbar` gewesen. Vor dem Lauf berichtigt, dazu ruff format. Textkopie 083e5a5d.
6. **43-27-10:** der Rahmen schreibt `NOTES-VERSION GLEICH appapi_basic=ja` ohne `nc=33`.
7. **43-RULES B** geht vor execute-plan: STATE.md, ROADMAP.md und REQUIREMENTS.md nicht geschrieben. Commits ohne Trailer.

## Auth Gates

Keine.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche außerhalb des Bedrohungsmodells. Das AppAPI-Geheimnis ist nie ausgegeben worden. Der Rückfrageport war nur während der Eintragung offen. Die Verbindungsdatei hat kein Shell-Befehl genannt.

## Self-Check: PASSED

- Dateien vorhanden: `raw/43-27-appapi33-vorpruefung.txt`, `raw/43-27-appapi33-lauf.txt`, `raw/43-27-messung4327.py.txt`.
- Commits cb75abb2 und 07b3a6ff liegen in HEAD.
- verify von Task 2 und Task 3 grün, bis auf die Glieder aus den Abweichungen 1, 3 und 6.

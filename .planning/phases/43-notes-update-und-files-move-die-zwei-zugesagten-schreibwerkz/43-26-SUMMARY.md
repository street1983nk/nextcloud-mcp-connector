---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 26
subsystem: Messinstanz Nextcloud 33 (Vorprüfung, D-43-12, Rahmenfassung 43-26, Aufbauwerkzeuge)
tags: [meas-01, d-43-11, d-43-12, nc33, messrahmen-89f18ffa, messrahmen-8e4ea63d, zeitgrenze, hintergrundanfrage, files_lock, appapi]
status: complete
requires:
  - phase: 43-07
    provides: Messrahmen 8dee649a mit Testdatei 890cbaa1 und Mutationen 17cc4f19, Laufreigabe und Auflagen aus review-3 und review-4
  - phase: 43-02
    provides: Vorlagen compose.nc32.yml, raw/43-02-nc32.sh.txt, raw/43-02-appapi32.py.txt samt Tests und Mutationen
provides:
  - lesende Vorprüfung für nc33 (Namen, Volumes, Netz, Subnetz 172.31.43.0/24, Port 8084 frei; Image 33.0.12-apache; Quellen zu occ, AppAPI v33.0.12 und files_lock)
  - Vorlage D-43-12 mit Owner-Entscheid (aufbau-wie-vorgeschlagen, messumfang wie-vorgeschlagen, rahmen-umfang ja)
  - Rahmenfassung 43-26 (sha256_lf 89f18ffa...) mit nc33, Zeitgrenze für eine Anfrage und einer Hintergrundanfrage, 972 Kontrollen, 556 Mutationen; nach review-1 ersetzt durch die Nacharbeit 8e4ea63d... mit 990 Kontrollen und 569 Mutationen (siehe Abschnitt Nacharbeit)
  - compose.nc33.yml und die .gitignore-Zeile der fünften Env-Datei
  - Aufbauskript nc33.sh (869aa110...) mit Trockenlauf und zehn Gegenproben (nach review-1 zwölf und eine zweite Positivkontrolle), AppAPI-Programm appapi33.py (3d40d6cc...) mit 23 Kontrollen und 25 Mutationen
  - Scan-Vorschlag ohne neue Nennung des AppAPI-Kopfes
affects: [43-27 (unabhängige Prüfung, Laufreigabe, Aufbau, erster AppAPI-Lauf), 43-28 (Messung auf 33 und Gegenprobe auf 35), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS, Scan-Ausnahmen)]
tech-stack:
  added: []
  patterns:
    - "Zeitgrenze einer Anfrage am Client des Rahmens, Zeitablauf als Ergebnis nach seiner Phase (abgebrochen nur beim Lesen der Antwort, sonst nicht-gesendet oder gesendet-unklar), nie wiederholt"
    - "Drahtkontrolle gegen eigenen TCP-Server, der die Anfrage roh liest und seine Antwort absichtlich zurückhält"
    - "Trockenlauf eines Shell-Skripts mit Docker-Attrappe im PATH, die Argumente und Werte festhält, samt Positivkontrolle der Wertprüfung"
key-files:
  created:
    - compose.nc33.yml
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-vorpruefung.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-neuaufbau-vorlage.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-test-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-mutationen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-nc33.sh.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-appapi33.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-test-appapi33.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-mutationen-appapi33.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-trockenlauf-nc33.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-26-scan-vorschlag.txt
  modified:
    - .gitignore
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Die Zeitgrenze gilt nur für eine gewöhnliche Anfrage: nicht für Sperre, Freigabe und PROPFIND der Datei-ID, damit ein Abbruch Register und Server nicht auseinanderbringt"
  - "Die Hintergrundanfrage trägt nur content (D-43-03) und nimmt ihren Platz unter derselben Sperre wie der langsame Upload"
  - "Sperren nur im Hauptfaden, geprüft zentral in aufruf"
  - "Aufbauskript gibt Schlüssel und Admin-Passwort nur der Umgebung des einen up mit, statt sie zu exportieren"
metrics:
  duration: "etwa 4 h"
  completed: 2026-12-25
actuals:
  tokens: 180000
  tasks: 3
  commits: 7
plan_head_before: 4adf72c9c85add29003664d7444e1b87e410396d
plan_head_after: 6d1b4c59
---

# Phase 43 Plan 26: Messinstanz Nextcloud 33, Rahmenfassung und Aufbauwerkzeuge Summary

Rahmenfassung 89f18ffa kennt nc33, bricht eine Anfrage an einer festen Zeitgrenze ab und sendet genau einen Notes-PUT im Hintergrund; Compose-Datei, Aufbauskript und AppAPI-Programm für nc33 liegen gegen Attrappen geprüft vor, ohne dass ein Docker-Befehl geschrieben hat.

## Ergebnis je Task

- **Task 1** (ef8279ae, f4adbb8e): lesende Vorprüfung, alle Sollwerte frei, Image `nextcloud:33.0.12-apache` (Docker Hub und Release-Tags), Quellen zu `--name`, `--keep-disabled`, AppAPI v33.0.12 und files_lock; Vorlage D-43-12. Owner-Entscheid in 2d1f6c01 durch die Hauptsitzung.
- **Task 2** (75102fff): Basis 8dee649a und 890cbaa1 bestätigt, roter Lauf 72 von 72, danach 972 Kontrollen grün, 57 neue Mutationen, voller Lauf aller 556 ohne Abweichung, jede Kontrolle mindestens einmal rot; 21 Hunks, alle in nc33, Zeitgrenze oder Hintergrund.
- **Task 3** (dc470990, 6d1b4c59): `compose.nc33.yml` mit `--pull never` im Skript und Admin-Passwort als Pflichtvariable, `.gitignore`-Zeile vor jedem Schreiben, `nc33.sh` im Trockenlauf grün mit zehn Gegenproben und Positivkontrolle der Wertprüfung, `appapi33.py` mit 23 Kontrollen und 25 Mutationen, Diffs gegen die Vorlagen, Scan-Vorschlag, sieben Gates grün.

## Deviations from Plan

1. **[ABWEICHUNG 43-26-01]** Fünf Stellen der alten Testdatei, die die ganze Tabelle nennen, tragen nc33 mit; die Fixture setzt `_HINTERGRUND` zurück; die Mutation `h1-tabelle-beschreibbar` um die nc33-Zeile ergänzt. Keine Erwartung entfernt.
2. **[ABWEICHUNG 43-26-02]** Zeitgrenze enger als geplant (siehe key-decisions); Rumpf der Hintergrundanfrage nur `content`.
3. **[ABWEICHUNG 43-26-03]** Textkopie des Trockenlaufprogramms zusätzlich, nach 43-RULES B.
4. Arbeitsort: eigener Worktree statt `main` (Anweisung der Hauptsitzung, D-43-05 abweichend), vermerkt in `GATE-EINGANG 43-26`.
5. Die Ergebnisdateien der Mutationsläufe liegen nur im Scratch (sha256 in `raw/43-ablauf.txt`), nicht im Repo.
6. Die Mutationsdatei trägt dieselben Ruff-Befunde wie ihre Vorlage aus 43-07 (E501, ISC004), nicht im Gate, weil außerhalb des Repo-Baums.

## Nacharbeit nach review-1

Die unabhängige Prüfung `raw/43-26-review-1.txt` urteilte für 89f18ffa `freigabe=nein nacharbeit=N48`; für 89f18ffa gibt es keine Laufreigabe. Die Nacharbeit ersetzt sie durch die Fassung **8e4ea63d** (sha256_lf `8e4ea63d5384f9ee6ed8a8447101e689b612195147e106705fa831ba1766eb16`, Testdatei `8aab4f05717a376681f459af005ce0cfe5e64d8b3d5c026baa4c5c12882a23cb`, Mutationen `2e42f0a36bb6e7f41ca7b123ca78d17236b79589814566a26a3aaf08dc2cf094`), die eine eigene unabhängige Prüfung `raw/43-26-review-2.txt` braucht.

- **N48 behoben:** `abgebrochen` nur noch für `httpx.ReadTimeout`; `ConnectTimeout` und `PoolTimeout` sind `nicht-gesendet`, `WriteTimeout` ist `gesendet-unklar`, jeder andere Zeitablauf bleibt ein Fehler. Kontrollen auf dem echten Draht (Port ohne Hörer, Server, der nie antwortet) und über die Attrappe; die Mutation der Prüfstelle (jeder Zeitablauf ist abgebrochen) ist jetzt rot.
- **N49:** nicht behoben, die Zeitgrenze bleibt je Phase; Docstring nachgezogen, Auflage B3 für 43-28.
- **N50:** Befund, kein Eingriff; die Aussagen "kept nowhere" und "never stored" in `nc33.sh` und `compose.nc33.yml` sind im Ablauf berichtigt, die Dateien bleiben byte-gleich; Auflage A3.
- **N51 behoben** im Trockenlauf (Nebendateien gegen alle Werte, zwei Gegenproben mehr, zweite Positivkontrolle); **N52 behoben** mit vier neuen Kontrollen und eigenen Mutationen.
- Stand: 990 Kontrollen grün (Exit 0), 569 Mutationen ohne Abweichung (vorher 556), jede Kontrolle mindestens einmal rot; `nc33.sh`, `appapi33.py` und `compose.nc33.yml` byte-gleich (869aa110, 3d40d6cc, 9bd43637). Einzelheiten in `raw/43-ablauf.txt`, Zeilen ab `NACHARBEIT 43-26`.

## Threat Flags

Keine neue Fläche außer der geplanten (T-43-63 bis T-43-65). Die fünfte Env-Datei existiert noch nicht.

## Self-Check: PASSED

Alle Dateien aus key-files vorhanden, Commits ef8279ae, f4adbb8e, 75102fff, dc470990, 6d1b4c59 auf dem Branch, beide Verify-Ketten von Task 2 und 3 grün.

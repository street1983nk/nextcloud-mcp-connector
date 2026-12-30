---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 13
subsystem: Notes-Client, Transportschicht der Notizänderung
tags: [nupd-01, d-43-03, d-43-11, notes, if-match, 412, nc33, nc35]
status: complete
requires:
  - phase: 43-12
    provides: MEAS-01 abgeschlossen, beide Hälften der Messung abgenommen
  - phase: 43-29
    provides: FREIGABE teil-a und FREIGABE vorbedingungen-43-13
provides:
  - "update_note(client, creds, note_id, *, content, etag) in clients/notes.py"
  - "change_refused(note_id): der eine Konfliktsatz für 412 und 404, den 43-14 wiederverwenden soll"
  - "Vertragstor zählt neun PUT und prüft update_note eigens"
affects: [43-14 (Aufrufer, Whitelist-Eintrag entfernen), 43-16 (Modulkopf), 43-24 (Texte), Release (DI-43-02, DI-43-04)]
tech-stack:
  added: []
  patterns:
    - "Status wird vor jedem Parsen entschieden, der Rumpf einer Ablehnung bleibt ungeöffnet"
    - "Ein 200 zählt nur mit der angefragten Notiz und brauchbarem ETag"
    - "Köpfe im PUT ausgeschrieben, damit das Vertragstor sie lesen kann"
key-files:
  created:
    - tests/unit/test_notes_update_client.py
    - tests/unit/test_notes_client.py
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-13-client.txt
  modified:
    - src/mcp_connector/nextcloud/clients/notes.py
    - tests/contract/test_no_destructive_calls.py
    - vulture_whitelist.py
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/deferred-items.md
key-decisions:
  - "Owner 2026-12-30: EXPECTED_PUT_CALLS von 8 auf 9, dazu vulture_whitelist.py (FREIGABE 43-13-put-zahl)"
  - "412-Behandlung im Notes-Client statt in ocs._status_error"
  - "Nach Befund M2: ein 200 ohne passende id oder ohne brauchbaren ETag ist ein offener Ausgang"
metrics:
  duration: "30.12.2026, mit Halt am Vertragstor und unabhängiger Durchsicht"
  completed: 2026-12-30
actuals:
  tokens: 31586    # Zeichen/4 über den ganzen Diff seit Planstart, davon 10498 Quellcode und Tests
  tasks: 3
  commits: 11
plan_head_before: d2308e6e82b748e8da9ff963a4157acf49f704d1
plan_head_after: c689e438bcfecc6d2b0ac55a16b7099dd49b42c8
---

# Phase 43 Plan 13: update_note in der Transportschicht Summary

`clients/notes.py` kann jetzt eine vorhandene Notiz ändern: nur das Feld `content`, immer mit einem starken ETag als `If-Match`, genau eine Anfrage. Der Rumpf eines 412, der die ganze Notiz trägt, wird nicht geöffnet. Es ist noch kein Werkzeug registriert, die Werkzeugliste ist unverändert.

## Ergebnisse

- **Task 1, Statusbehandlung** (ea2ede25, 9018f759):
  - 412 und 404 bekommen denselben Satz: "is locked or has changed since it was read; nothing was written".
  - 403, 423 und 507 haben je einen eigenen Satz. Jeder andere Status wird ohne Servertext genannt, nach einem 5xx bleibt der Ausgang offen.
  - Zeitüberschreitung und eine nach dem Senden verlorene Verbindung heißen "Outcome unknown", mit Aufforderung zum Neuladen.
  - Ein Verbindungsfehler vor dem Senden bleibt der gemeinsame Fehler "nicht erreichbar".
- **Task 2, Kopfzwang und Ein-Feld-Rumpf** (61b29b27, 9149a8df):
  - `etag` hat keinen Vorgabewert und geht durch `dav.normalize_etag`, bevor etwas den Prozess verlässt.
  - Ein Mengenvergleich der gesendeten Schlüssel bewacht D-43-03.
- **Vertragstor** (a01dc4d6, 5b353220): neun statt acht PUT. Neu ist ein eigener Test für `update_note` mit fünf gepflanzten Umgehungen.
- **Nachbesserung M2 aus der Durchsicht** (b2d88e6c, 44c93d7c): Ein 200 gilt nur noch, wenn die id zur angefragten Notiz passt und ein brauchbarer ETag im Rumpf steht. Sonst heißt es "Outcome unknown".
- **Task 3, Gates und Nachweis** (c689e438), siehe unten.

## Nachweise

| Gate auf main | Ergebnis |
|---|---|
| pytest unit und contract | Exit 0, 10522 bestanden, 35 übersprungen |
| pytest gesamt | Exit 0, 10522 bestanden, 35 übersprungen, 10557 gesammelt |
| Werkzeugbudget | Exit 0, 28 Werkzeuge mit 19571 Bytes, mit allen Schaltern 36 mit 26975 Bytes |
| ruff check, ruff format, pyright, vulture | je Exit 0 |

- **Werkzeugliste:** beide Prüfsummen gleich dem Planstart, der Standard auch gleich 0.10.1.
- **Rot vor Grün:** 55 von 55, dann 25 von 99, für M2 17 von 118. Danach je alles grün.
- **Gegenproben:** 43 Mutationen, alle erkannt (`raw/43-13-client.txt`).
- **Auf dem Draht:** Kopf, Rumpf, 412-Kanarie und genau eine Anfrage bei Zeitüberschreitung und Abbruch laufen auch gegen einen echten Loopback-Server.
- **verify:** alle drei Ketten aus dem Plan Exit 0.
- **Diff-Beweis:** fremd=0, zwei Dateien durch die Freigabe zusätzlich gedeckt.

## Deviations from Plan

1. **Halt am Vertragstor (BEFUND 43-13-01):** `update_note` ist der neunte PUT, das Tor erlaubte acht, und kein Plan nannte die Änderung. Der Plan hielt an. Der Owner gab die Zahl 9 und `vulture_whitelist.py` frei, unter der Bedingung einer unabhängigen Durchsicht. Deren Urteil lautet "Einspielen: ja".
2. **In einer Kopie gebaut, dann als Patches eingespielt:** So stand auf `main` vor der Freigabe kein rotes Tor. Zwischen 9018f759 und 9149a8df ist das Tor in der Historie rot, a01dc4d6 macht es wieder grün.
3. **Erste Fassung am strengeren Tor gescheitert:** Sie baute die Köpfe aus `**_HEADERS`. Geändert ist der Code, nicht das Tor.
4. **`tests/unit/test_notes_client.py` neu angelegt:** Der Plan nannte die Datei als vorhandene Vorlage, es gab sie nicht.
5. **Verlorene Verbindung nach dem Senden:** wird wie eine Zeitüberschreitung gemeldet. Der Plan nannte dafür nur das Wiederholungsverbot.
6. **M2 ändert eine Regel dieses Plans:** Zuerst galt ein 200 ohne brauchbaren ETag als Erfolg mit leerem Wert. Der Test dazu ist ersetzt.
7. **Bezug der Prüfsumme mit allen Schaltern** ist der Planstart, nicht 43-01, weil PR 95 sie verschoben hat (43-RULES D).
8. **Zusätzliche Dateien unter `raw/`:** sechs Patches und zwei Textkopien des Mutationsprogramms.
9. **Mehr Commits als geplant:** elf seit Planstart, einer davon ist die Freigabe der Hauptsitzung (53f5a0d6).
10. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer.

## Offen

In `deferred-items.md`, nicht behoben:

- **DI-43-02 (M1):** Das PUT-Tor sieht nur zwei Schreibweisen eines PUT. Vor dem Release schließen, braucht ein Ja des Owners.
- **DI-43-03 (N4):** `normalize_etag` nimmt Nicht-ASCII und NUL an. Es geht nichts hinaus, die Meldung fehlt oder ist falsch.
- **DI-43-04 (N5):** Ein Testkommentar und der Modulkopf von `notes.py` sind veraltet. Bis dahin nicht veröffentlichen.
- **DI-43-05 (N1):** Restfenster im Server zwischen Vergleich und Schreiben. Kein Text darf ein Überschreiben als ausgeschlossen versprechen.

## Nicht gemessen

- `update_note` lief nicht gegen eine Nextcloud. Die Statuszweige folgen den Messungen aus 43-03 und 43-28, der Live-Beweis ist 43-20.
- Die id im Rumpf des PUT ist nicht eigens protokolliert. Gemessen ist sie beim Anlegen als ganze Zahl, beim PUT folgt sie aus dem Quelltext von Notes (RESEARCH 1.2 c).
- Der Geheimnis-Scan lief nicht, weil er Env-Dateien liest. Es gibt keine Live-Ausgabe.

## Auth Gates

Keine.

## Known Stubs

Keine. `update_note` hat bis 43-14 keinen Aufrufer, dafür steht der Eintrag in `vulture_whitelist.py`.

## Threat Flags

Keine Fläche außerhalb des Bedrohungsmodells. T-43-28 (Kopfzwang), T-43-29 (412-Rumpf) und T-43-30 (zweites Feld) sind durch Tests und Mutationen belegt. T-43-SC: kein Paket installiert, pyproject.toml und uv.lock unverändert.

## Self-Check: PASSED

- Alle genannten Dateien stehen in HEAD, alle genannten Commits sind Vorfahren von HEAD.
- `commits: 11` ist mit `git rev-list --count` von Planstart bis c689e438 gemessen, der Commit dieser Datei zählt nicht mit.

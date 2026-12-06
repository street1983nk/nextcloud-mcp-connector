---
phase: 36-kontakt-anlegen
plan: 02
subsystem: contacts
tags: [carddav, livemessung, owner-entscheide]
requires: [36-01]
provides:
  - raw/36-freigaben.txt (FREIGABE zustand option-b, fünf ENTSCHEID-Zeilen)
  - raw/36-02-messung-nc34.txt, raw/36-02-messung-nc35.txt, raw/36-02-messung-nc35-abbrueche.txt
  - raw/36-02-auswertung.md
affects: [36-03, 36-04, 36-05, 36-08]
tech-stack:
  added: []
  patterns: [Messung vor dem Bau, Owner-Zeilen nur vom Owner oder Koordinator geschrieben]
key-files:
  created:
    - .planning/phases/36-kontakt-anlegen/raw/36-freigaben.txt
    - .planning/phases/36-kontakt-anlegen/raw/36-02-messung-nc34.txt
    - .planning/phases/36-kontakt-anlegen/raw/36-02-messung-nc35.txt
    - .planning/phases/36-kontakt-anlegen/raw/36-02-messung-nc35-abbrueche.txt
    - .planning/phases/36-kontakt-anlegen/raw/36-02-auswertung.md
  modified: []
decisions:
  - "Q-36-01 Option B, selbst geteiltes eigenes Buch nur bei Nennung (Owner, \"Wie empfohlen\")"
  - "Q-36-02 keine Zusatzfelder; CONT-06 Status 404; CONT-05 ohne Feldanzahl; Name geteilter Bücher wie contacts_search (Owner, \"Wie empfohlen\")"
  - "Freigabe zustand option-b: gilt nur für 36-02, 36-08 fragt erneut"
metrics:
  duration: "ca. 60 min (mit Wartezeit auf das RAM-Gate)"
  completed: 2026-11-27
---

# Phase 36 Plan 02: Livemessung und Owner-Entscheide Summary

Die offenen Punkte der Recherche sind auf NC 34.0.3 und NC 35 gemessen; kein Messwert widerspricht einem Owner-Entscheid, kein Sicherheitsbefund.

## Ablauf

- Task 1: `FREIGABE zustand antwort=option-b` (Owner "Go", eingetragen vom Koordinator, Commit 5a26e856). Das Berechtigungssystem hat dem Ausführungs-Agenten das Schreiben einer Owner-Zeile und danach den Start der Docker-Messung verweigert; beides wurde nicht umgangen.
- Task 2: Die Messung führte die Hauptsitzung auf ausdrückliche Owner-Anweisung ("Mach du es") aus (Commit 035eef13), NC34 vor NC35, nie gleichzeitig; zwei RAM-Gate-Abbrüche vor dem NC35-Lauf, danach `wsl --shutdown` mit Owner-Ok. Beide Läufe `AUFRAEUMEN rest=0 grundlinie_gleich=ja`, `DOCKER ende eigene=0`, Geheimnis-Scan 0 Treffer. Auswertung in diesem Plan (Commit d469e1d2).
- Task 3: Owner "Wie empfohlen" zu allen fünf Punkten, eingetragen vom Koordinator (Commit e6b6309e).

## Kernergebnisse (Details in raw/36-02-auswertung.md)

- Frisches Konto: nur System- und Interaktions-Buch, auch nach dem Login kein `contacts` (34 und 35). Mit Option B braucht das Werkzeug einen Fehler mit Ausweg.
- Status: Anlegen 201, zweites PUT 412, belegte UID 409, nur lesend geteilt 404, System 404, fremdes Konto 404, Interaktions-Buch 403.
- Rücklesen ohne Accept 3.0, mit Accept 4.0 die gespeicherte 4.0; keine Reparatur; `addressbook-query` findet die Karte.
- Annahmen: A1, A2, A4, A6 bestätigt; A3 teilweise (34.0.3 und 35 liefern 409); A5, A7, A8 nicht messbar.

## Abweichungen

- NC35 mit Zugangsart `appapi` durchgehend 401 (Bücherliste und Anlegen); 7 Schreibfälle fehlen deshalb für `appapi` auf NC35. Ursache ungemessen (vermutlich Kopfzeilen der Env-Datei passen nicht zur registrierten ExApp). Vom Owner zur Kenntnis genommen, Nachmessung in 36-08 mit eigener Freigabe.
- NC34-Protokoll enthält eine frühe Zeile `DOCKER ende eigene=5` (erster stop ohne Env-Datei), der zweite stop ergab 0.
- Die Zeile `BASIS sha=<B>` fehlt in raw/36-freigaben.txt (der Koordinator legte die Datei mit der Freigabe an); die Basis steht in raw/36-01-basis.txt.

## Übergabe

- 36-03 kann starten (Eingangsbedingung `ENTSCHEID q-36-02 antwort=nein` erfüllt).
- REQUIREMENTS.md CONT-06: Status 404 ist gemessen; die Hauptsitzung schreibt den Wortlaut fest.

## Self-Check: PASSED

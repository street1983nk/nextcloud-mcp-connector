---
phase: 36-kontakt-anlegen
plan: 08
subsystem: contacts
tags: [livevalidierung, nc34, nc35, impersonation, appapi]
requires: [36-07]
provides:
  - raw/36-08-ablauf.txt, raw/36-08-live34-08b.txt, raw/36-08-live35-08.txt
  - raw/36-08-canary34b.txt, raw/36-08-canary35.txt, raw/36-08-acc34.txt, raw/36-08-acc35.txt
  - raw/36-08-nc34-*.txt (erster Lauf vor dem Fix, Befunde)
  - Fix c9b67d0f (geteilte Bücher ohne Eigentümer)
affects: [36-09, 39]
tech-stack:
  added: []
  patterns: [Livelauf vor dem Fix als Rohprotokoll behalten, Fix per TDD, Wiederholung auf beiden Fassungen]
key-files:
  created:
    - .planning/phases/36-kontakt-anlegen/raw/36-08-ablauf.txt
  modified:
    - src/mcp_connector/tools/contacts.py
    - tests/unit/test_contacts_create.py
decisions:
  - "Geteilte Bücher erscheinen in contacts_create nur unter ihrem öffentlichen Namen (Anzeigename ohne den von Nextcloud angehängten Eigentümer); die Nennung löst über diesen Namen oder den vollen Namen wie in contacts_search auf, nie über die URI"
  - "contacts_search bleibt unverändert (zeigt weiter Name und Eigentümer); Owner-Frage dazu offen"
metrics:
  duration: "ca. 3 h mit Fix und zwei Läufen (Ausführung der Docker-Schritte durch die Hauptsitzung)"
  completed: 2026-11-27
---

# Phase 36 Plan 08: Livevalidierung contacts_create Summary

`contacts_create` ist auf Nextcloud 34.0.3 und 35.0.0 unter AppAPI-Impersonation und mit App-Passwort live belegt; der erste Lauf fand drei Fehler bei geteilten Büchern, die per TDD behoben und im zweiten Lauf auf beiden Fassungen grün sind.

## Ablauf

- Freigabe: `FREIGABE live` vom Owner (Commit 037eb234, eingetragen vom Koordinator). Die Docker-Schritte (Start, Rückweg-Tag, Neuregistrierung, Livetest, Kanarie, Abnahme, Stopp) führte die Hauptsitzung aus; dieser Plan liefert Fix, Auswertung und SUMMARY.
- Rückweg-Tag: `127.0.0.1:5000/mcp_connector:d6c0765a-vor36` (vom 0.9.0-Stand).
- Erster Lauf NC34 (Commit 6e34bc17): Livetest mit drei Fehlschlägen.
  1. `geteilt-schreibend-genannt`: die Nennung des geteilten Buchs fand es nicht, weil Nextcloud den Anzeigenamen eines geteilten Buchs als `<name> (<Eigentümer>)` liefert.
  2. `fremdname`: Hinweise und Kandidatenlisten nannten den Eigentümer (bei den Testkonten gleich der Konto-Id). Datenschutzbefund im eigenen Code, vor jedem Release behoben.
  3. `geteilt-lesend-genannt`: ein genanntes, nur lesend geteiltes Buch wurde als "nicht vorhanden" statt als geprüfte Ablehnung beantwortet.
- Fix per TDD: RED 2a6f6598, GREEN c9b67d0f "fix(36-08): name shared address books without their owner".
- Zweiter Lauf (Commit 351acf9c): NC34 und NC35 nacheinander, nie gleichzeitig; `DOCKER ende eigene=0`; Geheimnis-Scan 0 Treffer.

## Ergebnisse nach dem Fix

| Prüfung | NC34 (34.0.3) | NC35 (35.0.0) |
|---------|---------------|---------------|
| Livetest `test_contacts_create_live.py` | Exit 0, 31 Zeilen `ok` (15 Fälle je appapi und apppw, dazu fremdname) | Exit 0, 31 Zeilen `ok`, appapi eingeschlossen |
| BASELINE vorher gleich nachher | ja, alle Konten | ja, alle Konten |
| AUFRAEUMEN | karten=10 freigaben=4 konten=5 rest=0 | gleich |
| Kanarie | 5 passed | 5 passed |
| Abnahme stdio | Exit 1, nur `tasks_create` und Folgefälle (siehe Umgebungsbefund); `contacts_create` und `contacts_search` OK, 28 Werkzeuge | Exit 0, 28 Werkzeuge, alle OK |

## Befunde und Abweichungen

- **NC35-401 aus 36-02 geklärt:** Ursache war ein veralteter HaRP-Schlüssel im registrierten Daemon `harp_proxy_docker`; nach dessen Neuregistrierung lief appapi auf NC35 grün. Kein Produktbefund. Hinweis für spätere Läufe: vor dem Bootstrap den Daemon prüfen und bei 401 beim Image-Pull neu registrieren; `ENV_FILE` beim Bootstrap auf den absoluten Pfad im Hauptrepo, damit `APP_SECRET` stabil bleibt.
- **NC34 `unregister` brauchte `--force`**, weil der ExApp-Container fehlte (ein Container für beide Stapel, siehe 35-05).
- **Umgebungsbefund NC34, kein Produktbefund:** Die Abnahme scheiterte bei `tasks_create` mit "the test account should hold one own task list and holds more"; das Testkonto hat nach früheren Kanarienläufen eine zusätzliche eigene Aufgabenliste. Vorgemerkt für Phase 39: vor dem Volltest auf NC34 die Zusatzliste des Testkontos aufräumen oder das Abnahmeskript mit einer genannten Liste fahren.
- **Rohprotokolle der Phase 28** (`28-07-world.txt`, `28-10-canary.txt`) wurden von den Kanarienläufen überschrieben und vom Koordinator zurückgesetzt; nicht Teil dieses Plans.
- **Offen beim Owner:** `contacts_search` zeigt bei geteilten Büchern weiter `<name> (<Eigentümer>)`; das ist vorhandenes Verhalten und bleibt bis zu seiner Antwort unverändert.

## Übergabe

- 36-09: Threat Model und 36-SECURITY.md, darin der behobene Befund (Eigentümer in Meldungen) und der offene Punkt contacts_search.
- 39: Aufgabenliste des NC34-Testkontos vor dem Volltest bereinigen.

## Self-Check: PASSED

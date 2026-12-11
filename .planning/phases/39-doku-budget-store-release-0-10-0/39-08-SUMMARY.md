---
phase: 39-doku-budget-store-release-0-10-0
plan: 08
subsystem: release
tags: [volltest, nc35, contacts, forms, stdio, sichtpruefung, EXAPP-17]
requires:
  - raw/39-01-tor.txt (UMFANG contacts=ja forms=ja pr54=nein, BUDGET alle=35 standard=28)
  - raw/39-06-volltest-nc34.txt (Messung NC34, ETag-Befund Weg A)
  - raw/39-07-sprache.txt (Sprachdurchsicht, 13 Korrekturen)
  - FREIGABE volltest-nc35 antwort=option-a (raw/39-freigaben.txt)
provides:
  - Volltest 0.10.0 auf Nextcloud 35.0.0.10 (VOLLTEST nc35 ergebnis=ok fail=0 sicherheitsbefunde=0)
  - Abgleich der NC34- und NC35-Aussage in CHANGELOG DE/EN/FR, Release-Notiz und PR-Text
  - Gemeinsame Sichtprüfung DE/EN/FR in drei Breiten, hell und dunkel (drei SICHT-Zeilen)
  - Owner-Abnahme beider Instanzen (FREIGABE volltest antwort=abgenommen sichtpruefung=gemeinsam)
affects: [39-09, 0.10.1]
tech-stack:
  added: []
  patterns: [Element-Aufnahme mit an die Abschnittshöhe angepasstem Sichtfenster, weil Nextcloud die Einstellungen in einem inneren Bildlaufbehälter führt]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-08-volltest-nc35.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-08-SUMMARY.md
  modified:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-release-notes.md
decisions:
  - "Owner 2026-12-11 ('Überlauf notieren für 10.1'): der Überlauf der Adressfeld-Beschreibung unter 480 px hält 0.10.0 nicht an und ist Kandidat für 0.10.1"
  - "Owner 2026-12-11 ('Ja'): Volltest auf NC34 und NC35 abgenommen, Sichtprüfung gemeinsam gelaufen"
  - "CHANGELOG blieb unverändert: die einzige Instanz-Aussage stimmt mit beiden Messungen; nur die Zeile TODO-39-08 der Release-Notiz wurde durch gemessene Werte ersetzt"
metrics:
  duration: ca. 5 h Messung (10.12.) plus ca. 1 h 15 min Sichtprüfung (11.12.)
  completed: 2026-12-11
---

# Phase 39 Plan 08: Volltest 0.10.0 auf Nextcloud 35 Summary

0.10.0 auf der oberen Grenze des Fensters gemessen (Nextcloud 35.0.0.10), danach die Aussagen aller Texte gegen beide Instanzen abgeglichen und die Oberfläche gemeinsam in drei Sprachen angesehen. Ergebnis: fail=0, sicherheitsbefunde=0, ein kosmetischer Befund unter 480 px, vom Owner als Kandidat für 0.10.1 notiert.

## Instanz und Apps

| Gegenstand | Wert |
|------------|------|
| Nextcloud | 35.0.0 (intern 35.0.0.10) |
| Contacts | 8.10.1, stabiles Store-Release, mit Freigabe option-a installiert |
| Forms | 5.4.5, vorhanden, nicht verändert |
| Profile Fields | nicht installiert, im Store für 35.0.0 weiter nur Nightly 5.0.0 (bekannte Lücke aus Phase 35) |
| ExApp | 0.10.0, Daemon harp_proxy_docker, Image-Digest 07fc7fae, health=healthy |

## Werkzeugzahlen je Schalterstand (gleich wie NC34)

| Zustand | Anzahl | erwartet |
|---------|--------|----------|
| standard | 28 | 28 |
| files_update | 29 | 29 |
| tasks_update | 31 | 31 |
| profile_fields_read | 29 | 29 |
| forms | 30 | 30 |
| ungültiger Wert | 28 | 28, Warnung im Log |
| alle an | 35 | 35 |
| wieder aus | 28 | 28 |

## Live-Validierung

- contacts_create: eigenes Buch angelegt und wiedergefunden, Systembuch abgelehnt, fremdes Buch abgelehnt, die Karte von alice für bob unsichtbar; 35 von 35 Zellen
- Forms: forms_browse und forms_create live, 9 von 9; ein angelegtes Formular startet ungeteilt
- Rollenprobe der Kette: 36 von 36 Zellen gleich, sicherheitsbefunde=0
- stdio mit Schaltern an: tools_list 35, 49 OK und 1 PREREQ (profile_fields, App fehlt auf nc35, benannte Lücke); stdio aus: tools_list 28, 40 von 40 OK
- BASELINE, KONTAKTE, FORMULARE und FORMS-GESAMT nachher gleich vorher, je Konto

## Abgleich der Texte

- CHANGELOG DE/EN/FR: die einzige Instanz-Aussage ("measured on Nextcloud 34 and 35") ist auf beiden Instanzen gemessen, Text unverändert
- raw/39-05-release-notes.md: Zeile TODO-39-08 durch die gemessene Faktenzeile ersetzt (Versionen je Instanz, Werkzeugzahlen, Live-Ergebnisse, Lücke Profile Fields)
- raw/39-05-pr-text.md: keine Instanz-Aussage, Werkzeugzahl stimmt, nichts geändert

## Gemeinsame Sichtprüfung (2026-12-11)

36 Abschnittsbilder und 36 Umgebungsbilder mit Playwright: DE, EN und FR, Breiten 360, 600 und 1280, hell und dunkel, Admin- und Nutzerseite.

- Der Admin-Abschnitt zeigt alle elf Felder, der Forms-Schalter aus 0.10.0 ist in allen achtzehn Darstellungen da
- Dunkelmodus ohne Befund: dunkle Fläche, lesbarer Text, Schalter erkennbar
- Befund bei 360 px (alle drei Sprachen gleich): die Beschreibung des Feldes "Public address of this connector" läuft rechts aus dem Inhaltsbereich, weil die Beispieladresse nicht umbricht; gemessen 347 gegen 300 px, ab 480 px verschwunden, nicht neu in 0.10.0, der Text bleibt durch waagerechtes Schieben erreichbar, und Kernabschnitte von Nextcloud auf derselben Seite sind breiter als unserer
- Unsere Texte bleiben in einer deutschen oder französischen Nextcloud englisch; das ist so gebaut (src/mcp_connector/exapp/ui/strings.py, "v1 ships English only") und kein Fehler dieses Laufs

## Gates und Hygiene

| Gate | Ergebnis |
|------|----------|
| pytest unit+contract | 9694 passed, 35 skipped, Exit 0 |
| SCAN gegen alle Env-Dateien | treffer=0, Positivkontrolle treffer=1 |
| Tokendateien | gelöscht=ja |
| ADMIN-SPRACHE | ende=en |
| DOCKER | ende eigene=0, kein down, kein rm |

## Deviations from Plan

- Der Plan lief über zwei Tage: ein unerwarteter Rechner-Neustart in der Nacht zum 11.12. beendete die Sitzung nach dem Abgleich. Der Stapel war zu diesem Zeitpunkt bereits ordentlich gestoppt, der Arbeitsbaum sauber, nichts ging verloren. Für Task 4 wurde nc35 nur mit docker start wieder hochgefahren, ohne Bootstrap und ohne Neuregistrierung.
- Der Einrichtungsassistent von nc35 liegt als Dialog über der Seite und schnitt die ersten Aufnahmen ab. Er wurde allein im Browser aus dem DOM entfernt, nicht weggeklickt, damit der Serverzustand unverändert bleibt.
- Die Einstellung core lang des Admin-Kontos existierte auf nc35 vorher nicht (Standard en) und steht nach dem Lauf ausdrücklich auf en.
- Die Bilder liegen im Scratchpad und nicht im Repo; der Plan nennt keine Bildartefakte.

## Known Stubs

Keine.

## Commits

- 79f72d0c docs(39-08): full live test of 0.10.0 on Nextcloud 35
- b41f4c9e docs(39-08): tested statement as measured on Nextcloud 34 and 35
- docs(39-08): owner acceptance of the full test (SICHT-Zeilen, Freigaben, diese SUMMARY)

## Self-Check: PASSED

- raw/39-08-volltest-nc35.txt: VOLLTEST nc35 ergebnis=ok fail=0 sicherheitsbefunde=0, ABGLEICH nc35-aussage changelog=stimmt notiz=angepasst, drei SICHT-Zeilen, ADMIN-SPRACHE ende=en, DOCKER ende eigene=0
- raw/39-freigaben.txt: FREIGABE volltest antwort=abgenommen sichtpruefung=gemeinsam datum=2026-12-11 und FREIGABE sicht-ueberlauf-360 antwort=kandidat-0.10.1
- Verify-Befehl aus 39-08-PLAN Task 4 greift: FREIGABE volltest vorhanden, sichtpruefung=gemeinsam, drei SICHT-Zeilen, DOCKER ende eigene=0

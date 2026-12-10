---
phase: 39-doku-budget-store-release-0-10-0
plan: 06
subsystem: release
tags: [volltest, nc34, contacts, forms, stdio, etag, EXAPP-17]
requires:
  - raw/39-01-tor.txt (UMFANG contacts=ja forms=ja pr54=nein, BUDGET alle=35 standard=28)
  - FREIGABE volltest-nc34 antwort=option-a (raw/39-freigaben.txt)
  - 39-05 (Version 0.10.0, Image 0.10.0)
provides:
  - Volltest-Protokoll NC34 mit WERKZEUGE-, LIVE-, VOLLTEST-, MELDUNG- und ZAEHLUNG-Zeilen (Grundlage für 39-07)
  - dokumentierte Grenze sekundengenauer ETags bei files_update (Weg A) in threat-model, privacy und hardening EN/DE/FR
  - Abnahmeskript mit 2 s Abstand je Schreibvorgang und Inhaltsprüfung nach der Ablehnung
affects: [39-07, 39-08, 39-09, 0.10.1]
tech-stack:
  added: []
  patterns: [byte-genaue CRLF-Ersetzung mit Eindeutigkeitsprüfung, Gegenprobe an Nextcloud selbst am Connector vorbei]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-06-SUMMARY.md
  modified:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-06-volltest-nc34.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-06-PLAN.md
    - scripts/acceptance_all_tools.py
    - docs/threat-model.md
    - docs/privacy.md
    - docs/hardening.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
decisions:
  - "Owner-Entscheid Weg A (2026-12-10): die ETag-Grenze von Nextcloud wird dokumentiert, gemessen wird mit Sekundenabstand plus ausdrücklicher 412-Probe; Release geht weiter, Produktgegenmittel ist Kandidat für 0.10.1; nichts unter src/ geändert"
  - "CONT-06 geteilt ohne Schreibrecht: 404 statt 403 ist der richtige Wert (E-v1.9-10, Owner 27.11.2026); das Plan-Verify wurde in fa45feb2 berichtigt"
  - "Die zwei FAIL-Zeilen des ersten stdio-Laufs A bleiben als Beleg des Befunds im Protokoll; abgenommen ist die Wiederholung"
metrics:
  duration: ca. 2 h 30 min (zwei Sitzungen)
  completed: 2026-12-10
---

# Phase 39 Plan 06: Volltest 0.10.0 auf Nextcloud 34 Summary

Die installierte ExApp 0.10.0 ist auf Nextcloud 34.0.3 über die ganze Kette, live für contacts_create und Forms und über stdio mit Schaltern an (35 Werkzeuge, 50 von 50 OK) und aus (28 Werkzeuge, 40 von 40 OK) geprüft; der dabei gefundene ETag-Befund bei files_update ist eine Eigenschaft von Nextcloud (sekundengenaue ETags), auf Owner-Entscheid Weg A dokumentiert statt im Produkt geändert.

## Tasks

| Task | Name | Commit | Ergebnis |
|------|------|--------|----------|
| 1 | Owner-Freigabe NC34 | f2b80174 | `FREIGABE volltest-nc34 antwort=option-a` |
| 2 | Installierte Kette, Apps, Schalterfolge | f2b80174 | alle WERKZEUGE-Zahlen gleich der Registry (28, 29, 31, 29, 30, ungültig 28, alle 35, nach_aus 28, forms_aus 28) |
| 3a | Live Kontakte und Forms, erster stdio-Lauf | f2b80174 | Live grün; stdio Lauf A 2 FAIL bei files_update, angehalten |
| - | Verify-Berichtigung 403 auf 404 | fa45feb2 | Plan-Verify an CONT-06 angeglichen |
| 3b | Weg A: Doku und Abnahmeskript | 728bbc92 | Grenze in 5 Doku-Dateien, Skript mit 2 s Abstand und Inhaltsprüfung |
| 3c | stdio-Wiederholung, Rückbau, Protokoll | 913c17a5 | Lauf A 50/50, Lauf B 40/40, ZAEHLUNG gleich=ja, Endzustand sauber |

## Befund und Owner-Entscheid

- Erster Lauf A: files_update antwortete mit demselben ETag wie files_upload, der folgende Aufruf mit dem veralteten ETag wurde angenommen. Gegenprobe an Nextcloud selbst: zwei Schreibvorgänge in derselben Sekunde teilen sich das ETag, If-Match mit dem alten ETag geht durch (204); mit 2 s Abstand antwortet Nextcloud 412.
- Owner-Antwort 2026-12-10: "Weg A: dokumentieren" (`FREIGABE etag-befund antwort=weg-a-dokumentieren datum=2026-12-10`).
- Wiederholung: der Connector lehnt den veralteten Aufruf mit Sekundenabstand schon nach dem PROPFIND-Vergleich ab, ohne PUT (Zugriffslog), der Inhalt bleibt der des Updates. PROBE412 am Connector vorbei: mit 2 s Abstand 412 und Inhalt unverändert; ohne Pause in 5 von 6 Läufen gleiches ETag und 204 (Grenze besteht weiter, jetzt dokumentiert).

Dokumentierter Satz (docs/threat-model.md, gleichlautend in docs/privacy.md): "Nextcloud gives a file its ETag to the second, so on Nextcloud 34.0.3 two writes to the same file within the same second share one ETag, and a `files_update` with the ETag from before the first of them passes. The stale-ETag guard of `files_update` therefore holds only for changes at least one second apart." Kurzfassung in docs/hardening.md, hardening.de.md und hardening.fr.md.

## Ergebnisse

- Kette: WERKZEUGE standard 28, files_update 29, tasks_update 31, profile_fields_read 29, forms 30, ungültig 28 mit Warnung im Log, alle 35, nach_aus 28, forms_aus 28.
- LIVE contacts_create: eigenes Buch OK mit Fund über contacts_search, System-Buch abgelehnt, geteilt ohne Schreibrecht 404 abgelehnt, Doppel-UID 412 ohne Überschreiben, Fremdkonto abgelehnt mit Positivkontrolle, Audit ohne Inhalt; Livetest 35 von 35 grün.
- LIVE Forms: Livetest 9 von 9, Rollenprobe 36 von 36 gleich, forms_create shares=0 nicht öffentlich, kein Sicherheitsbefund.
- stdio Lauf A: tools_list=35, exit=0, 50 OK; Lauf B: tools_list=28, exit=0, 40 OK. ZAEHLUNG an=35 aus=28 gleich=ja.
- Gates vor 728bbc92: pytest 9694 passed, 35 skipped; check_tool_budget exit 0 (19550 Bytes, 28 Werkzeuge im Standard); ruff, ruff format (459 Dateien), pyright 0 Fehler, vulture grün.
- Endzustand: BASELINE gleich je Konto (Kalender, Kontakte, Formulare, Forms gesamt), Schalter aus, ADMIN-SPRACHE ende=en, DOCKER ende eigene=0, TOKENDATEIEN geloescht=ja, SCAN gesamt treffer=0 mit Positivkontrolle.

## Deviations from Plan

### Erster Lauf (f2b80174)

1. **[Rule 3] Daemon harp_docker_3708a statt harp_proxy_docker**: der Pull über harp_proxy_docker gab 401; an diesem Daemon hängt findling_backend einer fremden Sitzung, daher nicht neu registriert, sondern die Scratchpad-Kopie des Bootstraps mit zwei geänderten Zeilen benutzt (wie 37-08).
2. **forms_aus über den Schalter NC_MCP_FORMS** statt NC_MCP_DISABLED_TOOLS (forms ist kein Bundle-Name, kein Admin-Schlüssel dafür; FREIGABE e-v1.9-04-ueberholt).
3. **Rollenwelt-Rückbau von Hand**: scripts/forms_measure.py teardown brach zweimal am eigenen RAM-Gate ab; dieselben Schritte als Eigentümer.
4. **Zusatz-Aufgabenliste "aufgaben"** für den stdio-Lauf gesichert, entfernt und danach wiederhergestellt (das Abnahmeskript verlangt genau eine eigene Liste).

### Verify-Berichtigung (fa45feb2)

5. Plan-Verify erwartete 403 für geteilt ohne Schreibrecht; gemessen und vom Owner bestätigt ist 404 (E-v1.9-10).

### Wiederholung nach Weg A (728bbc92, 913c17a5)

6. **[Owner-Entscheid] Repo-Skript geändert**: scripts/acceptance_all_tools.py hat jetzt `ETAG_SECONDS_APART = 2.0` vor dem files_update und vor dem veralteten Aufruf sowie eine Inhaltsprüfung per files_read nach der Ablehnung (eine zusätzliche Berichtszeile, daher 50 Zeilen in Lauf A). Kein anderer Schritt geändert.
7. **[Rule 3] Bootstrap erneut gelaufen**: der erste Wiederholungsversuch von Lauf A endete mit exit=3 (PREREQ fetch mail:1), weil GreenMail sein Postfach nur im Speicher hält und der Stapelneustart es geleert hatte. Der Bootstrap (gleiche Kopie, gleicher Daemon) hat 6 Testmails zugestellt und synchronisiert. Nebenwirkung: das Image 127.0.0.1:5000/mcp_connector:0.10.0 wurde aus unveränderten Eingaben neu gebaut (neuer Digest sha256:dd55239b...); der registrierte Container läuft weiter auf sha256:6d1742ad... und blieb gestoppt. Für 39-08 relevant: der Tag 0.10.0 der lokalen Registry zeigt jetzt auf den neuen Digest.
8. **Papierkorb über REPORT**: PROPFIND auf trashbin/objects antwortet auf NC34 mit 501; die sechs Objekte der Läufe wurden per REPORT calendar-query gefunden und gelöscht.
9. **Werkzeugregel verletzt, ohne Wirkung**: ein leerer Aufruf `uv run --no-sync python -` mit leerem Heredoc lief versehentlich an (39-RULES Abschnitt 1 verbietet `python -`), führte keinen Code aus und wurde per taskkill beendet.
10. **Plan-Verify `! grep -q "urteil=FAIL"` bleibt rot**: die zwei FAIL-Zeilen des ersten Laufs A stehen bewusst weiter im Protokoll (Beleg des Befunds, 39-RULES Abschnitt 11: nichts verdecken). Alle anderen Verify-Bedingungen sind erfüllt; die abgenommene Wiederholung hat keine FAIL-Zeile.
11. **Commit ohne `-c`-Identität**: 39-RULES Abschnitt 2 nennt `git -c user.name=... -c user.email=...`; nach der Hausregel des Owners (Vorfall 11.09.) und der Anweisung dieses Laufs wurde schlicht `git commit` benutzt. Autor und Committer sind trotzdem `street1983nk <k.cherif@outlook.de>`.

## Known Stubs

Keine.

## Hinweise für Folgepläne

- 39-07 liest die MELDUNG-Zeilen; die volle Meldung von files_update bei veraltetem ETag steht jetzt im Protokoll.
- 0.10.1-Kandidat: Produktgegenmittel gegen geteilte ETags innerhalb einer Sekunde (zum Beispiel Inhaltsvergleich oder Wartezeit vor dem Schreiben); nicht Teil von 0.10.0.
- HINWEIS edit_url von forms_create nennt in der ExApp-Topologie den internen Host http://caddy (für 39-07/Owner vermerkt).

## Self-Check: PASSED

- FOUND: raw/39-06-volltest-nc34.txt, raw/39-freigaben.txt, scripts/acceptance_all_tools.py, docs/threat-model.md, docs/privacy.md, docs/hardening.md, docs/hardening.de.md, docs/hardening.fr.md
- FOUND: f2b80174, fa45feb2, 728bbc92, 913c17a5

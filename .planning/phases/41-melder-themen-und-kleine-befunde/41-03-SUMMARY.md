---
phase: 41-melder-themen-und-kleine-befunde
plan: 03
subsystem: tools/files (files_update, beide Wege), nextcloud/clients/dav (stat), docs, acceptance run, changelog
tags: [etag-01, ar-39-04, files_update, same-second, live-measurement, nc34, nc35]
requires:
  - phase: 40 (PR #54 gemergt, Anhang-Weg mit _update_preconditions)
  - phase: 41-02 (derselbe Arbeitsbaum auf main, seriell)
provides:
  - files_update lehnt ein veraltetes ETag aus derselben Sekunde auf Text- und Anhang-Weg ab (V2, Zweitprüfung in _update_preconditions)
  - dav.stat liefert server_date (Date-Header derselben PROPFIND-Antwort)
  - Live-Messung vorher/nachher auf NC34 und NC35 mit Signaltabelle (raw/41-03-etag.txt)
  - Restgrenze mit gemessenen Zahlen in threat-model, privacy, hardening DE/EN/FR, client-setup; CHANGELOG Unreleased in drei Sprachen
  - R-07 als eigener Umbruch-Commit
affects: [42 (Volltest, Release-Doku, REL-03), secure-phase 41 (T-41-10 bis T-41-16)]
tech-stack:
  added: []
  patterns:
    - "Zeitvergleich ohne eigene Uhr: getlastmodified gegen den Date-Header derselben Server-Antwort"
    - "Vorher-Messung auf NC35 aus losgelöstem Hilfs-Worktree am Start-Commit, IMPORTPFAD als Beleg"
key-files:
  created:
    - tests/unit/test_files_update_same_second.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-03-etag.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-03-same_second.py.txt
  modified:
    - src/mcp_connector/tools/files.py
    - src/mcp_connector/nextcloud/clients/dav.py
    - tests/unit/test_files_upload.py
    - docs/threat-model.md
    - docs/privacy.md
    - docs/hardening.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
    - docs/client-setup.md
    - scripts/acceptance_all_tools.py
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-ablauf.txt
key-decisions:
  - "V1 (Nextcloud-Signal) nicht tragfähig: Nextcloud behält das ETag auch bei anderer Größe, legt keine Version an, und keine Eigenschaft unterscheidet eine Kollision gleicher Größe (0 von 79 bzw. 80)"
  - "V2 gewählt: Ablehnung, solange getlastmodified in der laufenden Server-Sekunde liegt (oder danach), beide Zeiten aus derselben PROPFIND-Antwort, 0 Zusatzanfragen, Ablehnung über _update_conflict"
  - "Fehlende oder unlesbare Zeit: ToolError ohne PUT (fail-closed), Meldung ohne Pfad (Echo-Wächter)"
  - "Nebenpunkt Audit-Grund nicht mitgelöst: keine passende eingefrorene Konstante"
requirements-completed: [ETAG-01]
duration: ca. 1 h 25 min
completed: 2026-12-16
---

# Phase 41 Plan 03: veraltetes ETag aus derselben Sekunde (ETAG-01) Summary

**files_update lehnt jetzt auf Text- und Anhang-Weg ab, solange die letzte Änderung der Datei in der laufenden Sekunde des Servers liegt. Vorher nahm es auf NC34 und NC35 jedes veraltete ETag aus derselben Sekunde an (159 von 159 Kollisionen, gleiche und andere Größe), nachher wurden 158 von 158 abgelehnt und die Datei behielt den fremden Inhalt; legitime Updates mit mindestens 1,1 s Abstand liefen 80 von 80 durch.**

## Performance

- Dauer: ca. 1 h 25 min (07:00 bis 08:25 UTC), davon rund 35 min Live-Messung und 25 min Gates
- Tasks: 3 von 3
- Commits: 4 (fix, docs A, docs B R-07, docs C Protokolle) plus dieser SUMMARY-Commit

## Was gemessen wurde

| Lauf | Weg | gleiche Sekunde, gleiche Größe (angenommen/Kollisionen) | andere Größe | abstand-2s abgelehnt | legitim-1s angenommen | legitim-schnell abgelehnt |
|------|-----|------|------|------|------|------|
| NC34 vorher | text | 20/20 | 19/19 | 20/20 | 20/20 | 0/20 |
| NC34 vorher | anhang | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 |
| NC35 vorher (Worktree c51c8722) | text | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 |
| NC35 vorher | anhang | 20/20 | 20/20 | 20/20 | 20/20 | 0/20 |
| NC34 nachher | text | 0/20 | 0/20 | 20/20 | 20/20 | 20/20 |
| NC34 nachher | anhang | 0/19 | 0/20 | 20/20 | 20/20 | 20/20 |
| NC35 nachher | text | 0/19 | 0/20 | 20/20 | 20/20 | 20/20 |
| NC35 nachher | anhang | 0/20 | 0/20 | 20/20 | 20/20 | 20/20 |

Signaltabelle (je Instanz): getetag, getlastmodified, oc:fileid, nc:upload_time, nc:creation_time, oc:checksums (fehlt) und die Versionsliste unterscheiden 0 Kollisionen; getcontentlength und oc:size nur die mit anderer Größe. Positivkontrolle des Programms `kontrolle=erkannt`, READK-01 live `text=3 content=0`.

## Task Commits

1. Task 1: Fehlfall live nachgestellt (kein Commit laut Plan, Protokoll in Commit C)
2. Task 2: `7b3ed19b` fix(41-03): refuse a stale ETag from the same second in files_update
3. Task 3: `24e7ca8c` docs(41-03): measured same-second ETag limit after the mitigation; `a02cee2c` docs(41-03): wrap long source lines in changelog and hardening (R-07, nur Umbrüche, zusammengefasster Text gleich); `cbd28975` docs(41-03): same-second ETag measurement, decision and gates

## Ehrliche Restgrenze (steht so in der Doku)

- Ein Update, das erst in einer späteren Sekunde ankommt, mit einem ETag, das in derselben Sekunde gelesen wurde wie ein zweiter Schreibvorgang, geht weiter durch. Nextcloud liefert dafür kein Merkmal; eine Lösung bräuchte eine Bindung an den gelesenen Inhalt (sichtbare ETag-Form, nach 41-RULES G ausgeschlossen) oder Zustand im Server.
- Ein Update unmittelbar nach dem eigenen Schreiben in derselben Sekunde wird abgelehnt (80 von 80); eine Sekunde später mit neu gelesenem ETag geht es durch. Die Ablehnung ist vorübergehend.
- Ein Proxy, der Date mit einer anderen Uhr setzt, verschiebt das Fenster (im Protokoll als RESTGRENZE).

## Deviations from Plan

1. **[eigener Fehler] RAM-Gate beim ersten Start übergangen.** Docker Desktop lief nicht und wurde gestartet; der erste NC34-Start lief im selben Befehl wie die RAM-Messung (4187320 KiB, 7 MiB unter der Schwelle). Bemerkt, Stapel sofort gestoppt, Rettungsweg bei leerem Docker, Messung 5381288 KiB, dann neu gestartet. Protokolliert.
2. **[Rule 3] Bestehende Update-Tests brauchten einen Date-Header.** Die gemockten Stat-Antworten in test_files_upload.py hatten keinen Date-Header (jeder echte Server sendet einen). 14 Aufrufstellen tragen jetzt `SERVER_CLOCK` (5 s nach getlastmodified); keine Erwartung geändert, keine Prüfung gelockert. Je Funktion eine TESTANPASSUNG-Zeile. Das ist keine Zusatzanfrage, sondern eine neue Pflichteingabe der Prüfung; der Plan sah nur den Fall der Zusatzanfrage vor.
3. **[Rule 1] Echo-Wächter.** Der erste Entwurf nannte den Pfad in der Fehlermeldung für fehlende Zeiten; tests/unit/test_echo_rule_guard.py meldete das. Lösung in files.py (Meldung ohne Pfad), der Wächter blieb unverändert.
4. **Messprogramm:** Notiz-Löschung über die Notes-API antwortete 405, die Notiz wurde per WebDAV gelöscht und aus dem Papierkorb entfernt (Rest 0 auf beiden Instanzen); die Zählung `kollisionen` bei legitim-schnell war im NC34-Nachher-Lauf ein Artefakt (abgelehnter zweiter Aufruf sendet keinen PUT), danach korrigiert; maßgeblich ist `abgelehnt`.
5. **R-07:** zusätzlich docs/hardening.de.md:109 umbrochen (dieselbe ungebrochene Langzeile wie EN/FR, in R-07 von 40-01 nicht gelistet).
6. **Kein Bootstrap:** Die Messung läuft wie 40-04 inprocess gegen Nextcloud mit dem App-Passwort des Testkontos; die ExApp-Kette war nicht nötig und blieb unberührt (die Freigabe zum frischen NC34-Bootstrap wurde nicht genutzt). NC35 lief nur mit nc35-nc und nc35-caddy.
7. **Versehentlicher Aufruf:** In einem Protokoll-Befehl stand ein leerer `uv run python -` (laut Hausregel verboten); er hing ohne Wirkung und wurde beendet, nichts geschrieben.

## Nebenpunkt

`NEBENPUNKT audit-grund=nicht-mitgeloest`: keine der zwölf eingefrorenen Konstanten passt; ein dreizehnter Grund ist laut errors.py eine Review-Entscheidung.

## Gates

pytest unit+contract 10012 passed, 35 skipped; Budget 28/35 Werkzeuge, 19550/26372 Bytes, files_update 1386; ruff, ruff format (464 Dateien), pyright latest, vulture je 0; Gesamtlauf 10012 + 35 = 10047 gesammelt; Warnungen nur die zwei bekannten. tools/list mit allen und ohne Schalter SHA-gleich zum Planstart.

## Threat Flags

Keine neue Angriffsfläche. Die Ablehnung nutzt `_update_conflict` (Test 6: gleiche Meldung für gleiche Sekunde, veraltet, gelöscht, versteckt). Die neue ToolError für fehlende Zeiten kommt erst nach Sichtbarkeits- und ETag-Prüfung und nennt keinen Pfad.

## Known Stubs

Keine.

## Übergabe an die Hauptsitzung

- Nichts gepusht. Lokaler main trägt 7b3ed19b, 24e7ca8c, a02cee2c, cbd28975 und diesen SUMMARY-Commit über origin/main c51c8722.
- STATE/ROADMAP/REQUIREMENTS nicht angefasst (41-RULES B); ETAG-01 bitte durch die Hauptsitzung abhaken.
- README-Dateien enthalten keine Sekunden-Aussage (0 Treffer), daher kein befund-phase42.
- Docker: keine eigene Instanz läuft; Docker Desktop selbst läuft noch.

## Self-Check: PASSED

---
phase: 41-melder-themen-und-kleine-befunde
plan: 05
subsystem: files-attachments
tags: [attachments, ssrf, config, issues-88-89]
status: halt
halt: budget-files_update (auch files_upload), Owner-Frage offen
requires: [41-04]
provides: [ATTH-01 Kern (Variable), ATTH-02]
affects: [files_upload, files_update, config]
key-files:
  created:
    - tests/unit/test_attachment_hosts.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-anhang-hosts.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-host_matrix.py.txt
  modified:
    - src/mcp_connector/config.py
    - src/mcp_connector/tools/files.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-ablauf.txt
decisions:
  - "Höchstzahl 20 Einträge, ein ungültiger Eintrag verwirft den ganzen Wert (owner=2026-12-16)"
  - "Eingebaute Azure-Hosts nur als exakte Namen, keine Suffixregel für blob.core.windows.net"
completed: 2026-12-16
---

# Phase 41 Plan 05: Anhang-Hosts und docx-Rest, Zwischenstand (Halt in Task 1, Schritt 7)

eastus2/eastus3 als exakte eingebaute Azure-Hosts plus eine fail-closed geprüfte, je Aufruf gelesene Zusatzliste `NC_MCP_ATTACHMENT_HOSTS`; die geplante Klarstellung der Beschreibungen von files_upload und files_update passt nicht ins Werkzeugbudget von 1400 Bytes, deshalb Halt mit Owner-Frage.

## Erledigt

| Schritt | Ergebnis | Commit |
|---|---|---|
| Eingangs-Gate | `GATE-EINGANG 41-05 attachment=0 betreff=0 summary=0 ancestor=0 kontrolle_v0100=128`, `PLAN 41-05 start main=4e9b252e` | (raw, mit SUMMARY) |
| Budget vorher | 28/35 Werkzeuge, 19550/26372 Bytes, files_upload 1377, files_update 1386 | |
| RED | 249 Fälle rot (Konfigurationsfunktionen fehlen, Hosts nicht eingebaut) | |
| GREEN Hosts (Test 1 bis 5) | 500 passed in den drei Moduldateien, 906 passed unit+contract-Auswahl | 56bb1d91 |
| Gegenprobe am Draht | `MATRIX gesamt feindlich=33 durchgelassen=0 netz_feindlich=0 erlaubt=7 angenommen=7`; Positivkontrolle `KONTROLLE matrix schwach=gemeldet durchgelassen=10` | |
| tools/list nach Fix | byte-gleich zum Planstart (SHA standard und alle unverändert) | |

ruff check, ruff format, pyright (latest) und vulture grün für die geänderten Dateien; Dash-Prüfung mit Positivkontrolle ohne Treffer; Pitfall 1 ohne Treffer.

## Halt: Beschreibungen passen nicht ins Budget (Owner-Frage)

Gemessen auf dem echten tools/list-JSON (Werkzeug mit allen Schaltern, Grenze `MAX_TOOL_BYTES = 1400`):

| Werkzeug | heute | mit Plan-Wortlaut | kürzeste Fassung | Spielraum |
|---|---|---|---|---|
| files_upload | 1377 | 1478 (Docstring-Satz plus `content_type` "Binary MIME type; not with file") | 1411 (" (only path and file; typed by it)") | 23 |
| files_update | 1386 | 1428 (" With file, send only path, etag and file.") | allein der Pflichtteil "only path, etag and file" kostet 24 Bytes | 14 |

Der Plan erlaubt nur, den neuen Satz zu kürzen; das reicht bei beiden Werkzeugen nicht. Nichts wurde gestrichen oder gelockert. Optionen für den Owner:

1. Bestehende Sätze gleichbedeutend kürzer fassen (keine Aussage streichen), z.B. files_update "Whether an older version is kept depends on the storage backend." knapper; Wortlaut vorher zeigen.
2. `MAX_TOOL_BYTES` anheben (Lockern eines Gates, nur mit ausdrücklichem Owner-Entscheid).
3. ATTH-03 nur über Fehlermeldungen lösen (die Ablehnung "content_type cannot be supplied with a ChatGPT attachment." gibt es schon) und die Beschreibungen unverändert lassen.

Nach dem Entscheid: Task 1 Schritte 7 bis 8 (Beschreibung, Test 6, `BUDGET 41-05 nachher`, `TOOLS nachher`, docs-Commit), dann Task 2 (Admin-Feld), Task 3 (docx-Rest, Live-Kette NC34/NC35), Task 4 (Bilder, Galerie). Task 2 bis 4 hängen nicht am Wortlaut, wurden aber wegen der Haltregel nicht begonnen.

## Abweichungen vom Plan

1. Test 6 (Beschreibungen am Draht) liegt noch nicht im Testmodul; er kommt mit dem docs-Commit nach dem Owner-Entscheid, damit der fix-Commit grün ist.
2. Regelverstoß durch mich, ohne Folgen im Repo: zweimal versehentlich ein Aufruf `uv run --no-sync python -` bzw. `python -c 1` (Tippfehler in einer Befehlskette). Der erste hing auf stdin und wurde gezielt beendet (eigener Prozessbaum PID 5968/17228/13604, keine fremden Prozesse angefasst); der zweite lief sofort leer durch. Keine Dateiänderung daraus.
3. Docker wurde nicht berührt (Halt vor Task 3); kein RUECKWEG-Tag, kein Bau.

## Für die Hauptsitzung

- Neue Requirement-IDs ATTH-01 bis ATTH-03 und TESTH-01 sind in REQUIREMENTS.md/ROADMAP.md nachzutragen (dieser Plan schreibt diese Dateien nicht; STATE/ROADMAP/REQUIREMENTS unberührt).
- Rückweg-Image `-vor4105` existiert noch nicht (erst vor dem ersten Bau in Task 3).
- PHASE42-Fundstellen noch nicht erhoben (Task 3 Schritt 8).
- /gsd:secure-phase 41 läuft durch die Hauptsitzung (T-41-22 bis T-41-33 neu); Pushes der Phase 41 sammelt die Hauptsitzung mit Owner-Freigabe.

## Self-Check: PASSED

- 56bb1d91 vorhanden, Autor street1983nk, ohne Trailer
- tests/unit/test_attachment_hosts.py, raw/41-05-anhang-hosts.txt, raw/41-05-host_matrix.py.txt vorhanden

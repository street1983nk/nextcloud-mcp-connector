---
phase: 42-release-0-10-1
plan: 07
subsystem: Volltest 0.10.1 auf Nextcloud 34 (installierte Kette, Live-Fälle, stdio, Admin-Bild)
tags: [rel-01, volltest, nc34, live, attachment-hosts, admin-bild]
status: checkpoint
requires:
  - phase: 42-06 (Version 0.10.1, TOOLS-Referenz f372b656/c012f0af)
provides:
  - raw/42-07-volltest-nc34.txt (Kette, Schalterfolge, Live-Fälle, stdio, Rückbau, Admin-Bild, Gates)
  - docs/screenshots/admin-settings-0.10.1.png und die drei README-Referenzen darauf
  - Textkopien aller eigenen Programme (raw/42-07-*.py.txt, raw/42-07-sw.sh.txt)
affects: [42-08, 42-09, 42-13]
tech-stack:
  added: []
  patterns:
    - "Bau aus git archive HEAD statt Arbeitsbaum; Code im Container per sha256 gegen den HEAD-Blob (LF-normiert)"
    - "Jeder Live-Fall mit Gegenprobe auf unabhängigem Weg (WebDAV, Notes-API, OCS, In-Memory-Client, Mock-Log)"
key-files:
  created:
    - docs/screenshots/admin-settings-0.10.1.png
    - .planning/phases/42-release-0-10-1/raw/42-07-volltest-nc34.txt
    - .planning/phases/42-release-0-10-1/raw/42-07-volltest_probe.py.txt
  modified:
    - README.md
    - README.de.md
    - README.fr.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "Owner-Checkpoint volltest-nc34 am Planende statt vor Task 2 (Auftrag der Hauptsitzung); die FREIGABE-Zeile schreibt erst die Owner-Antwort"
  - "Altes Bild docs/screenshots/admin-settings.png bleibt liegen (versionierter Name, Altlinks gültig); Löschen nur mit Owner-Entscheid"
  - "BEFUND 42-07-01 (LOW): Abruffehler der Anhangquelle meldet 'Could not reach Nextcloud'; nicht in 0.10.1 behoben, Owner-Entscheid"
requirements-completed: []
duration: ca. 50 min Arbeit plus ca. 25 min Gate-Läufe (18:15 bis 19:10)
completed: 2026-12-16
---

# Phase 42 Plan 07: Volltest 0.10.1 auf Nextcloud 34

0.10.1 aus sauberem HEAD (git archive) gebaut und über HaRP/OAuth auf NC 34.0.3 registriert; alle zehn Schalterstände gleich der Registry, alle Live-Fälle von 0.10.1 grün mit Gegenprobe, stdio 50/50 mit und 40/40 ohne Schalter, Admin-Formular neu aufgenommen (13 Felder, hell und dunkel ohne Überlauf), Instanz zurückgebaut und gestoppt. Owner-Abnahme volltest-nc34 offen.

## Ablauf

- Eingangs-Gate branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; main=ab1adfcf, 48 ungepusht.
- Docker-Gate: nichts lief, RAM 6173840 KiB (Schwelle 4194304); NC34 per compose up --wait.
- Rückweg 127.0.0.1:5000/mcp_connector:0.10.0-vor42 (sha256:09c2ae9cd6b2) lokal gepusht, 0.10.0-vor4105 unangetastet.
- BOOTSTRAP nr=1 aus git archive HEAD (Scratch-Kopie mit Daemon harp_docker_3708a), Image 0.10.1 sha256:a57341049c02; Code im Container gleich HEAD (10 Module); POST /mcp ohne Token 401.
- Schalterfolge, Live-Fälle, stdio, Rückbau, Admin-Bild, Gates; Commits fc323dfd (Bild, README) und 3753e207 (Protokoll, Textkopien).

## Volltest-Matrix

| Fall | Ergebnis | Gegenprobe |
|------|----------|------------|
| Schalterfolge: standard 28, files_update 29, attachment allein 28, beide 29, tasks_update 31, profile_fields_read 29, forms 30, ungültig 28 (Warnung im Log), alle 35, nach_aus 28 | Anzahl und Namen gleich Registry | frischer Interpreter je Zustand |
| Instructions-Satz Issue 84 | Zeichen 53 bis 360 (unter 512), standard und alle | In-Memory-Client, SHA gleich |
| files_update Anhang docx (eastus2) | ersetzt, Mock-GET 1 | WebDAV-SHA gleich Quelle, document.xml neu |
| files_update veralteter ETag | abgelehnt vor dem Abruf (Mock-GET 0) | WebDAV-SHA unverändert |
| text-Schlüssel files_read, files_read_as_markdown, notes_read | text ja, content nein | Inhalt gleich der per DAV/Notes-API angelegten Quelle |
| attachment_hosts exakt | angelegt, Mock-GET 1 | WebDAV-SHA gleich |
| attachment_hosts mit 1.2.3.0x4 | ganzer Wert verworfen, Mock-GET 0 | Log-Grund "looks like an IP address", Wert nicht im Log |
| attachment_hosts mit U+212A | ganzer Wert verworfen, Mock-GET 0 | Log-Grund "outside ASCII", Wert nicht im Log |
| attachment_hosts leer | abgelehnt, Mock-GET 0 | Datei fehlt |
| Hinweis Schreibrecht fehlt (bob, nur lesend geteilter Ordner) | "Ask the user to check the share permissions ..." | keine Datei bei alice und bob |
| Hinweis Pfad fehlt (files_read) | "List the parent folder first ..." (an das Modell) | Einordnung unter Abweichungen |
| stdio alle Schalter | exit=0, 50 OK | tools_list 35 gleich Registry |
| stdio ohne Schalter | exit=0, 40 OK | tools_list 28 gleich Registry |

## Admin-Bild

- docs/screenshots/admin-settings-0.10.1.png: Quelle admin-hell-1280, 963x2070, Abschnittsbild mit Sichtfenster auf Abschnittshöhe (kein full_page), Sprache en, Schalter im Werkszustand.
- 13 Felder je Modus und Breite (360/768/1280, hell und dunkel), kein Überlauf; Positivkontrollen (gepflanzter Überlauf 4131/360, gepflanztes 14. Feld) gemeldet; Abschnittstext nennt "thirteen fields".
- Kein firstrunwizard-Dialog vorhanden (Entfernen nur im DOM vorbereitet, nicht nötig).
- README EN/DE/FR je eine Zeile umgestellt, CRLF erhalten; altes Bild bleibt.

## Gates

- unit/contract 10232 passed, 35 skipped; Gesamtlauf 10232/35, 10267 gesammelt.
- Budget 28/35 Werkzeuge, 19571/26394 Bytes, größtes files_upload 1398; TOOLS standard f372b656..., alle c012f0af... gleich der Referenz aus 42-06 (Kontrolle erkannt).
- ruff, format (467), pyright 0/0, vulture grün; Warnungen nur anyio CallSpec2.
- SCAN treffer=0 kontrolle=1; Dash 0; Umlaut-Audit 0 Fehler.

## Deviations from Plan

1. **[Auftrag] Reihenfolge des Owner-Checkpoints:** Task 1 (checkpoint:decision vor jeder Zustandsänderung) ist laut Auftrag der Hauptsitzung an das Planende gerückt (Docker für diese Sitzung reserviert). Die Zeile `FREIGABE volltest-nc34` schreibt erst die Owner-Antwort; die Task-1-Verify ist deshalb noch offen.
2. **[FREIGABE 42-07-adminbild] Bild und README außerhalb files_modified:** docs/screenshots/admin-settings-0.10.1.png und je eine Zeile in README.md, README.de.md, README.fr.md; das Edit-Werkzeug setzte LF, CRLF per Skript wiederhergestellt (numstat 1/1 je Datei).
3. **[Rule 3] Bootstrap-Versuch 0 abgebrochen:** ohne geladenes HP_SHARED_KEY scheiterte docker compose exec an der Interpolation; vor jedem Bau beendet, danach mit geladener Umgebung grün.
4. **[Rule 3, Harness] Wegwerf-CA ohne keyUsage:** Python 3.13 prüft X.509 strikt; zwei docx-Versuche verworfen, Ursache mit tls_probe.py im Container gemessen, CA neu, danach grün.
5. **[Harness] stdio-Versuch 1 Exit 1:** Zusatzliste "aufgaben" von alice (bekannt aus 39-06, dort vor Lauf A gesichert und entfernt). Vorbereitung nachgeholt, Lauf A und B grün, Liste danach wiederhergestellt (2 Objekte).
6. **Plan-Zeile `LIVE hinweis pfad-fehlt beginnt_mit_ask_the_user=ja` so nicht messbar:** ein echter 404 liefert bewusst den Modell-Hinweis "List the parent folder first ..." (kein Öffnen-Imperativ, außerhalb D-42-01). "Ask the user to check the path" entsteht nur bei leerer 207-Antwort (in 42-02 am Draht belegt). Live belegt ist stattdessen der Nutzer-Hinweis bei fehlendem Schreibrecht. Owner-Sicht erbeten.
7. **Rückbau in zwei Durchgängen:** der erste fand Kalenderobjekte und Karten nicht (Ursache nicht verfolgt), der zweite mit festem Pfad schon; Notizdateien aus dem Papierkorb und Kalender-Papierkorb (REPORT) geleert; alle Grundlinien danach gleich.
8. **Mock mit `docker run --rm`** statt `docker rm` (42-RULES D); ein `docker restart` auf den Mock entfernte ihn, er wurde neu gestartet.
9. **Namensauflösung** einmal per `python -c` im ExApp-Container geprüft (nicht Host-Python), danach per getent.
10. **DIFFBEWEIS:** zusätzlich zu files_modified 15 Textkopien der eigenen Programme (42-RULES B), Bild, drei README-Zeilen und diese SUMMARY.

## Befunde

- BEFUND 42-07-01 (LOW): ein TLS- oder Verbindungsfehler der Anhangquelle erreicht das Modell als "Could not reach Nextcloud. Hint: check the configured Nextcloud URL ..." (server/__init__.py fängt httpx.RequestError allgemein). Vorschlag 0.10.2: eigener ToolError in _staged_attachment. Owner-Entscheid.
- Hinweis: occ app_api:app:config:get zeigt U+212A als "K"; die App liest das echte Zeichen (Log-Grund "outside ASCII").

## Docker-Endzustand

- Laufend: nichts (docker ps leer). NC34-Stapel und nc_app_mcp_connector gestoppt, nichts entfernt.
- NC34: mcp_connector 0.10.1 [enabled], Image 127.0.0.1:5000/mcp_connector:0.10.1 (a57341049c02), Schalter aus, attachment_hosts und files_update_attachment nicht gesetzt, Admin-Sprache en, CA-Bündel im Container original.
- NC35: keine Registrierung (42-08 registriert mit --nc35; Falle 6: Containername vorher auf NC34 freigeben).
- Registry-Tags neu: 0.10.1, 0.10.0-vor42; 0.10.0-vor4105 unverändert.

## Für den Owner am Checkpoint volltest-nc34

- raw/42-07-volltest-nc34.txt lesen (WERKZEUGE-, LIVE-, STDIO-, BILD-Zeilen).
- Bild docs/screenshots/admin-settings-0.10.1.png ansehen (weitere Breiten hell und dunkel im Scratchpad p42/shots).
- Entscheiden: Abweichung 6 (Hinweis Pfad fehlt), BEFUND 42-07-01 (0.10.2 oder jetzt), altes Bild behalten oder löschen.
- Antwort als `FREIGABE volltest-nc34 antwort=<...>`.

## Threat-Register

- T-42-07-01 mitigate: SCAN aller Protokolldateien (treffer=0, Kontrolle 1), ETags gekürzt, Tokens widerrufen (REVOKE 200) und Tokendateien gelöscht.
- T-42-07-02 mitigate: Parser-Fix über echte Anhang-Abrufe gemessen (Mock-GET 0 bei Hex und Kelvin, 1 bei exakt).
- T-42-07-03 mitigate: Rückbauzeilen SCHALTER, ANHANGHOSTS, BASELINE gleich, CA-Bündel original.
- T-42-07-04 mitigate: Docker-Gate vorher, fremde Container nicht angefasst, Stapel gestoppt.

## Known Stubs

Keine.

## Self-Check: PASSED

Commits fc323dfd und 3753e207 vorhanden; raw/42-07-volltest-nc34.txt, raw/42-07-volltest_probe.py.txt und docs/screenshots/admin-settings-0.10.1.png vorhanden.

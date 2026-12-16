---
phase: 41-melder-themen-und-kleine-befunde
plan: 05
subsystem: files-attachments
tags: [attachments, ssrf, config, admin-form, issues-88-89, test-hygiene]
status: checkpoint
checkpoint: Task 4 Galerie-Abnahme des Owners offen (FREIGABE 41-05-adminfeld-abnahme, danach PLAN 41-05 abnahme-ende)
requires: [41-04]
provides: [ATTH-01, ATTH-02, ATTH-03, TESTH-01]
affects: [files_upload, files_update, config, exapp-admin-form, entry_exapp, info.xml, test_files_roundtrip]
tech-stack:
  added: []
  patterns: [fail-closed host allowlist read per tool call, one parser for admin value and deploy variable, honest rest count from the account]
key-files:
  created:
    - tests/unit/test_attachment_hosts.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-anhang-hosts.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-docx-rest.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-adminfeld.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-host_matrix.py.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-live_hosts.py.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-mock_server.py.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-05-shots.py.txt
  modified:
    - src/mcp_connector/config.py
    - src/mcp_connector/tools/files.py
    - src/mcp_connector/server/reg_files.py
    - src/mcp_connector/exapp/config_values.py
    - src/mcp_connector/exapp/admin_settings.py
    - src/mcp_connector/exapp/ui/strings.py
    - src/mcp_connector/entry_exapp.py
    - appinfo/info.xml
    - docs/oauth-setup.md
    - tests/integration/test_files_roundtrip.py
    - tests/unit/test_exapp_config_values.py
    - tests/unit/test_exapp_admin_settings.py
    - tests/unit/test_docs_admin_form_truth.py
    - tests/unit/test_exapp_entry.py
    - tests/unit/test_exapp_env_setup.py
decisions:
  - "Höchstzahl 20 Einträge, ein ungültiger Eintrag verwirft den ganzen Wert (owner=2026-12-16)"
  - "Eingebaute Azure-Hosts nur als exakte Namen (denmarkeast, eastus2, eastus3), keine Suffixregel für blob.core.windows.net"
  - "Beschreibungswortlaut files_upload/files_update vom Owner freigegeben (2026-12-16), gemessen 1398/1387 von 1400 Bytes"
  - "files_upload-Docstring einzeilig mit noqa E501 (Muster reg_context/reg_search), weil ein Zeilenumbruch als \\n 1 Byte mehr kostet"
completed: 2026-12-16
---

# Phase 41 Plan 05: Anhang-Hosts (Issues 88 und 89) und docx-Rest Summary

eastus2/eastus3 als exakte eingebaute Azure-Hosts, eine fail-closed geprüfte Liste exakter Zusatzhosts als Admin-Feld `attachment_hosts` und Deploy-Variable `NC_MCP_ATTACHMENT_HOSTS` (ein Parser, je Tool-Aufruf gelesen), klargestellte Beschreibungen von files_upload und files_update im 1400-Byte-Budget, und ein Rundlauftest, der seine Dateien aus dem Konto zählt statt aus seiner Liste; live auf NC34 und NC35 belegt. Offen ist nur die Galerie-Abnahme des neuen Admin-Felds (Task 4, Owner-Checkpoint).

## Commits

| Task | Commit | Inhalt |
|---|---|---|
| 1 | 56bb1d91 | eastus2/eastus3 eingebaut, `NC_MCP_ATTACHMENT_HOSTS` mit `parse_attachment_hosts`/`attachment_hosts()` (vor dem Halt) |
| 1 | b13412e3 | Halt-Protokoll Budget (vor dem Owner-Entscheid) |
| 1 | 76cff7c5 | Beschreibungen files_upload/files_update nach Owner-Wortlaut, Test 6 am Draht |
| 2 | a02f0c44 | Admin-Feld `attachment_hosts` (13. Feld), Weitergabe in entry_exapp, info.xml, docs/oauth-setup.md |
| 2 | 244bf626 | Leitsatz "thirteen fields" auf eine Zeile (Plan-verify sucht die Wortfolge zeilenweise) |
| 3 | a70ca9a3 | Rundlauftest: Lauf-Kennzeichen, ehrliche Zählung, docx registriert, Sekundenregel abgewartet |
| 3 | 39cf3bb9 | Live-Kette NC34/NC35, docx-Rest, Phase-42-Fundstellen, Gates, Freigabezeile Wortlaut |
| 4 | da5a00e1 | Adminfeld-Messung und Bildprogramm vor der Abnahme |

Alle als street1983nk, ohne Trailer, kein Push.

## Gemessen

- Budget nachher (scripts/check_tool_budget.py, Exit 0): 28/35 Werkzeuge, 19571/26394 Bytes, files_upload **1398**, files_update **1387** von 1400; erwartet 1398/1387, Abweichung 0. Gegenprobe im anderen Muster: Textersetzung im tools/list-JSON des Planstarts sagt dieselben Werte voraus. tools/list: nur files_upload und files_update geändert (`TOOLS nachher geaendert=files_upload,files_update gleich_rest=ja`).
- RED/GREEN: Hosts 249 rot, dann 500 grün; Beschreibung 2 rot gegen reg_files.py aus HEAD, dann 664 grün; Admin 39 rot, dann 734 grün; docx RED rest_ehrlich=1, GREEN rest=0 (10 passed).
- Matrix am Draht: 33 feindliche Fälle, durchgelassen 0, Netz 0; Positivkontrolle mit geschwächter Prüfung meldet 10 Durchlässe.
- Live NC34 (18 Fälle, 0 Abweichungen, 4 Mock-Abrufe): leer abgelehnt; eastus2 und eastus3 ohne Einstellung angelegt (sha gleich, je 1 Abruf am Mock unter genau diesem Host); gesetzt files_upload angelegt und files_update ersetzt; 8 feindliche Varianten (Unterdomäne, Suffix, Punkt am Ende, Port 8443, http, Teilstring vorn/hinten, Userinfo) abgelehnt ohne Abruf; `*.anhang.test` abgelehnt, Log nennt nur das Feld; geleert wieder abgelehnt; In-Process mit Variable angelegt, ohne Variable abgelehnt. Vor jedem Aufruf `AUFLOESUNG ... mock=ja`.
- Live NC35 (4 Fälle, 0 Abweichungen): leer, eastus2, gesetzt (files_upload), Rückbau.
- Gates: unit+contract 10182 passed/35 skipped, Budget, ruff, ruff format (466 Dateien), pyright latest 0 Fehler, vulture, Gesamtlauf 10182 passed/35 skipped von 10217 gesammelt; alle Exit 0. Keine neuen Warnungen.
- Adminfeld: 30 Messwerte, bei 320/360/480 px Feld 260/260, 300/300, 420/420, Abschnitt ohne Überlauf, Positivkontrolle ueberlauf=ja; 18 Vorher-Bilder SHA-gleich zu 41-04, 18 Nachher-Bilder, Galerie `C:/Users/Student/AppData/Local/Temp/p4105-shots/abnahme-41-05.html`.

## Abweichungen vom Plan

1. **[Owner-Entscheid] Wortlaut der Beschreibungen** nach der Halt-Frage vom Owner freigegeben (raw/41-freigaben.txt). files_update behält "by first bytes only": genau dieser Satzbau ergibt die freigegebenen 1387 Bytes (Kandidat der Halt-Messung); keine Aussage gestrichen.
2. **[Rule 3] files_upload-Docstring einzeilig mit `# noqa: E501`.** Mit dem von ruff erzwungenen Umbruch maß die Beschreibung 1399 statt 1398 (Umbruch wird `\n`). Einzeilig ist der freigegebene Text exakt; Muster gibt es in reg_context.py und reg_search.py.
3. **[Rule 1, vorbestehend] Rundlauftest und die Sekundenregel aus 41-03.** 7b3ed19b lehnt eine Änderung in der laufenden Serversekunde ab; zwei Tests schrieben zweimal binnen einer Sekunde und scheiterten im RED-Lauf mit ConflictError. 41-03 hatte den Integrationstest nicht live gefahren. Je ein `asyncio.sleep(1.1)` mit Begründung, keine Prüfung gelockert.
4. **Testharness-Ergänzung:** `NUMBER_WORDS` in test_docs_admin_form_truth.py um "fourteen" ergänzt, weil die Gegenprobe ein vierzehntes Feld anhängt und sonst mit KeyError statt rot endete.
5. **LOG ungültig: zwei Zeilen statt "genau einer".** Die Admin-Werte werden je Aus/Ein zweimal gelesen (Prozessstart und Enable-Hook seit Issue 33); jede Lesung schreibt eine WARNING mit Feld und Grund, keine zitiert den Wert.
6. **RAM-Gate einmal unterschritten:** der NC34-Neustart für den Endbau lief bei 4066436 KiB (Schwelle 4194304), gemessen im selben Befehl. Vor NC35 griff der Rettungsweg aus 38-RULES (drop_caches, danach 5101792 KiB).
7. **Registrierungen:** Für NC35 wurde die App auf NC34 unregistriert (gemeinsamer Containername), danach auf NC35 und für den Endbau auf NC34 wieder gebaut (BOOTSTRAP nr=1 NC34, nr=2 NC35, nr=3 NC34). NC35 hat jetzt keine mcp_connector-Registrierung; der nächste NC35-Lauf braucht `bootstrap_exapp.sh --nc35` (vorher fehlte dort schon der Container).
8. **Gate 7 erster Versuch mit `-o addopts=""`** scheiterte an doppelten Modulnamen (tests/unit und tests/integration); Harnessfehler, ohne Überschreiben grün.
9. **SCAN:** drei NC35-Werte für die Prüfung per sed aus .env.nc35 in Variablen gelesen (nicht ausgegeben) statt per `set -a`; Treffer 0. 20 Mock-Nutzdateien (Zufallstext) liegen noch im Scratchpad, ein `rm` darauf wurde von der Sicherheitsprüfung gestoppt.
10. **STATE/ROADMAP/REQUIREMENTS nicht geschrieben** (41-RULES B und Planhinweis: die Hauptsitzung pflegt sie).

## Requirement-Status (für REQUIREMENTS.md/ROADMAP.md durch die Hauptsitzung)

- **ATTH-01** (Admin-Liste exakter Hosts): umgesetzt und live belegt; Galerie-Abnahme des Felds offen.
- **ATTH-02** (eastus2/eastus3 eingebaut): erfüllt, live NC34 und NC35.
- **ATTH-03** (Beschreibung Anhang-Modus): erfüllt, Wortlaut freigegeben, 1398/1387 Bytes.
- **TESTH-01** (docx-Rest, ehrliche Zählung): erfüllt, Positivkontrolle gezählt=1.

## Rückweg und Endzustand

- Rückweg-Image `127.0.0.1:5000/mcp_connector:0.10.0-vor4105` (sha256:b80faf32bff1, nur lokale Registry).
- `EXAPP ende code=a70ca9a3 image_id=sha256:09c2ae9cd6b2 src_gleich_head=ja` auf NC34 (Daemon harp_docker_3708a), CA im Bündel 0, Schalter aus, Admin-Sprache en, Mock-Container entfernt, `docker ps` leer.

## Für die Hauptsitzung

- **Task 4 Checkpoint:** Galerie `C:/Users/Student/AppData/Local/Temp/p4105-shots/abnahme-41-05.html` mit dem Owner abnehmen; danach `FREIGABE 41-05-adminfeld-abnahme antwort=<wortlaut> datum=<datum>` in raw/41-freigaben.txt, `PLAN 41-05 abnahme-ende` in raw/41-ablauf.txt, Commit `docs(41-05): admin field shots and owner acceptance`. Für eine Abnahme am Bildschirm: NC34 mit compose up (HP_SHARED_KEY aus .env.exapp), danach `docker start nc_app_mcp_connector`; kein neuer Bau nötig.
- **Phase 42 (Release 0.10.1):** anpassen docs/client-setup.md:198-199 (Hostliste), docs/exapp-install.md:54 (Variablenzeile NC_MCP_ATTACHMENT_HOSTS), docs/hardening.md/.de/.fr und docs/threat-model.md (Admin-Liste, Restgrenze T-41-24); README DE/EN/FR: Werkzeugzahl stimmt, Anhang-Aussagen nennen weder Hostliste noch Anhang-Modus von files_upload (phase42); CHANGELOG DE/EN/FR offen; Instanz aus compose.test.yml (mögliche alte docx) nicht angefasst.
- /gsd:secure-phase 41 läuft durch die Hauptsitzung (T-41-22 bis T-41-33 neu); Pushes der Phase 41 sammelt die Hauptsitzung mit Owner-Freigabe.

## Threat Flags

Keine Fläche außerhalb des Threat-Registers. T-41-24 (Admin trägt bewusst einen internen DNS-Namen ein) bleibt accept und ist als Doku-Fundstelle für Phase 42 notiert.

## Self-Check: PASSED

- Commits 56bb1d91, b13412e3, 76cff7c5, a02f0c44, 244bf626, a70ca9a3, 39cf3bb9, da5a00e1 vorhanden, Autor street1983nk, ohne Trailer.
- Verify-Blöcke Task 1, 2 und 3 des Plans Exit 0; Task 4 verify wartet nur auf FREIGABE und abnahme-ende.

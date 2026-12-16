---
phase: 41-melder-themen-und-kleine-befunde
plan: 04
status: complete
subsystem: deps (SDK-Auth des statischen Bearers), exapp/ui/strings (Admin-Formular)
tags: [fix-02, fix-03, validate_token_resource, mcp-sdk-3.0, declarative-settings, playwright, nc34]
requires:
  - phase: 41-03 (derselbe Arbeitsbaum auf main, seriell)
provides:
  - build_auth setzt validate_token_resource=False ausdrücklich, mit Begründung; keine MCPDeprecationWarning mehr, ohne Warnfilter
  - Test über den echten SDK-HTTP-Stack (gültiges Token 200, falsches/fehlendes 401, Passthrough ohne AuthSettings)
  - Beschreibung des Feldes "Public address of this connector" bricht bis 320 px um (zwei wörtliche Adressteile), Platzhalter unverändert
  - Messprotokoll vorher/nachher (30 + 30 Messpunkte) und 36 Abschnittsbilder
affects: [42 (Volltest, CHANGELOG), secure-phase 41 (T-41-17 bis T-41-21)]
tech-stack:
  added: []
  patterns:
    - "Überlauf eines inline-block messen: am ersten Blockkasten darum (div.declarative-form-field), nicht am mitwachsenden Element selbst"
    - "Auth-Verhalten belegen über MCPServer.streamable_http_app plus starlette TestClient (mit Lifespan), Host mit Port wegen DNS-Rebinding-Schutz"
key-files:
  created:
    - tests/unit/test_deps_auth_settings.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-04-deprecation.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-04-adressfeld.txt
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-04-shots.py.txt
  modified:
    - src/mcp_connector/deps.py
    - src/mcp_connector/exapp/ui/strings.py
    - tests/unit/test_exapp_admin_settings.py
    - .planning/phases/41-melder-themen-und-kleine-befunde/raw/41-ablauf.txt
key-decisions:
  - "FIX-03: validate_token_resource=False, weil der statische Bearer kein RFC-8707-Resource trägt und StaticBearerVerifier selbst prüft; True würde jedes Token ablehnen, None verhält sich heute schon wie False"
  - "FIX-02: Beispieladresse in der Beschreibung in Nextcloud-Adresse und App-Pfad geteilt, beide aus ADMIN_PUBLIC_URL_EXAMPLE abgeleitet; kein CSS, keine unsichtbaren Zeichen"
metrics:
  duration: "ca. 2 h 10 min"
  completed: 2026-12-16
  tasks_done: "3 von 3"
---

# Phase 41 Plan 04: FIX-03 Deprecation und FIX-02 Adressfeld, Summary

FIX-03: `build_auth` setzt `validate_token_resource=False` ausdrücklich. Damit ist die MCPDeprecationWarning an der Ursache behoben (vorher 1, nachher 0 im Gesamtlauf mit `-W always`), und der statische Modus bricht nicht still, wenn SDK 3.0 `True` zum Standard macht. FIX-02: die Beschreibung des Adressfelds nennt die Beispieladresse jetzt in zwei umbrechbaren, wörtlichen Teilen. Auf NC34 liegt die Beschreibung bei 320, 360 und 480 px in DE, EN und FR, hell und dunkel, innerhalb des Inhaltsbereichs (vorher 347/300 bei 360 px).

**Status: complete.** Owner-Abnahme FIX-02 am 16.12.2026 erteilt, Wortlaut "Abgenommen", nach Durchsicht der 18 + 18 Abschnittsbilder und der Sprachbelege (raw/41-freigaben.txt). Teil der Vorlage war der Hinweis, dass die Texte des Abschnitts absichtlich nur englisch sind (strings.py Zeile 8 "v1 ships English only", kein Übersetzungskatalog, in 39-08 genauso); die umgebende Nextcloud-Oberfläche war je Lauf übersetzt (SPRACHBELEG in raw/41-04-adressfeld.txt).

## Erledigte Tasks

| Task | Name | Commit | Dateien |
| ---- | ---- | ------ | ------- |
| 1 | FIX-03 Deprecation an der Ursache beheben | 3dab3507 | src/mcp_connector/deps.py, tests/unit/test_deps_auth_settings.py |
| 2 | FIX-02 Adressfeld umbruchfähig, Playwright vorher/nachher | 32aeac67 | src/mcp_connector/exapp/ui/strings.py, tests/unit/test_exapp_admin_settings.py |
| 3 | Owner-Abnahme FIX-02 | a43b6f3c, baa52f32, 8c4ca46b, docs-Abschluss | raw/41-freigaben.txt (FREIGABE fix02-abnahme antwort=Abgenommen datum=2026-12-16) |

Protokolle und Messprogramm: Commit `docs(41-04)` (siehe unten).

## FIX-03 im Detail

- Ursache: `mcp/server/auth/settings.py:61` (mcp 2.3.0) warnt, wenn `resource_server_url` gesetzt und `validate_token_resource` None ist; Auslöser `src/mcp_connector/deps.py:247`.
- `server.py:1199-1204` gibt `resource_server_url` nur bei wahrem Wert an den `BearerAuthBackend`; `bearer_auth.py:74-88` vergleicht dann `AccessToken.resource`, das der statische Verifier nicht setzt. Daraus folgt `False`, mit Kommentar im Code.
- RED: 2 Tests schlugen fehl (keine Warnung, Wert False); die drei Verhaltenstests waren mit dem alten Code schon grün und belegen damit den Ausgangszustand. GREEN: 5 von 5 grün.
- Gegenprobe gegen Unterdrückung: kein Warnfilter in pyproject.toml oder conftest (grep 0, Positivkontrolle 1).
- anyio-CallSpec2 bleibt unverändert (vorher 1, nachher 1). Zwei ResourceWarnings (sqlite, nur mit `-W always` sichtbar) sind fremd und unverändert.

## FIX-02 im Detail

- Neuer Text: "... including the app path: the address of your Nextcloud, for example https://cloud.example.com, followed by /exapps/mcp_connector. Leave it empty ..." Das längste Wort hat jetzt 26 Zeichen, vorher 47.
- `ADMIN_PUBLIC_URL_EXAMPLE` ist unverändert (Platzhalter, Verbindungsseite). Die Teile werden daraus abgeleitet (`removesuffix`).
- Neuer Test `test_the_public_url_description_wraps_on_narrow_screens` liest vom Draht: kein Wort länger als 30 Zeichen, keine Zeichen U+200B, U+00AD oder U+2060. Dazu die Gegenprobe mit dem alten Text. Der Bestandstest prüft jetzt beide Teile und die ganze Adresse im Platzhalter.
- Messung (raw/41-04-adressfeld.txt): vorher Überlauf bei 320 (347/260) und 360 (347/300), Abschnitt 377. Nachher bei 320, 360 und 480 Beschreibung gleich clientWidth, auch der Abschnitt 320/320 und 360/360. Positivkontrolle `ueberlauf=ja`.
- Bilder: 18 vorher und 18 nachher in `C:/Users/Student/AppData/Local/Temp/p41-shots` (`<phase>-<de|en|fr>-<hell|dunkel>-<360|768|1280>.png`), nicht im Repo, bis zum Phasenende aufbewahren.
- DE/EN/FR: das Formular ist bewusst nur englisch, die Sprachen betreffen die umgebende Nextcloud-Oberfläche. READMEs und Doku zitieren die Beschreibung nicht, `test_docs_admin_form_truth` ist grün.

## Gates (41-RULES C, alle exit=0)

- pytest unit+contract: 10019 passed, 35 skipped
- Budget: 28 Werkzeuge im Standard (19550 Bytes), 35 mit allen Schaltern (26372 Bytes), files_update 1386 Bytes
- ruff check, ruff format (465 Dateien), pyright latest (0/0), vulture: grün
- Gesamtlauf: 10019 passed, 35 skipped, 10054 gesammelt; validate_token_resource=0
- `WARNUNGEN 41-04 neu=0 art=nur-anyio-callspec2`, `DIFFBEWEIS 41-04 fremd=0`

## Abweichungen vom Plan

1. **[Rule 3, blockierend] Bootstrap über den zweiten Daemon.** `scripts/bootstrap_exapp.sh` scheiterte mit 401 beim Image-Pull, weil der Daemon `harp_proxy_docker` noch den alten HP_SHARED_KEY hält (Falle 1, schon in 37-08 so). Dieser Daemon trägt `findling_backend` einer fremden Sitzung, er bleibt deshalb unberührt. Gebaut wurde mit einer Scratchpad-Kopie mit genau zwei geänderten Zeilen (`DAEMON_NAME=harp_docker_3708a`, `cd` auf die Repo-Wurzel). Das Repo-Skript ist unverändert. Vor jedem Bau `occ app_api:app:unregister mcp_connector --force`, weil der Bootstrap eine registrierte App sonst überspringt (Falle 5).
2. **[Rule 1] Messziel im Bildprogramm korrigiert.** Der erste Vorher-Lauf maß `span.hint`. Das ist ein mitwachsender inline-block, darum zeigte er immer scroll gleich client. Die Sondierung (`p41/probe.py`) zeigte die Kette span 339/339, Feld-div 347/300, Abschnitt 377/360. Gemessen wird jetzt der erste Blockkasten, und der Vorher-Lauf wurde vollständig wiederholt. Diese Werte stimmen mit 39-08 überein.
3. **Instanz gestoppt statt laufend.** Der Plan lässt NC34 für den Checkpoint laufen, der Auftrag der Hauptsitzung verlangt den Abbau. NC34 ist gestoppt (`compose stop`, `docker stop nc_app_mcp_connector`, kein down, kein rm). Für die Abnahme: `set -a && . ./.env.exapp && set +a && NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait`, danach `docker start nc_app_mcp_connector`. Ein neuer Bau ist nicht nötig.
4. **Gates vor der Abnahme gelaufen** (Task 3 sieht sie danach vor). Verlangt der Owner eine Textänderung, müssen sie erneut laufen.
5. **BUDGET vorher nicht gemessen** (Versäumnis am Planstart). Ersatzbeleg: es gibt keine Änderung an Werkzeugen oder Schemas, und das Budget am Ende entspricht der Erwartung.
6. **Commits ohne Trailer** nach Hausregel 41-RULES B, entgegen der Harness-Vorgabe.
7. tests/unit/test_connections_page.py brauchte keine Änderung (steht in files_modified), weil SETUP_PUBLIC_URL_HINT die ganze Beispieladresse behält.

## Rückweg und Endzustand

- Rückweg ist allein das lokale Registry-Image `127.0.0.1:5000/mcp_connector:0.10.0-vor41` (image_id sha256:5ffdc7a3647f, nur lokale Test-Registry).
- Registriert ist die ExApp aus HEAD nach Task 2 (`EXAPP ende code=32aeac67... image_id=sha256:b80faf32bff1 src_gleich_head=ja`), Daemon harp_docker_3708a.
- `ADMIN-SPRACHE ende=en`, `SCHALTER ende alle=aus` (optionale Schalter auf Standard, keiner von Hand gesetzt), `DOCKER ende eigene=0`.
- SCAN der Protokolle gegen Env-Werte: 0 Treffer, die Positivkontrolle greift.

## Abnahme und Übergabe

1. Abnahme erteilt am 16.12.2026 ("Abgenommen") über die Bildergalerie der Hauptsitzung; Rückfrage zu englischen Abschnittstexten vorab geklärt und belegt (BEFUND texte=englisch-absichtlich, SPRACHBELEG, Umgebungsbilder umgebung-<de|fr|en>-hell-1280.png). Der Platzhalter ist per Test am Draht belegt.
2. `FREIGABE fix02-abnahme antwort=Abgenommen datum=2026-12-16` und `PLAN 41-04 ende` sind eingetragen; Admin-Sprache en, NC34 gestoppt, `docker ps` leer. Keine Textänderung verlangt, daher kein weiterer Bau; die EXAPP-ende-Zeile gilt unverändert.
3. CHANGELOG: FIX-02 und FIX-03 stehen nicht im Unreleased-Abschnitt (die Datei liegt nicht in files_modified), das gehört zu Phase 42.
4. "/gsd:secure-phase 41 läuft durch die Hauptsitzung; Pushes der Phase 41 sammelt die Hauptsitzung mit Owner-Freigabe."

## Threat Flags

Keine neue Angriffsfläche. T-41-17 bis T-41-21 sind wie im Plan abgedeckt; T-41-20 dadurch, dass Zugangsdaten nur über die Umgebung laufen und die Textkopie keine Werte enthält.

## Self-Check: PASSED

---
phase: 36-kontakt-anlegen
plan: 07
subsystem: contacts
tags: [contacts_create, livetest, kanarie, abnahme, ci, impersonation]
requires: [36-06]
provides:
  - tests/integration/test_contacts_create_live.py
  - Schreibart contact der Kanarienwelt
affects: [36-08, 39]
tech-stack:
  added: []
  patterns: [Livetest mit eigenen Konten und BASELINE vorher und nachher, Gegenprobe über Tabelle cards und Rohlesen statt contacts_search, Harness-Karte von Hand statt vobject, Unit-Tests für Harness-Logik unter tests/unit]
key-files:
  created:
    - tests/integration/test_contacts_create_live.py
    - tests/unit/test_canary_world_contact.py
  modified:
    - tests/integration/canary_world.py
    - tests/integration/test_canary.py
    - tests/integration/test_canary_world.py
    - tests/integration/test_profile_fields_live.py
    - scripts/acceptance_all_tools.py
    - .github/workflows/ci.yml
    - .planning/phases/36-kontakt-anlegen/raw/36-01-gates.txt
decisions:
  - "Der Livetest legt fünf eigene Konten p36live<stamp>{a,b,s,n,o} an und löscht sie wieder; die Testkonten der Env-Datei werden nur gelesen (BASELINE), nie beschrieben"
  - "Zugangsart apppw nutzt ein App-Passwort aus occ user:auth-tokens:add des Laufkontos; appapi nutzt APP_SECRET mit mode=appapi"
  - "Unit-Tests der Schreibart contact liegen in tests/unit/test_canary_world_contact.py, weil die gemeinsame conftest jeden Test unter tests/integration ohne NC_MCP_URL überspringt"
  - "test_profile_fields_live.py auf 28 nach ENTSCHEID gate-27 (Ausdehnung, Owner-Bestätigung offen); ci.yml-grep und Pin in test_live_requirement.py bleiben auf 27/28 und sind gemeldet"
metrics:
  duration: "ca. 80 min"
  completed: 2026-11-27
---

# Phase 36 Plan 07: Livebeweis contacts_create als Testcode Summary

Der Livebeweis für `contacts_create` steht als wiederholbarer Testcode: ein Livetest mit allen 15 Fällen in beiden Zugangsarten (appapi und App-Passwort), die Kanarie erwartet 31 Werkzeuge und legt einen Kontakt an, den `contacts_search` finden muss und das Aufräumen mit 404 nachliest, das Abnahmeskript ruft `contacts_create` und danach `contacts_search`, und beide Live-Jobs der CI haben einen Schritt. Nichts davon lief gegen eine Nextcloud (kein Docker); ohne Live-Umgebung überspringt sich alles.

## Commits

| Schritt | Commit | Inhalt |
|---------|--------|--------|
| Task 1 | ca48a8a1 | `test(36-07): live proof of contacts_create under impersonation`: tests/integration/test_contacts_create_live.py (neu) |
| Task 2 | cca9992f | `test(36-07): canary, acceptance and ci cover contacts_create`: canary_world.py, test_canary.py, test_canary_world.py, tests/unit/test_canary_world_contact.py (neu), acceptance_all_tools.py, ci.yml, test_profile_fields_live.py, raw/36-01-gates.txt |

## Livetest tests/integration/test_contacts_create_live.py

Aufbau nach test_tasks_live.py: Kopfdocstring mit Frage, Zeilenformat, Fällen, Konten, Aufrufen; Hook speichert nur Methode, Pfad unterhalb des Adressbuch-Homes und Status; jede Zeile zuerst, Assert danach; Marker `integration`, ohne Umgebung `skip_or_fail` (mit `NC_MCP_REQUIRE_LIVE=1` rot).

Konten des Laufs (alle `p36live<stamp><rolle>`, per `occ user:add`, App-Passwort per `occ user:auth-tokens:add`, am Ende `occ user:delete`):

| Rolle | Bücher | Zweck |
|-------|--------|-------|
| a | `contacts` (occ), `p36live-<stamp>-a-privat` (MKCOL mit Anzeigenamen); sieht `-ro` (lesend) und `-rw` (schreibend) von b | Standardziel, Gegenproben, geteilte Fälle |
| b | `p36live-<stamp>-ro`, `p36live-<stamp>-rw` (MKCOL mit Anzeigenamen), geteilt an a (ro, rw) und n (rw) | Eigentümer geteilter Bücher, zwei-konten |
| s | nur `contacts` (occ), selbst an b geteilt (lesend) | selbst-geteilt |
| n | kein eigenes Buch, sieht `-rw` | geteilt-schreibend-ohne-nennung |
| o | keins, nicht angemeldet | ohne-buch |

Zeilenformat: `KONTAKT <fall> nc=<version> art=<appapi|apppw> status=<METHOD:status,...> ergebnis=<ok|befund> | rolle=<r>; <marken>`. Marken sind ja/nein, Zahlen und Rollen; kein Passwort, kein Kontaktwert, keine URI eines geteilten Buchs. Dazu `LAUF`, `VERSION`, `SETUP ...`, `BASELINE nc<v> konto=<id> addressbooks=<n> cards=<n> shares=<n> phase=vorher|nachher [gleich=ja]`, `RUECKBAU ...` und `AUFRAEUMEN karten=<n> freigaben=<n> konten=5 rest=0`.

Erwartete Zeilen je Fall (jeweils für `art=appapi` und `art=apppw`):

| Fall | erwartet |
|------|----------|
| `anlegen-eigen` | genau ein PUT 201 auf `/contacts/<uid>.vcf`; created und confirmed true; addressbook = Anzeigename (ohne Anzeigenamen die URI); Antwort gleich gesendet; cards in contacts +1; Rohlesen (App-Passwort von a, Accept vCard 4.0, eigener Zeilenleser) FN, EMAIL, TEL, ORG (eine Komponente), UID gleich, inklusive Umlaute, ß, `;`, `,`, `\`; Zeile in cards vorhanden |
| `suche-findet` | `contacts_search` mit `p36live-<stamp>-<art>` liefert genau die UID aus anlegen-eigen mit gleichem full_name; kein PUT |
| `zweites-put` | Harness-PUT gleiche Adresse mit If-None-Match `*`: 412; ETag und sha256(carddata) aus cards gleich; Rohlesen gleich |
| `uid-belegt` | Harness-PUT neue Adresse, gleiche UID: 409 (400 erlaubt, A3); neue Adresse 404; genau eine Zeile mit der UID; erste Karte unverändert |
| `system-genannt` | addressbook = `z-server-generated--system`: guard_tripped, null Requests; Anzeigename des System-Buchs (falls vorhanden): guard_tripped; kein PUT; cards des System-Buchs gleich |
| `system-direkt` | Harness-PUT ins System-Buch von a: kein 2xx (36-02: 404); null Zeilen mit der UID; cards System gleich (nicht sichtbar: Zeile mit "entfaellt") |
| `geteilt-lesend-genannt` | addressbook = `p36live-<stamp>-ro`: guard_tripped vor dem PUT; cards ro gleich; Meldung ohne Konto-Id von b und ohne `_shared_by_` |
| `geteilt-lesend-direkt` | Harness-PUT in die Freigabe: 404; null Zeilen mit der UID; cards ro gleich |
| `geteilt-schreibend-ohne-nennung` | a ohne Nennung: PUT 201 in `/contacts/`; n ohne Nennung: Ablehnung "shared address book is only written to when it is named" (oder, falls die Instanz n inzwischen ein eigenes Buch gab, Karte dort und Marke); kein PUT mit `_shared_by_`; cards rw gleich |
| `geteilt-schreibend-genannt` | addressbook = `p36live-<stamp>-rw`: ein PUT 201; Antwort addressbook = Anzeigename, ohne Konto-Id und URI; cards rw +1; Rohlesen beim Eigentümer b mit gleichem FN |
| `selbst-geteilt` | s ohne Nennung: guard_tripped, "shared with others", kein PUT, cards gleich; mit `addressbook=contacts`: ein PUT 201, cards +1 |
| `zwei-konten` | b nennt das private Buch von a: "no address book called", kein PUT; Harness-PUT mit dem Zugang von b auf `a/contacts/<uid>.vcf`: 403 oder 404; Rohlesen 404, null Zeilen, cards von a gleich |
| `ohne-buch` | o: ToolError mit dem Ausweg `carddav._NO_ADDRESSBOOK[1]` im Hinweis; kein PUT; BASELINE von o als Marke |
| `eingabe-abgelehnt` | Zeilenumbruch (`chr(0x0A)`) im Namen: guard_tripped, null Requests, cards gleich |
| `audit` | das registrierte Werkzeug über `graceful` mit echtem AuditStore (tmp, sqlite3 selbst gelesen): Zeile 1 tool contacts_create, outcome ok, params `["addressbook"]`; Zeile 2 (Zeilenumbruch) rejected, guard_tripped, params `[]`; keiner der Werte (Name, Mail, Telefon, Organisation, UID) in irgendeiner Spalte |
| `fremdname` (Zusatz) | keine Antwort und keine Meldung des Laufs trägt die Konto-Id von b oder `_shared_by_` |

"Nichts geschrieben" wird nie über contacts_search allein geprüft (R9): Zeilen in `cards` je Buch und je UID, ETag plus sha256 von `carddata` per PHP im Container, Rohlesen mit dem App-Passwort des Eigentümers und eigener Zeilenleser. Die Direkt-PUTs bauen ihre Karte von Hand (`harness_card`), nie mit vobject oder `carddav.build_vcard`, und senden sie mit dem Zugang der Zugangsart unter Test (`creds.auth()`), nie über eine Schreibfunktion des Produkts.

Ohne Live-Umgebung: `pytest tests/integration/test_contacts_create_live.py -p no:xdist -q -o addopts="" --import-mode=importlib -rs` ergab 31 skipped (15 Fälle mal 2 plus fremdname), 0 failed. Alle 15 Fallnamen per Grep vorhanden; `mode="appapi"` steht im Docstring, im Code als `MODE_APPAPI`.

## Kanarie, Kanarienwelt, Abnahme

- tests/integration/test_canary.py: `EXPECTED_TOOLS = 31` (Kommentar: 28 Standard, contacts_create seit Phase 36, plus drei Aufgabenschalter; files_update und profile_fields_browse aus); Docstring `n == 31: the 28`; `WRITE_KINDS["contacts_create"] = "contact"`; Aufrufplan `"contacts_create": [{"full_name": f"{world.stamm} Kanarie"}]` direkt vor `contacts_search`; `book_write` nimmt bei `contact` die `uid` (das Werkzeug antwortet ohne `id`); neue Prüfzeilen `KONTAKT` im Normalzustand: contacts_create ohne Fehler und gebucht, contacts_search zeigt `<stem> Kanarie`.
- tests/integration/canary_world.py: `WRITE_KINDS` um `"contact"` (Kommentar: `card` ist die Deck-Karte); Harness `addressbook_home`, `own_addressbooks` (eigener Parser, ohne `_shared_by_` und generierte Präfixe), `contact_urls`; `_add_tool_write` Zweig `contact`: genau eine Fundstelle von `<uid>.vcf` in eigenen Büchern, DELETE, Nachlesen per PROPFIND (404 = `cleanup_ok`); keine oder zwei Fundstellen oder Netzfehler werden Restzeile `nicht aufgeloest`.
- tests/integration/test_canary_world.py: der Livetest bucht jetzt auch eine Harness-Karte der Art `contact` (sonst wäre `len(cw.WRITE_KINDS)` in Z. 243 rot); Docstring verweist auf die Unit-Tests.
- tests/unit/test_canary_world_contact.py (neu, 8 Fälle): Art erlaubt und `card` bleibt, unbekannte Art weiter ValueError, Aufräumen löscht genau eine Karte und liest 404, Restzeile bei keiner, zwei Fundstellen oder Netzfehler (ohne DELETE), Parser lässt geteilte und generierte Bücher weg, `contact_urls` nimmt nur 200. Gegenprobe: `== 1` auf `>= 1` und Filter `_shared_by_` entfernt, an einer Kopie: 2 Fälle rot, Datei danach per `cmp` gleich.
- scripts/acceptance_all_tools.py: `_contacts` ruft `contacts_create` mit `Abnahme <marker>-<zufall> Jürgen Groß` ohne Buchnamen, dann `contacts_search` mit dem Marker; Treffer per UID und gleichem Namen ergibt eine eigene Berichtszeile `contacts_search OK found: ...`, sonst FAIL. Der frühere Aufruf `contacts_search {"query": "a"}` entfällt. Kopfdocstring nennt contacts_create (für 39-06). Der Kontakt bleibt wie alle Objekte des Abnahmelaufs auf der Testinstanz.

## CI-Schritte (.github/workflows/ci.yml, nicht gepusht)

- Job `exapp` (NC 34.0.3), nach "Tasks bundle live without the Tasks app": `contacts_create live on Nextcloud 34 (CONT-06, plan 36-07)`, env `PYTHONUTF8: "1"`, `NC_MCP_REQUIRE_LIVE: "1"`, `set -a && . ./.env.exapp && set +a`, `uv run pytest tests/integration/test_contacts_create_live.py -m integration -s`.
- Job `canary-nc35` (35.0.1), nach "Tasks bundle live with the Tasks app": derselbe Schritt `contacts_create live on Nextcloud 35 (CONT-06, plan 36-07)`.
- Pin-Tests für ci.yml (tests/unit/test_live_requirement.py, test_project_layout.py) brauchten keine Änderung: die neuen Schritte setzen den Schalter nur am Schritt, kein Job-Schalter, die bestehenden Zählungen (genau ein Kanarien-Schritt, genau ein tasks-live-Schritt je Job) bleiben wahr.

## Aufrufe für 36-08

Livetest NC34 (Stapel `nc-mcp-exapp`):

```
set -a && . ./.env.exapp && set +a
PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_contacts_create_live.py -m integration -s -q -p no:xdist
```

Livetest NC35 (Stapel `nc35-*`):

```
set -a && . C:/Users/Student/nextcloud-mcp-connector/.env.nc35 && set +a
export NC_MCP_E2E_COMPOSE_FILE=compose.nc35.yml NC_MCP_E2E_PROJECT=nc-mcp-nc35 NC_MCP_E2E_NEXTCLOUD=nc35-nc NC_MCP_E2E_HARP=nc35-harp NC_MCP_E2E_CADDY=nc35-caddy NC_MCP_E2E_CONTAINERS=nc35-nc,nc_app_mcp_connector,nc35-harp,nc35-caddy,nc35-greenmail
PYTHONUTF8=1 uv run --no-sync pytest tests/integration/test_contacts_create_live.py -m integration -s -q -p no:xdist
```

Kanarie (nc35-Umgebung wie oben; der Schalter vor pytest, weil der Server ihn beim Import liest):

```
PYTHONUTF8=1 NC_MCP_TASKS_UPDATE=on uv run --no-sync pytest tests/integration/test_canary.py tests/integration/test_canary_world.py -m integration -s -p no:xdist
```

Abnahme (stdio, App-Passwort des Testkontos; Variablen `NC_MCP_URL`, `NC_MCP_USER`, `NC_MCP_APP_PASSWORD`):

```
uv run --no-sync python scripts/acceptance_all_tools.py
```

Für einen harten Lauf wie in CI zusätzlich `NC_MCP_REQUIRE_LIVE=1`. Ausgaben zuerst in den Scratchpad, Geheimnis-Scan, dann ins Rohprotokoll (36-RULES.md Abschnitt 6).

## Gate-Bewegungen

| Datei | alt | neu | Grund |
|-------|-----|-----|-------|
| tests/integration/test_canary.py `EXPECTED_TOOLS` samt Kommentar und Docstring Z. 16 | 30, "the 27" | 31, "the 28" | contacts_create im Standard (Abschnitt 7, GATE-ZEILE Z. 82 und GATE-ZUSATZ Z. 16) |
| test_canary.py `WRITE_KINDS`, Aufrufplan | ohne contacts_create | `contacts_create: contact`, Aufruf vor contacts_search | Abschnitt 7 |
| tests/integration/canary_world.py `WRITE_KINDS` | 6 Arten | + `contact`, Aufräumzweig | Abschnitt 7 |
| tests/integration/test_canary_world.py | 6 Harness-Schreibvorgänge | + eine Kontakt-Karte | folgt WRITE_KINDS (GATE-ZUSATZ Z. 243) |
| tests/integration/test_profile_fields_live.py | `DEFAULT_TOOL_COUNT = 27`, `..._27_default_tools`, Docstring "27 tools" | 28, `..._28_default_tools`, "28 tools"; Prüflogik gleich | ENTSCHEID gate-27, ausgedehnt auf diese in der Inventur fehlende Datei (Auftrag der Hauptsitzung); GATE-ZUSATZ-Zeile in raw/36-01-gates.txt, Bestätigung durch den Owner offen |

## Weitere feste Zahlen 27/32 (gesucht in tests/ und scripts/, nicht geändert)

- `tests/unit/test_live_requirement.py:199`: Pin `"PROFILE-FIELDS tools without switch=27 with switch=28" in step`, gekoppelt an `.github/workflows/ci.yml` (Schritt "Profile Fields live through a real MCP client"): `grep -E 'PROFILE-FIELDS tools without switch=27 with switch=28'` und Kommentar "exactly 27 tools without the switch". test_profile_fields_live.py druckt jetzt live `without switch=28 with switch=29`; damit schlägt dieser grep im CI-Job `integration` fehl, sobald er läuft (Phase 39). Ziehen gehört zusammen (ci.yml-grep und Kommentar auf 28/29, Pin auf 28/29) und braucht einen Owner-Entscheid wie gate-27.
- `tests/contract/test_tool_surface.py:1209`: Docstring "T-01-95 over all 32 schemas" (Prüfung mengenbasiert, nur der Text ist alt; wahr wäre 33).
- `scripts/check_tool_budget.py` Z. 136 bis 202: historische Messzeilen mit 27/32, Verlauf, kein Gate.

## Gates (36-RULES.md Abschnitt 3)

Vor ca48a8a1 (Task 1):
- pytest unit und contract (`-p no:xdist`, wie seit 36-04 mit `-W ignore::DeprecationWarning`): 8830 passed, 35 skipped, Exit 0 (256 s)
- check_tool_budget.py: Exit 0, 23876 Bytes / 33 Werkzeuge mit allen Schaltern, Standard 19549 / 28, Budget 26000 unverändert
- ruff check: All checks passed; ruff format: 427 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture: Exit 0

Vor cca9992f (Task 2, Verify des Plans plus Abschnitt 3):
- Verify-Greps: `EXPECTED_TOOLS = 31` (CRLF bereinigt), `"contacts_create": "contact"`, `test_contacts_create_live.py` in ci.yml, `contacts_create` im Abnahmeskript: alle da
- pytest `tests/unit tests/contract tests/integration/test_canary_world.py -m "not integration and not matrix"`: 8838 passed, 35 skipped, 1 deselected, Exit 0 (325 s); plus 8 gegenüber Task 1, alle aus tests/unit/test_canary_world_contact.py
- check_tool_budget.py: Exit 0, 23876 / 33, Standard 19549 / 28, Budget 26000
- ruff check: All checks passed; ruff format: 428 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture: Exit 0
- Skip-Lauf der geänderten Integrationsdateien ohne Live-Umgebung (test_contacts_create_live, test_canary, test_canary_world, test_profile_fields_live): 46 skipped, 0 failed

Sprachprüfung: UMLAUT 36-07-SUMMARY.md geprueft=64 fehler=0 (Fundstellen von ae/oe/ue/ss sind Code-Namen, Protokoll-Marker wie `entfaellt`, `aufgeloest` oder echte Wörter wie Passwort, Adresse, zuerst); UMLAUT raw/36-01-gates.txt geprueft=1 fehler=0.

Diff-Beweis gegen B 133ef319: Filter leer; `src/` in 36-07 unverändert (`git diff --quiet HEAD -- src/` vor jedem Commit). Strich-Prüfung mit Positivkontrolle: 0 Treffer in allen geänderten und neuen Dateien. Kein Docker, kein Push.

## Deviations from Plan

**1. [Rule 3] Unit-Tests der Schreibart contact unter tests/unit statt in test_canary_world.py**
- Gefunden in Task 2: die gemeinsame conftest markiert jeden Test, dessen Schlüsselwörter `integration` enthalten, als übersprungen, wenn `NC_MCP_URL` fehlt; das Verzeichnis `tests/integration` ist selbst ein Schlüsselwort. Unit-Tests in test_canary_world.py liefen deshalb nie (7 skipped), auch nicht im Verify des Plans und nicht in CI.
- Lösung: tests/unit/test_canary_world_contact.py (8 Fälle, Teil des Gates und des CI-Unit-Jobs); test_canary_world.py bekommt nur die Kontakt-Karte im Livetest und einen Verweis im Docstring.

**2. Eigene Konten statt der Testkonten der Env-Datei**
- Der Plan nennt "App-Passwort des Testkontos". Der Livetest legt fünf eigene Konten an und erzeugt deren App-Passwörter per occ, damit kein Buch und keine Karte eines vorhandenen Kontos verändert wird (36-RULES.md Abschnitt 5) und die Fälle selbst-geteilt, ohne-buch und geteilt ohne eigenes Buch deterministisch sind. Die Env-Konten stehen nur in den BASELINE-Zeilen.

**3. Zusatzfall fremdname, audit über das registrierte Werkzeug**
- Wie test_tasks_live.py prüft ein letzter Fall alle Antworten des Laufs auf die Konto-Id von b und `_shared_by_`. Der Fall `audit` ruft `reg_contacts.contacts_create` mit einem echten AuditStore und einem Kontext wie test_audit_record.py; `deps.resolve_clients` liefert per monkeypatch die gemessenen Clients der Zugangsart.

**4. Verify-Grep auf CRLF-Arbeitskopie**
- `grep -q '^EXPECTED_TOOLS = 31$'` trifft auf der CRLF-Arbeitskopie nicht (`\r` vor dem Zeilenende); geprüft mit `tr -d '\r' < tests/integration/test_canary.py | grep -q ...`. Im Index stehen LF.

**5. Ausdehnung ENTSCHEID gate-27 (Auftrag)**
- test_profile_fields_live.py auf 28 gezogen; der gekoppelte CI-grep und sein Pin bleiben, siehe oben.

## Threat-Abdeckung

| Threat | Umsetzung |
|--------|-----------|
| T-36-07-01 | Harness-Schreibwege nur unter tests/, Karte von Hand, keine Schreibfunktion des Produkts; src/ unverändert, Destruktiv-Gate (test_no_destructive_calls.py) grün im Lauf |
| T-36-07-02 | "nichts geschrieben" über cards-Zeilen, ETag mit sha256(carddata), Rohlesen mit eigenem Zeilenleser; contacts_search nur im Fall suche-findet als Positivbefund |
| T-36-07-03 | Konten und Bücher mit Stamm, Teardown löscht Karten, Freigaben, Bücher, Konten; `rest=0` über alle UIDs des Laufs; BASELINE vorher und nachher gleich (Assert); Kanarie liest das Entfernen mit 404 nach |
| T-36-07-04 | Zeilen ohne Passwort und Kontaktwert; App-Passwörter nur im Prozess, nie gedruckt; Scan vor Übernahme ins Repo bleibt Aufgabe von 36-08 |
| T-36-07-05 | Fall zwei-konten über Werkzeug und Direkt-PUT mit dem Zugang von b |

Neue Angriffsfläche: keine im Produkt. Der Testcode legt Konten an und gibt App-Passwörter nur über die Umgebung von `docker exec` weiter (Muster test_tasks_live.add_account).

## Für 36-08

- Freigabe nötig: `FREIGABE live` in raw/36-freigaben.txt (Zustandsänderung: fünf Konten, Bücher, Freigaben, Karten je Instanz; ExApp-Neuregistrierung laut 36-RULES.md Abschnitt 5).
- Instanzen streng seriell: erst NC34 (`nc-mcp-exapp`, 34.0.3), dann NC35 (`nc35-*`); Docker- und RAM-Gate vor jedem Start.
- Offen aus 36-02: appapi auf NC35 gab 401; der Livetest misst es erneut (alle appapi-Zeilen dort würden `befund`).
- Vor dem nächsten Lauf des CI-Jobs `integration` (Phase 39): Owner-Entscheid zu ci.yml-grep und Pin `27/28` im Profile-Fields-Schritt.

## Self-Check

- Dateien vorhanden: tests/integration/test_contacts_create_live.py, tests/unit/test_canary_world_contact.py, diese SUMMARY
- Commits vorhanden: ca48a8a1, cca9992f; Autor und Committer `street1983nk <k.cherif@outlook.de>`, ohne Trailer, ohne Schließwort vor einer Nummer, keine `.env*` im Index, keine Löschung
- Kein Docker, kein Live-Lauf, kein Push; STATE.md, ROADMAP.md, REQUIREMENTS.md, appinfo/info.xml und src/ nicht berührt
- Die drei README-Dateien stehen schon vor 36-07 als geändert im Arbeitsbaum (`git diff --stat` leer, nur Zeilenenden der Arbeitskopie aus 36-06); nicht angefasst, nicht gestaged

## Self-Check: PASSED

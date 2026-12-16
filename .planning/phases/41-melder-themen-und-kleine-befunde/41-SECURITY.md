---
phase: 41
slug: melder-themen-und-kleine-befunde
status: verified
threats_total: 33
threats_open: 0
findings_open: { crit: 0, high: 0, medium: 0, low: 4 }
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-12-16
audited_head: aba21330
---

# Phase 41: Security

Phase 41 bearbeitet Melder-Themen und kleine Befunde für 0.10.1: die Werkzeuggrenze aus Issue 84 in den Instructions (41-01), den Antwortschlüssel `text` der drei Lesetools aus Issue 59 (41-02), die Ablehnung eines veralteten ETags derselben Sekunde (41-03, AR-39-04), die ausdrücklich gesetzte Bearer-Einstellung und das Adressfeld (41-04) sowie die Anhang-Hosts aus den Issues 88 und 89 mit der neuen Admin-Liste exakter Hosts (41-05).

Geprüft wurde jeder der 33 Einträge aus den Threat-Models der Pläne 41-01 bis 41-05 am Stand `aba21330` (lokal `main`, ungepusht). Belege sind Fundstellen im Code (Datei:Zeile) oder Zeilen in den Protokollen unter `raw/`; jede zitierte Zeile steht in der genannten Datei. Wo möglich gibt es eine Gegenprobe in einem anderen Muster als dem der Umsetzung (Abschnitt "Gegenproben dieses Audits").

Ergebnis: 30 mitigate belegt, 3 accept mit Eintrag im Accepted Risks Log, 0 offen. Dazu vier LOW-Befunde aus der Gegenprüfung, keiner blockiert; sie sind unten einzeln beschrieben und warten auf einen Owner-Entscheid.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Connector -> Modell | Instructions und Tool-Hinweise, die ein Modell als Handlungsanweisung liest |
| Modell -> Nextcloud-Weboberfläche | ein Browser-Zugriff am Connector vorbei kann Dateien verändern (Issue 84) |
| Connector -> Client | Antwortform der Lesetools (`text` statt `content`) |
| Connector -> Nextcloud (PUT mit If-Match) | sekundengenaue ETags; zweiter Schreiber derselben Datei |
| Client -> MCP-Endpunkt (statischer Bearer) | SDK-Middleware und StaticBearerVerifier |
| Client/Modell -> Anhang-Download | `download_url` ist unvertraut; der Connector lädt von dort und schreibt nach Nextcloud |
| Administrator -> Konfiguration | Formularfeld `attachment_hosts` über HTTP aus Nextcloud, Deploy-Variable `NC_MCP_ATTACHMENT_HOSTS` |
| Testharness -> Testkonto, Testtopologie -> Internet | Aufräumen im Konto alice; Mock unter echten Azure-Namen ohne Anfrage nach außen |

## Threat Register

### 41-01: Werkzeuggrenze aus Issue 84, Hinweise an den Nutzer

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-41-01 | Tampering | Instructions, neuer Satz | mitigate | CLOSED | Zusagen wörtlich in src/mcp_connector/server/__init__.py:72-73; byte-genauer Vergleich `assert instruction == expected` in tests/contract/test_tool_surface.py:1659 gegen BASE_INSTRUCTION (:1582-1587) in allen acht Schalterkombinationen (:1632-1643); 512-Zeichen-Vertrag tests/contract/test_tool_surface.py:1693-1724 liest die Instructions am Draht aus einem frischen Interpreter; raw/41-01-instructions.txt:42 ff. `satz_ende=360 ... urteil=ok` in 32 von 32 Kombinationen |
| T-41-02 | Elevation of Privilege | Hinweise in documents/ | mitigate | CLOSED | src/mcp_connector/documents/__init__.py:65 und src/mcp_connector/documents/zipguard.py:36 beginnen mit "Ask the user"; tests/unit/test_documents_convert.py:57 und :77 `hint.startswith("Ask the user")`. Siehe LOW-Befund L-41-01 zu sieben Hinweisen außerhalb von documents/ |
| T-41-03 | Information Disclosure | Hinweistexte | accept | CLOSED | AR-41-01; tests/unit/test_documents_convert.py:48 und :54 (`"internal detail" not in str(...)`) bleibt aktiv |
| T-41-04 | Repudiation | Beispiele im Satz | mitigate | CLOSED | raw/41-01-instructions.txt:39 `FAKTENCHECK satz beispiele_wahr=ja` gegen alle 35 Werkzeuge |
| T-41-05 | Denial of Service | tools/list-Budget | mitigate | CLOSED | raw/41-01-instructions.txt:3 und :76 BUDGET vorher/nachher gleich; :4 und :77 TOOLS standard_sha und alle_sha gleich_vorher=ja |

### 41-02: `text` statt `content` (Issue 59)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-41-06 | Tampering | Übernahme von f5006912 | mitigate | CLOSED | raw/41-02-text-key.txt:14-15 `UEBERNAHME weg=cherry-pick quelle=f5006912 konflikte=0`, Diff 9 Dateien +17 -17 wie im Quellcommit (Commit 34622974 bestätigt per `git show --stat`); REST-Liste :16-21 mit Einordnung je Stelle. Heute: src/mcp_connector/tools/files.py:464 und :556 `"text": content`, :637 `"content"` nur in files_download; tools/notes.py:208 `"text"` |
| T-41-07 | Denial of Service | Clients, die `content` lesen | mitigate | CLOSED | CHANGELOG.md:60 "Breaking:", CHANGELOG.de.md:65 "Inkompatible Änderung:", CHANGELOG.fr.md:70 "Changement incompatible :"; Integrationstests nachgezogen: die verbleibenden `["content"]`-Zugriffe in tests/integration/test_files_roundtrip.py:414, :415 und :451 lesen files_download (:413, :450), test_canary_world.py:178 die rohe Notes-REST-Antwort |
| T-41-08 | Information Disclosure | Antwort der Lesetools | accept | CLOSED | AR-41-02 |
| T-41-09 | Tampering | files_download, Eingabe `content` von files_update | mitigate | CLOSED | raw/41-02-text-key.txt:32 `DRAHT files_download gleich_vorher=ja`, :37 `TOOLS nachher beschreibungen_gleich=ja eingaben_gleich=ja standard_sha_gleich=ja alle_sha_gleich=ja` |

### 41-03: veraltetes ETag derselben Sekunde (AR-39-04)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-41-10 | Tampering | files_update Textweg | mitigate | CLOSED | src/mcp_connector/tools/files.py:1267-1268 `if _changed_this_second(info): raise _update_conflict(target)` in `_update_preconditions` (:1226-1270), Textweg ruft sie in :1320; beide Zeiten aus derselben PROPFIND-Antwort (nextcloud/clients/dav.py:240 `server_date`). raw/41-03-etag.txt:167-168 `GEGENMESSUNG nc34 weg_text=40/40`, `nc35 weg_text=39/39` abgelehnt; Fall gleiche-sekunde nachher `angenommen=0` (:87-88, :142-143) gegen vorher `angenommen=20/19` (:20-21, :118-119) |
| T-41-11 | Tampering | files_update Anhang-Weg | mitigate | CLOSED | src/mcp_connector/tools/files.py:1412 (vor dem Download) und :1429 (nach dem Download, frischer Guard :1428) rufen beide `_update_preconditions`; tests/unit/test_files_update_same_second.py:143 und :159; raw/41-03-etag.txt:92-93 und :147-148 `weg=anhang ... angenommen=0` |
| T-41-12 | Denial of Service | falsche Ablehnung legitimer Schreibvorgänge | mitigate | CLOSED | raw/41-03-etag.txt:90, :95, :145, :150 `legitim-1s ... angenommen=20 abgelehnt=0`; :169 `DOKUZAHL ... legitim_schnell_abgelehnt=80/80 legitim_1s=80/80_angenommen`, :170 BEFUND; dokumentiert in docs/hardening.md:91, docs/threat-model.md:280, docs/privacy.md:276; Ablehnung laut mit Hinweis "Re-read the file" (files.py:1222) |
| T-41-13 | Information Disclosure | Ablehnung als Existenz-Orakel | mitigate | CLOSED | dieselbe `_update_conflict`-Meldung (files.py:1213-1223) für ETag-Abweichung (:1266) und Sekundenfall (:1268); tests/unit/test_files_update_same_second.py:317 `test_the_refusal_is_indistinguishable_from_a_stale_a_deleted_and_a_hidden_target`. Der neue Fehler für fehlende Zeiten (files.py:1283-1293) kommt erst nach Sichtbarkeits- und ETag-Prüfung und nennt keinen Pfad |
| T-41-14 | Tampering | Fehlerzweig der Zusatzprüfung | mitigate | CLOSED | fail-closed in files.py:1282-1293 (fehlendes oder unlesbares Date/getlastmodified wirft ToolError, kein PUT); `_http_second` gibt bei Parserfehler None (:1297-1307); Unit-Tests je Zweig tests/unit/test_files_update_same_second.py:252, :272, :293; raw/41-03-etag.txt:59 `ENTSCHEID ... k5=fail-closed ... k6=0 anfragen` |
| T-41-15 | Repudiation | Doku verspricht mehr als gemessen | mitigate | CLOSED | raw/41-03-etag.txt:169 DOKUZAHL `kollisionen_gesamt=158`; dieselben Zahlen in docs/hardening.md:86 und :91, docs/threat-model.md:275 und :280, docs/privacy.md:271 und :276 ("158 of 158", "80 of 80", "What remains: ..."); SEKUNDE-Liste :176-198 ordnet alle 21 Fundstellen ein |
| T-41-16 | Information Disclosure | Live-Protokolle | mitigate | CLOSED | raw/41-03-etag.txt:13 `GEHEIM dateien=2 treffer=0` mit Positivkontrolle, :166 `GEHEIM ... treffer=0`; ETags gekürzt (:152 `beispiel='08313580'`); Testordner `/p41-...` je Lauf gelöscht (:43, :48, :163 `CLEANUP ... geloescht=ja status=204 papierkorb_geleert=1`) |

### 41-04: Bearer-Einstellung und Adressfeld

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-41-17 | Spoofing | deps.build_auth | mitigate | CLOSED | src/mcp_connector/deps.py:257 `validate_token_resource=False` mit Begründung :251-256; tests/unit/test_deps_auth_settings.py:42 (Wert gesetzt), :60 (gültiges Token 200), :64-67 (falsches, verlängertes und fehlendes Token 401) |
| T-41-18 | Repudiation | Unterdrücken statt Beheben | mitigate | CLOSED | raw/41-04-deprecation.txt:9 `GEGENPROBE unterdrueckung=0` mit Positivkontrolle; :5 vorher 1, :8 nachher 0. Gegenprobe dieses Audits: `grep filterwarnings|simplefilter|MCPDeprecation` über pyproject.toml, tests/conftest.py und src/ ohne Treffer |
| T-41-19 | Tampering | Beispieladresse | mitigate | CLOSED | src/mcp_connector/exapp/ui/strings.py:721-722 (Adresse in zwei Hälften, sichtbare Zeichen), Platzhalter unverändert über exapp/admin_settings.py:155 `strings.ADMIN_PUBLIC_URL_EXAMPLE` (strings.py:713). Unsichtbare Zeichen: Gegenprobe dieses Audits, 0 Treffer |
| T-41-20 | Information Disclosure | Admin-Zugang im Bildprogramm | mitigate | CLOSED | raw/41-04-shots.py.txt:21-23 Zugangsdaten nur aus `os.environ`; raw/41-04-adressfeld.txt:85 Bilder unter C:/Users/Student/AppData/Local/Temp/p41-shots; :92 und :99 `SCAN 41-04 treffer=0` mit Positivkontrolle; `git ls-files` des Phasenordners: nur .md und .txt |
| T-41-21 | Tampering | Testinstanz nach dem Bau | mitigate | CLOSED | raw/41-04-adressfeld.txt:7 RUECKWEG-Tag, :87 `SCHALTER ende alle=aus`, :89 und :97 `ADMIN-SPRACHE ende=en`, :91 und :98 `DOCKER ende eigene=0` |

### 41-05: Anhang-Hosts (Issues 88 und 89) und docx-Rest

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-41-22 | Spoofing | `_openai_download_url`, eingebaute Hosts | mitigate | CLOSED | src/mcp_connector/tools/files.py:135-141 drei exakte Azure-Namen, keine Suffixregel für blob.core.windows.net (Suffix nur oaiusercontent.com, :134); Vergleich per Mengenzugehörigkeit :1034-1041; Redirects aus (:1126 `follow_redirects=False`). raw/41-05-anhang-hosts.txt:52 `MATRIX gesamt feindlich=33 durchgelassen=0 netz_feindlich=0`, :53 `KONTROLLE matrix schwach=gemeldet durchgelassen=10`; tests/unit/test_attachment_hosts.py:192-224 (33 feindliche URLs), :232-252 (je ohne und mit Zusatzhost, 0 Anfragen) |
| T-41-23 | Tampering | Zusatzliste, Parser | mitigate | CLOSED | ein Parser `config.parse_attachment_hosts` (src/mcp_connector/config.py:812-832) für Variable (:844) und Admin-Feld (src/mcp_connector/exapp/config_values.py:534); ein ungültiger Eintrag verwirft den ganzen Wert (config.py:828-831); Regeln in `_host_entry_reason` (config.py:781-809); Vergleich nur per Gleichheit mit dem kleingeschriebenen `hostname` (files.py:1034-1037); tests/unit/test_attachment_hosts.py:50-72 (21 ungültige Werte) und :317-329. Teilbefunde L-41-02 und L-41-03 (LOW) |
| T-41-24 | Elevation of Privilege | Admin-Liste als SSRF-Ziel | accept | CLOSED | AR-41-03; Doku-Fundstellen für Phase 42 in raw/41-05-anhang-hosts.txt:271, :273, :275, :294, :295 ("Restgrenze T-41-24 (interner DNS-Name durch Admin) ergänzen") |
| T-41-25 | Information Disclosure | Protokoll und Fehlermeldung | mitigate | CLOSED | src/mcp_connector/exapp/config_values.py:561-568 `_rejected` nennt Feld und Grund, nie den Wert; config.py:845-850 nennt Variable und Grund; Tool-Fehler files.py:1051-1053 zitiert nur `host`; tools/files.py enthält keinen Logger-Aufruf. tests/unit/test_attachment_hosts.py:317-329 (caplog, kein Eintrag im Text) und :335-339; raw/41-05-anhang-hosts.txt:128 `LOG ungueltig feld=attachment_hosts wert_zitiert=nein zeilen_mit_wert=0` |
| T-41-26 | Repudiation | Admin-Wert erreicht den Prozess nicht | mitigate | CLOSED | src/mcp_connector/entry_exapp.py:688-689; tests/unit/test_exapp_entry.py:3376, :3388, :3398, :3410; live raw/41-05-anhang-hosts.txt:91 (NC34 leer), :105-106 (gesetzt), :136-137 (rueckbau); :182 (NC35 leer), :194 (gesetzt), :203 (rueckbau) |
| T-41-27 | Denial of Service | sehr lange Liste | mitigate | CLOSED | config.py:778 `MAX_ATTACHMENT_HOSTS = 20`, :826-827; Label 63 (:798), Name 253 (:790); kein Regex im Parser (Schleife über Zeichen, :781-809). Teilbefund L-41-04 (LOW): die Deduplizierung vor der 20er-Grenze ist quadratisch |
| T-41-28 | Tampering | Tool-Beschreibungen, tools/list | mitigate | CLOSED | raw/41-05-anhang-hosts.txt:66 BUDGET nachher files_upload=1398 files_update=1387, :67 `TOOLS nachher geaendert=files_upload,files_update gleich_rest=ja`; FREIGABE 41-05-beschreibung-budget in raw/41-freigaben.txt:3; Nachmessung dieses Audits mit scripts/check_tool_budget.py am Stand aba21330: exit 0, 1398/1387 Bytes, 19571 Bytes und 28 Werkzeuge im Standard |
| T-41-29 | Tampering | Aufräumen im Testkonto | mitigate | CLOSED | tests/integration/test_files_roundtrip.py:52 `_RUN`, :97 `assert name.startswith(_run_prefix(run))` vor jedem Löschen; raw/41-05-docx-rest.txt:7 ALTLAST nur nach exaktem Muster, :16 `ALTLAST nc34 entfernt=0 rest=0` (Entferner hält ohne vollständige Übereinstimmung an), :13 Positivkontrolle `gepflanzt=1 gezaehlt=1 entfernt=ja` |
| T-41-30 | Information Disclosure | Live-Protokolle | mitigate | CLOSED | raw/41-05-anhang-hosts.txt:311 `SCAN treffer=0 kontrolle=1` über raw/41-05-*.txt, 41-ablauf.txt, 41-freigaben.txt gegen 15 Werte; :244 und :312 Tokendateien und CA-Schlüssel gelöscht. Abweichung: drei NC35-Werte per sed statt `set -a` gelesen (41-05-SUMMARY Abweichung 9), nicht ausgegeben. Unabhängige Gegenprobe dieses Audits: 0 Treffer |
| T-41-31 | Tampering | Wegwerf-CA im ExApp-Container | mitigate | CLOSED | raw/41-05-anhang-hosts.txt:84 Schlüssel nur im Scratchpad, :238 `CA ende im_buendel=0` nach dem Endbau, :239 `MOCK entfernt nc34=ja nc35=ja`, :242 `EXAPP ende ... src_gleich_head=ja` |
| T-41-32 | Spoofing | Mock unter echten Azure-Namen | mitigate | CLOSED | raw/41-05-anhang-hosts.txt: 24 Zeilen `AUFLOESUNG ... mock=ja` (erste :88), 0 Zeilen `mock=nein`; zweites Muster: jeder angenommene Fall zeigt `mock_get_delta=1` am Mock (z.B. :94, :95, :105). Die Haltbedingung lief in der Shell des Ausführers, nicht im Programm raw/41-05-live_hosts.py.txt; belegt sind die Auflösungszeilen vor jedem Aufrufblock |
| T-41-33 | Information Disclosure | Admin-Zugang im Bildprogramm | mitigate | CLOSED | raw/41-05-shots.py.txt:4 und :23-25 Zugangsdaten nur aus `os.environ`; raw/41-05-adminfeld.txt:47 Bilder unter C:/Users/Student/AppData/Local/Temp/p4105-shots; :53 `SCAN adminfeld treffer=0 kontrolle=1`; keine Bilddatei im Phasenordner versioniert |

## Befunde aus der Gegenprüfung

Keine CRIT-, HIGH- oder MEDIUM-Befunde. Vier LOW-Befunde, alle nicht blockierend und alle offen für einen Owner-Entscheid; keiner ist als akzeptiertes Risiko verbucht.

| ID | Schwere | Bezug | Befund | Fundstelle | Wirkung und Grenze |
|----|---------|-------|--------|------------|--------------------|
| L-41-01 | LOW | T-41-02, Issue 84 | Sieben Fehlerhinweise außerhalb von documents/ weisen das Modell im Imperativ an, die Nextcloud-Weboberfläche oder eine App zu öffnen, und widersprechen damit dem neuen Instructions-Satz "Do not open the Nextcloud web interface in a browser unless the user explicitly asks for it" | src/mcp_connector/nextcloud/clients/caldav.py:63, carddav.py:78, dav.py:226, dav.py:315, dav.py:773, clients/forms.py:413, clients/mail.py:254 | Ein Modell mit Browser-Werkzeug kann dem Hinweis folgen und eine Datei in der Weboberfläche öffnen, was sie laut Melder verändern kann. Die Instructions gehen voran und die Hinweise erscheinen nur in Fehlerfällen. Außerhalb des Plan-Umfangs von 41-01 bewusst nicht geändert und dort als Owner-Befund mit Vorschlag je Stelle gelistet (41-01-SUMMARY, raw/41-01-instructions.txt:126 ff.; dav.py-Zeilen seither um 2 verschoben) |
| L-41-02 | LOW | T-41-23, T-41-24 | Der Parser verwirft nur IPv4-Literale, deren letzte Stelle rein dezimal ist (config.py:807-808). Kurz- und Hexschreibweisen wie `127.0x1` oder `1.2.3.0x4` werden als Hostname angenommen | src/mcp_connector/config.py:807-808 | Gemessen mit dem Parser: beide Werte angenommen, `127.0.0.1` und `1.2.3.04` abgelehnt. Ob glibc (`inet_aton`-Semantik in getaddrinfo) solche Namen im ExApp-Container als IP auflöst, ist nicht gemessen; unter Windows lehnt getaddrinfo beide ab. Eintragen kann sie nur ein Admin; die Wirkung geht nicht über AR-41-03 hinaus. Die erklärte Regel "IP-Literal verwirft den Wert" ist aber nur für die übliche Schreibweise erfüllt |
| L-41-03 | LOW | T-41-23 | Die ASCII-Prüfung läuft nach `.lower()`: das Kelvinzeichen U+212A wird dabei zu `k`, ein Eintrag wie `\u212aevil.example.com` wird als `kevil.example.com` angenommen statt verworfen | src/mcp_connector/config.py:823 (lower) vor :788 (isascii) | Nur Admin-Eingabe; das Ergebnis ist ein exakter ASCII-Name, kein Umgehen der URL-Prüfung. Abweichung von der erklärten Regel "Nicht-ASCII verwirft den ganzen Wert" |
| L-41-04 | LOW | T-41-27 | Die Deduplizierung `entry not in entries` über eine Liste läuft vor der Prüfung auf 20 Einträge und wächst quadratisch mit der Zahl der Einträge | src/mcp_connector/config.py:822-827 (Liste :824, Grenze erst :826) | Gemessen: 2000 Einträge 0,014 s, 8000 Einträge 0,255 s, 20000 Einträge (128889 Bytes) 1,603 s. Über die Deploy-Variable wird der Wert bei jedem Anhang-Aufruf neu geparst (config.py:835-851), über das Admin-Feld bei Start und Enable-Hook. Nur Admin oder Deploy-Umgebung können den Wert setzen. Die erklärte Mitigation "Prüfung linear" ist für diesen Schritt nicht erfüllt; die Grenze von 20 wirkt erst danach |

Hinweise ohne Schweregrad:

- T-41-12: Das zweite eigene Update innerhalb derselben Sekunde wird bewusst abgelehnt (80 von 80) und geht nach einem neuen Lesen in der nächsten Sekunde durch (80 von 80); in docs/hardening.md, docs/threat-model.md und docs/privacy.md benannt. Das ist gewolltes Verhalten.
- T-41-14: Ein Proxy, der den Date-Header entfernt, schaltet files_update aus (fail-closed, Hinweis nennt die Ursache, files.py:1289-1292).
- T-41-30: 20 Mock-Nutzdateien mit Zufallstext liegen noch im Scratchpad außerhalb des Repos (raw/41-05-anhang-hosts.txt:312); kein Geheimnis.

## Gegenproben dieses Audits

Alle am 2026-12-16 auf `aba21330`, ohne Docker, statisch oder als sekundenschnelle Einzelaufrufe; Programme nur als Skriptdateien im Scratchpad.

| Prüfung | Muster | Ergebnis |
|---------|--------|----------|
| Unsichtbare Zeichen (T-41-19) | Python-Skript über strings.py und config.py auf U+200B, U+00AD, U+2060, U+FEFF, U+200C, U+200D | treffer=0; Positivkontrolle mit gepflanztem U+200B und U+00AD meldet 2 |
| Warnungsunterdrückung (T-41-18) | grep `filterwarnings|simplefilter|MCPDeprecation` über pyproject.toml, tests/conftest.py, src/ | 0 Treffer |
| Geheimnisse nach Wert (T-41-16, -20, -30, -33) | Skript liest .env.exapp, .env.nc35, .env.test (30 Werte ab 10 Zeichen, ohne URL-, Host-, Namens- und Versionsschlüssel) und sucht Wert und erste 12 Zeichen in allen 36 Dateien des Phasenordners, STATE.md und REQUIREMENTS.md; nichts ausgegeben | 4 Treffer, alle `NC_MCP_EXAPP_BASE` = lokale Testadresse http://127.0.0.1:8081/..., die auch in .env.exapp.example:21 steht, also öffentlich; sonst 0. Positivkontrolle mit gepflanzten 12 Zeichen von APP_SECRET meldet 1 |
| Geheimnisse nach Form | grep auf App-Passwort-Form, Bearer, `password=`/`token=`, `-----BEGIN`, `sig=`, `se=20` über den Phasenordner | 1 Treffer: `"matrix-dummy"` in raw/41-05-host_matrix.py.txt:11, ein Platzhalter; Positivkontrolle meldet 2 |
| Bilder im Repo (T-41-20, -33) | `git ls-files` des Phasenordners ohne .md/.txt, `git log` seit 15.12. nach png/jpg/webp | 0 |
| Parserdifferenz urlsplit gegen httpx (T-41-22) | Skript: Tab im Hostnamen, Backslash-Userinfo, Großschreibung | Tab: urlsplit sieht den vertrauten Host, httpx wirft InvalidURL, also keine Anfrage an einen anderen Host; Backslash-Userinfo: beide sehen `evil.example`, urlsplit meldet einen Benutzer, abgelehnt über files.py:1046 (`parsed.username is not None`); Großschreibung: beide gleich |
| Parser-Randfälle (T-41-23, -27) | Skript gegen `parse_attachment_hosts` | ergab L-41-02, L-41-03, L-41-04 |
| Gezielte Tests | pytest tests/unit/test_attachment_hosts.py, test_files_update_same_second.py, test_deps_auth_settings.py | 147 gesammelt, 147 grün, exit 0 |
| Budget (T-41-28) | scripts/check_tool_budget.py | exit 0, files_upload 1398, files_update 1387, Standard 19571 Bytes und 28 Werkzeuge |

## Accepted Risks Log

| ID | Risiko | Begründung | Owner-Zeile |
|----|--------|------------|-------------|
| AR-41-01 | Die umformulierten documents-Hinweise könnten interne Details tragen (T-41-03) | Hinweise enthalten weder Pfad noch Fehlerdetail; der Test "internal detail" not in str bleibt aktiv (tests/unit/test_documents_convert.py:48, :54); keine neue Ausgabe | Disposition accept im Plan 41-01 |
| AR-41-02 | Die Antwort der Lesetools ändert sich (T-41-08) | nur Umbenennung `content` zu `text`, gleicher Inhalt, gleiche Ausschluss- und Rechteprüfungen (tests/unit/test_notes_exclusion.py, im Diff von 34622974 nur der Schlüssel) | Disposition accept im Plan 41-02 |
| AR-41-03 | Ein Administrator trägt bewusst einen internen DNS-Namen in `attachment_hosts` oder `NC_MCP_ATTACHMENT_HOSTS` ein, der Connector lädt dann von dort (SSRF-Ziel durch Admin, T-41-24) | IP-Literale in üblicher Schreibweise und einteilige Namen sind abgelehnt (config.py:793-794, :807-808); wer den Wert setzt, hat Admin-Rechte in Nextcloud oder in der Deploy-Umgebung. Die Restgrenze gehört in die Doku der Phase 42 (docs/hardening.md, .de, .fr, docs/threat-model.md; Fundstellen raw/41-05-anhang-hosts.txt:271-295). Nicht als Lücke gezählt. Bezug L-41-02 | Disposition accept im Plan 41-05; 41-05-SUMMARY "Threat Flags" |

## Unregistered Flags

Keine. Die Threat Flags in 41-03-SUMMARY, 41-04-SUMMARY und 41-05-SUMMARY melden keine Fläche außerhalb des Registers; 41-01 und 41-02 nennen in ihrem Abschnitt "Threat Model" ebenfalls keine neue Fläche. L-41-01 bis L-41-04 sind Befunde zu registrierten Einträgen, keine neue Angriffsfläche.

## Security Audit Trail

| Datum | Ereignis | Ergebnis |
|-------|----------|----------|
| 2026-12-16 | /gsd:secure-phase 41, Auditor-Lauf auf aba21330 (lokal main, ungepusht): 33 Einträge aus 41-01 bis 41-05 gegen Code und Protokolle geprüft, Gegenproben in eigenem Muster | SECURED 33/33 CLOSED (30 mitigate belegt, 3 accept mit AR-41-01 bis AR-41-03), threats_open 0; vier LOW-Befunde L-41-01 bis L-41-04 offen, nicht blockierend |

## Sign-Off

Der Vertrag trägt `threats_open: 0`. Keine offene CRIT-, HIGH- oder MEDIUM-Feststellung; das Release 0.10.1 ist von dieser Phase aus nicht blockiert. Die vier LOW-Befunde bleiben offen, bis der Owner entscheidet: beheben (in 0.10.1 oder später) oder ausdrücklich akzeptieren. Für L-41-02 und AR-41-03 ist der Text der Phase-42-Doku die vorgesehene Stelle.

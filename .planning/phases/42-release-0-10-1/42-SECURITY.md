---
phase: 42
slug: release-0-10-1
status: verified
threats_total: 46
threats_open: 0
threats_offen_bis_push: 0
ci_sha: cdf7875e77abfca9a393eada641a1ea3aaf7ed1a
findings_open: { crit: 0, high: 0, medium: 0, low: 6 }
asvs_level: 2
block_on: high
register_authored_at_plan_time: true
threats_offen_bis_42_13: 0
abschluss_42_13: 2026-12-17
nachtrag_register: 2026-12-17
secure_phase_run_2: 2026-12-17
ci_sha_nachtrag: 32f1b3c0ee66dfd92f3509596e0f61d082ca52c4
created: 2026-12-17
audited_head: 02295ab4
secure_phase_run_3: 2026-12-17
audited_head_run_3: 284e877e
secure_phase_run: 2026-12-17
unregistered_flags: 1
---

# Phase 42: Security

Phase 42 liefert 0.10.1 aus. Anders als Phase 39 ändert sie noch eigenen Produktcode: 42-01 schließt die drei Parser-Befunde L-41-02 bis L-41-04 aus dem Audit der Phase 41, 42-02 den Hinweis-Befund L-41-01, und 42-07 behebt nach Owner-Entscheid einen Fehlertext, der eine fehlgeschlagene Anhangquelle als Nextcloud-Fehler auswies. Die Pläne 42-03 bis 42-06 ändern nur Doku, Texte und die Version, 42-07 und 42-08 sind die beiden Volltests auf NC 34.0.3 und NC 35.0.0.

Dieser Vertrag entsteht vor der ersten Außenwirkung der Phase (42-RULES J). Er schließt drei Dinge ab: das eigene Register der Phase 42 (32 Einträge aus den `threat_model`-Blöcken der Pläne 42-01 bis 42-09), den Stand der Verträge 40 und 41 gegen den heutigen Code, und die vier LOW-Befunde der Phase 41, die der Owner am 16.12.2026 zur Behebung in 0.10.1 freigegeben hat.

Die vier Einträge von 42-09 waren bis zum Push offen (T-42-09-01 bis T-42-09-04) und zählten nicht in `threats_open` (Muster 39-09). Sie sind am 17.12.2026 mit Push, Draft-PR 90 und acht grünen CI-Jobs geschlossen; `threats_offen_bis_push` steht auf 0. Jeder Eintrag des damaligen Registers ist damit geschlossen. Nach dem Nachtrag 42-12 trägt das Register 46 Einträge; die vier Einträge von 42-13 sind weiter offen (Abschnitt "Nachtrag 42-12" und der zweite Auditlauf am Ende).

Der Punkt, der beim Verfassen offen blieb, ist ebenfalls erledigt: die CI auf `origin/main` war rot, die Ursache war im Vertrag gelesen und erst zu belegen. Der Lauf auf dem Release-Zweig hat sie belegt, der Job `integration` ist dort grün (Abschnitt "Offener Punkt: rote CI auf origin/main", Nachtrag am Ende).

Geprüft wurde am Stand `cc5a7e16` (lokal `main`, 61 Commits vor `origin/main`, nichts gepusht). Belege sind Fundstellen im Code (Datei:Zeile) oder Zeilen in den Protokollen unter `raw/`; jede zitierte Zeile steht in der genannten Datei. Gegenproben dieses Vertrags laufen in einem anderen Muster als die Umsetzung und tragen je eine Positivkontrolle (Abschnitt "Gegenproben dieses Vertrags").

Ergebnis: 28 von 32 Einträgen geschlossen (27 mitigate belegt, 1 accept mit AR-41-03), 4 offen bis zum Push, 0 sonst offen. Die vier LOW-Befunde L-41-01 bis L-41-04 sind in 0.10.1 behoben und hier je mit Fundstelle und eigener Messung als CLOSED geführt.

Nach dem Verfassen ist `/gsd:secure-phase 42` gelaufen (17.12.2026, State A, Stand 8fc5a840, SECURED). Der Auditor hat jeden Eintrag nachgeprüft, die vier LOW-Befunde je in einem dritten Muster bestätigt und vier eigene Befunde erhoben: drei an der Belegführung (A-42-01 bis A-42-03) und einen an einer Änderung, die nach dem Vertrag kam (B-42-09-01, Metadaten im neuen Store-Hauptbild). Alle vier sind nachgearbeitet und geschlossen; dazu kommt ein neuer LOW-Befund B-42-09-02, den der Owner bewusst auf 0.10.2 gelegt hat. Die Abschnitte "Audit /gsd:secure-phase 42" und "Nacharbeiten nach dem Audit" halten das fest.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Admin-Feld bzw. Deploy-Umgebung -> Parser | Admin- oder Deploy-Rechte setzen die Zusatzliste `attachment_hosts`; der Wert wird bei jedem Anhang-Aufruf neu gelesen |
| Zusatzliste -> Download-Prüfung | ein angenommener Eintrag erlaubt Downloads von genau diesem Host |
| Connector-Fehlerhinweis -> Modell mit Browser-Werkzeug | Text, den ein Modell als Handlungsanweisung für den nächsten Schritt liest |
| Doku -> Admin-Entscheidung | Admins entscheiden nach der Doku, welche Hosts sie freigeben |
| README, CHANGELOG, Store-Text -> Nutzer, Admin, Store-Prüfer | öffentliche Zusagen über Rechte und Verhalten |
| Versionsstellen -> release-Workflow und Store | der Workflow lehnt einen Tag ab, der nicht zur Manifest-Version passt |
| Testinstanz -> Rohprotokoll im Repo | Live-Ausgaben können Geheimnisse tragen |
| NC35-HaRP -> bootstrap, Bilder -> Owner | HP_SHARED_KEY wird aus dem Container gelesen; Screenshots können Konto- oder Instanzdaten zeigen |
| lokales main -> origin (öffentlich) | erste Außenwirkung der Phase |
| PR -> CI | die CI prüft mit eigenem, lesendem Token |

## Threat Register

### 42-01: Hostlisten-Parser (L-41-02 bis L-41-04)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-01-01 | Elevation of Privilege (SSRF über eine IPv4-Schreibweise) | config._host_entry_reason | mitigate | CLOSED | src/mcp_connector/config.py:812-813 `if labels[-1][0] not in _HOST_LETTER` mit `_HOST_LETTER` :779; raw/42-01-parser.txt:35-41 alle sieben Schreibweisen nachher mit IP-Grund abgelehnt gegen :9-18 vorher (127.0x1 und 1.2.3.0x4 angenommen); tests/unit/test_attachment_hosts.py `test_every_ipv4_spelling_is_refused_as_an_address`; live NC34 raw/42-07-volltest-nc34.txt:86 und NC35 raw/42-08-volltest-nc35.txt:96 (`ergebnis=abgelehnt-host mock_get_delta=0`); Gegenprobe dieses Vertrags raw/42-09-sicherheit.txt:18 `AUDIT L-41-02 gesamt ip_schreibweisen=18 durchgelassen=0 kontrolle_echter_name_angenommen=ja`; drittes Muster im Audit vom 17.12. (kombinatorischer Korpus aus 69904 Schreibweisen an drei Stellen, 0 angenommen) |
| T-42-01-02 | Tampering (Unicode-Faltung zu ASCII) | config.parse_attachment_hosts | mitigate | CLOSED | config.py:836-838 (`isascii` auf dem getrimmten Rohwert :836, Ablehnung :837, `.lower()` erst :838), zweite Linie :793; raw/42-01-parser.txt:45-46 nachher ASCII-Grund gegen :19-20 vorher (`kevil.example.com` angenommen); live NC34 raw/42-07-volltest-nc34.txt:88-90, NC35 raw/42-08-volltest-nc35.txt:98-100; Gegenprobe dieses Vertrags `AUDIT L-41-03` (Sweep über alle faltenden Zeichen) |
| T-42-01-03 | Denial of Service (quadratische Deduplizierung) | config.parse_attachment_hosts | mitigate | CLOSED | config.py:830 (`seen: set[str]`), :839-842 (Dedup über das set), :843-844 (20er-Grenze in derselben Schleife), :845-848 (Label-Prüfung erst danach); raw/42-01-parser.txt:47-50 nachher 2000/8000/20000 Einträge 0,000053/0,000173/0,000425 s gegen :21-23 vorher 0,0167/0,2764/2,7391 s; tests `test_parser_stops_reading_at_the_twenty_first_unique_entry`, `test_entry_limit_check_is_linear`; Gegenprobe dieses Vertrags `AUDIT L-41-04` mit der alten Schleife als Positivkontrolle im selben Lauf |
| T-42-01-04 | Information Disclosure (Wert im Log) | config.attachment_hosts | mitigate | CLOSED | config.py:862-867 (Warnung nennt Variable und Grund, nie den Wert); raw/42-01-parser.txt:55-57 `GEGENPROBE env-weg ... wert_im_log=nein`, :58 Kontrolle mit gültigem Wert, :59 `KONTROLLE log-pruefung gepflanzt_erkannt=ja`; live raw/42-07-volltest-nc34.txt:92 und raw/42-08-volltest-nc35.txt:102 (`Zeilen mit "0x4"=0, mit "elvin"=0`, Treffer der Suche belegt, dass sie greift) |
| T-42-01-05 | Elevation of Privilege (Admin trägt bewusst einen internen DNS-Namen ein) | Zusatzliste | accept | CLOSED | AR-41-03 bleibt bestehen; in 42-03 dokumentiert: docs/hardening.md:121-125 ("What remains: the list checks the name, not the address it resolves to" beginnt auf :121), docs/threat-model.md:380-387 (Restrisiko 7), dazu die DE- und FR-Fassungen; raw/42-03-doku.txt:21 `FAKT restgrenze=AR-41-03` |

### 42-02: Fehlerhinweise an den Nutzer (L-41-01)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-02-01 | Elevation of Privilege (Modell verlässt die Tool-Grenze und öffnet eine Datei in der Weboberfläche) | 18 Hinweise in 7 Dateien unter src/ | mitigate | CLOSED | tests/contract/test_hints_address_the_user.py:95-107 (`open_hints` über den Syntaxbaum), :125-131 Positivkontrolle mit drei gepflanzten Sätzen, :150-161 Prüfung auf veraltete Ausnahmen; raw/42-02-hinweise.txt:99-100 `ZAEHLUNG nachher ... oeffnen=0` gegen :20 und :70 vorher (15 plus 3 Grenzfälle); :102-103 `DRAHT ... beginnt_mit_ask_the_user=ja` am In-Memory-Client, :104 Kontrolle gegen den alten Stand a1b1ed3b meldet die alten Texte; live NC34 raw/42-07-volltest-nc34.txt:99; Gegenprobe dieses Vertrags raw/42-09-sicherheit.txt:15 `AUDIT L-41-01 grep_muster treffer=0 positivkontrolle=4/4 docstrings_ausgenommen=ja` in einem lexikalischen Muster statt über den Syntaxbaum; drittes Muster im Audit vom 17.12. (kompilierte `co_consts` über 138 Dateien, 0 Öffnen-Imperative) |
| T-42-02-02 | Tampering (Diagnose geht beim Umformulieren verloren) | Hinweistexte | mitigate | CLOSED | raw/42-02-hinweise.txt `AENDERUNG`-Zeilen mit Alt- und Neutext je Stelle; :96 `GREEN 42-02 vertrag=gruen familien_exit=0` (Vertrag plus test_forms_tools 78 passed, Familien 1148 passed) |
| T-42-02-03 | Tampering (Werkzeugoberfläche ändert sich unbemerkt) | tools/list | mitigate | CLOSED | raw/42-02-hinweise.txt:106-108 `BUDGET` und `TOOLS` byte- und SHA-gleich zur Referenz aus 42-01 (raw/42-01-parser.txt:3-4), `REFERENZ ende gleich=ja`; keine der 18 Stellen steht in einer Werkzeugbeschreibung |
| T-42-02-04 | Elevation of Privilege (Grenzfälle "Check the share permissions ... in Nextcloud") | dav.py drei Stellen | im Plan accept, durch Owner-Freigabe mitigate | CLOSED | raw/42-freigaben.txt:2 `FREIGABE 42-02-umfang antwort=alle 15 Oeffnen-Hinweise plus die 3 Grenzfaelle dav.py:994/1283/1339 mitnehmen`; raw/42-02-hinweise.txt:3 Verweiszeile; der Vertragstest hält die Grenzfälle (tests/contract/test_hints_address_the_user.py:128-129 meldet einen gepflanzten "Check ... in Nextcloud"-Satz); live NC34 raw/42-07-volltest-nc34.txt:99 `hint="Ask the user to check the share permissions of the target folder in Nextcloud." beginnt_mit_ask_the_user=ja` |

### 42-03: Doku-Nachträge aus Phase 41

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-03-01 | Elevation of Privilege (Admin trägt aus Unkenntnis einen internen Host ein) | hardening, threat-model, client-setup | mitigate | CLOSED | docs/hardening.md:112-125 nennt alle Regeln der Liste und die Restgrenze, docs/threat-model.md:380-387; raw/42-03-doku.txt:17 `FAKT parser regeln=...` (vollständige Regelliste aus dem Code), :21 `FAKT restgrenze=AR-41-03` |
| T-42-03-02 | Repudiation (Beleg nachträglich verändert) | docs/exchange-evidence.md | mitigate | CLOSED | raw/42-03-doku.txt:88 `MITSCHNITT unveraendert=ja` (5 hinzugefügte, 0 entfernte Zeilen; md5 aller Codeblöcke gleich HEAD, 63fb5471088a10511de77acb711e04fe) |
| T-42-03-03 | Spoofing (falsche Zahl oder Hostliste in der Doku) | n8n-setup, client-setup | mitigate | CLOSED | raw/42-03-doku.txt:6 `FAKT werkzeuge` aus check_tool_budget und test_tool_surface, :9-10 `GEGENPROBE werkzeuge muster=draht ... gleich_fakt=ja` je Schalterzustand, :11 `KONTROLLE werkzeuge gepflanzte_erwartung=99 ... abweichung_erkannt=ja`, :89-90 `ZAHLEN gesamt=32 gefunden=32`, :91 Kontrolle mit gepflanzter Zahl erkannt |

### 42-04: README- und CHANGELOG-Nachträge

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-04-01 | Spoofing (Zusage stimmt nicht mit dem Code überein) | README*.md | mitigate | CLOSED | raw/42-04-faktencheck.txt:7-26 `FAKT`-Zeilen am Draht (In-Memory-Client je Schalterzustand im eigenen Interpreter, Skript raw/42-04-readme_facts.py.txt), :27 `ABGLEICH fakt_42-03 gleich=ja`, ab :31 `README-CHECK` je Aussage mit Urteil und Beleg; Gates mit test_write_promise_truth, test_tool_surface und test_docs_admin_form_truth grün ohne Lockern (raw/42-05-budget.txt:24, raw/42-06-abschluss.txt:29-31) |
| T-42-04-02 | Repudiation (Breaking Change oder Sicherheitsfix nicht angekündigt) | CHANGELOG*.md | mitigate | CLOSED | raw/42-04-faktencheck.txt:99-109 `ABGLEICH changelog <requirement> en/de/fr` je Requirement mit Einordnung; raw/42-06-abschluss.txt:25 `CHANGELOG-PARITAET 0.10.1 en=13 de=13 fr=13 gleich=ja je_abschnitt=[5, 4, 4]`, raw/42-06-sprache.txt `PARITAET nach_korrektur` gleich |
| T-42-04-03 | Tampering (Issue wird durch ein Schließwort automatisch geschlossen) | CHANGELOG, Commits | mitigate | CLOSED | raw/42-04-faktencheck.txt:136 `SCHLIESSWORT grep CHANGELOG*.md README*.md treffer=0 exit=1`, raw/42-05-budget.txt:21 `SCHLIESSWORT treffer=0`; Issues stehen als "issue 84" ohne Rautenzeichen |

### 42-05: Budget und Store-Text

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-05-01 | Spoofing (Store verspricht, was der Code nicht hält) | Store-Texte | mitigate | CLOSED | raw/42-05-store-entwurf.md Abschnitt 4 (Beleg je Aussage); raw/42-05-budget.txt:24 `GATE 42-05 unit-contract exit=0 passed=10232` mit test_write_promise_truth und test_exapp_env_setup, kein Test gelockert |
| T-42-05-02 | Tampering (Store-Text ändert sich ohne Owner) | appinfo/info.xml | mitigate | CLOSED | raw/42-freigaben.txt:3-4 `FREIGABE store-text antwort=K` mit wörtlicher ANTWORT-Zeile; raw/42-05-budget.txt:11 `PINSHA tag_v0.10.0=... main_9477cc5c=... test_pin=... gleich=ja`, :12 Rot-Gegenprobe der Variante N, :32 `STORE-TEXT unveraendert pin=ec397832` |
| T-42-05-03 | Denial of Service (Budget überschritten, Clients kappen Werkzeuge) | Werkzeugoberfläche | mitigate | CLOSED | raw/42-05-budget.txt:3 `MESSUNG ... standard=28 bytes_standard=19571 alle=35 bytes_alle=26394 groesstes=files_upload:1398` gleich der Referenz raw/42-01-parser.txt:3, :9 `BUDGET-JETZT 30000 rest=3606`, kein Werkzeug über 1400; :6 Kontrolle des SHA-Programms erkennt eine gepflanzte Änderung |

### 42-06: Version 0.10.1 und Entwürfe

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-06-01 | Tampering (Versionen laufen auseinander, falsches Image) | vier Versionsstellen plus uv.lock | mitigate | CLOSED | raw/42-06-abschluss.txt:9-13 je Stelle 0.10.1 (pyproject.toml:3, src/mcp_connector/__init__.py:7, appinfo/info.xml:116 und :196, uv.lock:613), :14 `VERSION import=0.10.1 infoxml=0.10.1 gleich=ja` mit Gegenprobe über Import, ElementTree und tomllib und Kontrolle mit gepflanztem image-tag; :31 `GATE 42-06 versionstests exit=0 passed=189` |
| T-42-06-02 | Information Disclosure (Session-, Attributions- oder interne Angaben in öffentlichen Texten) | Release-Notiz, PR-Text, fünf Antworten | mitigate | CLOSED | Nachmessung dieses Vertrags über alle sieben Entwurfsdateien: raw/42-09-sicherheit.txt:36 `ENTWUERFE dateien=7 (42-06-antwort-59/84/88/89/pr54.md, 42-06-pr-text.md, 42-06-release-notes.md) claude=0 session=0 trailer=0 closes_woerter=0 dash=0 kontrolle=meldet`; 42-06-SUMMARY.md:72; spätere Nachträge je geprüft (raw/42-07-volltest-nc34.txt:311, raw/42-08-volltest-nc35.txt:248); der Owner sieht jeden Text vor dem Posten (42-RULES F) |
| T-42-06-03 | Repudiation (Antwort verspricht, was nicht ausgeliefert ist) | Antwortentwürfe | mitigate | CLOSED | die fünf Antworten nennen nur Fakten aus dem CHANGELOG-Block 0.10.1 und dem Code (Instructions-Satz wörtlich aus server/__init__.py, stdio-Lesepfad aus config.py); 42-06-SUMMARY.md:96. Restprüfung: 42-13 gleicht jede Antwort vor dem Posten gegen den ausgelieferten Stand ab |

### 42-07: Volltest NC 34.0.3

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-07-01 | Information Disclosure (Token, App-Passwort, signierte URL im Protokoll) | raw/42-07-* | mitigate | CLOSED | raw/42-07-volltest-nc34.txt:294 `SCAN gesamt treffer=0 kontrolle=1` (alle Protokolldateien, Textkopien, Ablauf und Freigaben gegen drei Env-Dateien per `set -a`, voll und erste 12 Zeichen, dazu beide Tokendateien und der Wegwerf-CA-Schlüssel; Positivkontrolle meldet je Env-Datei einen Treffer), :252-253 `REVOKE konto=alice/bob status=200`, :295 `TOKENDATEIEN geloescht=ja` |
| T-42-07-02 | Elevation of Privilege (der Parser-Fix wirkt live nicht) | attachment_hosts | mitigate | CLOSED | raw/42-07-volltest-nc34.txt:84-85 exakter Host angenommen (`mock_get_delta=1`, Datei angelegt, SHA gleich), :86-90 Hex- und Kelvin-Stand abgelehnt mit `mock_get_delta=0`, :91 leerer Stand abgelehnt, :93 `LIVE attachment_hosts hex verworfen=ja kelvin verworfen=ja wert_im_log=nein`; gemessen über echte Anhang-Abrufe, nicht nur über das Speichern des Formulars |
| T-42-07-03 | Tampering (Testinstanz bleibt mit Schaltern an) | NC34 | mitigate | CLOSED | raw/42-07-volltest-nc34.txt:245-248 `BASELINE` und `BASELINE-DATEN` nachher je `gleich=ja` für alice und bob, :249-250 `SCHALTER ende alle=aus` mit 28 Werkzeugen nach dem Ausschalten, :251 `ANHANGHOSTS ende=leer`, :254 `CA ende buendel_sha=50f79f98dac1 gleich_original=ja` |
| T-42-07-04 | Denial of Service (ein fremdes Projekt verliert Docker) | Docker | mitigate | CLOSED | raw/42-07-volltest-nc34.txt:8 `DOCKER fremd=0 laufend=0` (der beendete Fremdcontainer nc_app_findling_backend nicht angefasst), :9 `RAM frei_kib=6173840 schwelle=4194304 ergebnis=ok`, :258 und :351 `DOCKER ende` (kein `down`, kein `rm`); heute 0 laufende Container (Gegenprobe dieses Vertrags) |

### 42-08: Volltest NC 35.0.0 und Abnahme

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-08-01 | Information Disclosure (HP_SHARED_KEY oder Admin-Passwort in einer Ausgabe) | bootstrap, Playwright | mitigate | CLOSED | raw/42-08-volltest-nc35.txt:254 `SCAN gesamt treffer=2 kontrolle=20 je_env_datei` (die zwei Treffer sind der Kopfname AUTHORIZATION-APP-API im Quelltext des Scan-Programms, kein Wert; die Positivkontrolle meldet 20), :272 `SCAN nachtrag dateien=5 treffer=4 kontrolle=9` (dieselbe Art Treffer), :255 und :270 `TOKENDATEIEN geloescht=ja`; Admin-Zugang nur aus der Umgebung (raw/42-08-shots.py.txt) |
| T-42-08-02 | Information Disclosure (Bilder im Repo) | Screenshots | mitigate | CLOSED | raw/42-08-volltest-nc35.txt:227 `BILDER scratch=p42/shots08 (54 Dateien) ... Bilder nie im Repo`; Gegenprobe dieses Vertrags: `git ls-files` des Phasenordners ohne .md und .txt ergibt 0 Dateien |
| T-42-08-03 | Repudiation (Abnahme ohne Owner) | FREIGABE volltest | mitigate | CLOSED | raw/42-freigaben.txt `FREIGABE volltest-nc35 antwort=abgenommen` und `FREIGABE volltest antwort=abgenommen sichtpruefung=gemeinsam`, darunter die wörtliche ANTWORT-Zeile; der Ausführer hat keine Freigabezeile selbst geschrieben (42-08-SUMMARY "der Checkpoint ist offen") |

### 42-09: Push, PR und CI (mit dem Push am 17.12.2026 geschlossen)

Diese vier Einträge waren bis zum Push offen und zählten nicht in `threats_open`. Sie sind am 17.12.2026 mit `PRUEFUNG`, Push, Draft-PR 90 und acht grünen CI-Jobs auf `CI_SHA cdf7875e77abfca9a393eada641a1ea3aaf7ed1a` geschlossen; `threats_offen_bis_push` steht damit auf 0.

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-09-01 | Spoofing (fremder Autor oder Session-Trailer im öffentlichen Verlauf) | Commits | mitigate | CLOSED | raw/42-09-push.txt `PRUEFUNG vor=push-branch bereich=origin/main..main commits=69 autor_committer_fremd=0 trailer=0 closes_woerter=0`, unmittelbar vor dem Push gemessen (dazu `claude_zeilen=0`, Positivkontrolle der Schließwortsuche meldet 1) |
| T-42-09-02 | Tampering (Release ohne geschlossenen Sicherheitsvertrag) | Push | mitigate | CLOSED | Reihenfolge belegt: Vertrag (Commit 5dec18cf) vor `FREIGABE secure-phase antwort=threats_open=0` (7dacc39f) vor `FREIGABE push-branch antwort=push` (15d625f4) vor dem Push von cdf7875e; alle drei Zeilen in raw/42-freigaben.txt |
| T-42-09-03 | Tampering (Issue durch ein Schließwort geschlossen) | PR-Body, Commits | mitigate | CLOSED | raw/42-09-push.txt `PR-PRUEFUNG body vor der Anlage: claude_session_attribution=0 closes_woerter=0 dash=0`; im Commitbereich 0 Schließwörter; PR 90 nennt die Issues als `#54`, `#59`, `#84`, `#88`, `#89` ohne Schließwort, kein Issue wurde durch die PR-Anlage geschlossen |
| T-42-09-04 | Denial of Service (ein roter Job wird still wiederholt) | CI | mitigate | CLOSED | Beide Läufe beim ersten Versuch grün, keine Wiederholung nötig und keine ausgelöst: raw/42-09-push.txt `CI`-Zeilen für unit, image, exapp, canary-nc35, integration (Lauf 50016502659) und codeql, reuse, pip-audit (Lauf 50016502594), je `conclusion=success final=ja` auf demselben SHA; keine Zeile `FREIGABE rerun-` im Register |

### 42-10: Fast-Forward, Tag und release-Workflow (Nachtrag 42-12)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-10-01 | Tampering (Tag auf ungeprüftem Stand) | git tag | mitigate | CLOSED | raw/42-10-release.txt:73 `jobs=8 success=8 failure=0 cancelled=0 wiederholungen=0`, :64 `MAIN sha=37d32e6d5b06754ac19fd098d397424285dd5a12`, :86 `PRUEFUNG vor=tag bereich=origin/main..v0.10.1 commits=0 tag_auf_main=ja`, :87 `TAG v0.10.1 sha=37d32e6d5b06754ac19fd098d397424285dd5a12`; Owner-Wort in raw/42-freigaben.txt `FREIGABE tag-v0.10.1 antwort=tag` mit der wörtlichen ANTWORT-Zeile darunter |
| T-42-10-02 | Tampering (History umgeschrieben, ungeprüfter Code nach der CI) | main | mitigate | CLOSED | raw/42-10-release.txt:61 `PUSH main 2d3f5564..37d32e6d exit=0` (Fast-Forward, kein force), :57 `PRUEFUNG vor=push-main bereich=origin/main..main commits=75 autor_committer_fremd=0 trailer=0 closes_woerter=0`, :58 Diff gegen `CI_SHA` neben `.planning` genau `CHANGELOG.de.md, CHANGELOG.fr.md, CHANGELOG.md`; Owner-Wort `FREIGABE merge-main antwort=merge` |
| T-42-10-03 | Denial of Service (Installationen brechen) | Asset, Image | mitigate | CLOSED | kein Asset gelöscht, kein Tag umgeschrieben: raw/42-10-release.txt:85 `TAG-ART git cat-file -t v0.10.1 ergibt commit`, :94 `ASSET mcp_connector-0.10.1.tar.gz groesse=82774`; heute unabhängig nachgemessen in raw/42-12-nachweise.txt:13 `NACHWEIS asset status=302,200 groesse=82774` und :15 `NACHWEIS tags enthaelt=0.10.1 anzahl=1 von=37` |
| T-42-10-04 | Repudiation (falsches Datum im signierten Archiv) | CHANGELOG*.md | mitigate | CLOSED | raw/42-10-release.txt:83 `DATUM tag=2026-12-17 changelog_main=2026-12-17 gleich=ja`, :97 `ASSET-INHALT 8 Eintraege` mit der Zeile `## [0.10.1] - 2026-12-17` im Archiv selbst; die Datumsänderung lief vor dem Fast-Forward (:12 `DATUM-COMMIT 0da67871bd6c135683ec03e848972d88b53ba7d0`) |

### 42-11: Signatur und Store-Einreichung (Nachtrag 42-12)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-11-01 | Tampering (signiertes Artefakt ungleich dem ausgelieferten) | Asset | mitigate | CLOSED | signiert wurde das heruntergeladene Asset: raw/42-11-store.txt:14 `DOWNLOAD groesse=82774 sha256=7711c7605e9f4df274b921313e947634b057c67a602c65bba71b429008bfde3b`, :15 `SIGNATUR verify=Verified OK groesse=512`, Positivkontrolle :16 mit einem gepflanzten Byte meldet `Verification failure`, :18 die zurückgeladene `.sig` verifiziert erneut |
| T-42-11-02 | Information Disclosure (Schlüssel oder Token geleakt) | key, APPSTORE_TOKEN | mitigate | CLOSED | raw/42-11-store.txt:19 `SCHLUESSEL kein Schluesselmaterial und keine Base64-Signatur in einer Datei des Repos`, :32 `SCAN 42-11 task4 bereich=phasenordner privatekey=0 base64sig=0 token=0`, :34 `SCRATCH geloescht=ja`; in diesem Plan erneut gescannt, siehe T-42-12-02 |
| T-42-11-03 | Elevation of Privilege (Berechtigungssystem umgangen) | Workflow-Start | mitigate | CLOSED | raw/42-11-store.txt:26 `SUBMIT weg=workflow run=50053072160 http=201 datum=2026-12-17`, dort ausdrücklich: der Start wurde nicht verweigert, ein Umweg war nicht nötig und wurde nicht gesucht; Owner-Wort `FREIGABE submit antwort=workflow` |

### 42-12: Nachweise, Runbook-Zeilen und Nachtrag (Nachtrag 42-12)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-12-01 | Repudiation (Runbook behauptet ungemessene Zahl) | docs/store-submission.md | mitigate | CLOSED | raw/42-12-nachweise.txt `ZAHLEN gesamt=86 gefunden=86`: jedes Zahl-Token der beiden neuen Runbook-Zeilen steht als Token in einem Rohprotokoll der Phase, auch in der strengen Lesart ohne die Textkopien der Programme (16 Protokolldateien); Positivkontrolle mit einer gepflanzten Zahl meldet sie als fehlend, und das Programm weist eine Kontrollzahl zurück, die schon im Bestand steht (`BEFUND 42-12-01`, selbst gefunden und behoben). Die fünf Nachweise selbst sind in dieser Sitzung neu gemessen (raw/42-12-nachweise.txt:12 bis :19), nicht aus einer Zusammenfassung übernommen |
| T-42-12-02 | Information Disclosure (ghcr-Token im Protokoll) | Nachweis image | mitigate | CLOSED | das anonyme Pull-Token lag nur in einer Shell-Variablen und steht in keiner Datei (raw/42-12-nachweise.txt:14); Scan über den Phasenordner mit unverändert breitem Muster, Selbsttreffer als solche benannt und mit der Gegenmessung daneben (`SCAN 42-12` und `SCAN-NACHLAUF 42-12` in raw/42-12-nachweise.txt); enges Muster, privater Schlüssel und lange Base64-Blöcke je 0 Zeilen, drei Positivkontrollen in Scratch-Kopien melden je einen Treffer |
| T-42-12-03 | Spoofing (fremder Autor im Nachtrag) | Push | mitigate | CLOSED | Vorschau gemessen: raw/42-12-nachweise.txt `PRUEFUNG vor=push-nachtrag-vorschau bereich=origin/main..main`; die verbindliche Zeile `PRUEFUNG vor=push-nachtrag` wird unmittelbar vor dem Push erneut gemessen und erst danach gepusht. Voraussetzung ist die eigene Owner-Antwort `FREIGABE push-nachtrag`, die beim Verfassen dieses Nachtrags noch ausstand. Nachtrag des zweiten Auditlaufs: die Antwort steht in raw/42-freigaben.txt:35 (`FREIGABE push-nachtrag antwort=push datum=2026-12-17`) mit dem Wortlaut auf :36, die verbindliche Messung in raw/42-12-nachweise.txt:62 (`PRUEFUNG vor=push-nachtrag bereich=origin/main..main commits=9 autor_committer_fremd=0 trailer=0 claude_zeilen=0 closes_woerter=0`) und die Nachmessung auf :64, der Push auf :65 (`PUSH 42-12 plan/release-0101 37d32e6d..32f1b3c0 exit=0 und main 37d32e6d..32f1b3c0 exit=0`), die acht grünen Jobs auf :66 bis :74. Unabhängig nachgeprüft: `git rev-parse origin/main origin/plan/release-0101` je 32f1b3c0, Lauf 50065561026 conclusion success auf headSha 32f1b3c0, Autor und Committer im Bereich durchgehend street1983nk |

### 42-13: Antworten an die Melder und Aufräumen (geschlossen am 17.12.2026)

Diese vier Einträge waren bis zum Plan 42-13 offen und zählten nicht in `threats_open` (Muster der vier Einträge von 42-09). Sie sind am 17.12.2026 geschlossen: die fünf Antworten sind nach je eigener Freigabe gepostet und zeichengleich belegt, kein Ziel ist geschlossen worden, und die Bildordner sind gelöscht. Der Abschnitt "Abschluss von 42-13" am Ende dieser Datei hält die Belege zusammen; `threats_offen_bis_42_13` steht damit auf 0.

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-13-01 | Spoofing (Antwort ohne Owner-Wort im Namen des Owners) | gh comment | mitigate | CLOSED (17.12.2026) | fünf eigene Zeilen `FREIGABE kommentar-<ziel> antwort=claude-postet datum=2026-12-17` in raw/42-freigaben.txt, darunter eine ANTWORT-Zeile mit dem Owner-Wortlaut "Go" und dem Vermerk, dass diese eine Antwort alle fünf einzeln im Wortlaut vorgelegten Texte deckt (nicht zu fünf Antworten geglättet). Je Ziel Id und URL in raw/42-13-antworten.txt (`GEPOSTET ...`); jeder Kommentar nach dem Posten aus der GitHub-API zurückgelesen und Zeichen für Zeichen gegen den übergebenen Body verglichen, SHA-256 beider Seiten gleich, `text_gleich_freigabe=ja` fünfmal, Positivkontrolle mit einem um ein Zeichen veränderten Body meldet UNGLEICH |
| T-42-13-02 | Repudiation (Zusage vor dem Release) | Antworten | mitigate | CLOSED (17.12.2026) | Voraussetzung belegt vor dem ersten Posten: raw/42-11-store.txt:26 `SUBMIT weg=workflow run=50053072160 http=201 datum=2026-12-17` und raw/42-12-nachweise.txt:17 `NACHWEIS detailseite nennt=0.10.1`. Die fünf Kommentare tragen `created_at` zwischen 2026-12-17T15:03:54Z und 15:04:26Z, also nach der Einreichung um 12:29:34Z desselben Tages; jede Aussage im Text ist zusätzlich gegen den Stand des Tags geprüft (14 BELEG-Zeilen mit Datei und Zeilennummer, `BELEGE geprueft=14 fehler=0`, `git diff v0.10.1 HEAD -- src tests appinfo` leer) |
| T-42-13-03 | Tampering (Issue durch Schließwort oder ohne Melder geschlossen) | Issues/PR | mitigate | CLOSED (17.12.2026) | Schließwort-Grep über jeden Body vor dem Posten (Muster aus 42-RULES F), dazu Prüfung auf Trailer-Zeile und Erwähnung mit @; Positivkontrolle mit einem gepflanzten Schließwort schlägt an. Kein Ziel ist geschlossen worden: der Owner hat ausdrücklich "kein Ziel wird geschlossen" entschieden, weil vier Melder noch nicht bestätigt haben; nach dem Posten stehen 84, 59, 88 und 89 auf OPEN und PR 54 auf MERGED seit dem 14.12., nicht durch diesen Plan. Je Ziel genau ein neuer Kommentar seit 2026-12-17T00:00:00Z (54=1, 84=1, 59=1, 88=1, 89=1) |
| T-42-13-04 | Information Disclosure (alte Screenshots bleiben liegen) | p41-shots, p4105-shots, $S42/shots (dazu zwei weitere, siehe Beleg) | mitigate | CLOSED (17.12.2026) | Nach `FREIGABE aufraeumen-shots antwort=loeschen datum=2026-12-17` (Owner-Wortlaut "Ok deine Empfehlung") sind fünf Ordner gelöscht, nicht drei: p41-shots (40 Dateien, 39 PNG), p4105-shots (37/36), p42/shots der Volltest-Sitzung (6/6), p42/shots08 (56/54) und der erst in 42-13 gefundene p39sicht/shots aus Phase 39 (72/72), zusammen 211 Dateien, 207 PNG und 25970186 Bytes. Gegenprobe `test ! -e` je Ordner Exit 0, Elternverzeichnisse unberührt, Suche nach shots-Ordnern findet 0. Das Ergebnis der Bilder ist im Repo gesichert: docs/screenshots/admin-settings-0.10.1.png ist byte-identisch zu shots/admin-hell-1280.png (sha256 je 59d5af8668099c8d). Dieser Eintrag minderte einen bestehenden Zustand, nicht eine künftige Handlung (Befund C-42-12-04); mit der Löschung ist der Zustand beendet |

## LOW findings of phase 41

Die vier LOW-Befunde aus 41-SECURITY.md waren dort offen und warteten auf einen Owner-Entscheid. Der Owner hat am 16.12.2026 entschieden, alle vier in 0.10.1 zu beheben (D-42-01 bis D-42-04). Jeder ist hier mit Fundstelle der Behebung, Beleg aus der Phase und einer eigenen Messung dieses Vertrags geführt. Keiner ist akzeptiert, keiner bleibt offen.

| ID | Befund der Phase 41 | Fundstelle der Behebung | Beleg | Status |
|----|---------------------|-------------------------|-------|--------|
| L-41-01 | Sieben Fehlerhinweise außerhalb von documents/ wiesen das Modell im Imperativ an, die Nextcloud-Weboberfläche oder eine App zu öffnen, gegen den Instructions-Satz aus Issue 84 | 18 Stellen in 7 Dateien, gehalten von tests/contract/test_hints_address_the_user.py:95-107 (Syntaxbaum, keine grep-Prüfung), Positivkontrollen :125-131, Prüfung auf veraltete Ausnahmen :150-161 | raw/42-02-hinweise.txt:99-100 (`oeffnen=0` in beiden Mustern, vorher 15 plus 3), :102-104 (Draht und Kontrolle gegen den alten Stand); live NC34 raw/42-07-volltest-nc34.txt:99; eigene Gegenprobe: raw/42-09-sicherheit.txt:15 `AUDIT L-41-01 grep_muster treffer=0 positivkontrolle=4/4 docstrings_ausgenommen=ja`; Lauf von test_hints_address_the_user.py heute exit=0 | CLOSED |
| L-41-02 | Der Parser verwarf nur IPv4-Literale mit rein dezimalem letzten Teil; `127.0x1` und `1.2.3.0x4` galten als Hostname | src/mcp_connector/config.py:812-813: das letzte Label muss mit einem Buchstaben beginnen (`_HOST_LETTER` :779) | raw/42-01-parser.txt:35-41 (nachher alle abgelehnt) gegen :9-10 (vorher angenommen); live im NC35-Volltest verworfen, raw/42-08-volltest-nc35.txt:96-97 und :103 (`1.2.3.0x4` im Admin-Feld, Werkzeugaufruf abgelehnt, `mock_get_delta=0`, Log nennt den Grund ohne den Wert); eigene Gegenprobe mit `socket.inet_aton` als Orakel: 18 von 18 Schreibweisen verworfen, echter Name weiter angenommen | CLOSED |
| L-41-03 | Die ASCII-Prüfung lief nach `.lower()`, das Kelvinzeichen U+212A faltete zu `k` und wurde angenommen | src/mcp_connector/config.py:836-838: `isascii()` auf dem getrimmten Rohwert vor `.lower()` | raw/42-01-parser.txt:45-46 (ASCII-Grund) gegen :19-20; live raw/42-07-volltest-nc34.txt:88-90 und raw/42-08-volltest-nc35.txt:98-100; eigene Gegenprobe als Sweep über U+0080 bis U+10FFF: genau ein Zeichen faltet in ASCII (U+212A), es wird verworfen, `kevil.example.com` als reiner ASCII-Name bleibt angenommen | CLOSED |
| L-41-04 | Die Deduplizierung `entry not in entries` über eine Liste lief vor der 20er-Grenze und wuchs quadratisch | src/mcp_connector/config.py:830 (`set`), :839-842 (Dedup über das set), :843-844 (Grenze innerhalb der Schleife), :845-848 (Label-Prüfung erst danach) | raw/42-01-parser.txt:47-50 (2000/8000/20000/200000 Einträge in 0,000053/0,000173/0,000425/0,008392 s) gegen :21-23 (0,0167/0,2764/2,7391 s); eigene Gegenprobe mit Wanduhr und Zähler: 200000 Einträge in 0,0100 s, 0 Label-Prüfungen, die nachgebaute alte Schleife braucht für 20000 Einträge 1,15 s (Faktor 2355) | CLOSED |

## Contracts of phases 40 and 41

Beide Verträge tragen `threats_open: 0`. Der Code hat sich seit beiden Audits an benannten Stellen geändert; je Datei steht der Commit, der sie geändert hat.

| VERTRAG | threats_open | audited_head | Code seit dem Audit | Beleg der Änderung |
|---------|--------------|--------------|---------------------|--------------------|
| phase=40 | 0 (40-SECURITY.md:5) | 14ab895d6cc169a706ceaaeaca45a341c1bbba8b, gemergt als d8fc506d | geändert: src/mcp_connector/tools/files.py; unverändert: src/mcp_connector/tools/attachment_type.py (der Kern des PR 54) | 56bb1d91 (41-05, Anhang-Hosts eastus2/eastus3 und Zusatzliste), fd699f11 (42-07, Fehlertext der Anhangquelle nach FREIGABE 42-07-befund-01) |
| phase=41 | 0 (41-SECURITY.md:6) | aba21330 | geändert: config.py; nextcloud/clients/caldav.py, carddav.py, dav.py, forms.py, mail.py; tools/chatgpt.py, tools/files.py, tools/forms.py | 3a78cf2f (42-01, Parser: L-41-02 bis L-41-04), 98dd58d5 (42-02, Hinweise: L-41-01), fd699f11 (42-07, Fehlertext) |

Die Änderungen betreffen genau die Stellen, zu denen Phase 41 ihre vier LOW-Befunde erhoben hat, dazu den Fehlertext aus 42-07. Sie schwächen keine der in 40 und 41 belegten Minderungen: die Hostprüfung wird strenger (T-42-01-01 bis T-42-01-03), die Hinweistexte ändern keinen Kontrollfluss (T-42-02-02, Familientests grün), und der Fehlertext von 42-07 nennt weder Host noch Link (raw/42-07-volltest-nc34.txt:307, :328-329). Die Werkzeugoberfläche ist unverändert: Namen, Beschreibungen und Schemata sind byte-gleich, nur die Versionszeile im tools/list-JSON wechselt von 0.10.0 auf 0.10.1 (raw/42-06-abschluss.txt:40, Ursache gemessen, Kontrolle erkennt eine zusätzliche Beschreibungsänderung).

## Offener Punkt: rote CI auf origin/main

Der letzte CI-Lauf auf `origin/main` ist rot. Stand, eigener Abruf am 17.12.2026:

| Feld | Wert |
|------|------|
| Lauf | 49763367203 |
| SHA | 2d3f556489e37e3599dd066dbe2cc47966637d9b (gleich `origin/main`) |
| Ergebnis | failure; Job `integration` failure, Jobs `unit`, `exapp`, `image`, `canary-nc35` success |
| Tests | tests/integration/test_files_roundtrip.py::test_read_then_update_round_trip_uses_the_returned_etag (ConflictError, die Datei habe sich vor dem Update geändert) und ::test_update_attachment_replaces_a_binary_and_guards_with_the_download_etag (Erwartungsmuster traf nicht) |

Zur Ursache: die Annahme, die ETag-Minderung aus Phase 41 liege in den ungepushten Commits und behebe das, trifft so nicht zu. Die Sekunden-Sperre aus 41-03 liegt bereits auf `origin/main` (`git show origin/main:src/mcp_connector/tools/files.py` enthält `_changed_this_second` dreimal, gleich `main`); rot wird die CI gerade deshalb. Ungepusht ist die Anpassung der beiden Integrationstests an die Sperre: Commit a70ca9a3 ("test(41-05): count every file of the round trip run and remove the docx it leaves behind") fügt in beiden Tests ein `await asyncio.sleep(1.1)` mit der Begründung "plan 41-03" ein (tests/integration/test_files_roundtrip.py:303-305 und :419-421). Im zweiten Test steht die Wartezeit vor zwei Ablehnungen, deren zweite auf `match="not a Word"` prüft (:441); unter der Sekunden-Sperre tritt dieser Fall nie ein, das Muster trifft nicht. Beides passt genau zu den beiden gemeldeten Fehlern.

Status: Ursache gelesen, Behebung **nicht belegt**. Der Beleg kann nur aus der CI des Zweiges `plan/release-0101` kommen (Task 4 dieses Plans, Zeilen `CI <job> conclusion=success ... final=ja` und `CI_SHA`). Bis dahin bleibt dieser Punkt offen. Bleibt der Job `integration` auch auf dem Release-Zweig rot, gilt 42-RULES I: anhalten, dem Owner zeigen, kein Fast-Forward und kein Tag.

**Nachtrag vom 17.12.2026, der Punkt ist belegt und geschlossen.** Auf `plan/release-0101` ist der Job `integration` beim ersten Versuch grün (Lauf 50016502659 auf cdf7875e, Schritt "Integration tests against Nextcloud": 68 passed, 278 skipped, 0 failed, gegen zwei Fehlschläge desselben Schritts auf origin/main). Damit ist die im Vertrag gelesene Ursache bestätigt: auf `origin/main` fehlten die zwei Wartezeiten, die Commit a70ca9a3 mitbringt, und die Sekundensperre aus 41-03 war schon dort. Es war ein Testrückstand des veröffentlichten Standes, keine fehlende Minderung. Eine Wiederholung war nicht nötig, es gibt keine Zeile `FREIGABE rerun-`.

## Gegenproben dieses Vertrags

Alle am 2026-12-17 auf `cc5a7e16`, ohne Docker, statisch oder als sekundenschnelle Einzelaufrufe; Programme nur als Skriptdateien im Scratchpad, Textkopien unter raw/.

| Prüfung | Muster | Ergebnis |
|---------|--------|----------|
| L-41-02, jede IPv4-Schreibweise (T-42-01-01) | `socket.inet_aton` und `ipaddress.ip_address` als Orakel statt der TLD-Regel der Umsetzung | 18 von 18 Schreibweisen, die der C-Parser annimmt, werden verworfen (15 mit IP-Grund, 3 als einteiliger Name); Positivkontrolle `files.example.co` bleibt angenommen |
| L-41-03, Unicode-Faltung (T-42-01-02) | Sweep über U+0080 bis U+10FFF nach Zeichen, deren `lower()` ASCII ist, statt des einen Kelvin-Falls | genau ein Zeichen (U+212A), verworfen mit dem ASCII-Grund; Positivkontrolle: reiner ASCII-Name angenommen |
| L-41-04, Laufzeit (T-42-01-03) | Wanduhr plus Zähler auf `_host_entry_reason`, dazu die alte Schleife im selben Lauf als Positivkontrolle | 200000 Einträge (3088889 Bytes) in 0,0100 s, 0 Label-Prüfungen; die alte Schleife braucht für 20000 Einträge 1,15 s, Faktor 2355 |
| L-41-01, Öffnen-Hinweise (T-42-02-01) | lexikalisches Muster über den Quelltext (Docstring-Blöcke und Kommentare ausgenommen) statt des Syntaxbaums des Vertragstests | 0 Treffer, Positivkontrolle meldet 4 von 4 gepflanzten Sätzen. Zwei Zwischenstände des Musters waren falsch und wurden repariert, nicht geglaubt: der erste meldete vier Docstrings und eine stumme Positivkontrolle, der zweite drei Kommentare |
| Vertrags- und Parsertests | pytest tests/contract/test_hints_address_the_user.py tests/unit/test_attachment_hosts.py | 168 passed, exit 0 |
| Entwürfe (T-42-06-02) | grep über alle sieben Entwurfsdateien nach Claude, session_, Attributions-Trailern, Schließwörtern vor `#` und U+2013/U+2014 | je 0 Treffer; Positivkontrolle der Dash-Suche meldet ein gepflanztes U+2014 |
| Bilder im Repo (T-42-08-02) | `git ls-files` des Phasenordners ohne .md und .txt | 0 Dateien |
| Docker (T-42-07-04) | `docker ps` | 0 laufende Container |
| Verträge der Vorphasen (42-RULES A) | Grep auf `^threats_open: 0` in 40-SECURITY.md und 41-SECURITY.md, dazu dieselbe Prüfung gegen eine Scratch-Kopie mit `threats_open: 1` | je Exit 0, Kontrolle meldet Exit 1 |
| CI auf origin/main | ein Abruf `gh run view 49763367203` und `git show origin/main:...` statt des Gedächtnisses der Hauptsitzung | Lauf rot, Ursache anders als angenommen (siehe oben) |

## Accepted Risks Log

| ID | Risiko | Begründung | Owner-Zeile |
|----|--------|------------|-------------|
| AR-41-03 | Ein Administrator trägt bewusst einen internen DNS-Namen in `attachment_hosts` oder `NC_MCP_ATTACHMENT_HOSTS` ein; der Connector lädt dann von dort (T-41-24, T-42-01-05) | Jede IPv4-Schreibweise und jeder einteilige Name sind jetzt abgelehnt (config.py:812-813 und :798-799); wer den Wert setzt, hat Admin-Rechte in Nextcloud oder in der Deploy-Umgebung. Die Restgrenze ist mit 42-03 dokumentiert: docs/hardening.md:121-125 und die DE- und FR-Fassungen, docs/threat-model.md:380-387. Mit der Behebung von L-41-02 ist die erklärte Regel jetzt auch für Kurz- und Hexschreibweisen erfüllt | Disposition accept in den Plänen 41-05 und 42-01; in 42-03 dokumentiert |

Keine weiteren akzeptierten Risiken. AR-41-01 und AR-41-02 bleiben als Einträge der Phase 41 bestehen und sind von Phase 42 nicht berührt.

## Unregistered Flags

Keine der acht SUMMARYs 42-01 bis 42-08 meldet einen Threat Flag, und keine der Änderungen dieser Phase legt eine neue Netz-, Rechte- oder Schemafläche an: 42-01 verschärft nur einen Parser, 42-02 ändert nur Hinweistexte, 42-03 bis 42-06 ändern Doku, Texte und die Version, 42-07 und 42-08 messen.

Zwei Flächen sind nach dem Verfassen dieses Vertrags dazugekommen und stehen unten im Abschnitt des Audits und in den Nacharbeiten: B-42-09-01 (das neue Store-Hauptbild, CLOSED mit 0b160e9a) und B-42-09-02 (der Store-Pin deckt die Bilder nicht ab, offen bis 0.10.2 nach Owner-Entscheid).

Ein Vorfall gehört trotzdem benannt, weil er nicht in den Threat-Models steht:

| ID | Schwere | Befund | Fundstelle | Status |
|----|---------|--------|------------|--------|
| B-42-08-01 | LOW (Prozess, keine Produktwirkung) | Beim Rückbau des NC35-Volltests kam die Markerliste per grep aus einer stdio-Ausgabe, in der `files_list` die Wurzel von alice zeigte. Dadurch wurden vier Altlasten eines Abnahmelaufs vom 20.11.2026 (Marker abnahme00b4fffc98) gelöscht und aus dem Papierkorb entfernt, die 39-08 bewusst stehen gelassen hatte. Nur Testobjekte im Testkonto alice einer Wegwerf-Instanz, keine Produktdaten; nicht wiederherstellbar | raw/42-08-volltest-nc35.txt:152 `ABWEICHUNG rueckbau-fehlgriff`, Wirkung in :156 (`dateien_wurzel` 68 statt 71, `notizen` 55 statt 56) | CLOSED mit Lehre: Marker nur aus der Kopfzeile des eigenen Laufs nehmen, nie per grep aus einer Listenausgabe |

## Security Audit Trail

| Datum | Ereignis | Ergebnis |
|-------|----------|----------|
| 2026-12-16 | /gsd:secure-phase 41 auf aba21330 | threats_open 0; vier LOW-Befunde L-41-01 bis L-41-04 offen an den Owner |
| 2026-12-16 | Owner-Entscheid D-42-01 bis D-42-04: alle vier LOW-Befunde in 0.10.1 beheben | 42-01 (Parser) und 42-02 (Hinweise) umgesetzt, je mit TDD und Positivkontrollen |
| 2026-12-17 | Vertrag der Phase 42 verfasst (42-09 Task 1) auf cc5a7e16, dazu eine eigene Prüfung der vier LOW-Befunde in je einem anderen Muster als die Umsetzung | threats=32, closed=28, open=0, offen_bis_push=4; L-41-01 bis L-41-04 geschlossen (4/4); ein offener Punkt: die rote CI auf origin/main, Ursache gelesen, Behebung erst durch die CI des Release-Zweiges belegbar |
| 2026-12-17 | `/gsd:secure-phase 42` (State A) auf `8fc5a840`, ASVS 2: jeder der 32 Einträge gegen Code und Protokoll nachgeprüft, die vier LOW-Befunde je in einem dritten Muster gegengeprüft | 28/28 prüfbare Einträge belegt, 4 offen bis zum Push wie gekennzeichnet; drei LOW-Dokumentationsbefunde (A-42-01 bis A-42-03) und ein unregistrierter Flag (B-42-09-01, neues Store-Hauptbild) |
| 2026-12-17 | Push von `main` als `plan/release-0101` (cdf7875e) nach `FREIGABE push-branch antwort=push`, Draft-PR 90, beide CI-Läufe beim ersten Versuch grün | acht von acht Jobs success auf demselben SHA (unit, image, exapp, canary-nc35, integration, codeql, reuse, pip-audit); T-42-09-01 bis T-42-09-04 mit Beleg geschlossen, `threats_offen_bis_push` 4 auf 0; der offene CI-Punkt ist belegt und geschlossen, `main` selbst unverändert |
| 2026-12-17 | Nacharbeiten des Verfassers auf `0b160e9a`: A-42-01 bis A-42-03 berichtigt, B-42-09-01 selbst nachgemessen und mit Commit 0b160e9a geschlossen, Owner-Zeile zum Hauptbild nachgetragen, Lauf der secure-phase als `FREIGABE secure-phase antwort=threats_open=0` festgehalten | A-42-01 bis A-42-03 CLOSED, B-42-09-01 CLOSED; ein neuer LOW-Befund B-42-09-02 (der Store-Pin deckt die Bilder nicht ab), nach Owner-Entscheid vom 17.12. offen bis 0.10.2; threats_open bleibt 0, offen_bis_push bleibt 4 |
| 2026-12-17 | Nachtrag 42-12 auf `05b2b1f0`: Register der Pläne 42-10 bis 42-13 ergänzt, nachdem Fast-Forward, Tag, Signatur und Store-Einreichung gelaufen sind; die fünf Nachweise aus Runbook-Schritt 8 in dieser Sitzung neu gemessen | `threats_total` 32 auf 46, `threats_open` bleibt 0; 42-10 (4) und 42-11 (3) je mit Beleg geschlossen, von 42-12 zwei geschlossen und T-42-12-03 offen bis zum Push des Nachtrags (`threats_offen_bis_push` 1), die vier Einträge von 42-13 offen bis zu den Antworten an die Melder (`threats_offen_bis_42_13` 4); erneuter Lauf von `/gsd:secure-phase 42` an die Hauptsitzung übergeben |
| 2026-12-17 | `/gsd:secure-phase 42`, zweiter Lauf (State A) auf `02295ab4`, ASVS 2: die 14 Einträge der Register 42-10 bis 42-13 gegen Code, Protokoll und eigene Messungen geprüft, die 28 Zitate in einem anderen Muster als der Ausführer, Signatur, Asset, Tag und beide CI-Läufe selbst nachgerechnet | 13 der 14 Einträge belegt, T-42-12-03 von OPEN auf CLOSED berichtigt, die vier Einträge von 42-13 offen wie gekennzeichnet; sechs eigene Befunde C-42-12-01 bis C-42-12-06, davon vier in diesem Lauf geschlossen, C-42-12-03 als Lehre und C-42-12-05 mit B-42-09-02 offen |
| 2026-12-17 | Abschluss 42-13: die fünf Antworten an die Melder nach je eigener Freigabe gepostet und zeichengleich gegengeprüft, kein Ziel geschlossen, fünf Bildordner nach `FREIGABE aufraeumen-shots` gelöscht | T-42-13-01 bis T-42-13-04 CLOSED, `threats_offen_bis_42_13` 4 auf 0; Befund C-42-12-04 mit der Löschung geschlossen, `findings_open.low` 4 auf 3; der Umfang der Behebung für 0.10.2 nach Befund C-42-12-05 erweitert; die Gates aus 42-RULES C erneut gefahren |
| 2026-12-17 | `/gsd:secure-phase 42`, dritter Lauf (State A) auf `284e877e`, ASVS 2: nur der Abschluss durch 42-13 geprüft, die fünf Kommentare selbst aus der GitHub-API geholt (Autor, Zeit, Länge, sha256, genau einer je Ziel, kein Ziel geschlossen), die Löschung im Dateisystem nachgesehen, der Regelverstoß und die Mengenaussage der Gates nachgerechnet | T-42-13-01 bis T-42-13-04 bestätigt geschlossen, `threats_open: 0` im geschlossenen Zustand ehrlich; vier eigene LOW-Befunde E-42-13-01 bis E-42-13-04, davon E-42-13-04 in diesem Lauf geschlossen, `findings_open.low` 3 auf 6; kein CRIT, HIGH oder MEDIUM, `block_on: high` nicht berührt |

## Audit /gsd:secure-phase 42 (17.12.2026, Stand 8fc5a840)

Geprüft wurde nicht der Text dieses Vertrags, sondern jede Behauptung gegen Code, Protokoll und einen eigenen Lauf. Die Programme liegen im Scratchpad (`check_hints.py`, `check_parser.py`, `cites.py`, `png_chunks.py`, `png_meta.py`, `exif_thumb.py`), keine Implementierungsdatei wurde angefasst.

### Ergebnis je Gruppe

| Gruppe | Ergebnis | Beleg des Audits |
|--------|----------|------------------|
| T-42-01-01 bis -04 | bestätigt | config.py:779, :793, :798-799, :812-813, :830, :836-848, :862-867 je wörtlich an der genannten Zeile; eigener Lauf siehe unten |
| T-42-01-05 (accept) | bestätigt | AR-41-03 im Log, docs/hardening.md:121-125 ("What remains: the list checks the name, not the address it resolves to"), docs/threat-model.md:380-387 (Restrisiko 7), DE- und FR-Fassung je mit Restgrenze |
| T-42-02-01 bis -04 | bestätigt | eigener Scan über die kompilierten Konstanten (drittes Muster): 0 Öffnen-Imperative außerhalb der benannten Ausnahmen, Positivkontrolle 4/4; FREIGABE 42-02-umfang steht wörtlich in raw/42-freigaben.txt:2 |
| T-42-03-01 bis -03 | bestätigt | raw/42-03-doku.txt:6, :9, :11, :17, :21, :88, :89 je an der zitierten Zeile |
| T-42-04-01 bis -03 | bestätigt | raw/42-04-faktencheck.txt:27, :99, :136; eigene Zählung der Schließwörter über `origin/main..main` = 0 |
| T-42-05-01 bis -03 | bestätigt | eigener Lauf von `scripts/check_tool_budget.py` auf 8fc5a840: 28 Werkzeuge, 19571 Bytes, größtes files_upload 1398, gleich der Zeile raw/42-05-budget.txt:3; Pin-Test grün (siehe Gate unten) |
| T-42-06-01 bis -03 | bestätigt | alle fünf Versionsstellen auf 8fc5a840 gelesen: pyproject.toml:3, src/mcp_connector/__init__.py:7, appinfo/info.xml:116 und :196, uv.lock:613 je `0.10.1`; eigener Grep über die sieben Entwürfe: claude=0, session_=0, anthropic=0, Attributions-Trailer=0, Schließwörter=0, Dash=0 (Positivkontrolle auf einer gepflanzten Datei meldet 1); die fünf `@` stehen nur in den Merksätzen der Entwürfe, nie im Posttext |
| T-42-07-01 bis -04 | bestätigt | raw/42-07-volltest-nc34.txt:8, :9, :84, :86, :92, :93, :99, :245, :249-250, :251, :252, :254, :294, :295, :351 je an der zitierten Zeile; `docker ps` heute 0 |
| T-42-08-01 bis -03 | bestätigt | raw/42-08-volltest-nc35.txt:96, :102, :152, :156, :227, :254, :255, :270, :272; `git ls-files` des Phasenordners ohne .md und .txt = 0 Dateien |
| T-42-09-01 bis -04 | offen wie gekennzeichnet, zulässig | siehe "Bewertung der vier Einträge bis zum Push" |

Gate dieses Audits auf 8fc5a840: `pytest tests/unit/test_store_texts_frozen.py tests/unit/test_attachment_hosts.py tests/contract/test_hints_address_the_user.py tests/unit/test_exapp_env_setup.py` = 357 passed, exit 0.

### Gegenproben der vier LOW-Befunde, je in einem dritten Muster

| Befund | Muster dieses Audits | Ergebnis |
|--------|----------------------|----------|
| L-41-01 | Zeichenkettenkonstanten aus den kompilierten Code-Objekten (`compile` plus `co_consts`), nicht der Syntaxbaum des Vertragstests und nicht das lexikalische Muster des Vertrags; Suchmuster absichtlich weiter (open, go to, navigate, visit, browse, click, view sowie web interface, in a browser, in the browser, in Nextcloud) | 138 Dateien, kein Öffnen-Imperative an ein Modell; alle 71 weiten Treffer sind "Ask the user ..."-Sätze, Beschreibungen ("is locked in Nextcloud"), Einzelwörter aus Schlüsseln oder stehen in den benannten Ausnahmen. Positivkontrolle meldet 4 von 4 gepflanzten Sätzen |
| L-41-02 | kombinatorischer Korpus (alle Punkt-Kombinationen aus 16 Zahlschreibweisen, Länge 1 bis 4) statt einer Liste von 18 Werten, geprüft an drei Stellen: Umgebungsweg `config.attachment_hosts`, Admin-Formular `exapp.config_values._attachment_hosts` und am Verbraucher `tools.files._openai_download_url` | 69904 Schreibweisen, env angenommen=0, Formular angenommen=0, am Verbraucher vertraut=0. Positivkontrolle `files.example.co` wird auf allen drei Wegen angenommen |
| L-41-03 | `unicodedata` als Orakel (NFKC und `casefold`) statt `str.lower()` | 172 Zeichen fallen unter dieses weitere Orakel, 172 davon werden verworfen, 0 angenommen; der Grund nennt den Wert nicht. Positivkontrolle: `kevil.example.com` als reiner ASCII-Name bleibt angenommen |
| L-41-04 | Syntaxbaum von `parse_attachment_hosts` plus Zähler auf `_host_entry_reason`, ganz ohne Uhr | zwei Schleifen, Dedup über ein `set`, die 20er-Grenze in Schleife 1, die Label-Prüfung ausschließlich in Schleife 2; 200000 Einträge (3888889 Bytes) kosten 0 Label-Prüfungen. Kontrolle: bei 5 Einträgen zählt der Zähler 5 |

Alle vier Befunde sind damit in einem dritten Muster bestätigt geschlossen.

### Bewertung der vier Einträge bis zum Push (T-42-09-01 bis -04)

Zulässig, mit einer Auflage an die Lesart. Die vier Einträge mindern eine Handlung, die noch nicht stattgefunden hat; eine Minderung kann vor der Handlung weder vorhanden noch abwesend sein. Sie sind einzeln gekennzeichnet, stehen in `threats_offen_bis_push: 4` zusätzlich maschinenlesbar im Frontmatter, und die Verify-Zeile von 42-09 Task 4 erzwingt je Job eine `CI`-Zeile und `CI_SHA`.

Die Auflage: `threats_open: 0` allein ist keine Freigabe. T-42-09-02 schließt ausgerechnet gegen diese Zahl, das ist zirkulär, wenn jemand nur sie liest. Wer die Push-Entscheidung trifft, muss `threats_offen_bis_push` mitlesen. Heute gemessener Stand der beiden Einträge, die ohne Push prüfbar sind: `origin/main..main` = 63 Commits, Autor und Committer durchgehend `street1983nk <k.cherif@outlook.de>`, 0 fremde, 0 Attributions- oder Session-Trailer, 0 Schließwörter vor einer Nummer. Die `PRUEFUNG`-Zeile wird also voraussichtlich sauber ausfallen, geschrieben ist sie noch nicht.

### Bewertung des offenen CI-Punkts

Die Begründung des Vertrags trägt, in jedem Schritt am Code nachgeprüft:

* `git show origin/main:src/mcp_connector/tools/files.py` enthält `_changed_this_second` dreimal, `main` ebenfalls dreimal; der Unterschied der Datei zwischen beiden Ständen (43 Zeilen) betrifft die Azure-Hostliste, die Zusatzliste, den Hinweistext und die zwei neuen Fehlerzweige aus 42-07, nicht die Sekundensperre.
* Auf `origin/main` hat `test_read_then_update_round_trip_uses_the_returned_etag` (dort ab Zeile 250) kein `asyncio.sleep`; der ConflictError ist die Sperre selbst.
* Auf `origin/main` steht im zweiten Test zwischen dem erfolgreichen Schreiben (dort :352-359) und den beiden Ablehnungen (:370, :388) keine Wartezeit; die zweite prüft auf `match="not a Word"` und kann unter der Sperre nicht eintreten.
* Auf `main` fügt genau ein ungepushter Commit (a70ca9a3) die zwei fehlenden Wartezeiten ein: tests/integration/test_files_roundtrip.py:305 (Kommentar :303-304) und :421 (Kommentar :419-420), vor der Prüfung `match="not a Word"` auf :441. Gezählt: 3 Wartezeiten auf `origin/main`, 5 auf `main`.

Die rote CI belegt also einen Testrückstand des veröffentlichten Standes, keine fehlende Minderung. Den Punkt als offen zu führen statt den Release zu blockieren ist richtig; die Auflage aus 42-RULES I (bleibt `integration` auf dem Release-Zweig rot: anhalten, kein Fast-Forward, kein Tag) bleibt bestehen und wird nicht gelockert.

### Unregistrierter Flag aus einer Änderung nach dem Vertrag

| ID | Schwere | Befund | Fundstelle | Status |
|----|---------|--------|------------|--------|
| B-42-09-01 | LOW (Information Disclosure, öffentliches Store-Bild) | Commit `8fc5a840` setzt den ersten `<screenshot>` in appinfo/info.xml auf `docs/screenshots/connections-0101.png` und legt dieses PNG an. Die URL ist unbedenklich (gleiches Schema, gleicher Host `raw.githubusercontent.com`, gleiches Konto, gleiches Repo, gleicher Zweig `main`, gleiches Verzeichnis, nur der Dateiname wechselt, und zwar genau nach der Regel in docs/store-submission.md:206, weil der Store-Spiegel eine einmal geholte URL nie neu holt). Die Datei ist ein echtes PNG (1344x756, keine Bytes nach IEND) und zeigt eine Marketinggrafik ohne Konto- oder Instanzdaten; der eingebettete Vorschau-Daumen zeigt dasselbe Bild, also kein unbeschnittenes Original. Sie trägt aber als einzige Bilddatei des Repos rund 31 KB Metadaten: ein zTXt "Raw profile type APP1" (Exif mit `Software=Picasa`, `ImageUniqueID=da64bf45d669f6bb0000000000000000` und einem 3677-Byte-JPEG-Daumen) und ein caBX-Kasten von 26501 Bytes mit C2PA-Herkunftsdaten von "Google Media Processing Services" samt Google-Zertifikaten und Zeitstempeln 2026-12-16T17:35Z, 17:42Z, 2026-12-17T07:25Z und 08:19Z. connections-v2.png und admin-settings-0.10.1.png enthalten nur IHDR, IDAT und IEND | appinfo/info.xml:146, docs/screenshots/connections-0101.png, Vergleich mit docs/screenshots/connections-v2.png | CLOSED mit Commit 0b160e9a, eigene Nachmessung im Abschnitt "Nacharbeiten nach dem Audit" |

Dazu drei Punkte, die mit diesem Bild zusammenhängen und vor dem Push zu entscheiden sind:

1. Der Pin aus T-42-05-02 greift hier nicht: tests/unit/test_store_texts_frozen.py:53 friert nur `summary` und `description` ein, nicht `screenshot`. Der Pin-Test ist deshalb weiter grün (eigener Lauf), hat die Änderung aber auch nicht bemerkt.
2. In raw/42-freigaben.txt steht keine Zeile zum neuen Store-Hauptbild. Für den Store-Text gibt es `FREIGABE store-text antwort=K` (:3-4), für das Adminbild `FREIGABE 42-07-adminbild` (:5) und `FREIGABE 42-07-altbild` (:12), für das Hauptbild nichts.
3. docs/store-submission.md:446 verlangt für jeden `<screenshot>` einen Beleg, dass die URL 200 antwortet. Der ist für `connections-0101.png` erst nach dem Push möglich und gehört vor den Tag.

### LOW-Befunde an der Belegführung dieses Vertrags

Keiner davon ist eine Lücke im Code; alle drei betreffen Zitate, die der Verfasser nachziehen sollte, damit ein Leser sie wörtlich wiederfindet (Regel 11.12.).

| ID | Befund | Wortlaut in der Datei |
|----|--------|-----------------------|
| A-42-01 | Der Vertrag zitiert `raw/42-09-sicherheit.txt` an drei Stellen sinngemäß statt wörtlich; ein `grep -F` auf das Zitat findet nichts | T-42-01-01 zitiert `AUDIT L-41-02 ip_schreibweisen=18 durchgelassen=0`, in der Datei steht :18 `AUDIT L-41-02 gesamt ip_schreibweisen=18 durchgelassen=0 kontrolle_echter_name_angenommen=ja`. T-42-02-01 und die LOW-Tabelle zitieren `AUDIT L-41-01 treffer=0 positivkontrolle=4/4`, in der Datei steht :15 `AUDIT L-41-01 grep_muster treffer=0 positivkontrolle=4/4 docstrings_ausgenommen=ja`. T-42-06-02 zitiert `ENTWUERFE dateien=7 claude=0 session=0 ...`, in der Datei steht :36 `ENTWUERFE dateien=7 (42-06-antwort-59/84/88/89/pr54.md, 42-06-pr-text.md, 42-06-release-notes.md) claude=0 session=0 ...` |
| A-42-02 | Die Zählung je Datei in raw/42-09-sicherheit.txt:16 stimmt nicht mit der Umsetzung überein | Dort steht `dateien_mit_nutzersatz=5/5 (caldav 2, carddav 2, dav 8, forms 1, mail 1)`; gezählt im Code hat dav.py sechs "Ask the user"-Sätze, wie raw/42-02-hinweise.txt:95 (`SUMME aenderungen=18 caldav=2 carddav=2 dav=6 ...`). Die Gesamtsumme 18 über sieben Dateien stimmt (Commit 98dd58d5 ändert genau diese sieben Quelldateien) |
| A-42-03 | Zwei Zeilenbereiche sind um eine Zeile versetzt | T-42-01-05 und AR-41-03 nennen docs/hardening.md:122-126 für den Satz "What remains: the list checks the name, not the address it resolves to"; der Satz beginnt auf :121. T-42-03-01 nennt docs/threat-model.md:383, der Restrisiko-Punkt 7 steht auf :380-387 |

### Was dieses Audit nicht abdeckt

Der volle Satz aus 10232 Unit- und Vertragstests wurde nicht erneut gefahren; die Belege dafür stammen aus raw/42-05-budget.txt:24 und raw/42-06-abschluss.txt:29 auf einem älteren Stand. Seit cc5a7e16 haben sich nur `.planning`, appinfo/info.xml (eine Zeile) und das neue PNG geändert, und die vier Tests, die info.xml lesen und die Version prüfen, laufen hier grün.

## Nacharbeiten nach dem Audit (17.12.2026, Stand 0b160e9a)

Jeder Befund des Audits ist nachgegangen worden, auch die drei LOW-Befunde an der Belegführung (Owner-Regel 17.12.: jedem Befund nachgehen, nichts aus Bequemlichkeit annehmen). Die Messungen unten sind eigene Messungen dieses Plans, nicht übernommene Zahlen.

| Befund | Nacharbeit | Status |
|--------|------------|--------|
| A-42-01 (drei Zitate nicht wörtlich) | Alle drei Zitate wörtlich nachgezogen und mit Zeilennummer versehen: T-42-01-01 zitiert jetzt raw/42-09-sicherheit.txt:18, T-42-02-01 und die LOW-Tabelle :15, T-42-06-02 :36 samt Klammer mit den sieben Dateinamen. Gegenprobe: `grep -F` auf jedes der drei Zitate findet die Zeile in raw/42-09-sicherheit.txt | CLOSED |
| A-42-02 (Zählung "dav 8") | Berichtigt. Die 8 war kein Zählfehler, sondern ein zu grobes Muster: das Auditprogramm zählte `"Ask the user"` plus `"The user "`, und die zwei zusätzlichen Treffer in dav.py (:382 und :386) sind Docstring-Prosa über das `user`-Segment der DAV-URL, also gar keine Hinweise. Gemessen je Datei: caldav 2+0, carddav 2+0, dav 6+2, forms 1+0, mail 1+0. Maßgeblich sind die sechs Stellen in dav.py aus raw/42-02-hinweise.txt:95 (`SUMME aenderungen=18 caldav=2 carddav=2 dav=6 clients_forms=1 mail=1 chatgpt=4 tools_forms=2`). Die Zeile raw/42-09-sicherheit.txt:16 trägt jetzt die aufgeschlüsselte Zahl, darunter eine `BERICHTIGUNG`-Zeile mit dem Grund | CLOSED |
| A-42-03 (zwei Fundstellen um eine Zeile versetzt) | Berichtigt an vier Stellen: docs/hardening.md:121-125 statt :122-126 (T-42-01-05, AR-41-03), docs/hardening.md:112-125 statt :112-126 (T-42-03-01), docs/threat-model.md:380-387 statt :383 (T-42-01-05, T-42-03-01). Selbst gegengelesen: der Satz "What remains: the list checks the name, not the address it resolves to" beginnt auf hardening.md:121, der Restrisiko-Punkt 7 steht auf threat-model.md:380-387 | CLOSED |
| B-42-09-01 (Metadaten im neuen Store-Hauptbild) | Behoben mit Commit `0b160e9a` "fix(42-09): the new store screenshot carries pixels only, no metadata". Eigene Nachmessung über die PNG-Kästen beider Stände (Programm raw/42-09-png_check.py.txt, der frühere Stand per `git show 8fc5a840:docs/screenshots/connections-0101.png`): vorher `IHDR:13, sBIT:3, zTXt:4332, caBX:26501, IDAT:852204, IEND:0`, 884381 Bytes; nachher `IHDR:13, IDAT:852204, IEND:0`, 853509 Bytes; entfernte Metadaten 30836 Bytes plus 36 Bytes Kastenköpfe. Der Pixelstrom ist byteweise identisch (sha256 des zusammengesetzten IDAT `6afd4da134287914...` vorher wie nachher), 1344x756 unverändert, nichts nach IEND. Gegenprobe über alle neun PNG unter docs/screenshots: keine Datei trägt noch einen fremden Kasten | CLOSED |

### Neuer Befund: der Store-Pin deckt die Bilder nicht ab

| ID | Schwere | Befund | Fundstelle | Status |
|----|---------|--------|------------|--------|
| B-42-09-02 | LOW (Repudiation, öffentliche Store-Angabe ohne Pin) | Der eingefrorene Store-Text schützt nur Text: `tests/unit/test_store_texts_frozen.py:53` setzt `_STORE_TAGS = ("summary", "description")`, der SHA-Pin `ec397832` deckt die `<screenshot>`-Einträge nicht ab. Der Bildwechsel in Commit 8fc5a840 lief deshalb an jedem Test vorbei, der Pin-Test blieb grün. Selbst nachgelesen: `_STORE_TAGS` nennt genau diese zwei Marken, `EXPECTED_COUNT = 6` zählt nur die Textkinder | tests/unit/test_store_texts_frozen.py:49-53 | OFFEN, Behebung in 0.10.2 nach Owner-Entscheid vom 17.12.2026; Umfang nach Befund C-42-12-05 erweitert, siehe Abschnitt "Abschluss von 42-13" |

Owner-Entscheid vom 17.12.2026 auf den Vorschlag "als Befund aufnehmen und in 0.10.2 schliessen, damit der Release jetzt nicht groesser wird": "Ok". Jetzt wird nichts umgebaut.

Vorschlag für 0.10.2, zur Entscheidung des Owners: die `<screenshot>`-Einträge in den Pin aufnehmen (zweite Markenliste plus eigener SHA), und zusätzlich einen Test, der jede PNG unter `docs/screenshots` auf ausschließlich `IHDR`, `IDAT` und `IEND` prüft. Der zweite Teil ist der wirksamere von beiden: er hätte die 31 KB Exif- und C2PA-Daten dieses Bildes von selbst gemeldet, ohne dass jemand an einen Pin denken muss, und er kostet keinen Netzzugriff. Begründung für "nicht jetzt": die Änderung läge in `tests/`, also in genau dem Stand, auf dem beide Volltests und alle Gates bereits gelaufen sind; eine Teständerung nach der Abnahme und unmittelbar vor dem Push widerspricht "Sorgfalt vor Tempo", und der Befund selbst ist kein fehlender Schutz im Erzeugnis, sondern eine fehlende Fangleine.

### Freigaben und Restschritte zum neuen Store-Hauptbild

- Die fehlende Owner-Zeile ist nachgetragen: `FREIGABE 42-09-hauptbild` in raw/42-freigaben.txt, Wortlaut "Beim Release bitte das Hauptbild im Store aendern" und auf Rückfrage "Es soll das vorhandene ersetzen". Das zweite Bild `connections-page-v2.png` bleibt stehen, das alte `connections-v2.png` bleibt im Repo (Store-Historie, der Spiegel holt eine einmal geholte URL nie neu).
- Der Beleg nach docs/store-submission.md:446, dass jede `<screenshot>`-URL mit 200 antwortet, ist für `connections-0101.png` erst nach dem Push möglich. Er gehört vor den Tag und ist für den Release-Schritt eingeplant (42-10); die Push-Vorlage an den Owner nennt ihn ausdrücklich.

## Sign-Off

Der Vertrag trägt `threats_open: 0`, bestätigt durch den Lauf von `/gsd:secure-phase 42` am 17.12.2026 (State A, Stand 8fc5a840, SECURED; raw/42-freigaben.txt `FREIGABE secure-phase antwort=threats_open=0`). Keine offene CRIT-, HIGH- oder MEDIUM-Feststellung. Die vier LOW-Befunde der Phase 41 sind in 0.10.1 behoben und hier je mit Fundstelle und eigener Messung geschlossen; keiner ist akzeptiert worden. Die drei Belegbefunde des Audits (A-42-01 bis A-42-03) und der unregistrierte Flag B-42-09-01 sind nachgearbeitet und geschlossen.

**`threats_open: 0` allein ist keine Freigabe.** T-42-09-02 schließt ausgerechnet gegen diese Zahl; wer nur sie liest, liest im Kreis. Wer über den Push entscheidet, muss `threats_offen_bis_push: 4` mitlesen (Auflage des Audits vom 17.12.2026). Dieser Satz steht auch in der Push-Vorlage an den Owner.

Die vier Einträge von 42-09 sind am 17.12.2026 geschlossen: `PRUEFUNG` sauber, Push von cdf7875e als `plan/release-0101`, Draft-PR 90, acht von acht CI-Jobs grün auf `CI_SHA cdf7875e77abfca9a393eada641a1ea3aaf7ed1a`, keine Wiederholung. Kein Eintrag des damaligen Registers von 32 Einträgen ist mehr offen. (Nach dem Nachtrag 42-12 gilt das für 42 der 46 Einträge: T-42-12-03 ist mit dem Push vom 17.12.2026 belegt geschlossen, die vier Einträge von 42-13 sind offen.)

Offen bleibt ein LOW-Befund, bewusst und mit Owner-Entscheid: B-42-09-02 (der Store-Pin deckt die `<screenshot>`-Einträge nicht ab) wird in 0.10.2 geschlossen, nicht in diesem Release.

Was dieser Vertrag nicht freigibt: Fast-Forward von `main`, Tag `v0.10.1`, Signatur und Store-Einreichung brauchen je eine eigene Owner-Antwort (42-RULES F). `main` steht unverändert auf 2d3f5564, der geprüfte Stand liegt nur auf dem Release-Zweig.

Offen bleibt die rote CI auf `origin/main`. (Überholt und hier nur als Zeitdokument des Vormittags stehengelassen: auf dem Fast-Forward-Stand 37d32e6d sind alle acht Jobs grün, Lauf 50043257724 conclusion success, beendet 11:40:09Z und damit vor dem Tag-Push um 11:53:46Z; auf dem Nachtragsstand 32f1b3c0 ebenso, Lauf 50065561026. Beide Läufe sind im zweiten Auditlauf selbst abgerufen.) Die Ursache ist gelesen, die Behebung ist nicht belegt. Deshalb ist dieser Vertrag kein Freibrief für den Push: gepusht wird erst nach dem Lauf von `/gsd:secure-phase 42` durch die Hauptsitzung und nach der Owner-Antwort `FREIGABE push-branch`, und `main` zieht in 42-10 erst weiter, wenn alle acht CI-Jobs auf demselben SHA grün stehen.

## Nachtrag 42-12: die Register 42-10 bis 42-13 (17.12.2026)

Dieser Nachtrag ergänzt den Vertrag um die vier Register der Pläne, die beim Verfassen am Vormittag des 17.12.2026 noch nicht gelaufen waren. Gezählt wird jetzt: `threats_total` 46 (32 aus 42-01 bis 42-09, dazu 4 aus 42-10, 3 aus 42-11, 3 aus 42-12 und 4 aus 42-13), `threats_open` bleibt 0, `threats_offen_bis_push` steht auf 1 (T-42-12-03, der Push dieses Nachtrags) und `threats_offen_bis_42_13` auf 4 (die vier Einträge von 42-13, die mit den Antworten an die Melder schließen).

Was den Satz "Was dieser Vertrag nicht freigibt" im Sign-Off oben einholt: Fast-Forward von `main`, Tag `v0.10.1`, Signatur und Store-Einreichung sind je nach eigener Owner-Antwort gelaufen (`FREIGABE merge-main`, `FREIGABE tag-v0.10.1`, `FREIGABE signatur`, `FREIGABE submit`, je mit wörtlicher ANTWORT-Zeile in raw/42-freigaben.txt). `main` steht nicht mehr auf 2d3f5564, sondern auf 37d32e6d5b06754ac19fd098d397424285dd5a12, und der Tag v0.10.1 zeigt auf denselben Commit. Der Satz oben bleibt als Zeitdokument des Vormittags stehen, er ist durch diesen Abschnitt überholt und nicht gelöscht.

Die fünf Nachweise aus Runbook-Schritt 8 sind am 17.12.2026 zwischen 12:50Z und 12:52Z neu gemessen, nicht aus einer Zusammenfassung übernommen: Katalog (`appapi_apps.json`, 0.10.1 als jüngster von 35 Releases), Asset (302 dann 200, 82774 Bytes), Image (OCI-Index mit linux/amd64 und linux/arm64), Tagliste (37 Tags, 0.10.1 genau einmal) und Autor-Adresse (Katalog gleich `appinfo/info.xml` am Tag), dazu die Detailseite und beide Store-Bilder. Belege: raw/42-12-nachweise.txt:12 bis :19, je mit einer eigenen Positivkontrolle gegen eine erfundene Id, ein erfundenes Asset, einen erfundenen Tag, eine erfundene Adresse oder eine erfundene Fassung.

**Übergabe an die Hauptsitzung:** Nach diesem Nachtrag läuft `/gsd:secure-phase 42` erneut (State A), wie es 42-RULES J verlangt, bevor ROADMAP und STATE die Phase abhaken. Der Ausführer startet diesen Lauf nicht selbst; er ist Teil der Übergabe an die Hauptsitzung, zusammen mit dem Push des Nachtrags nach `FREIGABE push-nachtrag`.

Unverändert offen und bewusst so: der LOW-Befund B-42-09-02 (der Store-Pin deckt die `<screenshot>`-Einträge nicht ab) schließt nach Owner-Entscheid vom 17.12.2026 erst in 0.10.2.

**`threats_open: 0` allein ist auch hier keine Freigabe.** Wer über den Push des Nachtrags entscheidet, musste `threats_offen_bis_push: 1` mitlesen; der Push ist am 17.12.2026 belegt gelaufen, der Wert steht jetzt auf 0, und wer die Phase abhakt, musste `threats_offen_bis_42_13: 4` mitlesen; dieser Wert steht seit dem Abschluss von 42-13 am 17.12.2026 ebenfalls auf 0, siehe den Abschnitt "Abschluss von 42-13".

## Audit /gsd:secure-phase 42, zweiter Lauf (17.12.2026, Stand 02295ab4)

Dieser Lauf prüft den Nachtrag: die 14 Einträge der Register 42-10 bis 42-13 (Zeilen 135 bis 169 dieses Standes), die Frage, ob `threats_open: 0` nach dem Nachtrag noch ehrlich ist, und die zwei Punkte, die der Ausführer selbst gemeldet hat. Die 32 Einträge von 42-01 bis 42-09 sind nicht erneut vollständig geprüft; geprüft ist, ob ihr Codebeleg heute noch steht: `git diff --name-only v0.10.1..main` nennt außerhalb von `.planning` genau `docs/store-submission.md`; `src/mcp_connector/config.py` und `tests/unit/test_store_texts_frozen.py` sind byte-gleich zum Tag, und die zitierten Zeilen config.py:779, :793, :812-813, :830, :836-838, :862-867 stehen wörtlich dort. Programme dieses Laufs liegen im Scratchpad (`pruefe.sh`, `zitate.tsv`, `edit.awk`); keine Implementierungsdatei wurde angefasst.

### Zitatprüfung in einem anderen Muster

Der Ausführer meldet `ZITATE geprueft=31 fehler=0` (raw/42-12-nachweise.txt:27), gemessen mit `grep -nF` über die ganze Datei und einem Vergleich der Zeilennummer. Dieser Lauf dreht das Muster um: er holt die Zeile mit `awk NR==n` genau an der genannten Nummer und prüft das Zitat als Teilzeichenkette dieser einen Zeile (Shell-Containment), zählt daneben die Vorkommen in der Datei und unterscheidet so zwischen "fehlt" und "steht, aber woanders".

Ergebnis über 28 Zitate der 14 neuen Einträge: `ERGEBNIS ok=28 zeile_falsch=0 fehlt=0`. Drei Kontrollen zeigen, dass die Prüfung nicht stumm ist: eine erfundene Variante der CI-Zeile meldet `FEHLT`, die TAG-Zeile an der Nummer der MAIN-Zeile meldet `ZEILE-FALSCH 42-10-release.txt:64 steht_aber_auf=87`, ein echtes Zitat an seiner Zeile meldet `OK`. Die Behauptung des Ausführers trägt damit auch in einem fremden Muster.

### Ergebnis je Eintrag

| Eintrag | Ergebnis | Beleg dieses Laufs |
|---------|----------|--------------------|
| T-42-10-01 | bestätigt | Zitate :73, :64, :86, :87 je an der Zeile; unabhängig: `git cat-file -t v0.10.1` = commit, `git rev-parse v0.10.1` = 37d32e6d, `git tag --points-at 37d32e6d` nennt genau v0.10.1, `git ls-remote --tags origin v0.10.1` denselben SHA; Lauf 50043257724 conclusion success auf headSha 37d32e6d, beendet 11:40:09Z und damit vor dem Tag-Push 11:53:46Z (eigener Abruf) |
| T-42-10-02 | bestätigt | Zitate :61, :57 je an der Zeile; unabhängig: 2d3f5564, cdf7875e, 37d32e6d und 32f1b3c0 sind je Vorfahr von `origin/main` (`git merge-base --is-ancestor`), also kein force und keine umgeschriebene History |
| T-42-10-03 | bestätigt, selbst nachgemessen | Zitate :85, :94 und raw/42-12-nachweise.txt:13, :15 je an der Zeile; eigener Download des veröffentlichten Assets: 82774 Bytes, sha256 7711c7605e9f4df274b921313e947634b057c67a602c65bba71b429008bfde3b, gleich der Protokollzeile |
| T-42-10-04 | bestätigt, selbst nachgemessen | Zitate :83, :97, :12 je an der Zeile; `git show v0.10.1:CHANGELOG.md`, `.de.md`, `.fr.md` tragen je `## [0.10.1] - 2026-12-17`; im heruntergeladenen Archiv selbst: 8 Einträge, `<version>0.10.1</version>` genau einmal, `## [0.10.1] - 2026-12-17` genau einmal |
| T-42-11-01 | bestätigt, in einem eigenen Muster | Zitate :14, :15, :16 je an der Zeile; eigene Gegenprobe ohne den privaten Schlüssel: öffentlicher Schlüssel aus `~/.nextcloud/certificates/mcp_connector.crt`, frisch geladene `.sig` (512 Bytes) vom Release, `openssl dgst -sha512 -verify` meldet `Verified OK` exit=0; Negativkontrolle mit einem gepflanzten Byte an Stelle 40001 meldet `Verification failure` exit=1 |
| T-42-11-02 | bestätigt, mit einem Zusatzbefund | Zitate :19, :32, :34 je an der Zeile; eigener breiter Scan über die 136 committeten Dateien der Phase, siehe "Eigener Geheimnis-Scan"; Zusatzbefund C-42-12-03 betrifft die Vollständigkeit der Zählung, nicht das Ergebnis |
| T-42-11-03 | bestätigt | Zitat :26 an der Zeile, `FREIGABE submit antwort=workflow` in raw/42-freigaben.txt:33 mit dem Wortlaut auf :34; unabhängig: die Detailseite des Stores antwortet 200 und nennt 0.10.1, 0.10.0 kein einziges Mal |
| T-42-12-01 | bestätigt, eigene Nachmessung statt übernommener Zahl | siehe "Nachmessung der Runbook-Zahlen" und "BEFUND 42-12-01" |
| T-42-12-02 | bestätigt | Zitat :14 an der Zeile; eigener Scan siehe unten: kein Store-Token, kein Schlüsselmaterial, keine Base64-Signatur, keine echten Zugangsdaten in den committeten Dateien |
| T-42-12-03 | von OPEN auf CLOSED berichtigt | Owner-Wort raw/42-freigaben.txt:35 und :36, verbindliche Messung raw/42-12-nachweise.txt:62, Nachmessung :64, Push :65, acht grüne Jobs :66 bis :74; unabhängig: `origin/main` und `origin/plan/release-0101` stehen beide auf 32f1b3c0, Lauf 50065561026 conclusion success auf demselben Kopf |
| T-42-13-01 | offen wie gekennzeichnet, zulässig | mindert eine Handlung, die noch nicht stattgefunden hat; kein Kommentar ist gepostet |
| T-42-13-02 | offen wie gekennzeichnet, Voraussetzung belegt | Zitate raw/42-11-store.txt:26 und raw/42-12-nachweise.txt:17 je an der Zeile; die Store-Detailseite nennt 0.10.1 (eigener Abruf) |
| T-42-13-03 | offen wie gekennzeichnet, zulässig | dieselbe Lesart wie T-42-13-01 |
| T-42-13-04 | offen, aber nicht erst künftig: der Zustand besteht heute | Befund C-42-12-04 |

### Antwort auf die Frage, ob `threats_open: 0` hier ehrlich ist

Die Zahl schönt nichts, sie ist aber ohne die beiden Nebenzahlen wertlos, und für genau einen Eintrag trägt das Muster von 42-09 nicht.

Das Muster lautet: eine Minderung für eine Handlung, die noch nicht stattgefunden hat, kann weder vorhanden noch abwesend sein, deshalb zählt der Eintrag nicht in `threats_open`, sondern in eine eigene, maschinenlesbare Nebenzahl. Für T-42-13-01, T-42-13-02 und T-42-13-03 trägt das: es ist kein Kommentar gepostet, kein Issue geschlossen, und jede dieser Handlungen braucht nach dem Register eine eigene Owner-Antwort. Für T-42-12-03 trägt es ebenfalls, und mehr noch: die Handlung hat stattgefunden, der Beleg ist vollständig, der Eintrag ist in diesem Lauf geschlossen worden.

Für T-42-13-04 trägt es nicht. Dort wird keine künftige Handlung gemindert, sondern ein Zustand beschrieben, der jetzt besteht: die Bilder der beiden Testinstanzen liegen noch im Scratchpad. Selbst nachgezählt am 17.12.2026: 6 PNG in `p42/shots` und 54 PNG in `p42/shots08` der Sitzung 691985736293, dazu ein PNG in einem p41-Ordner. Die Minderung dieses Eintrags ist die Löschung, und die ist nicht gelaufen. Richtig ist, dass kein Bild je im Repo lag (`git ls-files` des Phasenordners ohne .md und .txt = 0 Dateien, heute nachgezählt) und dass es sich um lokale Dateien auf dem Rechner des Owners handelt, also um ein LOW-Risiko. Falsch wäre, diesen Eintrag unter derselben Begründung wie die drei anderen zu führen.

Urteil: `threats_open: 0` ist für die 42 Einträge, die eine Eigenschaft des ausgelieferten Standes beschreiben, belegt und ehrlich. Die Zahl allein ist keine Freigabe, und sie ist auch keine Aussage über T-42-13-04. Wer die Phase abhakt, muss `threats_offen_bis_42_13: 4` mitlesen und weiß dann, dass darin ein bestehender Zustand steckt und nicht nur vier Absichten.

### BEFUND 42-12-01, unabhängig nachgeprüft

Der Fix greift. Das Programm raw/42-12-zahlen.py.txt prüft in Zeile 48 `tauglich = pflanze not in haystack`, meldet die Zeile `KONTROLLE zahl=<n> tauglich=ja|nein` und bricht bei `nein` mit `SystemExit(3)` ab, und zwar bevor die Zahl in die geprüften Zeilen wandert. Selbst ausgeführt auf dem heutigen Stand: mit der verbrauchten Zahl 918273645546372819 meldet es `tauglich=nein` und exit 3, mit einer frischen Zahl `tauglich=ja` und nennt sie als fehlend. Die Kontrolle ist also nicht mehr stumm.

Dieselbe Falle steckt an einer weiteren Stelle der Phase nicht: die zweite Zahlenprüfung raw/42-03-zahlen.py.txt pflanzt eine fest verdrahtete 99 gegen die FAKT-Zeilen von raw/42-03-doku.txt; die 99 kommt dort als Token nicht vor (eigene Zählung: 0 Treffer in den 15 FAKT-Zeilen), und die Protokollzeile `KONTROLLE zahlen gepflanzt=99` steht außerhalb des Suchbestands. Die Kontrolle von 42-03 war und bleibt laut. Alle übrigen Positivkontrollen der Phase pflanzen in Scratch-Kopien, nicht in den Suchbestand.

### Nachmessung der Runbook-Zahlen

Die Zeile `ZAHLEN gesamt=86 gefunden=86` ist am heutigen Stand nicht mehr nachspielbar, weil das Programm `git diff -U0 HEAD -- docs/store-submission.md` liest und die zwei Zeilen committet sind; ein Lauf heute sieht 0 hinzugefügte Zeilen (Befund C-42-12-06, LOW, Nachspielbarkeit). Deshalb in einem eigenen Muster nachgemessen: die zwei Zeilen aus `git show 39b372ee -- docs/store-submission.md` gezogen, jedes Zahl-Token mit einem breiteren Muster als dem des Ausführers geschnitten (auch Token, die an einem Buchstaben kleben, also `v0.10.1` als `0.10.1`), 59 verschiedene Token, und jedes als Zeichenkette in den Protokollen gesucht: `ZAHLEN-EIGEN tokens=59 fehlend_alle=0 fehlend_streng=0`. Positivkontrolle mit einer frischen Zahl meldet sie als fehlend. Die zwei Zeilen sind außerdem reines ASCII (eigene Prüfung mit `grep -P` auf Nicht-ASCII: 0 Zeilen).

### Eigener Geheimnis-Scan über die committeten Dateien der Phase

Eigenes, breites Muster, nicht das des Ausführers, über alle 136 Dateien, die `git ls-files` für den Phasenordner nennt (dieser Ordner liegt auf `origin/main` und ist damit öffentlich):

| Suchmuster | Treffer | Bewertung |
|------------|---------|-----------|
| PEM-Köpfe jeder Form (PRIVATE KEY, RSA, EC PARAMETERS, CERTIFICATE, PuTTY-User-Key) | 2 | beide Selbsttreffer: raw/42-12-nachweise.txt:34 und :40 beschreiben das Suchmuster selbst |
| JWT (`eyJ...`) | 0 | kein Treffer |
| Token-Präfixe (ghp_, gho_, ghu_, ghs_, ghr_, github_pat_, AKIA, xox*, sk-) | 0 | kein Treffer, also kein Store- und kein GitHub-Token |
| Basic-Auth in einer URL (`https://user:pass@`) | 0 | kein Treffer |
| Nextcloud-App-Passwort-Form (fünf Gruppen zu fünf Zeichen) | 0 | kein Treffer |
| Base64- oder Hex-Läufe ab 60 Zeichen | 15 verschiedene | 13 sind sha256-Digests (Werkzeug-SHA, Store-Text-Pin ec397832, Asset-Prüfsumme 7711c760, Image-Digest 253b0643, CA-Bündel), 2 sind Scratchpad-Pfade; keine Base64-Signatur |
| Schlüssel-Wert-Paare mit pass/secret/token/api_key/credential | 14 | 8 davon sind Feldnamen in Programmtexten (`access_token`, `client_secret` als Schlüssel ohne Wert) und zwei Regex-Konstanten; die übrigen sind die Talk-Kennung unten |
| HP_SHARED_KEY, NEXTCLOUD_ADMIN, `--password` | nur Variablennamen | kein Wert in einer Datei |

Ergebnis: in den committeten Dateien der Phase steht kein Store-Token, kein Schlüsselmaterial, keine Base64-Signatur und kein echtes Zugangsdatum.

Zur Bewertung der Talk-Kennungen der Wegwerf-Instanz NC34: es ist eine einzige Kennung, `6gqsdmfz`, die Gesprächskennung eines Testgesprächs auf der Instanz unter `http://127.0.0.1:8081`. Sie ist keine Anmeldeinformation und gilt nur zusammen mit einem erreichbaren Server; dieser Server ist ein Wegwerf-Container auf der Rückschleife, nicht erreichbar von außen. Sie steht außerdem nicht erst seit dieser Phase im öffentlichen Repo, sondern seit 35-04, 36-08 und 39-06. Bleibt ein Restpunkt, den dieser Lauf als Lehre notiert und nicht als Leck: eine Gesprächskennung ist für ein offenes Gespräch die Eintrittskarte eines Gastes, deshalb gehört sie in Protokollen maskiert, sobald eine Testinstanz je von außen erreichbar wäre. Für 0.10.1 ist daraus kein Schaden ableitbar.

### Befunde dieses Laufs

| ID | Schwere | Befund | Fundstelle | Status |
|----|---------|--------|------------|--------|
| C-42-12-01 | MEDIUM (Vertragstreue, kein Codemangel) | Der Nachtrag hat drei ältere Sätze nicht eingeholt, die seitdem etwas Falsches behaupten: die Einleitung sagte "Jeder Eintrag des Registers ist damit geschlossen", der Sign-Off "Kein Eintrag des Registers ist mehr offen", obwohl das Register seit dem Nachtrag fünf als offen gekennzeichnete Einträge trägt. Wer nur Einleitung oder Sign-Off liest, bekommt ein falsches Bild, und `threats_open: 0` wirkt dadurch stärker, als es ist | 42-SECURITY.md:27 und :364 (vor der Berichtigung) | CLOSED in diesem Lauf: beide Sätze auf den Stand von 46 Einträgen gebracht, der Nachtrag ist als die maßgebliche Stelle benannt |
| C-42-12-02 | MEDIUM (veralteter Registereintrag) | T-42-12-03 stand als "OPEN bis zum Push des Nachtrags" mit dem Zusatz, die Owner-Antwort `FREIGABE push-nachtrag` stehe noch aus, und das Frontmatter trug `threats_offen_bis_push: 1`. Beides war beim Lesen schon falsch: die Antwort steht in raw/42-freigaben.txt:35, die verbindliche Messung in raw/42-12-nachweise.txt:62 und :64, der Push auf :65, die acht grünen Jobs auf :66 bis :74 | 42-SECURITY.md:7 und :156 (vor der Berichtigung) | CLOSED in diesem Lauf: Eintrag auf CLOSED mit Beleg, `threats_offen_bis_push` auf 0 |
| C-42-12-03 | LOW (Vollständigkeit des Scans, kein Geheimnis) | Das breite Suchmuster des Ausführers hängt an `"token":` und zählt deshalb 6 der 8 Zeilen, die die Talk-Kennung `6gqsdmfz` tragen; raw/42-07-volltest-nc34.txt:154 und :195 führen dieselbe Kennung in der Form `message:6gqsdmfz:496` und sind in der Zeile `SCAN 42-12` nicht genannt. Gezählt werden Treffer eines Musters, nicht Vorkommen einer Kennung | raw/42-12-nachweise.txt:34 gegen raw/42-07-volltest-nc34.txt:137-139, :154, :181-183, :195 | OFFEN als Lehre: Geheimnis-Scans über die Kennung zählen, nicht über ihre Schreibweise; keine Wirkung auf 0.10.1 |
| C-42-12-04 | LOW (Lesart der offenen Einträge) | T-42-13-04 wird mit derselben Begründung nicht gezählt wie die drei anderen Einträge von 42-13, mindert aber keine künftige Handlung, sondern einen Zustand, der heute besteht: 6 plus 54 PNG der Volltests liegen noch im Scratchpad | 42-SECURITY.md:167, eigene Zählung am 17.12.2026 | CLOSED am 17.12.2026: die Minderung ist die Löschung, und sie ist gelaufen. Nach `FREIGABE aufraeumen-shots antwort=loeschen` sind fünf Ordner mit 207 PNG gelöscht, je mit Zählung vorher, `test ! -e` nachher und unberührten Elternverzeichnissen (raw/42-13-antworten.txt, Marker AUFRAEUMEN). Der Befund war berechtigt: T-42-13-04 beschrieb einen bestehenden Zustand und ist deshalb nicht mit derselben Begründung geführt worden wie die drei anderen Einträge |
| C-42-12-05 | LOW (Befund B-42-09-02 ist enger beschrieben als die Lücke) | Der Pin friert `summary` und `description` ein (`_STORE_TAGS`, `EXPECTED_COUNT = 6`). Nicht nur die `screenshot`-Einträge stehen außerhalb: ebenso `name`, `documentation`, die drei `category`, `website`, `bugs`, `repository` und `donation`, also jede weitere Angabe, die der Store öffentlich zeigt. Der Vorschlag für 0.10.2 (zweite Markenliste plus ein PNG-Kastentest) deckt die URL-Felder weiterhin nicht ab | tests/unit/test_store_texts_frozen.py:49-53, appinfo/info.xml:116-160 | OFFEN mit B-42-09-02 in 0.10.2; der Befund ist angenommen, und der Umfang für 0.10.2 ist am 17.12.2026 im Abschnitt "Abschluss von 42-13" entsprechend erweitert worden (nicht nur `screenshot`, sondern auch `name`, `documentation`, die drei `category`, `website`, `bugs`, `repository` und `donation`) |
| C-42-12-06 | LOW (Nachspielbarkeit eines Belegs) | `ZAHLEN gesamt=86 gefunden=86` lässt sich am committeten Stand nicht wiederholen, weil das Programm gegen `git diff HEAD` misst; ein Lauf heute sieht 0 hinzugefügte Zeilen und meldet `ZAHLEN gesamt=0`. Der Beleg ist dadurch an den Augenblick gebunden | raw/42-12-nachweise.txt:23 und :25, raw/42-12-zahlen.py.txt:36 | CLOSED in diesem Lauf durch eine eigene Nachmessung gegen den Commit 39b372ee (59 Token, 0 fehlend) |

Offen blieben aus diesem Lauf drei LOW-Punkte: C-42-12-03 als Lehre an der Belegführung, C-42-12-04 bis zur Löschung in 42-13 und C-42-12-05 zusammen mit B-42-09-02 in 0.10.2. C-42-12-04 ist am 17.12.2026 mit der Löschung geschlossen, das Frontmatter trug die verbliebenen als `findings_open: { crit: 0, high: 0, medium: 0, low: 3 }` (seit dem dritten Auditlauf `low: 6`, siehe dort); keiner davon ist eine fehlende Minderung im ausgelieferten Stand, und keiner hebt `block_on: high`.

### B-42-09-02, Stand der Verschiebung

Die Verschiebung steht sauber: der Befund ist mit Schwere, Fundstelle und Owner-Entscheid im Abschnitt "Neuer Befund" geführt, im Sign-Off, in den Unregistered Flags und im Nachtrag 42-12 je wiederholt, und das Frontmatter trägt ihn als `findings_open: { ..., low: 1 }`. Das Owner-Wort steht wörtlich in raw/42-freigaben.txt:21 mit dem Wortlaut "Ok" auf :22.

Größer geworden ist der Befund nicht, genauer beschrieben gehört er trotzdem: die Beschreibung nennt die `screenshot`-Einträge, die Lücke ist breiter (Befund C-42-12-05). Dazu zwei Beobachtungen ohne eigene Schwere: der Pin steht weiterhin auf `FROZEN_AT = "release 0.10.0"`, obwohl 0.10.1 ausgeliefert ist, was richtig ist, solange die Texte gleich bleiben, aber beim nächsten Textwechsel auffallen muss; und das Feld, das der Pin nicht deckt, ist seit der Einreichung öffentlich wirksam, denn die Store-Seite zeigt jetzt genau das neue Hauptbild (eigener Abruf: beide Rohadressen antworten 200).

### Was dieser Lauf nicht abdeckt

Die 32 Einträge von 42-01 bis 42-09 sind nicht erneut einzeln belegt, sondern nur gegen die Frage geprüft, ob sich der Code seit dem Tag bewegt hat. Die Gates sind nicht erneut gefahren; die Zahlen stammen aus raw/42-12-nachweise.txt:43 bis :49 auf einem Stand, der seit dem Tag keinen Produktcode mehr ändert. Kein Container wurde gestartet, keine Implementierungsdatei angefasst; geändert sind nur dieser Vertrag und nichts sonst.

## Abschluss von 42-13 (17.12.2026)

Dieser Abschnitt schließt die vier Einträge des Registers 42-13 und zieht die zwei Befunde
des zweiten Auditlaufs nach, die den Plan 42-13 betrafen.

### Die fünf Antworten an die Melder

Gepostet wurde erst nach dem Store-Release und erst nach einer eigenen Freigabe je Ziel. Dem
Owner lag jeder der fünf Texte einzeln im Wortlaut vor, je mit Ziel, Zweck, englischem Text
und deutscher Übersetzung; seine Antwort war "Go" auf die Frage "Soll ich die fuenf Antworten
so posten, ohne ein Issue zu schliessen?". Es gab eine Antwort, die alle fünf vorgelegten
Texte deckt; sie ist in raw/42-freigaben.txt nicht zu fünf getrennten Antworten geglättet
worden, weil es fünf getrennte Antworten nicht gab.

| Ziel | Melder | Kommentar-Id | Zeichen | sha256 (12) Freigabe = gepostet | Status danach |
|------|--------|--------------|---------|----------------------------------|---------------|
| PR 54 | Excauboi | 7810207279 | 333 | c227a298efab = c227a298efab | MERGED (seit 14.12., nicht durch diesen Plan) |
| 84 | Excauboi | 7810211725 | 909 | fbd7f6b21933 = fbd7f6b21933 | OPEN |
| 59 | Excauboi | 7810216449 | 317 | 1f52ccb658e5 = 1f52ccb658e5 | OPEN |
| 88 | tylers-username | 7810220783 | 604 | 85c36fb40002 = 85c36fb40002 | OPEN |
| 89 | jlipworth | 7810224492 | 713 | 232c75465eee = 232c75465eee | OPEN |

Kein Ziel ist geschlossen worden. Der Owner hat das ausdrücklich entschieden, mit der
Begründung, dass vier Melder noch nicht bestätigt haben, dass es bei ihnen läuft, und dass
ein Issue vor dieser Bestätigung zuzumachen genau das wäre, was wir anderen vorwerfen
würden.

Gegenproben: jeder Kommentar wurde nach dem Posten aus der GitHub-API zurückgelesen und
Zeichen für Zeichen gegen die übergebene Body-Datei verglichen, dazu die SHA-256 beider
Seiten (`POSTINGS geprueft=5 fehler=0`, Positivkontrolle mit einem um ein Zeichen
veränderten Body meldet UNGLEICH). Je Ziel steht genau ein neuer Kommentar seit
2026-12-17T00:00:00Z, kein Posten wurde wiederholt. Vor dem Posten lief über jeden Body die
Prüfung auf Em-Dash, En-Dash, Schließwort vor einer Nummer, Trailer-Zeile und Erwähnung
mit @; der gepflanzte Kontrollsatz wird erkannt.

Jede Tatsachenbehauptung der fünf Texte ist gegen den ausgelieferten Stand geprüft, nicht
gegen eine SUMMARY: 14 BELEG-Zeilen mit Datei und Zeilennummer in raw/42-13-antworten.txt,
je aus der Datei selbst gelesen statt per grep (`BELEGE geprueft=14 fehler=0`,
Positivkontrolle mit falscher Zeilennummer meldet FEHLER). `git diff --name-only v0.10.1 HEAD
-- src tests appinfo` ist leer, die Zeilennummern gelten daher für 0.10.1 (37d32e6d).

Zur Bitte um eine Store-Bewertung: sie steht nur in 88 und 89. Grundlage ist eine eigene
Messung über alle 143 Kommentare des Repos (GitHub-API, Volltexte, Fehltreffer einzeln
gelesen und verworfen, Positivkontrolle greift): Excauboi wurde am 06.12. und am 11.12.2026
in Issue 66 bereits zweimal gefragt und ist zusätzlich Beitragender mit gemergter PR,
tylers-username und jlipworth wurden nie gefragt. Die Fundstellen stehen als
BEWERTUNGS-FUND-Zeilen im Protokoll, damit die Prüfung beim nächsten Release nicht neu
gemacht werden muss.

### Das Aufräumen der Bildordner (Befund C-42-12-04)

Der Auditor hatte recht: T-42-13-04 beschrieb keinen künftigen Schritt, sondern einen
bestehenden Zustand, und die Minderung war die Löschung. Sie ist am 17.12.2026 nach
`FREIGABE aufraeumen-shots antwort=loeschen` gelaufen (Owner-Wortlaut "Ok deine Empfehlung";
der Unterschied zum Optionsnamen steht unverändert in raw/42-freigaben.txt). Gelöscht sind
fünf Ordner, nicht drei: `p41-shots` (40 Dateien, 39 PNG), `p4105-shots` (37/36),
`p42/shots` der Volltest-Sitzung (6/6), `p42/shots08` (56/54) und `p39sicht/shots` aus Phase
39 (72/72), den erst dieser Plan gefunden hat. Zusammen 211 Dateien, 207 PNG, 25970186
Bytes. Je Ordner Zählung vorher, `test ! -e` nachher mit Exit 0, Elternverzeichnisse
unberührt, Suche nach shots-Ordnern findet jetzt 0.

Das Löschprogramm trägt die fünf Pfade wörtlich, ohne Platzhalter und ohne Wildcard, und
prüft je Pfad vor dem ersten Löschen, dass er unterhalb von `Temp` liegt, tief genug steht,
ein Ordner ist und genau die Zahlen der Owner-Frage trägt; bei jeder Abweichung hätte es
abgebrochen, bevor der erste Ordner fällt. Verloren geht nichts: das ausgelieferte Adminbild
`docs/screenshots/admin-settings-0.10.1.png` ist byte-identisch zu `shots/admin-hell-1280.png`
(sha256 je `59d5af8668099c8d`), die beiden Abnahme-Galerien sind durch die Freigaben und die
SUMMARYs ersetzt. Die lokalen Rückweg-Images `0.10.0-vor4105` und `0.10.0-vor42` bleiben
unberührt.

Nicht gelöscht und bewusst liegen gelassen (BEFUND 42-13-01): sieben `abnahme-*.png` vom
10.12.2026 in `Temp/.playwright-mcp`, die zu Findling gehören und nicht zu diesem Projekt,
sowie die Bildordner anderer Projekte in den Scratchpads. Sie gehören nicht zu D-42-11; der
Owner entscheidet darüber getrennt.

### Erweiterter Umfang für 0.10.2 (Befund C-42-12-05 zu B-42-09-02)

Der Auditor hat den Befund B-42-09-02 zu eng beschrieben gefunden, und das trifft zu. Der
Pin friert nur `summary` und `description` ein (`_STORE_TAGS`, `EXPECTED_COUNT = 6`,
tests/unit/test_store_texts_frozen.py:49-53). Außerhalb stehen nicht nur die
`screenshot`-Einträge, sondern jede weitere Angabe, die der Store öffentlich zeigt
(appinfo/info.xml:116-160). Der Vorschlag für 0.10.2 wird deshalb erweitert und deckt ab:

| Feld in appinfo/info.xml | Heute vom Pin gedeckt | In 0.10.2 zu pinnen |
|--------------------------|-----------------------|---------------------|
| `summary`, `description` (je drei Sprachen) | ja | bleibt |
| `name` | nein | ja |
| `documentation` (user, admin, developer) | nein | ja, als exakte URL |
| die drei `category` | nein | ja, Menge und Reihenfolge |
| `website` | nein | ja, als exakte URL |
| `bugs` | nein | ja, als exakte URL |
| `repository` | nein | ja, als exakte URL |
| `donation` | nein | ja, als exakte URL |
| die `screenshot`-Einträge | nein | ja, Reihenfolge und Dateiname, dazu ein Kastentest je PNG (keine Metadaten) |

Dazu gehört in 0.10.2 die Frage, ob `FROZEN_AT` von "release 0.10.0" auf den dann
ausgelieferten Stand gehoben wird; solange die Texte gleich bleiben, ist der alte Wert
richtig, beim nächsten Textwechsel muss er auffallen. Nichts davon wird in 0.10.1 umgebaut
(Owner-Entscheid vom 17.12.2026 "Ok" auf raw/42-freigaben.txt).

### Was dieser Abschluss nicht abdeckt

Der erneute Lauf von `/gsd:secure-phase 42` (State A) nach diesem Abschluss gehört der
Hauptsitzung, ebenso der Push der lokalen Commits, die Buchführung in STATE, ROADMAP und
REQUIREMENTS und der Abschluss des Milestones. Der Ausführer hat nichts gepusht.

## Audit /gsd:secure-phase 42, dritter Lauf (17.12.2026, Stand 284e877e)

Dieser Lauf prüft nur den Abschluss durch den Plan 42-13: die vier Einträge T-42-13-01 bis
T-42-13-04 gegen ihre Belege, die Frage, ob `threats_open: 0` im geschlossenen Zustand ehrlich
ist, die Einstufung der drei verbliebenen LOW-Befunde, den selbst gemeldeten Regelverstoß und
die Mengenaussage der Gates. Die übrigen 42 Einträge sind im ersten und zweiten Lauf geprüft
und hier nicht erneut aufgerollt; geprüft ist nur, dass ihr Codebeleg noch steht:
`git diff --name-only v0.10.1 HEAD -- src tests appinfo` ist leer, der Arbeitsbaum ist sauber,
und die Änderungen des Plans liegen ausschließlich unter `.planning` (18 Pfade, selbst gezählt
gegen `ff188d67`). Keine Implementierungsdatei und kein öffentlicher Kommentar wurde angefasst,
nichts gepostet, nichts committet, kein Container gestartet.

### Die fünf Kommentare, selbst aus der GitHub-API geholt

Abgerufen wurden die fünf Ids einzeln über `repos/.../issues/comments/<id>`, nicht über die
Zusammenfassung des Ausführers:

| Ziel | Id | Autor | created_at | updated_at | Zeichen | sha256 (12) eigene Messung |
|------|----|-------|------------|------------|---------|----------------------------|
| PR 54 | 7810207279 | street1983nk (OWNER) | 2026-12-17T15:03:54Z | gleich created | 333 | c227a298efab |
| 84 | 7810211725 | street1983nk (OWNER) | 2026-12-17T15:04:02Z | gleich created | 909 | fbd7f6b21933 |
| 59 | 7810216449 | street1983nk (OWNER) | 2026-12-17T15:04:11Z | gleich created | 317 | 1f52ccb658e5 |
| 88 | 7810220783 | street1983nk (OWNER) | 2026-12-17T15:04:19Z | gleich created | 604 | 85c36fb40002 |
| 89 | 7810224492 | street1983nk (OWNER) | 2026-12-17T15:04:26Z | gleich created | 713 | 232c75465eee |

Alle fünf Hashes und alle fünf Zeichenzahlen stimmen mit der Tabelle im Abschnitt "Abschluss
von 42-13" überein. `updated_at` ist je gleich `created_at`, kein Kommentar ist nachträglich
bearbeitet worden. Eine Falle dabei, hier benannt, damit sie beim nächsten Mal niemanden
irreführt: schreibt man den Body unter Git Bash mit `jq -j` in eine Datei, wandelt die
Textausgabe jedes LF in CRLF, und der einzige mehrzeilige Body (84) hasht dann 9159f60ad448
statt fbd7f6b21933. Das rohe JSON trägt viermal `\n` und keinmal `\r\n`; mit LF stimmt der Hash
des Ausführers auf das Zeichen.

Je Ziel steht genau ein Kommentar seit 2026-12-17T00:00:00Z (54=1, 84=1, 59=1, 88=1, 89=1;
Gesamtzahl der Kommentare je Ziel 11, 1, 4, 2, 2). Kein Ziel ist geschlossen: 84, 59, 88 und 89
antworten je `state=open` mit `closed_at=null`, und die Ereignisliste dieser vier nennt kein
`closed`-Ereignis überhaupt. PR 54 trägt `merged=true` mit `merged_at=2026-12-14T17:21:14Z` und
dem Merge-Commit d8fc506d, also seit dem 14.12. und nicht durch diesen Plan; die Ereignisliste
bestätigt `merged` und `closed` am 14.12.2026.

Die geposteten Texte sind zeichengleich mit dem Abschnitt "Text (englisch, zum Posten)" der
fünf Entwürfe im Repo: eigener Vergleich Zeile für Zeile, Unterschied nur die Leerzeile vor dem
Abschnitt und das Dateiende. Die fünf Bodys sind reines ASCII (eigene Prüfung mit
Positivkontrolle auf ein gepflanztes U+2014), tragen kein `@`, kein Schließwort vor einer
Nummer und keine Attributions- oder Session-Zeile. Die Entwurfsänderung des Plans (Commit
5a585033) liegt um 14:33Z und damit vor dem ersten Posten um 15:03:54Z, der Protokoll-Commit
af5e381b um 15:06:04Z danach; die Reihenfolge Entwurf, Freigabe, Posten, Protokoll stimmt.

### Jede Sachaussage der fünf Texte gegen den ausgelieferten Stand

Geprüft am Tag `v0.10.1` selbst (`git show v0.10.1:<datei>`), nicht am Arbeitsbaum:

* PR 54: `strings.py:846` trägt die Marke "Allow replacing existing files with an attachment",
  `config.py:52` den Namen `NC_MCP_FILES_UPDATE_ATTACHMENT`, und `reg_files.py` schaltet den
  Anhangweg nur zusammen mit `files_update_enabled()`. Die Aussage "together with
  NC_MCP_FILES_UPDATE" trägt also am Code, nicht nur am CHANGELOG.
* 84: der zitierte Satz steht wortgleich in `server/__init__.py:68-72` und wortgleich im
  Vorschlag des Melders (Zeile 15 des Issue-Textes, 307 Zeichen, eigener Abgleich gegen
  `TOOL_BOUNDARY_SENTENCE` in tests/contract/test_tool_surface.py:1576-1581). "right after the
  first sentence" hält der Test mit `startswith(first + TOOL_BOUNDARY_SENTENCE)`, "in every
  switch combination" ist die Parametrisierung über `itertools.product` der fünf Schalter
  (test_tool_surface.py:1679-1690), die 512er-Grenze die Zusicherung auf :1724.
* 59: `files.py:464`, `files.py:556` und `notes.py:208` geben den Text unter `text` zurück.
* 88: `files.py` führt `oaisdmntpreastus2.blob.core.windows.net` im eingebauten Satz,
  `strings.py:865` die Marke "Extra hosts for ChatGPT attachments", `config.py:53` den Namen
  `NC_MCP_ATTACHMENT_HOSTS`.
* 89: `oaisdmntpreastus3...` steht neben Denmark East und East US 2 im selben Satz, die
  Beschreibung von `files_upload` nennt den Anhangweg (`reg_files.py:186`).
* "0.10.1 is in the app store now": eigener Abruf der Store-Detailseite, HTTP 200, nennt 0.10.1
  zwölfmal und 0.10.0 kein einziges Mal.

Eine Aussage trägt nicht in jeder Lesart, siehe Befund E-42-13-01.

### Das Aufräumen, selbst im Dateisystem nachgesehen

Alle fünf Ordner sind weg (`p41-shots`, `p4105-shots`, `p42/shots`, `p42/shots08`,
`p39sicht/shots`, je `test ! -e` Exit 0 in einem eigenen Lauf). Die Elternverzeichnisse stehen
und tragen ihre alten Dateien mit ihren alten Zeitstempeln: `p42` 344 Einträge mit 10
Unterordnern, `p39sicht` 10 Dateien (alle vom 11.12.2026), die Temp-Wurzel 837 Einträge, je mit
zwei Zählmethoden gemessen. Eine Suche nach Ordnern mit "shots" im Namen findet im Temp-Baum
nur `screenshots`-Ordner fremder Projekte (deutsche Oberflächenbilder mit Landlock- und
Jail-Marken, also PII Redaction, nicht der Connector) und keinen Bildordner dieses Projekts
mehr. Das ausgelieferte Adminbild `docs/screenshots/admin-settings-0.10.1.png` trägt den im
Vertrag genannten sha256-Anfang `59d5af8668099c8d`. Zuviel gelöscht wurde nichts, und die drei
Zahlen im Protokoll zu den Elternverzeichnissen sind trotzdem nicht die des Zustands nach der
Löschung, siehe Befund E-42-13-02.

### Ist `threats_open: 0` jetzt ehrlich, wo kein Eintrag mehr offen ist?

Ja, und anders als im zweiten Lauf ohne Einschränkung an einem Eintrag.

Der zweite Lauf musste die Zahl an vier Stellen relativieren: drei Einträge minderten eine
Handlung, die noch nicht stattgefunden hatte, und T-42-13-04 beschrieb sogar einen bestehenden
Zustand, dessen Minderung ausstand. Beides ist erledigt und in diesem Lauf nicht geglaubt,
sondern nachgemessen worden: die Handlungen haben stattgefunden (fünf Kommentare mit Autor,
Zeit, Länge und Hash aus der API; kein Ziel geschlossen), und der Zustand ist beendet (fünf
Ordner im Dateisystem nachweislich weg, Eltern unberührt). Damit beschreiben alle 46 Einträge
entweder eine Eigenschaft des ausgelieferten Standes oder eine abgeschlossene Handlung mit
Beleg, und `threats_offen_bis_push` wie `threats_offen_bis_42_13` stehen beide auf 0, ohne dass
noch etwas hinter einer Nebenzahl wartet.

Zwei Sätze gehören weiter dazu. Erstens bleibt die Form der Zirkularität bestehen, die der
erste Lauf benannt hat: T-42-09-02 schließt gegen eben diese Zahl. Sie verdeckt jetzt nichts
mehr, weil beide Nebenzahlen 0 sind, aber die Zahl allein bleibt kein Urteil. Zweitens sagt
`threats_open: 0` nichts über die offenen LOW-Befunde; die stehen getrennt in `findings_open`
und heben `block_on: high` nicht.

Zur Einstufung der drei verbliebenen LOW-Befunde: LOW ist bei allen dreien vertretbar.
C-42-12-03 betrifft die Zählweise eines Geheimnis-Scans, nicht ein Geheimnis; das Ergebnis des
Scans ist unabhängig geprüft. C-42-12-05 beschreibt den Umfang eines anderen Befundes genauer
und wirkt nicht im Erzeugnis. B-42-09-02 ist die einzige der drei mit öffentlicher Wirkung, und
dort gehört ein Satz nachgeschoben, der in der bisherigen Beschreibung fehlt: die
empfindlichsten der ungepinnten Felder sind nicht die `screenshot`-Einträge, sondern die beiden
`donation`-Adressen (appinfo/info.xml:160-161, PayPal und Stripe). Eine stille Änderung dort
leitet Geld um, nicht nur ein Bild. Voraussetzung bleibt Schreibzugriff auf das Repo, also das
Owner-Konto selbst, und genau deshalb bleibt die Einstufung LOW und die Behebung in 0.10.2
richtig. Der Satz steht hier, damit der Umfang für 0.10.2 nach Wirkung sortiert wird und nicht
nach der Reihenfolge im Befundtext.

### Der selbst gemeldete Regelverstoß (`python -`)

Die Darstellung trägt, soweit sie nachprüfbar ist, und der eine Punkt, der sie hätte widerlegen
können, löst sich.

Nachgeprüft: es läuft heute kein `python.exe` und kein `uv.exe` mehr. Der Arbeitsbaum ist
sauber, und die Änderungen des Plans liegen ausschließlich unter `.planning` (18 Pfade gegen
`ff188d67`, darunter keine Datei unter `src`, `tests` oder `appinfo`); gegen den Tag v0.10.1
ist in `src`, `tests` und `appinfo` nichts geändert. Alle acht Gates haben `exit=0` in ihrer
eigenen Datei, auch die beiden, die zeitlich im Fenster des Vorfalls liegen (Dateizeit 16:26,
Löschung 16:12). Ein durch `taskkill` beendeter pytest-Lauf hätte einen Exit-Code ungleich 0
hinterlassen.

Der Punkt, der zunächst gegen die Darstellung sprach: in den Ausgaben der beiden letzten Gates
(`pytest-voll` und `collect`) fehlt die Abschlusszeile, während das erste pytest-Gate sie
trägt. Das sieht aus wie ein abgeschnittener Lauf. Die Ursache ist eine andere und
reproduzierbar: `addopts` in pyproject.toml:58 enthält bereits `-q`, und beide Gates geben
zusätzlich `-q` auf der Befehlszeile, also zweimal `-q`; das erste pytest-Gate setzt
`-o addopts=""` und hat damit nur ein `-q`. Eigene Gegenprobe auf einer einzigen Testdatei: mit
zwei `-q` fehlt die Zeile "11 tests collected in 0.05s", mit einem `-q` steht sie da, beide
Male `exit=0`. Der Vorfall hat die Gates also nicht berührt.

Nicht prüfbar sind die beiden Prozessnummern selbst (12384 beendet, 24676 schon weg); dazu gibt
es kein Artefakt, und das bleibt so. Prüfbar ist, dass nichts Unbeabsichtigtes zurückgeblieben
ist: keine fremde Datei, kein veränderter Produktcode, keine abgebrochene Messung. "Kein Code
ausgeführt, keine Datei geändert" ist damit so weit getragen, wie es nachträglich getragen
werden kann.

### Trägt die Mengenaussage des Gesamtlaufs?

Sie trägt, aber nicht mit der Begründung, die im Protokoll steht, und die Lücke ist in diesem
Lauf geschlossen worden, nicht zugerechnet.

Der Ausführer hat richtig gehandelt, als er aus der fehlenden Abschlusszeile keine Zahl
zitierte. Seine Gegenprobe (`collect` 10273 gleich der Summe 10238 passed plus 35 skipped) ist
aber eine Probe innerhalb eines Umfangs: beide Läufe sehen dieselben Tests, weil `addopts`
`-m 'not integration and not matrix'` setzt und die Sammelliste ausschließlich Dateien unter
`tests/unit` (9862 Tests in 192 Dateien) und `tests/contract` (411 in 14 Dateien) nennt. Über
den Gesamtlauf selbst sagt die Gleichung damit nichts; sie bestätigt den Umfang, nicht seine
Ausführung.

Deshalb hier eigenständig gezählt, direkt in der Fortschrittsausgabe des Gesamtlaufs: 10238
Punkte, 35 `s`, 0 `F`, 0 `E`, 0 `x`, letzte Zeile `[100%]`. Summe 10273, genau die Zahl der
Sammelliste und genau die Summe der Abschlusszeile des ersten pytest-Gates. Eine Falle steckte
darin: eine Fortschrittszeile ist mitten im Lauf durch die Ausgabe eines Tests zerrissen
(`MESSWERT kettenbericht_bytes=3641 ids=50`), die 65 Marken davor stehen auf einer Zeile ohne
Prozentmarke. Wer nur die Zeilen mit Prozentmarke zählt, kommt auf 10208 und meint eine Lücke
von 65 Tests zu sehen; die gibt es nicht. Der Gesamtlauf ist vollständig und ohne Fehlschlag
gelaufen.

### Befunde dieses Laufs

| ID | Schwere | Befund | Fundstelle | Status |
|----|---------|--------|------------|--------|
| E-42-13-01 | LOW (Formulierung in einer öffentlichen Antwort, kein Codemangel) | Der Kommentar an Issue 84 sagt "the tool list is unchanged". Gegen 0.10.0 gelesen stimmt das nicht: `git diff v0.10.0 v0.10.1 -- src/mcp_connector/server/reg_files.py` kürzt vier Parameterbeschreibungen von `files_upload` und erweitert dessen Docstring, und mit dem neuen Schalter tritt eine zweite Fassung von `files_update` an. Gemeint ist ersichtlich "die Instruktionsänderung lässt die Werkzeugliste unberührt", und genau dieser Satz steht so schon im veröffentlichten CHANGELOG, zwei Punkte vor dem Punkt, der die geänderten Beschreibungen ansagt. Im Kommentar steht er ohne diesen Zusammenhang | Kommentar 7810211725, CHANGELOG.md Abschnitt 0.10.1 "Changed", `git diff v0.10.0 v0.10.1 -- src/mcp_connector/server` | OFFEN als Lehre: Aussagen über "unverändert" in öffentlichen Antworten an ihren Bezugspunkt binden (unverändert gegenüber 0.10.0 oder unverändert durch diese eine Änderung). Eine Korrektur des Kommentars ist nicht empfohlen, der Melder liest ihn im Zusammenhang seiner eigenen Messung |
| E-42-13-02 | LOW (Belegführung) | Die Zeile `AUFRAEUMEN-GEGENPROBE ... Elternverzeichnisse unberührt (p42 ... 345 Einträge, p39sicht 11, Temp 839)` beschreibt nicht den Zustand nach der Löschung. Selbst gemessen mit zwei Methoden: p42 344, p39sicht 10, Temp 837. Die Unterschiede sind genau die gelöschten Ordner (Temp ohne die zwei Ordner der Wurzel, p39sicht ohne `shots`), die Zahlen stammen also aus der Zählung vor oder zwischen den Löschungen. Die Aussage selbst ist richtig, ihr Beleg belegt sie nicht | raw/42-13-antworten.txt:78 gegen eigene Zählung am 17.12.2026 | OFFEN: die Protokollzeile gehört auf die Zahlen nach der Löschung gebracht oder als Zählung davor gekennzeichnet. Der Auditor ändert kein Protokoll; die gemessenen Zahlen stehen oben in diesem Abschnitt |
| E-42-13-03 | LOW (Umfang eines künftigen Plans) | Die erweiterte Tabelle für 0.10.2 nennt `documentation` mit "(user, admin, developer)", appinfo/info.xml:125-128 hat nur `user` und `admin`; sie führt `donation` als ein Feld, es sind zwei Einträge (:160 und :161); und sie lässt `author` aus, obwohl der Store ihn öffentlich zeigt und der Nachweis in 42-12 ausdrücklich die Autor-Adresse des Katalogs gegen info.xml geprüft hat | Abschnitt "Erweiterter Umfang für 0.10.2" gegen appinfo/info.xml:9, :125-128, :134-139, :146-147, :160-161 | OFFEN: in die Planung von 0.10.2 übernehmen, keine Wirkung auf 0.10.1 |
| E-42-13-04 | LOW (Belegführung, in diesem Lauf geschlossen) | `GATE 42-13 collect ... (Gegenprobe zum Gesamtlauf, gleich der Summe 10238 passed + 35 skipped aus unit+contract)` stellt zwei Messungen desselben Umfangs gegenüber und trägt den Gesamtlauf damit nicht; dass beide Umfänge gleich sind, steht nirgends | raw/42-13-antworten.txt:89-90 | CLOSED in diesem Lauf: Umfangsgleichheit belegt (pyproject.toml:58 und die Sammelliste aus 206 Dateien, alle unter tests/unit und tests/contract) und der Gesamtlauf selbst ausgezählt (10238 Punkte, 35 s, 0 F, 0 E, `[100%]`) |

Kein Befund dieses Laufs ist CRIT, HIGH oder MEDIUM; `block_on: high` ist nicht berührt. Mit
E-42-13-01, E-42-13-02 und E-42-13-03 steht `findings_open.low` auf 6 (B-42-09-02, C-42-12-03,
C-42-12-05 und diese drei).

### Urteil dieses Laufs

Aus Sicht der Sicherheit darf die Phase 42 abgehakt werden. Alle 46 Registereinträge sind
geschlossen und je mit Beleg, die vier Einträge von 42-13 in diesem Lauf unabhängig
nachgemessen; es gibt keine offene CRIT-, HIGH- oder MEDIUM-Feststellung, und die sechs offenen
LOW-Befunde sind je mit Schwere, Fundstelle und Zielrelease geführt. Was noch offen ist, ist
keine Sicherheitsfrage, sondern Buchführung: der Push der lokalen Commits, STATE, ROADMAP,
REQUIREMENTS und der Milestone gehören der Hauptsitzung.

### Was dieser Lauf nicht abdeckt

Die 42 Einträge der Register 42-01 bis 42-12 sind nicht erneut einzeln belegt. Die Gates sind
nicht erneut gefahren; gelesen sind die Ausgabedateien des Ausführers samt Exit-Zeile, dazu
eine eigene, sekundenschnelle Gegenprobe zum Verhalten von `-q -q` auf einer einzigen
Testdatei. Kein Container wurde gestartet, kein fremdes Repo angefasst; geändert ist nur dieser
Vertrag.

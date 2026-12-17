---
phase: 42
slug: release-0-10-1
status: draft
threats_total: 32
threats_open: 0
threats_offen_bis_push: 4
findings_open: { crit: 0, high: 0, medium: 0, low: 0 }
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-12-17
audited_head: cc5a7e16
---

# Phase 42: Security

Phase 42 liefert 0.10.1 aus. Anders als Phase 39 ändert sie noch eigenen Produktcode: 42-01 schließt die drei Parser-Befunde L-41-02 bis L-41-04 aus dem Audit der Phase 41, 42-02 den Hinweis-Befund L-41-01, und 42-07 behebt nach Owner-Entscheid einen Fehlertext, der eine fehlgeschlagene Anhangquelle als Nextcloud-Fehler auswies. Die Pläne 42-03 bis 42-06 ändern nur Doku, Texte und die Version, 42-07 und 42-08 sind die beiden Volltests auf NC 34.0.3 und NC 35.0.0.

Dieser Vertrag entsteht vor der ersten Außenwirkung der Phase (42-RULES J). Er schließt drei Dinge ab: das eigene Register der Phase 42 (32 Einträge aus den `threat_model`-Blöcken der Pläne 42-01 bis 42-09), den Stand der Verträge 40 und 41 gegen den heutigen Code, und die vier LOW-Befunde der Phase 41, die der Owner am 16.12.2026 zur Behebung in 0.10.1 freigegeben hat.

Die vier Einträge von 42-09, die erst mit dem Push schließen (T-42-09-01 bis T-42-09-04), sind als solche gekennzeichnet; sie zählen nicht in `threats_open` (Muster 39-09). Jeder andere Eintrag ist mit Fundstelle oder Protokollzeile geschlossen.

Offen bleibt ein Punkt, der nicht in das Register gehört und trotzdem hier steht, weil er das Release betrifft: die CI auf `origin/main` ist rot (Abschnitt "Offener Punkt: rote CI auf origin/main"). Ursache gelesen, Behebung nicht belegt; der Beleg kann erst aus der CI des Release-Zweiges kommen.

Geprüft wurde am Stand `cc5a7e16` (lokal `main`, 61 Commits vor `origin/main`, nichts gepusht). Belege sind Fundstellen im Code (Datei:Zeile) oder Zeilen in den Protokollen unter `raw/`; jede zitierte Zeile steht in der genannten Datei. Gegenproben dieses Vertrags laufen in einem anderen Muster als die Umsetzung und tragen je eine Positivkontrolle (Abschnitt "Gegenproben dieses Vertrags").

Ergebnis: 28 von 32 Einträgen geschlossen (27 mitigate belegt, 1 accept mit AR-41-03), 4 offen bis zum Push, 0 sonst offen. Die vier LOW-Befunde L-41-01 bis L-41-04 sind in 0.10.1 behoben und hier je mit Fundstelle und eigener Messung als CLOSED geführt.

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
| T-42-01-01 | Elevation of Privilege (SSRF über eine IPv4-Schreibweise) | config._host_entry_reason | mitigate | CLOSED | src/mcp_connector/config.py:812-813 `if labels[-1][0] not in _HOST_LETTER` mit `_HOST_LETTER` :779; raw/42-01-parser.txt:35-41 alle sieben Schreibweisen nachher mit IP-Grund abgelehnt gegen :9-18 vorher (127.0x1 und 1.2.3.0x4 angenommen); tests/unit/test_attachment_hosts.py `test_every_ipv4_spelling_is_refused_as_an_address`; live NC34 raw/42-07-volltest-nc34.txt:86 und NC35 raw/42-08-volltest-nc35.txt:96 (`ergebnis=abgelehnt-host mock_get_delta=0`); Gegenprobe dieses Vertrags raw/42-09-sicherheit.txt `AUDIT L-41-02 ip_schreibweisen=18 durchgelassen=0` |
| T-42-01-02 | Tampering (Unicode-Faltung zu ASCII) | config.parse_attachment_hosts | mitigate | CLOSED | config.py:836-838 (`isascii` auf dem getrimmten Rohwert :836, Ablehnung :837, `.lower()` erst :838), zweite Linie :793; raw/42-01-parser.txt:45-46 nachher ASCII-Grund gegen :19-20 vorher (`kevil.example.com` angenommen); live NC34 raw/42-07-volltest-nc34.txt:88-90, NC35 raw/42-08-volltest-nc35.txt:98-100; Gegenprobe dieses Vertrags `AUDIT L-41-03` (Sweep über alle faltenden Zeichen) |
| T-42-01-03 | Denial of Service (quadratische Deduplizierung) | config.parse_attachment_hosts | mitigate | CLOSED | config.py:830 (`seen: set[str]`), :839-842 (Dedup über das set), :843-844 (20er-Grenze in derselben Schleife), :845-848 (Label-Prüfung erst danach); raw/42-01-parser.txt:47-50 nachher 2000/8000/20000 Einträge 0,000053/0,000173/0,000425 s gegen :21-23 vorher 0,0167/0,2764/2,7391 s; tests `test_parser_stops_reading_at_the_twenty_first_unique_entry`, `test_entry_limit_check_is_linear`; Gegenprobe dieses Vertrags `AUDIT L-41-04` mit der alten Schleife als Positivkontrolle im selben Lauf |
| T-42-01-04 | Information Disclosure (Wert im Log) | config.attachment_hosts | mitigate | CLOSED | config.py:862-867 (Warnung nennt Variable und Grund, nie den Wert); raw/42-01-parser.txt:55-57 `GEGENPROBE env-weg ... wert_im_log=nein`, :58 Kontrolle mit gültigem Wert, :59 `KONTROLLE log-pruefung gepflanzt_erkannt=ja`; live raw/42-07-volltest-nc34.txt:92 und raw/42-08-volltest-nc35.txt:102 (`Zeilen mit "0x4"=0, mit "elvin"=0`, Treffer der Suche belegt, dass sie greift) |
| T-42-01-05 | Elevation of Privilege (Admin trägt bewusst einen internen DNS-Namen ein) | Zusatzliste | accept | CLOSED | AR-41-03 bleibt bestehen; in 42-03 dokumentiert: docs/hardening.md:122-126 ("What remains: the list checks the name, not the address it resolves to"), docs/threat-model.md:383, dazu die DE- und FR-Fassungen; raw/42-03-doku.txt:21 `FAKT restgrenze=AR-41-03` |

### 42-02: Fehlerhinweise an den Nutzer (L-41-01)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-02-01 | Elevation of Privilege (Modell verlässt die Tool-Grenze und öffnet eine Datei in der Weboberfläche) | 18 Hinweise in 7 Dateien unter src/ | mitigate | CLOSED | tests/contract/test_hints_address_the_user.py:95-107 (`open_hints` über den Syntaxbaum), :125-131 Positivkontrolle mit drei gepflanzten Sätzen, :150-161 Prüfung auf veraltete Ausnahmen; raw/42-02-hinweise.txt:99-100 `ZAEHLUNG nachher ... oeffnen=0` gegen :20 und :70 vorher (15 plus 3 Grenzfälle); :102-103 `DRAHT ... beginnt_mit_ask_the_user=ja` am In-Memory-Client, :104 Kontrolle gegen den alten Stand a1b1ed3b meldet die alten Texte; live NC34 raw/42-07-volltest-nc34.txt:99; Gegenprobe dieses Vertrags `AUDIT L-41-01 treffer=0 positivkontrolle=4/4` in einem lexikalischen Muster statt über den Syntaxbaum |
| T-42-02-02 | Tampering (Diagnose geht beim Umformulieren verloren) | Hinweistexte | mitigate | CLOSED | raw/42-02-hinweise.txt `AENDERUNG`-Zeilen mit Alt- und Neutext je Stelle; :96 `GREEN 42-02 vertrag=gruen familien_exit=0` (Vertrag plus test_forms_tools 78 passed, Familien 1148 passed) |
| T-42-02-03 | Tampering (Werkzeugoberfläche ändert sich unbemerkt) | tools/list | mitigate | CLOSED | raw/42-02-hinweise.txt:106-108 `BUDGET` und `TOOLS` byte- und SHA-gleich zur Referenz aus 42-01 (raw/42-01-parser.txt:3-4), `REFERENZ ende gleich=ja`; keine der 18 Stellen steht in einer Werkzeugbeschreibung |
| T-42-02-04 | Elevation of Privilege (Grenzfälle "Check the share permissions ... in Nextcloud") | dav.py drei Stellen | im Plan accept, durch Owner-Freigabe mitigate | CLOSED | raw/42-freigaben.txt:2 `FREIGABE 42-02-umfang antwort=alle 15 Oeffnen-Hinweise plus die 3 Grenzfaelle dav.py:994/1283/1339 mitnehmen`; raw/42-02-hinweise.txt:3 Verweiszeile; der Vertragstest hält die Grenzfälle (tests/contract/test_hints_address_the_user.py:128-129 meldet einen gepflanzten "Check ... in Nextcloud"-Satz); live NC34 raw/42-07-volltest-nc34.txt:99 `hint="Ask the user to check the share permissions of the target folder in Nextcloud." beginnt_mit_ask_the_user=ja` |

### 42-03: Doku-Nachträge aus Phase 41

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-42-03-01 | Elevation of Privilege (Admin trägt aus Unkenntnis einen internen Host ein) | hardening, threat-model, client-setup | mitigate | CLOSED | docs/hardening.md:112-126 nennt alle Regeln der Liste und die Restgrenze, docs/threat-model.md:383; raw/42-03-doku.txt:17 `FAKT parser regeln=...` (vollständige Regelliste aus dem Code), :21 `FAKT restgrenze=AR-41-03` |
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
| T-42-06-02 | Information Disclosure (Session-, Attributions- oder interne Angaben in öffentlichen Texten) | Release-Notiz, PR-Text, fünf Antworten | mitigate | CLOSED | Nachmessung dieses Vertrags über alle sieben Entwurfsdateien: raw/42-09-sicherheit.txt `ENTWUERFE dateien=7 claude=0 session=0 trailer=0 closes_woerter=0 dash=0 kontrolle=meldet`; 42-06-SUMMARY.md:72; spätere Nachträge je geprüft (raw/42-07-volltest-nc34.txt:311, raw/42-08-volltest-nc35.txt:248); der Owner sieht jeden Text vor dem Posten (42-RULES F) |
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

### 42-09: Push, PR und CI (offen bis zum Push)

Diese vier Einträge schließen mit Task 4 dieses Plans. Sie zählen nicht in `threats_open`; ohne ihren Beleg darf `main` in 42-10 nicht weiterziehen.

| Threat ID | Category | Component | Disposition | Status | Was den Eintrag schließt |
|-----------|----------|-----------|-------------|--------|--------------------------|
| T-42-09-01 | Spoofing (fremder Autor oder Session-Trailer im öffentlichen Verlauf) | Commits | mitigate | OPEN (closes with the push of 42-09) | Zeile `PRUEFUNG vor=push-branch bereich=origin/main..main commits=<n> autor_committer_fremd=0 trailer=0 closes_woerter=0` unmittelbar vor dem Push; jede Abweichung heißt kein Push |
| T-42-09-02 | Tampering (Release ohne geschlossenen Sicherheitsvertrag) | Push | mitigate | OPEN (closes with the push of 42-09) | dieser Vertrag mit `threats_open: 0`, der Lauf von `/gsd:secure-phase 42` durch die Hauptsitzung (`FREIGABE secure-phase antwort=threats_open=0`) und die Owner-Antwort `FREIGABE push-branch` |
| T-42-09-03 | Tampering (Issue durch ein Schließwort geschlossen) | PR-Body, Commits | mitigate | OPEN (closes with the push of 42-09) | Grep auf Schließwörter vor der PR-Anlage; der PR-Body kommt aus raw/42-06-pr-text.md, heute schon ohne Treffer gemessen (T-42-06-02) |
| T-42-09-04 | Denial of Service (ein roter Job wird still wiederholt) | CI | mitigate | OPEN (closes with the push of 42-09) | jede Wiederholung nur nach `FREIGABE rerun-<job>`; je Job eine Zeile `CI <job> conclusion=... final=<ja|nein>` und am Ende `CI_SHA` |

## LOW findings of phase 41

Die vier LOW-Befunde aus 41-SECURITY.md waren dort offen und warteten auf einen Owner-Entscheid. Der Owner hat am 16.12.2026 entschieden, alle vier in 0.10.1 zu beheben (D-42-01 bis D-42-04). Jeder ist hier mit Fundstelle der Behebung, Beleg aus der Phase und einer eigenen Messung dieses Vertrags geführt. Keiner ist akzeptiert, keiner bleibt offen.

| ID | Befund der Phase 41 | Fundstelle der Behebung | Beleg | Status |
|----|---------------------|-------------------------|-------|--------|
| L-41-01 | Sieben Fehlerhinweise außerhalb von documents/ wiesen das Modell im Imperativ an, die Nextcloud-Weboberfläche oder eine App zu öffnen, gegen den Instructions-Satz aus Issue 84 | 18 Stellen in 7 Dateien, gehalten von tests/contract/test_hints_address_the_user.py:95-107 (Syntaxbaum, keine grep-Prüfung), Positivkontrollen :125-131, Prüfung auf veraltete Ausnahmen :150-161 | raw/42-02-hinweise.txt:99-100 (`oeffnen=0` in beiden Mustern, vorher 15 plus 3), :102-104 (Draht und Kontrolle gegen den alten Stand); live NC34 raw/42-07-volltest-nc34.txt:99; eigene Gegenprobe: raw/42-09-sicherheit.txt `AUDIT L-41-01 treffer=0 positivkontrolle=4/4`; Lauf von test_hints_address_the_user.py heute exit=0 | CLOSED |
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
| AR-41-03 | Ein Administrator trägt bewusst einen internen DNS-Namen in `attachment_hosts` oder `NC_MCP_ATTACHMENT_HOSTS` ein; der Connector lädt dann von dort (T-41-24, T-42-01-05) | Jede IPv4-Schreibweise und jeder einteilige Name sind jetzt abgelehnt (config.py:812-813 und :798-799); wer den Wert setzt, hat Admin-Rechte in Nextcloud oder in der Deploy-Umgebung. Die Restgrenze ist mit 42-03 dokumentiert: docs/hardening.md:122-126 und die DE- und FR-Fassungen, docs/threat-model.md:383. Mit der Behebung von L-41-02 ist die erklärte Regel jetzt auch für Kurz- und Hexschreibweisen erfüllt | Disposition accept in den Plänen 41-05 und 42-01; in 42-03 dokumentiert |

Keine weiteren akzeptierten Risiken. AR-41-01 und AR-41-02 bleiben als Einträge der Phase 41 bestehen und sind von Phase 42 nicht berührt.

## Unregistered Flags

Keine der acht SUMMARYs 42-01 bis 42-08 meldet einen Threat Flag, und keine der Änderungen dieser Phase legt eine neue Netz-, Rechte- oder Schemafläche an: 42-01 verschärft nur einen Parser, 42-02 ändert nur Hinweistexte, 42-03 bis 42-06 ändern Doku, Texte und die Version, 42-07 und 42-08 messen.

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

Die Zeile zu `/gsd:secure-phase 42` trägt die Hauptsitzung nach ihrem Lauf nach (42-RULES J).

## Sign-Off

Der Vertrag trägt `threats_open: 0`. Keine offene CRIT-, HIGH- oder MEDIUM-Feststellung. Die vier LOW-Befunde der Phase 41 sind in 0.10.1 behoben und hier je mit Fundstelle und eigener Messung geschlossen; keiner ist akzeptiert worden.

Offen bis zum Push bleiben die vier Einträge von 42-09; sie schließen mit `PRUEFUNG`, Push, PR und grüner CI in Task 4 dieses Plans.

Offen bleibt die rote CI auf `origin/main`. Die Ursache ist gelesen, die Behebung ist nicht belegt. Deshalb ist dieser Vertrag kein Freibrief für den Push: gepusht wird erst nach dem Lauf von `/gsd:secure-phase 42` durch die Hauptsitzung und nach der Owner-Antwort `FREIGABE push-branch`, und `main` zieht in 42-10 erst weiter, wenn alle acht CI-Jobs auf demselben SHA grün stehen.

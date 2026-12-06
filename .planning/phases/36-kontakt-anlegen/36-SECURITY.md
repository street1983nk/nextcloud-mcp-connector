---
phase: 36
slug: kontakt-anlegen
status: closed
threats_open: 0
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-11-27
audited_head: e49f7ce1
---

# Phase 36: Security

> Sicherheitsvertrag je Phase: Bedrohungsregister, akzeptierte Risiken, Prüfspur.
> Register aus den `<threat_model>`-Blöcken von 36-01 bis 36-09 (47 Einträge, zur Planzeit verfasst; T-36-SC steht in 36-01 und 36-03 und zählt einmal), dazu drei Einträge aus der Ausführung: T-36-F-01 (Befund 36-08, behoben), T-36-F-02 (Befund 36-08, offen beim Owner) und T-36-F-03 (Umfeldprüfung).
> Audit gegen HEAD bc483423 auf dem lokalen Branch `plan/v1.9-0100` (Basis B = 133ef319 "docs(36): create phase plan", 39 Commits darüber, nichts gepusht, kein Upstream). Jeder Beleg ist am Code dieses Stands geöffnet; die Gegenproben laufen nicht über das Muster der Umsetzung (R9), siehe Abschnitt "Gegenproben dieses Audits".
> **Ergebnis an bc483423: 50 Einträge, 49 CLOSED (48 mitigate, 1 accept), 1 OPEN: T-36-F-02 (niedrig), `contacts_search` nennt bei geteilten Adressbüchern den Eigentümer.**
> **Nachprüfung an 9f725756 (Owner-Entscheid `ENTSCHEID threat-T-36-F-02 antwort=gap`, Commit b80082d0, mit Ausnahme vom Lese-Pin in 36-RULES.md Abschnitt 4): T-36-F-02 per Gap-Fix geschlossen (RED 06c1aba4, GREEN 9f725756). Stand jetzt: 50 Einträge, 50 CLOSED (49 mitigate, 1 accept), `threats_open: 0`. Der Livebeleg der Änderung an contacts_search mit geteiltem Buch folgt durch die Hauptsitzung.**
> **Unabhängige Prüfung `/gsd:secure-phase 36` an main ef89aef2: 58 Einträge, 56 CLOSED, 2 OPEN (T-36-F-04 URI eines geteilten Buchs in der Meldung von `safe_segment`, T-36-F-05 Eigentümername mit unpaarigen Klammern bleibt stehen; beide niedrig). Siehe Abschnitt "Prüfspur secure-phase 36 an ef89aef2".**
> **Zweite unabhängige Prüfung an main e49f7ce1 (nach bea49914, 263180c6): T-36-F-04, T-36-F-05 und T-36-F-06 CLOSED; neu T-36-F-07 OPEN (niedrig, Eigentümername mit der Folge `) (` bleibt teilweise stehen). 60 Einträge, 59 CLOSED, 1 OPEN. Siehe Abschnitt "Prüfspur zweite Prüfung an e49f7ce1".**

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| MCP-Client (Modell) -> contacts_create | `full_name`, `emails`, `phones`, `organization`, `addressbook` sind fremde Eingabe | Kontaktdaten einer dritten Person, Buchname |
| Connector -> Nextcloud CardDAV | PROPFIND, PUT, GET mit den Zugangsdaten des verbundenen Kontos (ExApp: AppAPI-Impersonation genau dieses Kontos) | vCard, Rechte und Eigentümer der Bücher |
| Nextcloud-Antwort -> Meldung an das Modell | Anzeigenamen und Status werden zu Sätzen | Buchnamen, Eigentümername (Nextcloud hängt ihn an) |
| Audit-Log | ein Eintrag je Aufruf | Parameternamen, Ergebnis |
| Mess- und Livelauf -> Rohprotokoll im Repo | Ausgaben mit Env-Werten und Konto-Ids in Reichweite | Geheimnisse, Konto-Ids |
| Phase 36 -> Phase 39 | Phase 39 übernimmt nur mit geschlossenem Vertrag | dieser Vertrag |

---

## Threat Register

### Register aus den Plänen (zur Planzeit verfasst)

| Threat ID | Category | Component | Disposition | Mitigation | Status | Beleg |
|-----------|----------|-----------|-------------|------------|--------|-------|
| T-36-01-01 | Information Disclosure | Protokollzeilen des Messprogramms | mitigate | Scan aus tasks_spike.py je Zeile, Gegenprobe | CLOSED | scripts/contacts_measure.py:330-337 (`format_line` ruft `spike.scan_for_secrets`); tests/unit/test_contacts_measure.py:295 `test_format_line_refuses_a_line_with_a_secret_value`, :307 `test_format_line_refuses_the_appapi_header_name`; 36-02-SUMMARY "Geheimnis-Scan 0 Treffer" |
| T-36-01-02 | Information Disclosure | Konto-Id in URI geteilter Bücher und oc:owner-principal | mitigate | owner_mark nur eigen/fremd | CLOSED | scripts/contacts_measure.py:165, :177; tests/unit/test_contacts_measure.py:264 `test_owner_mark_never_returns_the_id_itself`, :271 `test_uri_form_replaces_the_owner_id_of_a_shared_uri_by_its_mark`; raw/36-02-messung-nc34.txt:47-51 nur `<eigentuemer-fremd>` |
| T-36-01-03 | Tampering | Messprogramm verändert vorhandene Konten | mitigate | nur Konten mit Stamm mcp36, Teardown, rest=0 | CLOSED | scripts/contacts_measure.py:36-37, :91, :970 `teardown`; tests/unit/test_contacts_measure.py:331; raw/36-02-messung-nc34.txt:76, raw/36-02-messung-nc35.txt:59 `AUFRAEUMEN ... rest=0 grundlinie_gleich=ja` |
| T-36-01-04 | Tampering | Messcode im Produkt | mitigate | nur scripts/ und tests/unit | CLOSED | `git diff --name-only 133ef319 bc483423 -- src/` nennt nur die vier erlaubten Dateien (Umfeldprüfung unten); `grep -rn contacts_measure src/` 0 Treffer |
| T-36-01-05 | Denial of Service | Docker und Speicher | mitigate | docker-ps- und RAM-Gate, seriell | CLOSED | raw/36-02-messung-nc34.txt:4-6 (RAM-Gate rot, nichts gestartet), :10-11, :88 `DOCKER ende eigene=0`; raw/36-02-messung-nc35.txt:4-5, :67 |
| T-36-SC | Tampering | Paketinstallationen | accept | keine neue Abhängigkeit | CLOSED | AR-36-01; heute gemessen: `git diff --quiet 133ef319 bc483423 -- uv.lock pyproject.toml` Exit 0 |
| T-36-02-01 | Tampering | vorhandene Konten und Bücher | mitigate | Wegwerfkonten, Teardown gegen Grundlinie | CLOSED | raw/36-02-messung-nc34.txt:76, :80; raw/36-02-messung-nc35.txt:59, :63 `rest=0` |
| T-36-02-02 | Denial of Service | fremde Container und Speicher | mitigate | Gates, seriell, eigene=0 | CLOSED | raw/36-02-messung-nc34.txt:4, :10, :16 `DOCKER laufend=0 fremd=0`, :88; raw/36-02-messung-nc35.txt:4, :67 |
| T-36-02-03 | Information Disclosure | Geheimnisse und Konto-Ids im Protokoll | mitigate | Scan, Marken eigen/fremd | CLOSED | raw/36-02-messung-nc34.txt:47-51 (Marke statt Id); 36-02-SUMMARY Zeile 39 "Geheimnis-Scan 0 Treffer"; Gegenprobe G4 |
| T-36-02-04 | Elevation of Privilege | PUT in fremdes oder nur lesendes Buch | mitigate | gemessen, Erfolg wäre Stopp | CLOSED | raw/36-02-messung-nc34.txt:55, :67 `fall=geteilt-lesend status=404 karte_entstanden=nein`; live nach dem Bau raw/36-08-live34-08b.txt:47-57, :71-73 und raw/36-08-live35-08.txt:47-57, :71-73 (System-Buch, nur lesend geteilt, Pfad eines anderen Kontos: 404, keine Karte) |
| T-36-02-05 | Repudiation | stille Entscheide | mitigate | FREIGABE- und ENTSCHEID-Zeilen | CLOSED | raw/36-freigaben.txt:1-10 (jede Zeile mit Datum, Quelle, Zitat) |
| T-36-03-01 | Tampering | vCard-Injektion | mitigate | Zeichensperre, vobject maskiert, Gegenparser | CLOSED | carddav.py:299-315 `has_forbidden_char`, :318-360 `build_vcard`; tests/unit/test_carddav_vcard_builder.py:192-223 (eigener Zeilenparser mit Positivkontrolle), :279 `test_a_line_break_in_any_field_is_refused`, :285, :307; Gegenprobe dieses Audits G3 |
| T-36-03-02 | Tampering | Steuerzeichen, die vobject durchlässt | mitigate | ValueError im Bauer als zweite Sperre | CLOSED | carddav.py:337-345, :363-367; tests/unit/test_carddav_vcard_builder.py:28-36 (NUL, BEL, TAB, VT, DEL, NEL, U+2028, U+2029, Surrogat), :333, :349 |
| T-36-03-03 | Information Disclosure | geteiltes Buch als eigenes eingestuft | mitigate | own nur ohne fremden owner-principal und ohne Share-Marke; read-only schlägt Rechte | CLOSED | carddav.py:487-489, :521-532; tests/unit/test_carddav_write_discovery.py:236, :267 `test_an_owner_principal_of_the_login_name_is_not_own`, :275 `test_the_share_marker_in_the_uri_is_never_own`, :304 `test_a_read_only_text_beats_the_privileges` |
| T-36-03-04 | Tampering | Leseverhalten von contacts_search verändert | mitigate | eigener Rumpf, SHA-256-Pin aus Stand B | CLOSED | tests/unit/test_carddav_write_discovery.py:45-50, :424, :429; Gegenprobe dieses Audits G1 (Funktionstext gleich B, Hash unabhängig berechnet und gleich) |
| T-36-03-05 | Information Disclosure | System- oder App-Buch als Ziel | mitigate | generated aus GENERATED_PREFIXES | CLOSED | carddav.py:68, :491; contacts.py:345-349, :370-375, :390; tests/unit/test_contacts_create.py:397, :508, :578; tests/unit/test_carddav_write_discovery.py:250 |
| T-36-04-01 | Tampering | Überschreiben einer Karte | mitigate | If-None-Match: *, frische UUID, 412 und UID-Konflikt ohne zweiten Versuch | CLOSED | carddav.py:624-629 (literaler Header), :679-688; contacts.py:202-203 (`uuid.uuid4()` als UID und Objektname); tests/unit/test_carddav_writer.py:204, :215, :228; tests/unit/test_contacts_create.py:897 `test_a_conflict_is_reported_after_exactly_one_put`, :940; live raw/36-08-live34-08b.txt:35-41, raw/36-08-live35-08.txt:35-41 (412 und 409, erste Karte unverändert) |
| T-36-04-02 | Tampering | zweiter oder bedingungsloser Schreibweg | mitigate | AST-Nadel T-36-01, EXPECTED_PUT_CALLS 8, Pin create_only | CLOSED | tests/unit/test_carddav_client.py:481 `test_the_module_has_exactly_one_create_only_write` mit Gegenproben :543-556; tests/contract/test_no_destructive_calls.py:508 `EXPECTED_PUT_CALLS = 8`, :1062 `test_contact_writes_are_create_only`; Gegenprobe dieses Audits G2: eigener Grep `\.put\(` über src/ findet genau 8 Stellen (exapp/status.py:57, caldav.py:408, carddav.py:624, dav.py:902, :929, :1061, :1205, tasks.py:540), im Kontaktpfad nur carddav.py:624 |
| T-36-04-03 | Repudiation | Halter T-01-57 still entfernt | mitigate | Ersatz im selben Commit, Begründung in Docstring und Doku | CLOSED | Commit 5512ce96 (Ersatz durch die AST-Nadel); carddav.py:29-35 (Docstring nennt T-01-57 und T-36-01); docs/threat-model.md:121-122 (Commit bc483423) |
| T-36-04-04 | Information Disclosure | URI geteilter Bücher in Meldungen | mitigate | label statt URI | CLOSED | carddav.py:557-561, :608-635 (`label`, Ergebnis ohne URI), :638-660; tests/unit/test_carddav_writer.py:171, :474 |
| T-36-04-05 | Elevation of Privilege | Pfad eines anderen Kontos | mitigate | card_url aus creds.account, safe_segment für beide Segmente | CLOSED | carddav.py:115-123, :126-148, :602-605; tests/unit/test_account_id_paths.py:215 `test_the_card_url_uses_the_account_id`; tests/unit/test_carddav_writer.py:158, :403, :415 |
| T-36-04-06 | Denial of Service | großer Fehlerrumpf | mitigate | höchstens 64 KiB, gehärteter Parser | CLOSED | carddav.py:591, :684, :715-732 (`xml.hardened_parser()`, DTD abgelehnt); tests/unit/test_carddav_writer.py:344, :359, :374 |
| T-36-05-01 | Information Disclosure | stilles Schreiben in geteiltes oder selbst geteiltes Buch | mitigate | Zielregel nach ENTSCHEID q-36-01 | CLOSED | contacts.py:353-402; tests/unit/test_contacts_create.py:412-525 (Zielregel in vertauschter Reihenfolge, :421), :473, :486, :611; live raw/36-08-live34-08b.txt:59-69 und raw/36-08-live35-08.txt:59-69 (`kein PUT in ein geteiltes buch`, selbst geteilt nur mit Nennung) |
| T-36-05-02 | Elevation of Privilege | Confused Deputy über addressbook | mitigate | Auflösung nur gegen die eigene Discovery, kein Kontoparameter | CLOSED | contacts.py:198-199, :405-429; reg_contacts.py:36-63 (Parameter `full_name`, `emails`, `phones`, `organization`, `addressbook`, kein Konto); live raw/36-08-live34-08b.txt:71-73, raw/36-08-live35-08.txt:71-73 `zwei-konten` |
| T-36-05-03 | Tampering | Steuerzeichen, Übergrößen, Dubletten | mitigate | _validated vor jeder Anfrage | CLOSED | contacts.py:194-196, :236-350; tests/unit/test_contacts_create.py:278-397 (je Fall ohne Request); live raw/36-08-live34-08b.txt `eingabe-abgelehnt` |
| T-36-05-04 | Tampering | doppeltes Anlegen nach scheinbarem Fehler | mitigate | Rücklesefehler -> confirmed false; kein zweiter PUT | CLOSED | contacts.py:216-228, :530-541; carddav.py:616-622; tests/unit/test_contacts_create.py:844, :868, :897 |
| T-36-05-05 | Information Disclosure | Eigentümer-Id in Antwort oder Meldung | mitigate | Anzeigename statt URI | CLOSED | contacts.py:486-527 (`_shown`, `_quoted`); tests/unit/test_contacts_create.py:561, :598, :698-751; nach dem Befund T-36-F-01 auch ohne Eigentümernamen; live raw/36-08-live34-08b.txt:87 und raw/36-08-live35-08.txt:87 `fremdname antworten=28 mit-konto-id-oder-uri=0` |
| T-36-05-06 | Information Disclosure | generiertes Buch als Ziel | mitigate | Präfixprüfung vor jeder Anfrage | CLOSED | contacts.py:345-349 (vor `discover_write_targets`, :198); tests/unit/test_contacts_create.py:397; live raw/36-08-live34-08b.txt `system-genannt` |
| T-36-06-01 | Information Disclosure | Kontaktinhalt im Audit | mitigate | Allowlist nur addressbook, Inhalt in FORBIDDEN_PARAMS | CLOSED | audit/allowlist.py:22-35, :59; tests/contract/test_audit_surface.py:131, :180; live raw/36-08-live34-08b.txt:83-85, raw/36-08-live35-08.txt:83-85 `params=["addressbook"]; kein wert in irgendeiner spalte` |
| T-36-06-02 | Spoofing | falsche Annotation | mitigate | CREATE_ONLY per Contract-Test | CLOSED | reg_contacts.py:36; server/__init__.py:86-91; tests/contract/test_tool_surface.py:811 `test_contacts_create_is_annotated_as_create_only` |
| T-36-06-03 | Repudiation | Gates gelockert statt nachgezogen | mitigate | nur Gates aus Abschnitt 7 oder Owner-Entscheid | CLOSED | 36-06-SUMMARY Begründungszeilen; Owner-Entscheide raw/36-freigaben.txt:7-9 (gate-27, gate-27-live, gate-27b); Gates dieses Plans grün (unten) |
| T-36-06-04 | Denial of Service | Kontextbudget | mitigate | unter 1400 Bytes, BUDGET_BYTES unverändert | CLOSED | scripts/check_tool_budget.py:206-211 (`BUDGET_BYTES = 26_000`, contacts_create 937 Bytes); heute gemessen: 33 Werkzeuge 23876 Bytes, 28 Werkzeuge 19549 Bytes, Exit 0 |
| T-36-06-05 | Repudiation | Doku verspricht mehr als der Code | mitigate | Zahlen aus der Registry, Zielregel aus 36-05 | CLOSED | README.md:25, :110, :138, :179 gegen die Registry (28/33) und contacts.py:353-402; Detailtexte gegen Livebelege prüft Phase 39 (Übergabe 36-09-SUMMARY) |
| T-36-07-01 | Tampering | Harness-Schreibwege im Produkt | mitigate | Harness nur unter tests/ | CLOSED | Gegenprobe G2: kein neuer `.put(` in src/ außer carddav.py:624; tests/contract/test_no_destructive_calls.py:508 bleibt 8 |
| T-36-07-02 | Repudiation | Gegenprobe mit dem Muster der Umsetzung | mitigate | Rohlesen, ETag, Tabellenzeilen | CLOSED | 36-07-SUMMARY Zeile 84 (Harness-Karte von Hand, nie vobject); live Zeilen `etag und sha256(carddata) unveraendert`, `zeilen mit der uid=...` (raw/36-08-live34-08b.txt:35-57) |
| T-36-07-03 | Tampering | Testdaten bleiben liegen | mitigate | Teardown, BASELINE vorher = nachher | CLOSED | raw/36-08-live34-08b.txt:4-10, :106-113 `AUFRAEUMEN ... rest=0`, `gleich=ja`; raw/36-08-live35-08.txt gleich; Kanarie 5 passed (36-08-SUMMARY) |
| T-36-07-04 | Information Disclosure | Geheimnisse und Kontaktwerte in Zeilen | mitigate | keine Passwörter, Scan vor Übernahme | CLOSED | 36-08-SUMMARY Zeile 43 "Geheimnis-Scan 0 Treffer"; Zeilenformat ohne Passwort und ohne Kontaktwert (raw/36-08-live34-08b.txt durchgelesen) |
| T-36-07-05 | Elevation of Privilege | Zwei-Konten-Fall nicht belegt | mitigate | eigener Fall zwei-konten | CLOSED | tests/integration/test_contacts_create_live.py:1076; raw/36-08-live34-08b.txt:71-73, raw/36-08-live35-08.txt:71-73 |
| T-36-08-01 | Denial of Service | Test-Stapel nach Neuregistrierung kaputt | mitigate | Rückweg-Tag, kein docker rm | CLOSED | 36-08-SUMMARY Zeile 37 (Rückweg-Tag `...:d6c0765a-vor36`), Zeile 58 (`unregister --force`, kein `docker rm`); raw/36-08-ablauf.txt:1-2 |
| T-36-08-02 | Denial of Service | fremde Container, Speicher | mitigate | Gates, seriell, eigene=0 | CLOSED | raw/36-08-ablauf.txt:3 `DOCKER ende eigene=0`; NC34 und NC35 nacheinander (raw/36-08-ablauf.txt:1-2) |
| T-36-08-03 | Information Disclosure | Geheimnisse in Protokollen | mitigate | Scan, Env-Dateien nur geladen | CLOSED | 36-08-SUMMARY Zeile 43; eigener Grep dieses Audits über raw/36-08-*.txt nach `AUTHORIZATION-APP-API` und `HP_SHARED_KEY=`: 0 Treffer |
| T-36-08-04 | Elevation of Privilege | Schreiben in fremdes oder nicht genanntes Buch live | mitigate | Fälle zwei-konten, geteilt-*, system-* | CLOSED | raw/36-08-live34-08b.txt:47-73, raw/36-08-live35-08.txt:47-73, je `ergebnis=ok` für appapi und apppw |
| T-36-08-05 | Tampering | Testdaten bleiben | mitigate | Teardown, BASELINE, Kanarie | CLOSED | raw/36-08-live34-08b.txt:106-113; 36-08-SUMMARY Ergebnistabelle (AUFRAEUMEN rest=0 auf beiden Fassungen) |
| T-36-09-01 | Repudiation | Sicherheitsvertrag mit abgeschriebenen Belegen | mitigate | Belege am audited_head geöffnet, Gegenproben unabhängig | CLOSED | dieses Dokument: alle Zeilenangaben an bc483423 geöffnet; Gegenproben G1 bis G4 unten mit eigenem Programm (AST, Hash, Zeilenleser), nicht über die Tests der Umsetzung |
| T-36-09-02 | Repudiation | offener Threat still übergangen | mitigate | threats_open gezählt, Owner-Frage je offenen Punkt | CLOSED | `threats_open: 1` im Frontmatter (T-36-F-02); Owner-Frage im Checkpoint 36-09 Task 3 gestellt, nicht selbst akzeptiert |
| T-36-09-03 | Information Disclosure | Doku verspricht mehr als der Code | mitigate | jede neue Aussage mit Datei:Zeile | CLOSED | 36-09-SUMMARY Abschnitt "Belege der neuen Doku-Aussagen" |
| T-36-09-04 | Tampering | Requirement-Wortlaut still geändert | mitigate | nur Übergabe mit ENTSCHEID-Zeilen | CLOSED | `.planning/REQUIREMENTS.md` in Phase 36 unverändert (`git diff --quiet 133ef319 bc483423 -- .planning/REQUIREMENTS.md` Exit 0); Übergabe CONT-05 und CONT-06 in 36-09-SUMMARY nach raw/36-freigaben.txt:4-5 |

### Einträge aus der Ausführung

| Threat ID | Category | Component | Disposition | Mitigation | Status | Beleg |
|-----------|----------|-----------|-------------|------------|--------|-------|
| T-36-F-01 | Information Disclosure (Eigentümer eines geteilten Buchs in Meldungen von contacts_create) | tools/contacts.py `_shown`, `_names`, `_writable_hint`, `_candidate` | mitigate | Befund des ersten Livelaufs 36-08 (raw/36-08-nc34-live34-08.txt, Fall `fremdname`): Nextcloud liefert den Anzeigenamen geteilter Bücher als `<name> (<Eigentümer>)`, Hinweise und Kandidatenlisten trugen ihn weiter. Behoben per TDD: RED 2a6f6598, GREEN c9b67d0f | CLOSED | contacts.py:453-516 (Eigentümergruppe abgeschnitten, nur bei geteilten Büchern; ohne eigenen Namen generisch `a shared address book`); tests/unit/test_contacts_create.py:662-751; Zweitlauf raw/36-08-live34-08b.txt:87 und raw/36-08-live35-08.txt:87 `mit-konto-id-oder-uri=0` |
| T-36-F-02 | Information Disclosure (Eigentümer eines geteilten Buchs in Antworten von contacts_search) | tools/contacts.py:86-99, :138 (`book.display_name`), carddav.py:268-269 (`display_name or uri`) | mitigate (Owner-Entscheid gap, b80082d0) | gemeinsame Hilfsfunktion `carddav.public_name` (Anzeigename ohne angehängten Eigentümer, neutral "a shared address book" ohne Namen, nie die URI); `AddressBookRef.label` für Treffer und `degraded`; `query_contacts` nennt in Fehlern den Namen statt der URI; Tests tests/unit/test_contacts_search_shared_names.py (11 Fälle); Gegenprobe R9 an einer Kopie mit rohem Anzeigenamen: 4 failed | CLOSED (9f725756) | Nachtrag 2026-11-27: geschlossen per Gap-Fix, Ausnahme vom Lese-Pin vom Owner freigegeben; Livebeleg mit geteiltem Buch folgt durch die Hauptsitzung. Ursprünglicher Befund: Schwere niedrig. Seit dem ersten Release (05361569, milestone-v1.0) meldet contacts_search ein geteiltes Buch unter dem Anzeigenamen, den Nextcloud dem Konto liefert, also `<name> (<Anzeigename des Eigentümers>)`; fehlt ein Anzeigename, fällt der Name auf die URI zurück, die die Konto-Id des Eigentümers trägt (carddav.py:269). Der Fall ohne Anzeigenamen ist live nicht gemessen. contacts_create zeigt seit c9b67d0f keinen Eigentümer mehr, die beiden Werkzeuge sind damit uneinheitlich. Offen beim Owner seit 36-08 (36-08-SUMMARY Zeile 61); schließen nur per Gap-Plan oder als vom Owner akzeptiertes Risiko, nicht durch den Ausführer. Öffentlich und ehrlich beschrieben in docs/threat-model.md (Abschnitt Information disclosure, Commit bc483423) |
| T-36-F-03 | Tampering (Umfeld: Änderungen außerhalb der vier Dateien, neue Netzaufrufe) | src/ | mitigate | Umfeldprüfung | CLOSED | siehe Abschnitt "Umfeldprüfung", ohne Befund |
| T-36-F-04 | Information Disclosure (URI eines geteilten Buchs samt Konto-Id des Eigentümers in einer Fehlermeldung) | carddav.py:166-188 `safe_segment`, erreicht über :162 `addressbook_url` aus :785 `query_contacts` (contacts_search, auch in `degraded` und im Fehler "None of the address books could be read") und über :645 `card_url` (contacts_create) | mitigate (offen, Owner-Entscheid nötig) | keine: `safe_segment` schreibt den rohen Wert in die Meldung (`f"The {what} name {raw!r} contains a path separator."`, :180). Trägt die URI eines geteilten Buchs einen `\` (oder ein `%2F`, das :304 und :512 per `unquote` zu `/` machen), lautet die Antwort beider Werkzeuge `The address book name 'a\\b_shared_by_<konto-id>' contains a path separator.` | **CLOSED** (bea49914, bestätigt an e49f7ce1) | Fix: carddav.py:186-208 nennt in keinem Zweig den Wert (:199, :202); zweite unabhängige Prüfung P2/P3 an e49f7ce1 ohne Treffer. Ursprünglich: Befund der unabhängigen Prüfung an ef89aef2, Gegenprobe P2 unten (Fälle `geteilt-backslash-uri` und `geteilt-backslash-uri-genannt`: `konto_id_oder_uri=JA`). Ob Nextcloud ein Adressbuch mit `\` im URI anlegt (MKCOL mit `%5C`), ist nicht gemessen; der Codepfad selbst ist belegt und widerspricht der Zusage "nie die URI" aus T-36-04-04, T-36-05-05 und T-36-F-02. Vorschlag: Meldung von `safe_segment` ohne den Rohwert, mindestens bei `_shared_by_` im Wert; Test mit gepflanzter URI je Werkzeug |
| T-36-F-05 | Information Disclosure (Anzeigename des Eigentümers bleibt im Buchnamen) | carddav.py:109-139 `public_name`, `_group_start` | mitigate (offen, Owner-Entscheid nötig) | keine für Eigentümernamen mit unpaarigen Klammern: `_group_start` zählt Klammern rückwärts und findet bei `Bob :)`, `Bob)` oder `(Bob` keine abschließende Gruppe beziehungsweise keine mit Leerzeichen davor; dann bleibt der ganze Name `Team (Bob :))` stehen. Bei `Bob ((x)` kommt `Team (Bob` heraus, also ein Teil des Eigentümernamens | **CLOSED** für die Form mit unpaarigen Klammern (bea49914, bestätigt an e49f7ce1; Rest siehe T-36-F-07) | Fix: carddav.py:109-146 (`public_name` mit `_balanced`), P1 an e49f7ce1: alle vier Formen ergeben `a shared address book`. Ursprünglich: Gegenprobe P1 unten. Betrifft contacts_search (`AddressBookRef.label`, :152) und contacts_create (`_shown`, contacts.py:486-488) gleich. Die Konto-Id selbst ist nicht betroffen, solange Nextcloud-Konto-Ids keine Klammern enthalten (Annahme aus der Nextcloud-Zeichenregel für Benutzernamen, hier nicht gemessen); der Anzeigename des Eigentümers wählt dieser frei. Vorschlag: den Eigentümernamen gezielt als Suffix ` (<name>)` entfernen, wenn die Discovery ihn liefert (vorher messen, ob Nextcloud ihn für Adressbücher ausgibt); geht das nicht eindeutig, generisch `a shared address book` zeigen statt eines Teilnamens; Tests mit den Formen aus P1 |
| T-36-F-06 | Information Disclosure (URI eines geteilten Kalenders oder einer geteilten Aufgabenliste samt Konto-Id des Eigentümers in einer Fehlermeldung) | caldav.py:107-122 `safe_segment`, erreicht über `calendar_url` aus calendar_list_events, calendar_create_event und den Aufgabenwerkzeugen | mitigate (Owner-Entscheid 2026-11-27: Lücke, mitbeheben) | Meldungen ohne Rohwert, analog T-36-F-04 | **CLOSED** (263180c6, bestätigt an e49f7ce1) | Zweite unabhängige Prüfung: caldav.py:107-125 ohne Rohwert in allen Zweigen (P2), calendar_list_events mit `a%5Cb_shared_by_<id>` ohne Treffer (P3).  RED a80f73f9 (tests/unit/test_caldav_owner_leaks.py, 6 Fälle, vorher rot: Konto-Id in "… contains a path separator" und in `degraded` von calendar_list_events), GREEN 263180c6; Gegenprobe R9 an einer Kopie mit Rohwert in der Meldung: 4 failed |
| T-36-F-07 | Information Disclosure (Teil des Eigentümer-Anzeigenamens bleibt im Buchnamen, Rest der Klasse T-36-F-05) | carddav.py:109-146 `public_name` | mitigate (offen, Owner-Entscheid nötig) | keine für Eigentümernamen, die selbst die Folge `) (` tragen: Nextcloud liefert `<buch> (<eigentümer>)`; heißt der Eigentümer `x) (y`, lautet der Name `Team (x) (y)`, die letzte Gruppe `(y)` ist paarig, der Rest `Team (x)` ebenfalls, also wird `Team (x)` gezeigt. Ebenso `Bob) Team2 (Al` -> `Team (Bob) Team2`. Die Form ist nicht von einem Buch `Team (x)` mit Eigentümer `y` unterscheidbar; keine Klammerregel kann das trennen | **CLOSED** (Nachtrag 2026-12-06 durch die Hauptsitzung, Weg (b) aus Phase 36.1) | Befund der zweiten unabhängigen Prüfung an e49f7ce1, Gegenprobe P1 (Fälle `x) (y`, `Bob) Team2 (Al`); bestand schon vor bea49914 und ist keine Folge des Fixes. Konto-Id nicht betroffen (keine Klammern in Konto-Ids, Annahme nicht gemessen); der Eigentümer muss den Anzeigenamen selbst so wählen, und der Nutzer sieht ihn in Nextcloud ohnehin. Wege: (a) als Restrisiko akzeptieren; (b) den Eigentümer-Anzeigenamen aus der Discovery lesen, falls Nextcloud ihn für Adressbücher liefert (erst messen), und genau das Suffix ` (<name>)` entfernen, sonst generisch |

---

## Umfeldprüfung

- `git diff --stat 133ef319 bc483423 -- src/`: genau vier Dateien, `audit/allowlist.py` (+8/-1), `nextcloud/clients/carddav.py` (+479/-5), `server/reg_contacts.py` (+39/-5), `tools/contacts.py` (+406/-7). Keine weitere Datei unter src/, `appinfo/` unverändert, `uv.lock` und `pyproject.toml` unverändert.
- Netzaufrufe der vier Dateien (Gegenprobe G2, AST über jeden Aufruf `client.<methode>(...)`): carddav.py `PROPFIND`@211 (Suche, unverändert seit B), `PROPFIND`@424 (Schreibziele), `put`@624 (die eine Schreibstelle), `get`@650 (Rücklesen), `REPORT`@746 (Suche, unverändert seit B); tools/contacts.py, server/reg_contacts.py und audit/allowlist.py: keine. Damit kein neuer Netzaufruf außer PROPFIND, GET und dem einen PUT in carddav.py.
- Commits B..HEAD: 39, Autor und Committer alle `street1983nk <k.cherif@outlook.de>`, 0 Trailer, 0 Schließwörter vor `#Nummer`; Branch ohne Upstream (nichts gepusht).
- Pitfall 1 (Großbuchstaben-Teilstrings `MOVE`, `DELETE`, `COPY`, `PROPPATCH` unter src/): gehalten von tests/contract/test_no_destructive_calls.py:99 ff. und tests/unit/test_carddav_client.py, beide in den Gates grün.

## Gegenproben dieses Audits (R9, eigenes Programm, nicht die Tests der Umsetzung)

Programm im Scratchpad (`p36/gegenprobe.py`, nach dem Plan gelöscht), Aufruf `uv run --no-sync python <datei> 133ef319`:

- G1: Funktionstext von `build_discovery_body`, `build_addressbook_query`, `parse_addressbook_home`, `discover_addressbooks`, `query_contacts` per `git show 133ef319:` gegen HEAD verglichen: alle `gleich_wie_basis=ja`. SHA-256 selbst berechnet: Discovery `7b22f3b1...`, Query `33d2c89c...`, gleich den Pins.
- G2: Netzaufrufe per AST (Liste oben); zusätzlich `grep -rnE "\.put\(" src/` 8 Treffer, gleich `EXPECTED_PUT_CALLS = 8`.
- G3: `build_vcard` mit `;`, `,`, `\` in ORG und einem FN, der `END:VCARD BEGIN:VCARD` als Text enthält, mit einem eigenen Zeilenleser (Entfalten, Eigenschaftsname bis `:` oder `;`) gelesen: `BEGIN,VERSION,PRODID,UID,EMAIL,FN,ORG,TEL,END`, also eine Karte ohne eingeschmuggelte Eigenschaft. Ein LF im Namen: `ValueError` (abgelehnt).
- G4: Eigener Grep über raw/: `_shared_by_` gefolgt von einer Kennung (`_shared_by_[A-Za-z0-9]`) 0 Treffer (nur die Marke `<eigentuemer-fremd>`, der Platzhalter `<konto>` und das Wort selbst in Prosa); `AUTHORIZATION-APP-API` und `HP_SHARED_KEY=` 0 Dateien.

## Prüfspur secure-phase 36 an ef89aef2 (unabhängige Prüfung auf main)

Auftrag `/gsd:secure-phase 36` der Hauptsitzung, Prüfung gegen `main` = ef89aef2 (lokal, nichts gepusht). Code unter src/ und tests/unit, tests/contract ist seit 9f725756 unverändert (`git diff --stat 9f725756 ef89aef2 -- src/ tests/` nennt nur tests/integration/test_contacts_create_live.py). Die Zeilenangaben im Register oben beziehen sich auf bc483423 und 9f725756; durch den Gap-Fix T-36-F-02 sind Zeilen in carddav.py verschoben (die eine Schreibstelle steht jetzt bei :664, nicht :624). Die Zeilen dieses Abschnitts gelten an ef89aef2.

Eigenes Muster: ein Probenprogramm im Scratchpad (`p36/probe.py`, Aufruf `uv run --no-sync python <datei>`), das `contacts.search` und `contacts.create` über einen `httpx.MockTransport` mit selbst gebauten Multistatus-Antworten aufruft, jede Antwort und jede Fehlermeldung als Text nach einer gepflanzten Konto-Id und nach `_shared_by_` durchsucht und jeden PUT samt `If-None-Match` mitschreibt. Es nutzt keinen Test und keinen Helfer der Umsetzung.

### Ergebnis je Bedrohungsgruppe

| Gruppe | Threats | Ergebnis | Beleg an ef89aef2 |
|--------|---------|----------|-------------------|
| (1) kein PUT ohne `If-None-Match: *`, Pin | T-36-04-01, T-36-04-02, T-36-07-01 | CLOSED | eigener Grep `\.put\(` über src/: 8 Stellen (exapp/status.py:57, caldav.py:408, carddav.py:664, dav.py:902, :929, :1061, :1205, tasks.py:540), gleich `EXPECTED_PUT_CALLS = 8` (tests/contract/test_no_destructive_calls.py:508); carddav.py:664-669 literaler Header `{"If-None-Match": "*", ...}`, ohne `If-Match`, ohne eigenen Timeout; Netzaufrufe in carddav.py nur :251 PROPFIND, :464 PROPFIND, :664 PUT, :690 GET, :786 REPORT; tools/contacts.py und server/reg_contacts.py ohne einen Aufruf am Client. contacts.py:202-203 frische `uuid4` als UID und Objektname, :212 genau ein Aufruf `put_new_card`, kein zweiter nach 412/409 (carddav.py:719-728 `ConflictError`). Probe: jeder PUT trug `If-None-Match: *` (`inm=['*']`), bei 412 und 404 genau ein PUT |
| (2) keine Konto-Id oder URI fremder Eigentümer | T-36-04-04, T-36-05-05, T-36-F-01, T-36-F-02 | CLOSED mit zwei neuen Befunden | Normalfälle der Probe ohne Treffer: geteiltes Buch ohne Anzeigenamen in contacts_search mit 500 (Fehlertext und Hinweis nennen `a shared address book`), geteiltes Buch mit Namen und 404, contacts_create mit nur lesend geteiltem Buch (Kurzname und voller Name mit Eigentümer), ohne Anzeigenamen, schreibbar geteilt ungenannt, genannt mit 404 und 412. Code: carddav.py:118-126 (`_shared_by_` im Namen ergibt `a shared address book`), :152, :794 (Fehler nennen das Label, nicht die URI), contacts.py:97, :138, :486-499, :508. Live: raw/36-09-live34-09.txt und raw/36-09-live35-09.txt `suche-geteilt ... antwort ohne konto-id und ohne _shared_by_`, `fremdname antworten=30 mit-konto-id-oder-uri=0`. **Neu offen: T-36-F-04 und T-36-F-05** (Register oben) |
| (3) nur lesend geteilte, System- und generierte Bücher vor dem PUT abgelehnt | T-36-03-03, T-36-03-05, T-36-05-01, T-36-05-06, T-36-02-04, T-36-08-04 | CLOSED | contacts.py:345-349 (Präfix im genannten Namen, vor der Discovery), :370-387 (genannt: `generated` oder nicht `writable` wird abgelehnt), :390 (ungenannt nur eigen, schreibbar, nicht generiert); carddav.py:527-531 (`own` nur ohne fremden owner-principal und ohne `_shared_by_`, `writable` nur mit `bind`/`write`/`all` und ohne read-only-Text, `generated` per Präfix). Probe: `ro-geteilt-genannt`, `ro-geteilt-genannt-voll`, `system-genannt-anzeigename`, `system-genannt-uri`, `recent-mit-unbind` (generiertes Buch selbst mit Schreibrechten), `eigen-ro`, `rw-geteilt-ungenannt-kein-eigenes`: jeweils `puts=0`. Live: raw/36-09-live35-09.txt:43-57 (`der hook sah kein PUT`) |
| (4) Audit nennt nur Parameternamen | T-36-06-01 | CLOSED | audit/record.py:105 Schnittmenge der Argumentnamen mit `PARAM_ALLOWLIST`, kein Wert; audit/allowlist.py:59 `contacts_create` nur `addressbook`, :25-40 `full_name`, `emails`, `phones`, `organization` in `FORBIDDEN_PARAMS`; server/__init__.py:167-172 schreibt bei Ablehnung nur `reason`, nie die Meldung. Die Ablehnungstexte selbst nennen nur Feldnamen (contacts.py:257-328, Probe: kein Kontaktwert im Text). Live: raw/36-09-live35-09.txt `audit ... params=["addressbook"] ... kein wert in irgendeiner spalte` |
| (5) CR/LF und Steuerzeichen abgelehnt | T-36-03-01, T-36-03-02, T-36-05-03 | CLOSED | carddav.py:339-355 (`< 0x20`, `0x7F` bis `0x9F`, U+2028, U+2029, Surrogat), aufgerufen in contacts.py:258, :290, :319, :339 für alle fünf Parameter und zweitens im Bauer carddav.py:403-407. Probe: CR, LF, NUL, NEL, U+2028, DEL, TAB je in `full_name`, `organization`, `emails`, `phones`, `addressbook`: alle abgelehnt, keine einzige Anfrage, kein Wert im Text |
| übrige Plan-Threats (Messung, Docker, Teardown, Repudiation, Weg nach main) | T-36-01-*, T-36-02-01/02/03/05, T-36-04-03/05/06, T-36-05-02/04, T-36-06-02 bis -05, T-36-07-02 bis -05, T-36-08-01/02/03/05, T-36-09-*, T-36-10-*, T-36-SC | CLOSED | Belege des Registers oben stichprobenartig nachgelesen; eigener Grep über raw/*.txt nach `AUTHORIZATION-APP-API`, `HP_SHARED_KEY=`, `_shared_by_[A-Za-z0-9]`: 0 Dateien; raw/36-09-live35-09.txt `AUFRAEUMEN ... rest=0`, alle BASELINE `gleich=ja`; `git diff --stat 133ef319 ef89aef2 -- src/ uv.lock pyproject.toml appinfo/` nur die vier Dateien; 53 Commits 133ef319..ef89aef2 alle `street1983nk <k.cherif@outlook.de>`, 0 Trailer, 0 Schließwörter |

### Gegenproben dieses Laufs

- P1 `public_name("Team (<eigentümer>)", shared=True)`: `Alice` -> `Team`, `Alice (IT)` -> `Team`, Konto-Id ohne Klammern -> `Team`; aber `Bob :)` -> `Team (Bob :))`, `Bob)` -> `Team (Bob))`, `(Bob` -> `Team ((Bob)`, `Bob ((x)` -> `Team (Bob` (T-36-F-05).
- P2 Discovery mit `a%5Cb_shared_by_<konto-id>`: contacts_search antwortet mit dem Fehler `The address book name 'a\\b_shared_by_<konto-id>' contains a path separator.` im Hinweis, contacts_create mit derselben Meldung, beide ohne Anfrage an das Buch (T-36-F-04).
- P3 Tests der Phase gezielt: `uv run --no-sync pytest` über test_contacts_create, test_contacts_search_shared_names, test_contacts_tools, test_carddav_client, test_carddav_vcard_builder, test_carddav_write_discovery, test_carddav_writer, test_account_id_paths, contract/test_no_destructive_calls, contract/test_audit_surface, contract/test_tool_surface: 657 passed.

### Bewertung

Alle 56 bisherigen Einträge und die fünf Schwerpunkte des Auftrags sind am Code belegt; dazu kommen zwei neue Einträge, zusammen 58, davon 56 CLOSED und 2 OPEN. Die zwei neuen Befunde sind niedrig (T-36-F-04 setzt einen Pfadtrenner im URI eines fremden Buchs voraus, T-36-F-05 legt einen Anzeigenamen offen, den der Nutzer in Nextcloud ohnehin sieht), widersprechen aber der Zusage aus T-36-F-01 und T-36-F-02 und bleiben nach der Hausregel offen, bis der Owner per Gap-Plan oder als akzeptiertes Risiko entscheidet. Kein Befund an Implementierungsdateien geändert.

## Prüfspur zweite Prüfung an e49f7ce1 (unabhängig, nach den Fixes)

Prüfung gegen `main` = e49f7ce1 (lokal, nichts gepusht). `git diff --stat ef89aef2 e49f7ce1 -- src/ tests/`: nur carddav.py, caldav.py, die zwei neuen Testdateien test_carddav_owner_leaks.py und test_caldav_owner_leaks.py sowie eine Erwartung in test_contacts_search_shared_names.py (`"Plain"` geteilt ergibt jetzt `a shared address book`). Eigenes Probenprogramm `p36/probe2.py` im Scratchpad, wieder über `httpx.MockTransport` und Textsuche nach gepflanzter Konto-Id und `_shared_by_`, ohne Tests oder Helfer der Umsetzung.

- P1 `public_name` mit 16 Paaren aus Buch- und Eigentümername: `Bob :)`, `Bob)`, `(Bob`, `Bob ((x)` ergeben jetzt `a shared address book` (T-36-F-05 zu); `Alice`, `Alice (IT)`, `Al (b) c`, Konto-Id ergeben `Team`; Buch `Team (Nord)` bleibt `Team (Nord)`; Bücher `Team :(` und `Team :)` werden generisch (Preis der Regel, kein Leck); Formen ohne ` (` am Ende, leer oder mit `_shared_by_` ergeben generisch; eigene Bücher bleiben unverändert. Offen: `x) (y` ergibt `Team (x)`, `Bob) Team2 (Al` ergibt `Team (Bob) Team2` (T-36-F-07).
- P2 `safe_segment` beider Module mit `\`, `/`, `.`, `..`, Steuerzeichen, Leerraum, leer, jeweils mit `_shared_by_<id>` im Wert: 14 Meldungen, 0 Treffer (carddav.py:186-208, caldav.py:107-125).
- P3 Werkzeuge mit `a%5Cb_shared_by_<id>` in der Discovery: contacts_search (mit und ohne Anzeigenamen), contacts_create genannt, calendar_list_events (allein und neben einem eigenen Kalender): 0 Treffer in Antwort, `degraded` und Fehlertext (T-36-F-04, T-36-F-06 zu).
- Neue Wege durch die Fixes: keine gefunden. Eigener Grep über carddav.py, caldav.py und tools/contacts.py nach Meldungen mit Rohwert (`!r}`, `{raw`, `{uri`, `{calendar_uri`, `{addressbook_uri`, `{href`, `{path`, `{url`): in carddav.py und tools/contacts.py 0 Treffer; in caldav.py nur :297 `_check(response, f"the calendar {calendar_uri}")` in `query_events`. Diese Stelle nennt bei einem Statusfehler die rohe URI eines geteilten Kalenders; sie ist nicht durch die Fixes entstanden, gehört zum Kalender und ist als Befund in Phase 36.1 eingeplant (36.1-01-PLAN.md:61, 36.1-03-PLAN.md:86), ebenso die Hinweise `<display_name> (<uri>)` in tools/calendar.py (36.1-CONTEXT.md D-36.1-03). Für den Vertrag von Phase 36 (Kontakte) kein offener Punkt.
- Schreibweg unverändert: eigener Grep `\.put\(` über src/ weiter 8 Stellen.
- Gezielte Tests: 15 Dateien (die zwei neuen Owner-Leak-Tests, alle Kontakt- und CardDAV-Tests, test_caldav_client, test_calendar_tools, test_account_id_paths, contract/test_no_destructive_calls, test_audit_surface, test_tool_surface): 756 passed.

Ergebnis: 60 Einträge, 59 CLOSED, 1 OPEN (T-36-F-07, niedrig).

**Nachtrag 06.12.2026 (Hauptsitzung, Integration des Strangs nach main, Branch `integrate/36-36.1-shared-names`): T-36-F-07 ist CLOSED.** Phase 36.1 hat Weg (b) gebaut: die Klammerregel ist weg, `public_name` in `src/mcp_connector/nextcloud/clients/shared_names.py` schneidet genau das Suffix " (<owner-displayname>)" ab, wobei der Anzeigename aus der Discovery jeder Familie kommt; bleibt nichts davor oder passt das Suffix nicht, heißt die Sammlung generisch. Damit ist der Fall `x) (y` nicht mehr vom Namen abhängig. Belege am Code dieser Sitzung nachgeprüft: `shared_names.py` trägt die Regel, `_balanced`/`_group_start` sind aus `src/` verschwunden, `tests/unit/test_shared_names.py` und `tests/unit/test_contacts_owner_display.py` halten die Formen, und 36.1-SECURITY.md führt den Livebeleg `OWNERDISPLAY familie=adressbuch ... passt=ja` auf Nextcloud 34 und 35. Stand jetzt: 60 Einträge, 60 CLOSED, `threats_open: 0`, `status: closed`. `status: open`, bis der Owner T-36-F-07 per Gap-Plan schließt oder als Restrisiko akzeptiert. Kein Implementierungscode geändert.

## Gates an bc483423 (36-RULES.md Abschnitt 3, alle Exit 0)

- pytest unit+contract: 8854 passed, 35 skipped
- check_tool_budget: 33 Werkzeuge 23876 Bytes (Budget 26000), Standard 28 Werkzeuge 19549 Bytes
- ruff check: All checks passed; ruff format --check: 428 Dateien formatiert
- pyright: 0 errors, 0 warnings
- vulture: 0 Funde

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-36-01 | T-36-SC | keine neue Abhängigkeit; vobject 0.9.9, lxml und httpx waren schon im Lock; uv.lock und pyproject.toml unverändert gemessen (Disposition accept zur Planzeit) | Planung (Owner-Plan 36-01, 36-03) | 2026-11-27 |

T-36-F-02 ist **nicht** akzeptiert, sondern nach dem Owner-Entscheid `gap` behoben (9f725756).

---

## Nachtrag 36-10: Weg nach main (Register T-36-10)

Weg B nach `FREIGABE weg antwort=b` und `FREIGABE ff-lokal antwort=ja` (raw/36-freigaben.txt): lokaler Fast-Forward von `main` 7bce62c1 auf 77f2944d per `git merge --ff-only plan/v1.9-0100` im Hauptrepo, kein Push, `origin/main` unverändert 42e6a6cd. Belege in raw/36-10-weg-nach-main.txt (zwei STAND-Zeilen, ENDSTAND).

| Threat ID | Category | Component | Disposition | Mitigation | Status | Evidence |
|-----------|----------|-----------|-------------|------------|--------|----------|
| T-36-10-01 | Spoofing | fremde Autorschaft oder Trailer auf main | mitigate | Prüfung über main..Branch vor dem Fast-Forward | CLOSED | 43 Commits (Stand d8a6d137), Autor und Committer nur street1983nk, 0 Trailer, 0 Schließwörter; ab d8a6d137 nur Planungscommits mit derselben Identität |
| T-36-10-02 | Repudiation | Schritt nach main ohne Owner-Freigabe | mitigate | FREIGABE weg und ff-lokal vor dem Schritt | CLOSED | beide Zeilen in raw/36-freigaben.txt (cb103dda, 32603e03), vom Koordinator auf Owner-Antwort eingetragen |
| T-36-10-03 | Tampering | Merge-Commit, Force-Push, Rebase mit Fremdcode | mitigate | nur `--ff-only`, kein Rebase nötig (`main_ist_vorfahr=ja`) | CLOSED | `main` = Branch-Kopf 77f2944d, kein Merge-Commit, kein Push |
| T-36-10-04 | Tampering | Arbeit anderer Sitzungen im Hauptrepo überschrieben | mitigate | kein Checkout, `--ff-only` | CLOSED | Hauptrepo auf `main`, einzige unversionierte Datei `.planning/phases/35-release-0-9-0-profile-fields/.gitkeep` unberührt |
| T-36-10-05 | Information Disclosure | PR-Text mit Session-Zeile | mitigate | Weg B ohne PR | CLOSED | kein PR angelegt |
| T-36-10-06 | Denial of Service | GitHub-API-Last | mitigate | Weg B ohne CI-Beobachtung | CLOSED | keine GitHub-Abfrage außer `git fetch` |

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-27 | 50 | 49 | 1 (T-36-F-02, niedrig, Owner-Entscheid offen) | Ausführer 36-09, Audit an bc483423 |
| 2026-11-27 | 50 | 50 | 0 | Ausführer 36-09, Nachprüfung an 9f725756 nach Gap-Fix T-36-F-02 (Gates: 8865 passed, 35 skipped; Budget 23876/33, 19549/28; ruff, pyright 0, vulture grün) |
| 2026-11-27 | 56 | 56 | 0 | Ausführer 36-10, Nachtrag Register T-36-10 nach dem lokalen Fast-Forward auf 77f2944d |
| 2026-11-27 | 58 | 56 | 2 (T-36-F-04, T-36-F-05, beide niedrig, Owner-Entscheid offen) | unabhängige Prüfung `/gsd:secure-phase 36` an main ef89aef2 (eigenes Probenprogramm, 657 gezielte Tests grün) |
| 2026-11-27 | 60 | 59 | 1 (T-36-F-07, niedrig, Owner-Entscheid offen) | zweite unabhängige Prüfung an main e49f7ce1: T-36-F-04, -05, -06 bestätigt geschlossen (eigenes Probenprogramm, 756 gezielte Tests grün) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept); T-36-F-02 nach Owner-Entscheid `gap` behoben
- [x] Accepted risks documented in Accepted Risks Log
- [ ] `threats_open: 0` confirmed: an e49f7ce1 nicht erfüllt, `threats_open: 1` (T-36-F-07); T-36-F-04, -05, -06 sind bestätigt geschlossen
- [ ] `status: verified` set in frontmatter: zurückgenommen auf `status: open` bis zum Owner-Entscheid

**Approval:** verified 2026-11-27 für den lokalen Stand 9f725756; durch die unabhängige Prüfung an ef89aef2 aufgehoben. An e49f7ce1 sind T-36-F-04 bis T-36-F-06 bestätigt geschlossen; offen bleibt T-36-F-07, bis der Owner ihn per Gap-Plan schließt oder als Risiko akzeptiert. `/gsd:secure-phase 36` (State A) läuft durch die Hauptsitzung auf `main` nach 36-10; der Livebeleg von contacts_search mit geteiltem Buch folgt vorher durch die Hauptsitzung.

## Fix-Belege zu T-36-F-04, T-36-F-05 und T-36-F-06 (Ausführer, 2026-11-27, vor der erneuten unabhängigen Prüfung)

- Owner-Entscheide: T-36-F-04 und T-36-F-05 als Lücke (500e8212), T-36-F-06 mitbeheben (in OWNER-ENTSCHEIDE-v1.9.md).
- T-36-F-04: `carddav.safe_segment` nennt den Wert nicht mehr ("The address book name is a dot path segment.", "… contains a path separator."). RED 3c843216 (tests/unit/test_carddav_owner_leaks.py), GREEN bea49914.
- T-36-F-05: `carddav.public_name` kürzt einen fremd geteilten Namen nur in der genauen Form "<name> (<x>)" mit paarigen Klammern (Gruppe am Ende schließt paarig, beginnt nach einem Leerzeichen, Name davor vorhanden und selbst paarig), sonst `SHARED_LABEL`. Die Fehl-Beispiele des Prüfers (`Bob :)`, `Bob)`, `(Bob`, `Bob ((x)`) sind Testfälle. RED 3c843216, GREEN bea49914. Der frühere Testfall `("Plain", shared=True) -> "Plain"` erwartet jetzt `SHARED_LABEL` (Folge des Owner-Entscheids).
- T-36-F-06: siehe Registerzeile; RED a80f73f9, GREEN 263180c6.
- Gegenproben R9 an Kopien von `src` (nie über die Umsetzung): carddav mit zurückgedrehter Klammerprüfung und Rohwert in der Meldung 5 failed; caldav mit Rohwert 4 failed.
- Volle Gates vor den GREEN-Commits, allein im Vordergrund nach dem Signal "Speicher frei": pytest unit+contract 8893 passed, 35 skipped; Budget 23876 Bytes bei 33 Werkzeugen (26000), Standard 19549 bei 28; ruff check und format grün (431 Dateien); pyright 0; vulture grün; Strichprüfung mit Positivkontrolle 0 Treffer.
- `threats_open: 3` (T-36-F-04, -05, -06) bleibt, bis die unabhängige Prüfung die Fixes bestätigt.
- Nachtrag zweite unabhängige Prüfung an e49f7ce1: alle drei Fixes bestätigt, `threats_open: 1` wegen des neuen T-36-F-07 (Abschnitt "Prüfspur zweite Prüfung an e49f7ce1").

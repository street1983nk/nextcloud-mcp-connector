---
phase: 39
slug: doku-budget-store-release-0-10-0
status: verified
threats_open: 0
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-12-11
audited_head: 2af8b5f7
---

# Phase 39: Security

Phase 39 liefert 0.10.0 aus: Dokumentation, Budget, Store-Texte, Release-Stand, zwei Volltests und der erste öffentliche Schritt. Der ausgelieferte Code stammt aus den Phasen 36, 36.1 und 37; Phase 39 ändert an `src/` nur die Versionszeile. Der Vertrag schließt deshalb zwei Dinge ab: das eigene Register der Phase und den Nachweis, dass der Code, den 0.10.0 ausliefert, derselbe ist, den die Verträge der Vorphasen auditiert haben.

Die drei Einträge von 39-09, die erst mit dem Push schließen, sind als solche gekennzeichnet; sie zählen nicht in `threats_open`.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Messung -> öffentlicher Text | README, CHANGELOG, Store-Texte, Release-Notiz und PR-Text sagen etwas über Rechte, Schreibgrenzen und getestete Instanzen |
| Test-Nextcloud -> Protokoll | Rohausgaben der Volltests können Geheimnisse, Tokens und Inhalte tragen |
| Vorphasen-Code -> Release | 0.10.0 liefert erstmals schreibende Werkzeuge für Kontakte und Formulare an alle Installationen |
| lokal -> GitHub | Push und PR machen Commits und Texte öffentlich und unveränderlich |

## Threat Register

### Register aus den Plänen 39-01 bis 39-05 (zur Planzeit verfasst)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-39-01-01 | Elevation of Privilege | Vorphasen im Release | mitigate | CLOSED | raw/39-01-tor.txt VORAUS je Vorphase mit threats_open=0; VERTRAG-Zeilen unten |
| T-39-01-02 | Repudiation | UMFANG | mitigate | CLOSED | FREIGABE umfang; UMFANG contacts=ja forms=ja pr54=nein |
| T-39-01-03 | Tampering | Worktree-Basis | mitigate | CLOSED | BASIS 28cb32f2 mit Positivkontrolle, origin_vor_main=0; Commit 8a9f9d2b |
| T-39-01-04 | Denial of Service | Registry | mitigate | CLOSED | GRENZE max_tool=1400 ueber=0, WERKZEUG-Zeilen je Werkzeug |
| T-39-02-01 | Repudiation | README*, docs, CHANGELOG | mitigate | CLOSED | raw/39-02-faktencheck.txt FAKTEN offen=0; Commit 964f4e07 |
| T-39-02-02 | Tampering | server/__init__.py | mitigate | CLOSED | "AST entfaellt (unveraendert)"; SRC-DELTA nur die Versionszeile |
| T-39-02-03 | Tampering (Issue geschlossen) | CHANGELOG [Unreleased] | mitigate | CLOSED | SCHLIESSWORT treffer=0 |
| T-39-02-04 | Information Disclosure | raw/39-02-faktencheck.txt | accept | CLOSED | AR-39-01 |
| T-39-03-01 | Denial of Service | BUDGET_BYTES | mitigate | CLOSED | MESSUNG 25899/35, RECHNUNG 30000, FREIGABE budget=verankern; Decke 1400 unverändert |
| T-39-03-02 | Tampering | scripts/check_tool_budget.py | mitigate | CLOSED | GEGENPROBE decke 1401 gemeldet=ja, budget 30001 gemeldet=ja, Kontrolle 30000 gemeldet=nein |
| T-39-03-03 | Repudiation | Kommentarzeilen | mitigate | CLOSED | MESSUNG und RECHNUNG, GEGENPROBE e1 22198->26000; Commit aa70bd49 |
| T-39-04-01 | Repudiation | info.xml description | mitigate | CLOSED | raw/39-04-store-entwurf.md je Aussage mit Datei:Zeile, FREIGABE store-text Variante N |
| T-39-04-02 | Denial of Service | info.xml | mitigate | CLOSED | test_exapp_env_setup.py grün vor dem Commit |
| T-39-04-03 | Tampering | info.xml description | mitigate | CLOSED | tests/contract/test_write_promise_truth.py grün, Pin in tests/unit/test_store_texts_frozen.py erneuert (EXPECTED_SHA256 ab ec397832, kein Commit; Commit ist 6d089dc7) |
| T-39-05-01 | Tampering | info.xml image-tag | mitigate | CLOSED | Manifest-Gate version = image-tag = Paketversion 0.10.0; Commit 240f8c14 |
| T-39-05-02 | Tampering | uv.lock | mitigate | CLOSED | UVLOCK geaendert=1 nur_projekt=ja zeile=613, genau ein Zeilenpaar |
| T-39-05-03 | Tampering (Issue oder PR geschlossen) | Entwürfe, Changelogs | mitigate | CLOSED | SCHLIESSWORT treffer=0, DASH treffer=0 mit Positivkontrolle |
| T-39-05-04 | Spoofing | Antwortentwürfe | mitigate | CLOSED | drei Entwürfe als Dateien im Repo, kein gh-Schreibaufruf, der Owner postet |
| T-39-05-05 | Repudiation | raw/39-05-release-notes.md | mitigate | CLOSED | Notiz aus dem geprüften Changelog-Block, Tested-Zeile in 39-08 gefüllt (b41f4c9e) |

### Register aus den Plänen 39-06 bis 39-08 (Volltests und Sprache)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-39-06-01 | Information Disclosure | raw/39-06-volltest-nc34.txt | mitigate | CLOSED | SCAN gesamt treffer=0 mit Positivkontrolle |
| T-39-06-02 | Elevation of Privilege | forms_browse | mitigate | CLOSED | LIVE forms_browse ohne Ergebnisrecht 0, Fremdkonto 0, Admin ohne Freigabe 0 |
| T-39-06-03 | Tampering | contacts_create | mitigate | CLOSED | LIVE doppel_uid 412 ueberschrieben=nein, System-Buch und Fremdkonto abgelehnt; KETTENPROBE 36/36 |
| T-39-06-04 | Information Disclosure | forms_create | mitigate | CLOSED | LIVE forms_create shares=0 oeffentlich=nein |
| T-39-06-05 | Denial of Service | Docker | mitigate | CLOSED | Gates vor jedem Start, fremde Container unberührt, DOCKER ende eigene=0 |
| T-39-07-01 | Repudiation | Werkzeugtexte | mitigate | CLOSED | SPRACHE tools-list; sieben Funde unter src/ als Folgepunkte, FREIGABE textfix-src |
| T-39-07-02 | Tampering | appinfo/info.xml | mitigate | CLOSED | STORETEXT keine Fehler, info.xml in 39-07 unverändert; gegen origin/main zwei Zeilen aus 240f8c14 (version, image-tag), Store-Texte gepinnt und grün |
| T-39-07-03 | Tampering | src/ | mitigate | CLOSED | SRC-DELTA nur die Versionszeile aus 39-05 |
| T-39-08-01 | Information Disclosure | raw/39-08-volltest-nc35.txt | mitigate | CLOSED | SCAN task3 (:372), SCAN gesamt (:383) und SCAN task4 (:405, am 11.12. nachgetragen), je treffer=0 mit Positivkontrolle |
| T-39-08-02 | Elevation of Privilege | contacts_create, forms_browse | mitigate | CLOSED | System-Buch und fremdes Buch abgelehnt, KETTENPROBE 36/36; Lücke profile_fields mit FREIGABE pf-nc35 |
| T-39-08-03 | Tampering | Forms und Contacts auf nc35 | mitigate | CLOSED | APP store nc35 contacts und forms stabil=ja nightly=nein |
| T-39-08-04 | Repudiation | CHANGELOG*, Notiz, PR-Text | mitigate | CLOSED | ABGLEICH nc35-aussage changelog=stimmt notiz=angepasst |
| T-39-08-05 | Denial of Service | Docker | mitigate | CLOSED | RAM- und Docker-Gate vor jedem Start, DOCKER ende eigene=0 |

### Register aus 39-09 (Push, zur Planzeit verfasst)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-39-09-01 | Spoofing | Commits, PR-Text | mitigate | CLOSED | raw/39-09-push.txt `PRUEFUNG vor=push-branch bereich=origin/main..HEAD commits=32 autor_committer_fremd=0 trailer=0 closes_woerter=0`; PR #83 Body ohne Session- und Attributionszeile (Grep vor der Anlage, `gh pr view 83` bestätigt) |
| T-39-09-02 | Tampering | Commit-Texte, PR-Text | mitigate | CLOSED | Schließwort-Grep über alle 32 Commit-Texte und über den PR-Body: 0 Treffer, Positivkontrolle meldet einen gepflanzten Satz |
| T-39-09-03 | Elevation of Privilege | contacts_create, forms_* | mitigate | CLOSED | VERTRAG-Zeilen 36, 36.1, 37 mit threats_open=0 und code_seit_audit=unveraendert; T-39-QP-01 bis T-39-QP-07; Bestätigung durch /gsd:secure-phase 39 |
| T-39-09-04 | Information Disclosure | CI-Logs | mitigate | CLOSED | raw/39-09-push.txt trägt je Job nur Name, conclusion, Run-Id, Job-Id und Dauer, dazu vier benannte CI-LIVE-Zeilen (nur die Zählzeilen der Live-Schritte); kein Logauszug mit Daten |

### Querprüfungen am ausgelieferten Code (T-39-QP)

| ID | Prüfung | Code | Live-Beleg |
|----|---------|------|------------|
| T-39-QP-01 | contacts_create schreibt nur PUT mit `If-None-Match: *` | nextcloud/clients/carddav.py:665 (`put_new_card`), Docstring :673-677; tools/contacts.py:213 einziger Aufrufer | LIVE contacts_create fall=doppel_uid http=412 ueberschrieben=nein (39-06:143); KONTAKT zweites-put PUT:412, ETag und sha256 unverändert (39-06:95-96) |
| T-39-QP-02 | kein zweiter Schreibversuch nach einer Ablehnung | carddav.py:676 "A refusal is not repeated" | derselbe 412-Fall, danach kein weiterer PUT im Protokoll |
| T-39-QP-03 | nie in ein generiertes Buch | tools/contacts.py:371-373 (Abweisung vor der Anfrage), :348 | KETTE contacts_create fall=system_buch fehler=ja auf NC34 und NC35 |
| T-39-QP-04 | Audit ohne Inhalt, nur Parameternamen | audit/allowlist.py:1-5, audit/accounts.py:42 | SCAN gesamt treffer=0 in beiden Volltesten, mit Positivkontrolle |
| T-39-QP-05 | Forms ohne Freigabe-Route, ohne Veröffentlichungsfeld, ohne löschende Route; genau ein PATCH mit fester Schlüsselmenge | nextcloud/clients/forms.py: POST auf :178, :211-213, :301-304 und der einzige PATCH :279 (`_patch_created`, nur aus `create_form` :209 und :224); erlaubt sind allein `FORM_PATCH_KEYS` title, description (:66) und `QUESTION_PATCH_KEYS` isRequired, name (:69), alles andere wird vor der Anfrage abgewiesen (:267-277), `ownerId` und `access` sind damit ausgeschlossen (:32); kein DELETE; der PATCH ist in 37-SECURITY.md auditiert (T-37-28, T-37-PR-01, T-37-PR-02) und im Destruktiv-Gate gepinnt | LIVE forms_create shares=0 oeffentlich=nein (39-06:233); FORMS-GESAMT freigaben=0 vorher und nachher auf beiden Instanzen |
| T-39-QP-06 | Destruktiv-Gate mit den neuen Aufrufstellen grün | tests/contract/test_no_destructive_calls.py | Lauf 2026-12-11 auf HEAD 2497fcde: 134 passed, exit=0 |
| T-39-QP-07 | pr54-Schema | entfällt | pr54=nein, kein Anhang-Code im Umfang (raw/39-01-tor.txt) |

### Register aus 39-10 bis 39-12 (Release-Schritte, nach dem Release geschlossen)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-39-10-01 | Tampering (Tag auf ungeprüftem Stand) | git tag | mitigate | CLOSED | Tag erst nach acht CI-MAIN-success-Zeilen auf fd75afa2 und FREIGABE tag-v0.10.0; PRUEFUNG vor=tag bereich leer, tag_auf_main=ja (raw/39-10-release.txt) |
| T-39-10-02 | Tampering (History umgeschrieben) | main | mitigate | CLOSED | nur Fast-Forward nach FREIGABE merge-main, kein force; Diff gegen CI-SHA nur Planung plus belegter Datums-Commit ed3d9bb6 (VORAUS ueber_branch_nur_planung=ja-plus-datum) |
| T-39-10-03 | Denial of Service (Installationen brechen) | Release-Asset, Image | mitigate | CLOSED | kein Asset gelöscht, kein Tag umgeschrieben; NACHWEIS asset status=302,200 groesse=72251 nach dem Release (raw/39-12-nachweise.txt) |
| T-39-10-04 | Repudiation (falsches Datum im signierten Archiv) | CHANGELOG*.md | mitigate | CLOSED | DATUM-Prüfung vor dem Fast-Forward (gleich=angepasst, Commit ed3d9bb6) und am Tag gegen main (DATUM tag=2026-12-11 changelog_main=2026-12-11 gleich=ja) |
| T-39-11-01 | Information Disclosure | Signaturschlüssel | mitigate | CLOSED | Schlüssel nur als Pfad an openssl und SCRATCH geloescht=ja (raw/39-11-store.txt); Negativ-Grep über den Phasenordner als Zeile SCAN schluessel treffer=0 mit Positivkontrolle (raw/39-11-store.txt, nachgetragen nach dem secure-phase-Befund vom 11.12.) |
| T-39-11-02 | Tampering (falsche Bytes signiert) | Asset | mitigate | CLOSED | DOWNLOAD groesse=72251 gleich ASSET-Zeile aus 39-10, sha256 ef834647…, SIGNATUR verify=Verified OK |
| T-39-11-03 | Spoofing (Submit ohne Auftrag) | Store | mitigate | CLOSED | FREIGABE signatur und FREIGABE submit je mit eigener Owner-Antwort vor dem Schritt (raw/39-freigaben.txt) |
| T-39-11-04 | Information Disclosure | Store-Token | mitigate | CLOSED | Token blieb Secret APPSTORE_TOKEN des Workflows; Negativ-Grep als Zeile SCAN token treffer=0 mit Positivkontrolle in raw/39-11-store.txt (der einzige Treffer der generischen 40-Zeichen-Klasse ist der öffentliche sha256 des Assets) |
| T-39-11-05 | Tampering (falsche Workflow-Eingaben) | store-submit.yml | mitigate | CLOSED | WORKFLOW-EINGABEN aus der YAML gelesen, gleich_wie_0.9.x=ja (raw/39-11-store.txt); dass direct_download unsere GitHub-Release-URL ist, belegt die Katalog-Zeile NACHWEIS katalog (Download-Feld = unser GitHub-Asset, raw/39-12-nachweise.txt) und die Runbook-Zeile Step 8 |
| T-39-12-01 | Repudiation (unbelegte Zahl) | docs/store-submission.md | mitigate | CLOSED | ZAHLEN gesamt=40 gefunden=40 mit Positivkontrolle (gepflanzte Zahl wird nicht gefunden); Katalog-Nachmessung in der Step-8-Zeile geschlossen (raw/39-12-nachweise.txt) |
| T-39-12-02 | Information Disclosure | Nachweisausgaben | mitigate | CLOSED | Ausgaben zuerst im Scratchpad, ghcr-Token nur im Scratchpad und nie protokolliert; Geheimnisprüfung als Zeile SCAN nachweisausgaben treffer=0 in raw/39-12-nachweise.txt (nachgetragen nach dem secure-phase-Befund vom 11.12.) |
| T-39-12-03 | Spoofing (Kommentar ohne Auftrag) | Issues #61, #62, #66, #53, #59, PR #54 | mitigate | CLOSED | Owner-Anweisung vom 11.12. (ANTWORT-Zeile in raw/39-freigaben.txt) hob D-39-06 für diese Runde auf; je Ziel eine FREIGABE-kommentar-Zeile; #61/#62 mit den in 39-09 freigegebenen Entwürfen unverändert, PR #54 mit einer belegten Faktenanpassung |
| T-39-12-04 | Repudiation (Phase ohne Sicherheitsvertrag abgehakt) | 39-SECURITY.md | mitigate | CLOSED | dieser Nachtrag; erneuter Lauf von /gsd:secure-phase 39 vor dem Abhaken an die Hauptsitzung übergeben (39-12-SUMMARY) |
| T-39-12-05 | Tampering (Issue ungewollt geschlossen) | Antworten | mitigate | CLOSED | Schließwort-Grep über die Entwürfe und alle sechs geposteten Texte als Zeile SCAN posts-schliessworte treffer=0 mit Positivkontrolle (raw/39-12-nachweise.txt; die PRUEFUNG-Zeilen deckten nur Commit-Texte, nachgetragen nach dem secure-phase-Befund vom 11.12.); geschlossen wurden #61, #62, #66 ausdrücklich auf Owner-Anweisung über gh issue close |

## Contracts of phases 36 to 38

| Phase | Vertrag | threats_open | audited_head | Code seit dem Audit |
|-------|---------|--------------|--------------|---------------------|
| 36 | 36-SECURITY.md | 0 | 2ecd3131 | unverändert (tools/contacts.py, clients/carddav.py, server/reg_contacts.py); secure-phase 2026-12-10, Nachlauf b3d476e6 |
| 36.1 | 36.1-SECURITY.md | 0 | f0ba4f2b | unverändert (clients/shared_names.py, tools/); secure-phase 2026-12-09 |
| 37 | 37-SECURITY.md | 0 (`status: partial`) | 7f39f580 | unverändert (tools/forms.py, clients/forms.py, server/opt_forms.py); secure-phase 2026-12-09, Teil A nachgezogen. Der Teil B (37-06 bis 37-12) ist nicht ausgeführt, 13 Einträge ENTFALLEN, und die Null ruht auf AR-37-02 (kein unabhängiger Review) und AR-37-03; Befund auch in raw/39-01-tor.txt |
| 38 | entfällt | - | - | kein Code: Phase 38 ist mit option-c auf 0.10.1 zurückgestellt, PR #54 reist nicht mit (VORAUS phase=38 code_auf_main=nein) |

`git diff --stat <audited_head>..HEAD -- <Dateien der Phase>` ist in allen drei Fällen leer. Das einzige `src/`-Delta des Branches gegen `origin/main` ist `src/mcp_connector/__init__.py` mit einer Zeile (Versionszeile 0.9.1 auf 0.10.0, Commit 240f8c14).

## Accepted Risks Log

| ID | Risiko | Begründung | Owner-Zeile |
|----|--------|------------|-------------|
| AR-39-01 | Die Faktenchecks und Protokolle der Phase stehen im Repo und nennen Zeilennummern, Zahlen und den Wortlaut öffentlicher Texte | keine Geheimnisse, keine Inhalte der Testkonten; SCAN je Protokoll treffer=0 mit Positivkontrolle | Disposition accept im Plan 39-02 |
| AR-39-02 | Profile Fields ist auf Nextcloud 35 nur als Nightly verfügbar, das Werkzeug ist dort nicht live geprüft | Lücke benannt in Protokoll, Release-Notiz und CHANGELOG 0.9.0 | FREIGABE pf-nc35 antwort=luecke datum=2026-11-20 (raw/35-freigaben.txt) |
| AR-39-03 | Die Beschreibung des Adressfelds läuft unter 480 px rechts aus dem Inhaltsbereich | kosmetisch, nicht neu in 0.10.0, Text durch Schieben erreichbar | FREIGABE sicht-ueberlauf-360 antwort=kandidat-0.10.1 datum=2026-12-11 |
| AR-39-04 | Die Sperre gegen veraltete ETags bei `files_update` greift erst ab einer Sekunde Abstand, weil Nextcloud sekundengenaue ETags vergibt | Nextcloud-Verhalten, kein Delta von 0.10.0; dokumentiert in docs/threat-model.md:265-269, docs/privacy.md:261, docs/hardening.md:80 und den Sprachfassungen, Abnahmeprogramm mit `ETAG_SECONDS_APART`; Produktgegenmittel ist 0.10.1-Kandidat | FREIGABE etag-befund antwort=weg-a-dokumentieren datum=2026-12-10 |

## Security Audit Trail

| Datum | Ereignis | Ergebnis |
|-------|----------|----------|
| 2026-12-10 | secure-phase-Nachlauf Phase 36 vor dem 0.10.0-Tag (Commit b3d476e6) | threats_open 0, Register 60/60 CLOSED |
| 2026-12-11 | Querprüfungen T-39-QP-01 bis T-39-QP-07 am ausgelieferten Code | alle belegt, Destruktiv-Gate 134 passed |
| 2026-12-11 | Vertrag der Phase 39 verfasst (39-09 Task 1) | threats=36, closed=33, open=3 (alle drei erst mit dem Push) |
| 2026-12-11 | Push, PR #83 als Entwurf, CI 8 von 8 Jobs success im ersten Lauf (sha c6b0ade9) | T-39-09-01, -02 und -04 mit Beleg geschlossen; threats_open bleibt 0 |
| 2026-12-11 | /gsd:secure-phase 39 by the main session (State A, HEAD 5bff3f85) | threats_open 0; keine Implementierungslücke. Zwei Belegfehler im Vertragstext gefunden und berichtigt: die Zeile `SCAN task4` fehlte im Protokoll (Scan nachgeholt, treffer=0 mit Positivkontrolle), und die Beschreibung zu T-39-QP-05 verschwieg den einen PATCH des Forms-Clients (Text berichtigt, Minderung war vorhanden und in 37 auditiert). Dazu AR-39-04 nachgetragen, der `partial`-Status der Vorphase 37 benannt und zwei Zitatfehler berichtigt |
| 2026-12-11 | Nachtrag nach dem Release (39-10 bis 39-12): Fast-Forward, Tag, Workflow, Signatur, Submit, Nachweise; Register um 14 Einträge ergänzt, alle CLOSED | threats_open bleibt 0; audited_head 2af8b5f7 |
| 2026-12-11 | /gsd:secure-phase 39 nach dem Release (State A, HEAD fd5ade47): Auditor verifizierte die 14 Nachtrag-Einträge gegen die Protokolle | SECURED 14/14 CLOSED, keine Implementierungslücke; fünf Belegfehler gefunden (Negativ-Greps liefen nur im verify, eine Zitatstelle falsch), noch am selben Tag berichtigt: vier SCAN-Zeilen nachgetragen und die Beleg-Zellen korrigiert. threats_open bleibt 0 |

## Sign-Off

Der Vertrag trägt `threats_open: 0`, bestätigt durch den Lauf von `/gsd:secure-phase 39` am 2026-12-11. Die drei Einträge von 39-09, die mit dem Push schließen, sind am 2026-12-11 nach Push, PR-Anlage und grüner CI mit Beleg geschlossen worden; damit ist kein Eintrag des Registers mehr offen. Ohne diesen Vertrag und ohne den Lauf von `/gsd:secure-phase 39` wird nichts gepusht.

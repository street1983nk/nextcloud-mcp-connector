# Requirements: Milestone v1.9 "Forms und Kontakte anlegen" (Release 0.10.0)

**Defined:** 2026-11-27
**Core value:** Der Assistent sieht niemals mehr als der angemeldete Nutzer. Mit 0.10.0 kann er einen neuen Kontakt anlegen, Formulare der App Forms samt Antworten mit genau den Rechten der Ergebnisseite lesen und ein neues Formular anlegen, ohne dass eine bestehende Grenze (Rechte-Durchgriff, "No share changes", kein Überschreiben, kein Löschen, Audit) aufweicht.
**Grundlage:** Issues #61 (Forms, Excauboi) und #62 (Kontakte, Excauboi) samt Owner-Antworten vom 26.11.2026; PR #54 (Excauboi, offen, Owner im PR: "still aiming for 0.10.0"); Budgetmessung vom 27.11.2026 (unten). Keine Projekt-Recherche (Entscheid der Planung: der Umfang steht fest, die API-Fragen klärt die Recherche je Phase in `/gsd:plan-phase`).

## Scope-Entscheidungen

| ID | Entscheidung | Quelle | Konsequenz |
|----|--------------|--------|------------|
| E-v1.9-01 | Forms: keine Freigabe, kein öffentlicher Link, auch nicht hinter einem Schalter; das Formular bleibt unveröffentlicht, die Person veröffentlicht es in Forms. Antworten nur mit genau den Rechten der Ergebnisseite von Forms. `forms_create` legt nur neu an; kein Werkzeug ändert oder löscht ein Formular, seine Fragen oder Antworten | Owner, 26.11.2026, Antwort in #61; Excauboi bestätigt | FORM-03, FORM-05, FORM-06; Review prüft beides als Muss |
| E-v1.9-02 | `contacts_create`: nur Anlegen, neue UID, `If-None-Match: *`, kein Ändern, kein Löschen, ohne eigenen Schalter (wie `calendar_create_event`). Wir schreiben es | Owner, 26.11.2026, Antwort in #62; Excauboi: "Please go ahead with this one; I'll put my time into the Forms PR (#61)" | Phase 36 |
| E-v1.9-03 | Budget nach Hausregel E1 am gemessenen Endstand neu verankern (Messung plus 15 Prozent, auf 500 aufgerundet), Decke je Werkzeug bleibt 1400 | Planung 27.11.2026, BESTÄTIGT: Owner 27.11.2026 (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, b81e9f04) | BUDG-01 |
| E-v1.9-04 | Forms ohne eigenen Admin-Schalter; abschaltbar über das neue Bundle `forms` in `NC_MCP_DISABLED_TOOLS` (wie jedes Bundle) | Planung 27.11.2026, BESTÄTIGT: Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | FORM-02 |
| E-v1.9-05 | PR #54 (`files_update` aus einem ChatGPT-Anhang hinter `NC_MCP_FILES_UPDATE_ATTACHMENT`) reist in 0.10.0 nur mit, wenn er bis zum Release rebased ist und die vier Lesebefunde (Schalter aus nicht wie 0.9.x, Claude-Trailer, doppelte ZIP-Mitgliedsnamen, unbegrenzte Entpackgröße) geklärt sind; sonst 0.10.1. Eigene, abtrennbare Phase | Owner in PR #54 ("still aiming for 0.10.0"); präzisiert vom Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | Phase 38, FUPD-01 bis FUPD-03 |
| E-v1.9-07 | Stichtag Forms-PR 2026-12-11; kommt er nicht, geht 0.10.0 nur mit `contacts_create`, Forms in 0.11.0 | Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | Phase 37, Phase 39 |
| E-v1.9-08 | Standard-Adressbuch Option B: `contacts`, wenn vorhanden, eigen und beschreibbar; sonst genau ein eigenes beschreibbares; sonst Fehler mit Namen. Ein vom Nutzer selbst geteiltes eigenes Buch nur bei ausdrücklicher Nennung. Keine zusätzlichen Felder (Q-36-02) | Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | CONT-02 |
| E-v1.9-09 | Datei-Antworten von Forms gegen `kein-ki` prüfen (wie Tables-Linkzellen, D-28-14); `PATCH` nur mit Positivliste `title`, `description`, `isRequired` und Zähl-Pin `EXPECTED_PATCH_CALLS` | Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | FORM-04 bis FORM-06 |
| E-v1.9-10 | CONT-06 von 403 auf 404 nach der Messung; CONT-05 ohne "Anzahl der Felder"; Plan 36-10 Weg B (nur lokaler Fast-Forward, Push zusammen mit Phase 39) | Owner 27.11.2026 (OWNER-ENTSCHEIDE-v1.9.md) | CONT-05, CONT-06, Plan 36-10 |
| E-v1.9-06 | Neue Bundles und Werkzeugnamen frieren mit der Registrierung ein: Bundle `forms` (neu, elfte Familie), `contacts_create` im Bundle `contacts` | Planung 27.11.2026 | Changelog-Pflicht, `NC_MCP_DISABLED_TOOLS` |

## Budgetmessung vor dem Bau (27.11.2026, main 42e6a6cd, `uv run python scripts/check_tool_budget.py`)

| Zustand | Bytes | Werkzeuge |
|---------|-------|-----------|
| Alle Schalter an (autoritativ) | 22938 | 32 |
| Standard (Kontrollzeile) | 18611 | 27 |
| Budget | 26000 | |
| Rest | 3062 | |
| Decke je Werkzeug | 1400 | größtes heute: `files_upload` 1377 |

Schätzung der neuen Werkzeuge nach den nächsten Vorbildern (gemessen, nicht geraten, sind nur die Vorbilder):

| Werkzeug | Vorbild (Bytes) | Schätzung |
|----------|-----------------|-----------|
| `contacts_create` | `calendar_create_event` 1151, `notes_create` 545 | 900 bis 1150 |
| `forms_browse` | `profile_fields_browse` 910, `mail_browse` 1178, `tables_browse` 650 | 900 bis 1200 |
| `forms_create` | `tasks_create` 1363 (verschachtelte Fragenliste mit Typ-Enum, Optionen, `isRequired`) | 1100 bis 1400, Risiko an der Decke |
| PR #54 (kein neues Werkzeug, Parameter `file` an `files_update`) | vom Beitragenden auf f1acaca gemessen: 23410 mit allen Schaltern | plus 472 |

Folgerung: drei neue Werkzeuge kosten geschätzt 2900 bis 3750 Bytes (rund 730 bis 940 Token je Sitzung jedes Clients). Ohne PR #54 reicht der Rest von 3062 Bytes nur im günstigsten Fall; mit PR #54 (Rest dann 2590) reicht er nicht. Endstand geschätzt 26300 bis 27200 Bytes mit allen Schaltern (35 Werkzeuge), 21500 bis 22400 im Standard (30 Werkzeuge). Nach Hausregel E1 ergäbe das ein Budget von 30500 bis 31500. Werkzeugzahl weit unter Client-Grenzen (Cursor 80). `forms_create` muss unter 1400 bleiben, notfalls mit schmalerem Schema (Frage-Typ als Enum, keine Beispiele im Schema), nie durch Anheben der Decke.

## Durchgängige Regeln (keine eigenen Requirements, gelten in jedem Plan)

- R1: Jeder Plan, der `src/`, `tests/`, `scripts/`, `README*`, `docs/` oder `appinfo/` anfasst, endet mit `pytest tests/unit tests/contract -p no:xdist`, `scripts/check_tool_budget.py`, `ruff check`, `ruff format --check`, `pyright` (PYRIGHT_PYTHON_FORCE_VERSION=latest) und `vulture`, alle grün.
- R2: Alle nutzersichtbaren Texte dreisprachig DE/EN/FR; `CHANGELOG.md`, `CHANGELOG.de.md`, `CHANGELOG.fr.md` bewegen sich im selben Plan.
- R3: Kurze Produkttexte als Faktenliste; Store-Text-Entwurf vor dem Release dem Owner zeigen.
- R4: Vor JEDEM Push, Merge, Tag, Store-Submit, Kommentar und Review auf GitHub eine eigene Owner-Freigabe. Claude kommentiert und reviewt auf GitHub nicht; Antworten in #61, #62 und PR-Reviews liegen nur als Entwurf vor, Antworten auf Issues erst nach dem Store-Release.
- R5: Fremde PRs (#54, Forms-PR) nie ohne Antwort des Beitragenden oder fallbezogene Owner-Freigabe fertigstellen, umbauen oder mergen.
- R6: Probe- und Messprogramme nie unter `src/`; nie `python -c` oder `python -`, Skripte als Datei mit `uv run`.
- R7: Docker nur seriell, eine Instanz gleichzeitig, vor jedem Start `docker ps` und RAM-Gate (mindestens 4 GiB frei); laufen fremde Container (Findling-Sitzung, `avs-*`), wird gewartet, nie gestoppt.
- R8: Commits nur lokal mit `git -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit`, explizite Pfade, ohne Trailer, nie closes, fixes oder resolves vor einer Nummer.
- R9: Gegenproben nie mit dem Muster der Umsetzung (unabhängige Prüfung, Positivkontrolle).

## v1 Requirements

### Kontakt anlegen (CONT), Phase 36

- [x] **CONT-01**: Ein Assistent kann über `contacts_create` einen neuen Kontakt mit vollem Namen, E-Mail-Adressen, Telefonnummern und Organisation anlegen; der Connector schreibt eine neue vCard mit neuer UID per CardDAV-`PUT` mit `If-None-Match: *`, im DAV-Pfad die Konto-Id (Lehre aus #60, 0.9.1), und meldet die angelegte Karte zurück.
- [x] **CONT-02**: Ziel-Adressbuch: ohne Angabe nur, wenn das Ziel eindeutig ist (Regel wie E4 der Aufgaben: genau ein eigenes beschreibbares Adressbuch, sonst Fehler mit den Namen); nie still in ein geteiltes Adressbuch, nie in das System-Adressbuch (`z-server-generated--system`) oder ein anderes generiertes; ein geteiltes Ziel nur bei Nennung und Schreibrecht. Regel nach E-v1.9-08 (Option B): ohne Angabe das Buch `contacts`, wenn vorhanden, eigen und beschreibbar; sonst genau ein eigenes beschreibbares; sonst Fehler mit den Namen; ein vom Nutzer selbst geteiltes eigenes Buch nur bei ausdrücklicher Nennung.
- [x] **CONT-03**: Eine vorhandene Karte wird nie überschrieben: bei 412 oder belegter UID ein klarer Fehler ohne zweiten Schreibversuch; kein Ändern, kein Löschen, kein `MOVE`, kein `PROPPATCH`. Das Destruktiv-Gate (`EXPECTED_PUT_CALLS` von 7 auf 8, genau eine neue Aufrufstelle) und der Grep-Halter in `nextcloud/clients/carddav.py` ("contacts have no write path", T-01-57) werden bewusst und mit Gegenprobe umgestellt.
- [x] **CONT-04**: Eingaben können die vCard nicht aufbrechen: Zeilenumbrüche, `;`, `,`, `\` und Steuerzeichen werden nach RFC 6350 maskiert oder abgelehnt (keine eingeschleuste Eigenschaft, kein zweites `BEGIN:VCARD`), Längen und Anzahlen sind gedeckelt; belegt mit Negativtests.
- [x] **CONT-05**: Rechte und Audit: Schreiben nur mit den Rechten des verbundenen Kontos (AppAPI-Impersonation und App-Passwort), Audit-Eintrag ohne Kontaktinhalt (nur Ziel und Ergebnis, E-v1.9-10); Annotation nicht destruktiv, nicht idempotent; `contacts_search` findet die neue Karte (eine Kontakt-Id über `fetch` gibt es heute nicht und kommt nicht dazu).
- [x] **CONT-06**: Live belegt gegen echte Nextcloud (34 und 35) unter Impersonation: Anlegen im eigenen Adressbuch, Ablehnung im System-Adressbuch, geteiltes Adressbuch ohne Schreibrecht ergibt 404 (gemessen in 36-02 und 36-08 auf 34.0.3 und 35.0.0; E-v1.9-10), Doppel-UID ergibt Ablehnung ohne Überschreiben; Zwei-Konten-Negativbeweis.

### Geteilte Kalender und Aufgabenlisten ohne Eigentümer (SHARE), Phase 36.1

- [x] **SHARE-01**: Kalenderwerkzeuge (`calendar_list_events`, `calendar_create_event`, das Terminbein von `prepare_context` und Kalendertreffer in `fetch`/`search`/`unified_search`) nennen einen fremd geteilten Kalender nie mit Eigentümer, Konto-Id oder einer URI mit `_shared_by_`, auch nicht in Hinweisen, Kandidatenlisten und `degraded`; Namen nur in der genauen Form "<name> (<x>)" mit paarigen Klammern gekürzt, sonst neutral (Owner 27.11.2026).
- [x] **SHARE-02**: Aufgabenwerkzeuge halten dieselbe Regel auf jedem Ausgabeweg, auch wenn der Abgleich von D-32-14 nicht greift (dann neutral statt Name mit Eigentümer).
- [x] **SHARE-03**: Eine gemeinsame Hilfsfunktion für Kontakte, Kalender und Aufgaben; Unit-Tests mit den Fehl-Beispielen der Prüfung von Phase 36, Gegenprobe R9, Livebeleg auf NC34 und NC35 durch die Hauptsitzung, unabhängige secure-phase 36.1 mit `threats_open: 0`.

### Forms aus dem PR von Excauboi (FORM), Phase 37

- [ ] **FORM-01**: Vor dem Review liegt eine eigene, vom PR unabhängige Referenzmessung der Rechte von Forms (API v3, Forms 5.x) gegen eine echte Nextcloud mit Forms vor: wer welche Formulare listet, wer Fragen sieht, wer Antworten sieht (sechs Rollen laut 37-RESEARCH.md: Eigentümer, Freigabe mit Ergebnisrecht, Freigabe ohne Ergebnisrecht ohne und mit eigener Einreichung, Fremdkonto, Admin ohne Freigabe; dazu ein für alle Konten freigegebenes Formular), welche Routen das prüft, und wie sich Forms ohne installierte App verhält. Die Messung dient als Gegenprobe, nicht als Muster der Umsetzung.
- [ ] **FORM-02**: Neues Bundle `forms` (elfte Familie) mit `forms_browse` und `forms_create`, ohne eigenen Admin-Schalter (E-v1.9-04, vom Owner am 27.11.2026 bestätigt), abschaltbar über `NC_MCP_DISABLED_TOOLS`; ohne installierte Forms-App ein klarer Hinweis statt Fehlerkaskade.
- [ ] **FORM-03**: `forms_browse` listet ohne Argumente die eigenen und geteilten Formulare, mit Formular-Id das Formular mit Fragen und Optionen, mit `submissions=true` die Antworten seitenweise, jeweils nur über die Routen von Forms mit den Rechten des verbundenen Kontos; keine Antwort ist sichtbar, die die Ergebnisseite von Forms diesem Konto nicht zeigt (gegen FORM-01 live verglichen, inklusive Negativfälle).
- [ ] **FORM-04**: `forms_create` legt mit einem Aufruf ein neues Formular mit Titel, Beschreibung und Fragen an (Typen nach #61: `short`, `long`, `multiple`, `multiple_unique`, `dropdown`, `date`, `linearscale`, `file`; `text`; `isRequired`; Optionen), bleibt unter der Decke von 1400 Bytes und meldet bei einem Abbruch mittendrin, was angelegt wurde (der Connector kann nicht löschen).
- [ ] **FORM-05**: Kein Aufruf der Share-API von Forms (`/api/v3/forms/{formId}/shares` in keiner Methode), kein öffentlicher Link, kein Setzen von Zugriffs- oder Veröffentlichungsfeldern (`access`, `isPublic` oder gleichwertig), auch nicht hinter einem Schalter; gehalten von einer AST- oder Grep-Nadel mit Gegenprobe.
- [ ] **FORM-06**: Kein Werkzeug ändert oder löscht ein bestehendes Formular, seine Fragen oder Antworten; die einzigen schreibenden Routen sind die zum Neuanlegen in `forms_create`; Destruktiv-Gate und Audit decken die neuen Aufrufstellen ab, Antworttexte (Fremdtext) sind in `docs/threat-model.md` als Injektionsfläche benannt.
- [ ] **FORM-07**: Review-Befunde zum PR liegen als Entwurf beim Owner (keine Kommentare auf GitHub durch Claude); Merge erst nach Antwort des Beitragenden und Owner-Freigabe; Integrationstests gegen Nextcloud mit Forms grün; Live-Validierung unter Impersonation auf Nextcloud 34 und 35.

### Ersetzen aus einem ChatGPT-Anhang, PR #54 (FUPD), Phase 38 (Owner-Bestätigung offen)

- [ ] **FUPD-01**: Mit `NC_MCP_FILES_UPDATE` und `NC_MCP_FILES_UPDATE_ATTACHMENT` an kann `files_update` eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang ersetzen, nur mit ETag; mit dem neuen Schalter aus ist `files_update` byte-gleich zu 0.9.x (Schema-Vergleich).
- [ ] **FUPD-02**: Die Typprüfung liest die Bytes (Office/OpenDocument über `[Content_Types].xml` bzw. Manifest, PDF und Bilder über die ersten Bytes), ZIP-Grenzen vor `zipfile`, ZIP64 abgelehnt, XML über expat ohne DTD; vom Review mit eigenen bösartigen Dateien gegengeprüft.
- [ ] **FUPD-03**: Review des Owners samt Entwurf, Gates und Live-Rundlauf gegen Nextcloud; Merge nur mit Owner-Freigabe.

### Budget, Doku, Store, Release (BUDG, DOC, EXAPP), Phase 39

- [x] **BUDG-01** (complete 2026-12-11, Plan 39-03: Budget 30000 nach E1 am Endstand 25900/19550, Messzeile im Kopf von check_tool_budget.py; groesstes Werkzeug files_upload 1377): Budget am gemessenen Endstand neu verankert (E-v1.9-03, falls bestätigt) mit Messzeile im Kopf von `scripts/check_tool_budget.py`; jedes neue Werkzeug unter 1400 Bytes; die Schalterliste `SWITCHES` umfasst `NC_MCP_FILES_UPDATE_ATTACHMENT`, falls PR #54 mitreist.
- [x] **DOC-06** (complete 2026-12-11, Plaene 39-02/39-07: Faktencheck und Sprachdurchsicht EN/DE/FR, Doku-Wahrheitstests gruen): READMEs EN/DE/FR, `docs/` und Server-Instruktion sagen den Endstand: Werkzeugliste, Werkzeug- und Familienzahl, Bundle `forms`, Rechtetabelle, Schreibzusage um Kontakt anlegen und Formular anlegen präzisiert ("No share changes" bleibt wörtlich wahr), ehrliche Grenzen aus den Messungen; README-Faktencheck aller Sprachen; Doku-Wahrheits- und Zähltests grün.
- [x] **EXAPP-16** (complete 2026-12-11, Plan 39-04: Variante N freigegeben 10.12., Pin ec397832...): Store-Text dreisprachig mit einer Zeile "New in 0.10.0"; Entwurf vor dem Release beim Owner; SHA-256-Pin erst nach Freigabe erneuert.
- [x] **EXAPP-17** (complete 2026-12-11, Plaene 39-05 bis 39-12: Release 0.10.0 im Store, jede Freigabe einzeln in raw/39-freigaben.txt): Release 0.10.0 im Store nach Runbook `docs/store-submission.md`: Version an allen Stellen, CHANGELOG EN/DE/FR, Volltest DE/EN/FR auf Nextcloud 34 und 35 mit Forms, secure-phase mit `threats_open: 0` vor dem Tag, CI grün einschließlich `canary-nc35`, Signatur über das heruntergeladene Asset, Store-Einreichung über `store-submit.yml` im Findling-Repo im direct mode; Push, Fast-Forward von `main`, Tag, Signatur und Submit je mit eigener Owner-Freigabe.
- [x] **EXAPP-18** (complete 2026-12-11: Entwuerfe lagen seit 39-05; gepostet nach dem Store-Release am 11.12., auf ausdrueckliche Owner-Anweisung durch Claude ueber das Owner-Konto, #61/#62/#66 geschlossen, PR #54 kommentiert): Antwortentwürfe für #61, #62 und PR #54 (Dank an Excauboi, kurz, ohne Schließwörter) liegen vor; gepostet wird erst nach dem Store-Release, vom Owner.

## Future Requirements (deferred)

- `files_move` (Issue #52), laut Roadmap nach 0.10.0
- Tag-Alias `no-ai` neben `kein-ki` (Schreibweise beim Owner erfragen)
- Audit-Grund "unspecified" bei veraltetem ETag (offen aus 34-11)

## Out of Scope

- Formulare freigeben, veröffentlichen, öffentliche Links anlegen, auch hinter einem Schalter (E-v1.9-01)
- Formulare, Fragen oder Antworten ändern oder löschen; Antworten im Namen der Person abgeben
- Kontakte ändern, zusammenführen oder löschen; Adressbücher anlegen, freigeben oder löschen; Kontaktfotos und Gruppen schreiben
- Antworten von Forms in `prepare_context` oder in den Suchprovider ziehen
- Die mit Forms verknüpfte Tabellendatei anlegen oder ändern

## Offene Fragen (vor oder in der jeweiligen Phase an den Owner)

Stand 27.11.2026: Der Owner hat alle Punkte 1 bis 9 nach den Empfehlungen entschieden (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04; Scope-Tabelle E-v1.9-03 bis E-v1.9-10). Die Liste bleibt als Herkunft der Entscheide stehen.

1. E-v1.9-03 Budget neu verankern: ja?
2. E-v1.9-04 Forms ohne eigenen Schalter, nur über das Bundle abschaltbar: ja?
3. E-v1.9-05 PR #54 in 0.10.0: ja? Reihenfolge unabhängig, Phase 38 ist abtrennbar.
4. Wartet 0.10.0 auf den Forms-PR, oder geht 0.10.0 ohne Forms (dann Forms in 0.11.0), falls der PR bis zu einem Stichtag nicht reviewbar ist? Vorschlag: Stichtag beim Owner setzen lassen.
5. CONT-02: Standard-Adressbuch nach #62 ("first own address book that can be written to") oder strenger nach E4 (nur bei genau einem eigenen, sonst Fehler mit Namen)? Vorschlag der Planung: Nextcloud-Standardbuch `contacts` als Vorgabe, wenn vorhanden und eigen, sonst Regel E4; die Phase misst und legt vor.
6. Q-37-03 (aus 37-RESEARCH.md): Datei-Antworten von Forms (`fileId`) und die verknüpfte Tabelle gegen das Tag `kein-ki` prüfen? Vorschlag ja, wie bei den Tables-Linkzellen (D-28-14).
7. Q-37-04 (aus 37-RESEARCH.md): `forms_create` braucht `PATCH` (Titel, Beschreibung, `isRequired`), den ersten im Projekt; dieselben Routen setzen auch `access`, `ownerId`, Tabellendatei und Bestätigungsmail. Vorschlag: Positivliste `title`, `description`, `isRequired`, PATCH nur auf Ids aus demselben Aufruf, Zähl-Pin `EXPECTED_PATCH_CALLS`.
8. Wortlaut (aus 36-RESEARCH.md, nach Messung in 36-02 zu bestätigen): CONT-06 nennt 403 für ein nur lesend geteiltes Buch; laut Quellcode antwortet Nextcloud dort 404. CONT-05 "Anzahl der Felder" kann das Audit nicht abbilden (es kennt nur Parameternamen). Beides wird in 36-02 dem Owner als Änderung vorgeschlagen, nicht still geändert.
9. FORM-01 nennt fünf Rollen; die Recherche ergibt sechs (Einreichende ohne Ergebnisrecht sehen die eigene Antwort) plus ein für alle Konten freigegebenes Formular. Die Pläne messen sechs Rollen.

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| CONT-01 bis CONT-06 | 36 | Complete (2026-11-27; secure-phase durch, 36-SECURITY.md `status: closed`, `threats_open: 0`; auf `main` mit PR #70) |
| SHARE-01 bis SHARE-03 | 36.1 | Complete (2026-11-28; gemeinsame Hilfsfunktion `clients/shared_names.py`, Livebeleg NC 34 und NC 35 in 36.1-07 und 36.1-12, unabhängige secure-phase `status: closed`, `threats_open: 0`; auf `main` mit PR #70) |
| FORM-01 bis FORM-07 | 37 | Complete (2026-12-09; Forms kam über PR #65, Referenzmatrix FORM-01 und Live-Vergleich auf NC 34 und NC 35, FORM-07 mit `option-a` über die installierte ExApp-Kette belegt; Buchführung in PR #77) |
| FUPD-01 bis FUPD-03 | 38 | Pending (Owner-Bestätigung) |
| BUDG-01, DOC-06, EXAPP-16 bis EXAPP-18 | 39 | Complete (2026-12-11) |

Abdeckung: 24 Requirements, alle genau einer Phase zugeordnet.

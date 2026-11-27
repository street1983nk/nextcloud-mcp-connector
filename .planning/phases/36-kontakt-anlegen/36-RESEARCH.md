# Phase 36: Kontakt anlegen (`contacts_create`), Recherche

**Recherchiert:** 2026-11-27 (main f640002c, nur lesend, keine Nextcloud-Instanz berührt, kein Docker)
**Domäne:** CardDAV-Create auf Nextcloud 34/35 (sabre/dav 4.7.0, sabre/vobject 4.5.6), vCard-Bau mit vobject 0.9.9, Gates des Connectors
**Confidence:** HIGH für Code-Lage und Nextcloud-Quellcode, MEDIUM für Live-Verhalten (Statuscodes, Rechte unter Impersonation), das in der Phase gemessen werden muss

## Summary

Der Bau ist klein, die Gates sind groß. Das Werkzeug selbst ist ein `PUT` mit `If-None-Match: *` auf `addressbooks/users/<account id>/<book uri>/<uuid>.vcf`, eine vCard aus vobject, ein Rücklesen per `GET`. Fast die ganze Arbeit liegt in den Haltern, die heute "Kontakte schreiben nie" beweisen: zwei Grep-Tests verbieten das Wort `PUT` und den Aufruf `.put(` in `carddav.py`, das Destruktiv-Gate zählt genau 7 `PUT`, fünf Vertragstests frieren 27 bzw. 32 Werkzeuge, und das README-Gate verlangt eine Zeile in der Rechtetabelle aller drei READMEs sowie eine richtige Werkzeugzahl in `README.md`.

Drei Befunde aus dem Nextcloud-Quellcode ändern die Planung. (1) Ein `PUT` in ein fremdes Adressbuch ohne Schreibrecht (geteilt nur lesend, System-Adressbuch) antwortet **404, nicht 403**: `DavAclPlugin::checkPrivileges` wirft `NotFound`, sobald der Eigentümer des Knotens nicht der aktuelle Principal ist; 403 gibt es nur für den Eigentümer selbst. CONT-06 und 36-CONTEXT erwarten 403, das ist nach Quellcode falsch und muss live gemessen und dann im Requirement richtiggestellt werden. (2) Eine belegte UID antwortet auf 34.0.0 mit **400** ("VCard object with uid already exists in this addressbook collection."), auf 35.0.0 und dem heutigen Stand von stable34 mit **409** samt `card:no-uid-conflict`. 409 heißt bei sabre aber auch "Sammlung fehlt"; der Prüfer muss den Fehlerrumpf lesen. (3) sabre liefert Karten beim `GET` und im `addressbook-query` ohne `Accept`-Version immer als **vCard 3.0** aus und konvertiert gespeicherte 4.0-Karten dabei; die Contacts-App selbst schreibt neue Karten als **4.0**.

**Primäre Empfehlung:** `carddav.py` bekommt eine eigene Schreibziel-Discovery (eigener PROPFIND-Rumpf, die von `contacts_search` bleibt byte-gleich), genau einen Schreiber `put_new_card` mit literalem `If-None-Match: *` und einen `get_card`-Rückleser; die vCard wird als `VERSION:4.0` mit vobject gebaut, Steuerzeichen werden vor dem Bau abgelehnt; der Grep-Halter T-01-57 wird durch eine positive AST-Nadel ersetzt; Standard-Adressbuch nach Owner-Entscheid Q-36-01 (Vorschlag unten).

<user_constraints>
## User Constraints (aus 36-CONTEXT.md, wörtlich)

### Locked Decisions
- D-36-01: nur Anlegen, neue UID, CardDAV-`PUT` mit `If-None-Match: *`; kein Update, kein Delete (Owner in #62, 26.11.2026).
- D-36-02: ohne eigenen Admin-Schalter, wie `calendar_create_event` (Owner in #62).
- D-36-03: wir schreiben es, nicht Excauboi (Excauboi in #62: "Please go ahead with this one").
- D-36-04: Felder laut #62: voller Name, E-Mails, Telefonnummern, Organisation, Adressbuch.
- D-36-05: KEIN Push, kein Kommentar in #62 (Antwortentwurf erst in Phase 39, gepostet nach dem Store-Release vom Owner), Commits nur lokal nach R8 der REQUIREMENTS.md.

### Offen, Owner-Frage am Checkpoint der Phase (nicht still entscheiden)
- Q-36-01 Standard-Adressbuch: #62 schlägt "the user's first own address book that can be written to" vor; das Projekt hat für Aufgaben E4 (nur bei genau einer eigenen Liste, sonst Fehler mit Namen). Vorschlag der Planung: Nextcloud-Standardbuch `contacts` (URI), wenn vorhanden und eigen; sonst E4. Die Phase misst zuerst (wie viele Bücher hat ein frisches Konto auf 34 und 35, wie sehen geteilte Bücher aus, `{http://owncloud.org/ns}owner-principal`, `current-user-privilege-set`) und legt die Wahl dem Owner vor.
- Q-36-02 weitere Felder (Adresse, Notiz, Geburtstag): Vorschlag nein, nur #62-Umfang; jedes Feld kostet Budget.

### Claude's Discretion
- Schnitt der Pläne, TDD-Reihenfolge, Name und Form der Parameter (englisch, Stil der vorhandenen `*_create`-Werkzeuge), Rückgabeform (Vorbild `calendar_create_event`: bestätigte Werte vom Server).
- vCard-Version 3.0 oder 4.0: nach Messung, was Nextcloud Contacts schreibt und liest; Bau mit `vobject` (vorhandene Abhängigkeit, keine neue).

### Deferred Ideas (OUT OF SCOPE)
- Kontakt ändern oder löschen; Kontakt-Id über `fetch`; Adresse, Notiz, Geburtstag (falls Q-36-02 nein).
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Beschreibung (kurz) | Was die Recherche dafür liefert |
|----|---------------------|----------------------------------|
| CONT-01 | `contacts_create` legt Karte mit FN, E-Mails, Telefonen, ORG an; `PUT` + `If-None-Match: *`; Konto-Id im Pfad; meldet Karte zurück | Muster `caldav.put_new_object` und `calendar.create_event`; `carddav.addressbooks_home_url` nutzt schon `creds.account` (Test in `test_account_id_paths.py:209`); vobject-Bau gemessen (Abschnitt Code-Beispiele); Rücklesen per `GET`, sabre liefert 3.0 |
| CONT-02 | Ziel eindeutig, nie still geteilt, nie generiert, geteilt nur bei Nennung und Schreibrecht | Nextcloud-Quellcode: geteilte Bücher tragen `<uri>_shared_by_<owner id>`, `oc:owner-principal` und `oc:read-only` nur im 2xx-Propstat geteilter Bücher; Muster `tasks._pick_target` (E4, D-32-16, D-32-18); Contacts-App wählt "erstes aktiviertes nicht-readOnly", also auch ein geteiltes |
| CONT-03 | Nie überschreiben; 412 oder belegte UID ein Fehler ohne zweiten Versuch; Gates umstellen | 412 von sabre `checkPreconditions`; UID-Konflikt 400 (34.0.0) oder 409 + `card:no-uid-conflict` (35.0.0); `EXPECTED_PUT_CALLS` 7 auf 8; Grep-Halter in zwei Unit-Tests |
| CONT-04 | Keine Injektion, Längen und Anzahlen gedeckelt, Negativtests | Gemessen: vobject maskiert CRLF, `;`, `,`, `\` und faltet byte-genau; Steuerzeichen (NUL, BEL, VT, DEL) lässt vobject **unverändert** durch, also vorher ablehnen; unabhängiger Gegenparser im Test (R9) |
| CONT-05 | Rechte des Kontos, Audit ohne Inhalt, Annotation `CREATE_ONLY`, `contacts_search` findet die Karte | `audit/allowlist.py` Muster (Namen, nie Werte), `FORBIDDEN_PARAMS`; `CREATE_ONLY` in `server/__init__.py:86`; sabre-REPORT filtert serverseitig auf dem gespeicherten Text, neue Karte sofort auffindbar (live belegen) |
| CONT-06 | Live 34 und 35 unter Impersonation | Fallliste unten; **Korrektur: geteilt nur lesend und System-Buch ergeben nach Quellcode 404, nicht 403** |
</phase_requirements>

## Project Constraints (aus CLAUDE.md und REQUIREMENTS.md R1 bis R9)

- Python 3.13, `uv` als Toolchain (System-Python defekt), httpx roh, lxml für XML, vobject für vCard; keine neue Abhängigkeit.
- Security: der MCP sieht nie mehr als der angemeldete Nutzer; keine destruktiven Writes.
- Code und README englisch, Projektkommunikation deutsch, keine Em-Dashes, echte Umlaute in Prosa.
- R1: jeder Plan endet mit `pytest tests/unit tests/contract -p no:xdist`, `scripts/check_tool_budget.py`, `ruff check`, `ruff format --check`, `pyright` (PYRIGHT_PYTHON_FORCE_VERSION=latest), `vulture`.
- R2: nutzersichtbare Texte DE/EN/FR; `CHANGELOG.md`, `.de.md`, `.fr.md` im selben Plan.
- R4/D-36-05: kein Push, kein Kommentar, kein Tag ohne eigene Owner-Freigabe; Antwort in #62 erst Phase 39.
- R6: Mess- und Probeskripte nie unter `src/`, nie `python -c`/`python -`, Skript als Datei mit `uv run`.
- R7: Docker seriell, `docker ps` und RAM-Gate (mindestens 4 GiB frei), fremde Container (Findling 1.7.1, `avs-*`) nie stoppen.
- R8: Commits lokal mit `git -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -- <pfade>`, ohne Trailer, keine Schließwörter.
- R9: Gegenproben nie mit dem Muster der Umsetzung.
- Laufzeittexte (`ToolError`-Meldungen und Hinweise unter `tools/` und `nextcloud/clients/`) dürfen keine Zusicherungswörter tragen: `never`, `no delete|move|share|overwrite`, `create-only`, `guarantee`, `only ever`, `reads only` (`tests/contract/test_tool_text_assurances.py:46`). Die Wortwahl von `caldav.EVENT_WORDING` übersteht das Gate und ist das Vorbild.
- Werkzeugbeschreibung braucht ein Schreibverb (`create`, `add`, ...), Bindestrich-Komposita (`test_tool_text_style.py`).

## Architectural Responsibility Map

| Fähigkeit | Primäre Schicht | Sekundär | Begründung |
|-----------|-----------------|----------|------------|
| Eingaben prüfen, deckeln, Steuerzeichen ablehnen | Tool-Schicht `tools/contacts.py` | | Vor der ersten Anfrage, `REASON_GUARD_TRIPPED`, Muster `tasks._refused` |
| Schreibziel wählen (Q-36-01, CONT-02) | Tool-Schicht | Client liefert `own`, `writable`, `shared_out` | Muster `tasks._pick_target`; der Parameter trifft nur Einträge der Discovery (T-01-59) |
| Discovery mit Rechten | Client `nextcloud/clients/carddav.py` | | eigener PROPFIND-Rumpf, Muster `tasks.build_task_discovery_body` |
| vCard bauen | Tool-Schicht oder Client (Empfehlung: Client, neben `parse_vcard`) | vobject | RFC 6350 bleibt bei der Bibliothek (D-17) |
| `PUT` create-only, Statusübersetzung | Client `carddav.put_new_card` | | genau eine Aufrufstelle, AST-gepinnt |
| Rechte durchsetzen | Nextcloud (sabre ACL, `DavAclPlugin`) | Connector liest Rechte nur, um klarer abzulehnen | Rechte-Durchgriff, der Server hat das letzte Wort |
| Audit | `server.graceful` + `audit/allowlist.py` | | nur Parameternamen, nie Werte |

## Standard Stack

Keine neue Abhängigkeit. Alles ist im Lock.

| Bibliothek | Version (uv.lock / venv) | Zweck | Beleg |
|------------|--------------------------|-------|-------|
| vobject | 0.9.9 (`pyproject.toml:22`, `.venv/Lib/site-packages/vobject-0.9.9.dist-info`) | vCard bauen und rücklesen | [VERIFIED: venv-Quelltext gelesen und mit Probe gemessen] |
| lxml | im Lock | PROPFIND-Rumpf, Fehlerrumpf lesen (`xml.hardened_parser`) | [VERIFIED: Codebasis] |
| httpx | 0.28.x | `PUT`/`GET`/`PROPFIND` | [VERIFIED: Codebasis] |

Serverseite (nur zur Einordnung): Nextcloud 35 bündelt sabre/dav 4.7.0 und sabre/vobject 4.5.6 [VERIFIED: nextcloud/3rdparty stable35 composer.lock].

**Package Legitimacy Audit:** entfällt, die Phase installiert kein Paket.

## Architecture Patterns

### Datenfluss

```
MCP-Client
  -> contacts_create(full_name, emails?, phones?, organization?, addressbook?)
  -> graceful (Audit: Name "addressbook", Ergebnis, Dauer)
  -> tools/contacts.create
       1. Eingaben prüfen (leer, Längen, Anzahlen, Steuerzeichen)  -> Ablehnung, 0 Anfragen
       2. carddav.discover_write_targets  PROPFIND Depth 1 auf addressbooks/users/<account id>/
            -> Liste: uri, display_name, own, writable, shared_out, generated
       3. _pick_target (Q-36-01)                                    -> Ablehnung mit Namen
       4. carddav.build_vcard(uid=uuid4, VERSION:4.0, FN, EMAIL*, TEL*, ORG?)
       5. carddav.put_new_card  PUT <book>/<uuid>.vcf, If-None-Match: *
            201 -> weiter | 200/204 -> Fehler "ersetzt" | 412 -> ConflictError
            400/409 + uid-conflict -> ConflictError | 409 sonst / 404 -> "nicht gefunden oder nicht beschreibbar"
            403 -> permission_denied | Rest -> _check
       6. carddav.get_card  GET <book>/<uuid>.vcf (sabre liefert 3.0) -> parse_vcard
            Fehler beim Rücklesen -> confirmed false, nie Fehler (sonst legt das Modell doppelt an)
  -> Antwort: full_name, emails, phones, organization, addressbook (Name), uid, created, confirmed
```

### Empfohlene Dateiaufteilung

```
src/mcp_connector/nextcloud/clients/carddav.py   # + Write-Discovery, build_vcard, put_new_card, get_card, _check_new_card
src/mcp_connector/tools/contacts.py              # + create(), _pick_target, Eingabeprüfung; Docstring "It only reads" ersetzen
src/mcp_connector/server/reg_contacts.py         # + @mcp.tool(annotations=CREATE_ONLY) contacts_create
src/mcp_connector/audit/allowlist.py             # + Eintrag, + Payload-Namen in FORBIDDEN_PARAMS
tests/unit/test_carddav_client.py, test_contacts_tools.py, neue test_carddav_writer.py (Vorbild test_caldav_writer.py)
```

Alternative "eigenes Modul `carddav_write.py`" würde den Grep-Halter formal stehen lassen, ist aber genau das Umgehen, das CONTEXT verbietet ("bewusst und mit Begründung ersetzen, nicht löschen"). Nicht empfohlen.

### Muster 1: eigener Discovery-Rumpf für Schreibziele

`contacts_search` nutzt `build_discovery_body()` (displayname, resourcetype). Diesen Rumpf nicht erweitern; Begründung wie `tasks.py:3` bis `7` und der Byte-Pin `tests/unit/test_caldav_bytes_pin.py`. Empfehlung: neuer `build_write_discovery_body()` mit `d:displayname`, `d:resourcetype`, `d:current-user-privilege-set`, `oc:owner-principal`, `oc:read-only`, `oc:invite`; dazu ein Byte-Pin-Test für den alten Rumpf (sha256 vor der ersten Änderung nehmen), damit `contacts_search` beweisbar unverändert bleibt.

Was der Server je Buchart liefert [VERIFIED: `CardDavBackend::getAddressBooksForUser` stable34/35, `AddressBook::getACL`, `SystemAddressbook::getACL`]:

| Buchart | URI | `oc:owner-principal` | `oc:read-only` | ACL für den Nutzer |
|---------|-----|----------------------|----------------|--------------------|
| eigenes (`contacts`, Anzeigename lokalisiert "Contacts"/"Kontakte") | `contacts` | nicht gesetzt (404-Propstat) | nicht gesetzt | read, write, write-acl, write-properties |
| geteilt, lesend | `<uri>_shared_by_<owner id>` | `principals/users/<owner>` | true | read (plus Share-ACL) |
| geteilt, schreibend | dto. | dto. | false | read, write |
| System | `z-server-generated--system` (nur wenn `system_addressbook_exposed`) | System-Principal | | read, write-properties; write und all herausgefiltert |
| ContactsInteraction | `z-app-generated--contactsinteraction--recent` | Plugin-Buch | | Annahme: nur lesend, messen |

Anzeigename geteilter Bücher: `<name> (<Anzeigename des Eigentümers>)`; die URI trägt die Konto-Id des Eigentümers (bei LDAP eine GUID). Beides ist Personenbezug wie bei den Aufgaben (D-32-06); die URI eines geteilten Buchs darf in keiner Antwort und keiner Meldung stehen.

`writable`: Empfehlung `bind` oder eines von `write`, `all` im `current-user-privilege-set` UND `oc:read-only` nicht wahr; Wertelogik von `tasks._NOT_READ_ONLY` (`""`, `"0"`, `"false"`) übernehmen. PHP serialisiert `false` als leeren Text [ASSUMED, messen]. `tasks.WRITE_PRIVILEGES` enthält zusätzlich `write-content`; für ein Anlegen ist `bind` das sabre-Recht, das `beforeBind` prüft [VERIFIED: sabre DAVACL beforeBind über DavAclPlugin].

### Muster 2: Zielwahl (Q-36-01), Optionen für den Owner

| Option | Regel | Risiko |
|--------|-------|--------|
| A (#62, Contacts-App) | erstes eigenes beschreibbares Buch | Reihenfolge der Multistatus ist nicht garantiert (Lehre WR-04 in `calendar._pick_target`); die Contacts-App nimmt sogar das erste nicht-readOnly überhaupt, also auch ein geteiltes [VERIFIED: nextcloud/contacts `src/views/Contacts.vue` `defaultAddressbook`] |
| B (Vorschlag Planung) | `contacts`, wenn vorhanden, eigen und beschreibbar; sonst genau ein eigenes beschreibbares; sonst Fehler mit Namen | deterministisch; deckt das Normalkonto ab |
| C (strenges E4) | genau ein eigenes beschreibbares Buch, sonst Fehler mit Namen | gleich B auf frischen Konten, strenger bei Nutzern mit zwei eigenen Büchern |

Zusatzfrage an den Owner, analog D-32-18: darf der Standard in ein eigenes Buch schreiben, das der Nutzer selbst mit anderen teilt (`oc:invite` mit `oc:user`-Einträgen)? Bei den Aufgaben ist die Antwort "nur bei Nennung". `oc:invite` liefert der Sharing-Plugin für jedes `IShareable`, also auch für Adressbücher [VERIFIED: `DAV/Sharing/Plugin::propFind` stable35]. Ein öffentlicher Link existiert für Adressbücher nicht (kein `cs:publish-url` im CardDAV-Code) [ASSUMED, messen].

Benannter Parameter: Treffer auf URI oder Anzeigename wie `calendar._select`, mehrere Treffer ergeben Fehler, ein generiertes Buch (Präfix `GENERATED_PREFIXES`) ergibt eine eigene klare Ablehnung vor jeder Anfrage, ein nicht beschreibbares eine Ablehnung vor der Anfrage; die 404/403 des Servers bleiben das letzte Wort.

### Muster 3: der eine Schreiber

Vorbild `caldav.put_new_object` (`caldav.py:391` bis `419`). Für CardDAV:

- URL: `addressbook_url(creds, uri) + quote(safe_segment(object_name))`, Objektname `f"{uuid.uuid4()}.vcf"`, UID gleich dem UUID (so schreibt auch die Contacts-App über cdav-library `StringUtility.uid('', 'vcf')` [VERIFIED: nextcloud/cdav-library `addressBook.js` createVCard]).
- Kopf als **literales** Dict: `{"If-None-Match": "*", "Content-Type": "text/vcard; charset=utf-8"}`; sonst schlagen `_usable_precondition` und `_put_pin_findings` an.
- Keine Wiederholung, kein eigener Timeout um den Schreibvorgang (Lehre pitfall 4 aus `tasks.py`).
- `caldav._check_new_object` nicht wiederverwenden: es ist privat, kennt nur CalDAV und mappt 409 pauschal auf "fehlt". Eigener `_check_new_card` in `carddav.py`.

Statusübersetzung (Empfehlung, Belege rechts):

| Status | Bedeutung | Antwort | Beleg |
|--------|-----------|---------|-------|
| 201 | angelegt | weiter zum Rücklesen | sabre |
| 200, 204 | Server hat ersetzt | Fehler "replaced", Hinweis wie `EVENT_WORDING.replaced_hint` | Vorbild caldav |
| 412 | Adresse belegt | `ConflictError` | sabre `checkPreconditions` [CITED: RFC 7232] |
| 409 mit `card:no-uid-conflict` im Rumpf | UID belegt (35.0.0, stable34 heute) | `ConflictError` | [VERIFIED: `UidConflict::forAddressBook`] |
| 400 mit "VCard object with uid already exists" | UID belegt (34.0.0) | `ConflictError` | [VERIFIED: CardDavBackend v34.0.0 Zeile 638] |
| 409 sonst | Elternsammlung fehlt | "not found", `REASON_UNKNOWN_ID` | sabre |
| 404 | fehlt **oder** fremdes Buch ohne Schreibrecht | "was not found or does not allow writing" (Wortlaut wie `TASK_WORDING.missing`) | [VERIFIED: `DavAclPlugin::checkPrivileges` wirft NotFound, wenn Eigentümer nicht aktueller Principal] |
| 403 | eigenes Buch ohne Recht, oder Karte größer als `card_size_limit` (Standard 5242880) | `REASON_PERMISSION_DENIED` | [VERIFIED: DavAclPlugin, `CardDavValidatePlugin`] |
| 415 | vCard abgelehnt (Parsefehler, Validierung Stufe 3) | Fehler "bug in this connector" | [VERIFIED: sabre `validateVCard`] |

### Muster 4: vCard 4.0 mit vobject

Befund: vobject 0.9.9 kennt nur das Verhalten `VCard3_0`, schreibt aber den `VERSION`-Wert, den man setzt; Maskierung (`backslashEscape`) und Faltung sind für 3.0 und 4.0 identisch und RFC-6350-konform [VERIFIED: Probe `probe_vobject.py` im Scratchpad, Ausgabe unten]. Empfehlung **4.0**:

- die Contacts-App schreibt neue Karten als `VERSION:4.0` [VERIFIED: nextcloud/contacts `Contacts.vue` newContact];
- in 4.0 ist `N` optional (RFC 6350), in 3.0 verlangt RFC 2426 `N`, und eine Aufteilung von "voller Name" in Vor- und Nachname wäre geraten; sabre verlangt `N` in keiner Version (`'N' => '?'`) [VERIFIED: sabre/vobject 4.5.6 `VCard::getValidationRules`];
- CONT-04 nennt RFC 6350.

sabre gibt die Karte beim `GET` ohne `Accept: text/vcard; version=4.0` als 3.0 aus (`negotiateVCard` "defaults to vcard3") [VERIFIED: sabre/dav `CardDAV/Plugin.php`]. `parse_vcard` liest beides; der Rückleser sollte kein `Accept` mit Version setzen, damit er dieselbe Form liest wie `contacts_search`.

Pflichtfelder für sabre mit `PROFILE_CARDDAV`: `VERSION`, `UID`, genau ein `FN`; fehlt etwas, repariert sabre (Stufe 1) und schickt dann kein ETag [VERIFIED: `validateVCard`, `VCard::validate`]. Mit allen drei Feldern ist keine Reparatur zu erwarten [ASSUMED, messen über Kopf `X-Sabre-Ew-Gross`].

Keine Parameter (`TYPE=`) aus Nutzereingaben; `EMAIL` und `TEL` als Text ohne Parameter. `TEL` als Text ist in 4.0 erlaubt ("By default, it is a single free-form text value") [CITED: RFC 6350 6.4.1]. `PRODID` wie `calendar.PRODID`. `REV` ist optional; die Contacts-App ergänzt es beim Laden [VERIFIED: `contact.js`].

### Anti-Patterns

- **Positionswahl** `books[0]`: Reihenfolge der Multistatus ist nicht garantiert und enthält geteilte Bücher (WR-04).
- **Rumpf von `contacts_search` erweitern**: verändert das Leseverhalten; eigener Rumpf.
- **vCard per String-Verkettung**: T-01-55; vobject maskiert, faltet byte-genau.
- **Schreibversuch als Rechteprobe**: ein `PUT` als Test ist ein Schreibvorgang; Rechte aus der Discovery lesen, Server hat das letzte Wort.
- **Fehler nach erfolgreichem PUT**: Rücklesefehler wird `confirmed: false`, nie ein Fehler (`calendar._read_back`).
- **URI eines geteilten Buchs in Meldung oder Antwort**: trägt die Konto-Id des Eigentümers.

## Don't Hand-Roll

| Problem | Nicht bauen | Stattdessen | Warum |
|---------|-------------|-------------|-------|
| vCard-Maskierung, Faltung | eigener Serializer | vobject `vCard().serialize()` | gemessen: maskiert `\r\n`, `;`, `,`, `\`; faltet bei 75 Byte ohne UTF-8-Bruch |
| Überschreibschutz | Probe-`GET` vor `PUT` | `If-None-Match: *` | atomar im selben Request, kein Wettlauf |
| XML-Rümpfe | Literale | lxml wie `build_discovery_body` | Test `test_the_query_body_is_built_with_lxml_and_not_from_a_string` verbietet `<c:` im Modul |
| Rechteprüfung | Schreibversuch | `current-user-privilege-set` + `oc:read-only` | ein Versuch ist ein Write |
| Pfadsegment | eigene Prüfung | `carddav.safe_segment` | T-01-59 |

## Common Pitfalls

### Pitfall 1: Grep-Halter liest auch Docstrings
`test_the_module_has_no_write_path_at_all` (`tests/unit/test_carddav_client.py:371`) liest die **ganze Datei** inklusive Docstrings und verbietet `PUT`, `DELETE`, `MOVE`, `PROPPATCH`, `.put(`, `.delete(`, `.patch(`. Wer ihn ersetzt, muss die neue Fassung auf Code ohne Docstrings stützen (Funktion `_code_lines` aus `test_no_destructive_calls.py` oder AST), sonst kann der neue Modul-Docstring den Satz "kein DELETE" nicht sagen. Vorschlag: positive Nadel "genau ein `.put(` in genau `put_new_card`, mit literalem `If-None-Match: *` und ohne `If-Match`" über `_put_pin_findings(..., create_only=True)`, dazu weiterhin kein `DELETE`/`MOVE`/`COPY`/`PROPPATCH`/`.delete(`/`.patch(` im Code. Gegenprobe: dieselbe Nadel gegen eingepflanzte Quellen (zweites `.put(`, `If-Match`, Kopf in Variable). `tests/unit/test_contacts_tools.py:244` verbietet `.put(` im Tool-Modul; das bleibt wahr, wenn das Tool `carddav.put_new_card` ruft, der Docstring ("It only reads", "no create ... path") muss aber ehrlich umgeschrieben werden.

### Pitfall 2: 403 erwartet, 404 kommt
Siehe Summary. Ein Test oder eine Meldung, die "nur 403 heißt keine Rechte" annimmt, liest einen nur lesend geteilten Fall als "Buch weg". Wortlaut wie `TASK_WORDING.missing` ("was not found or does not allow writing"); CONT-06 nach der Messung richtigstellen.

### Pitfall 3: 409 ist zweideutig, 400 versionsabhängig
UID-Konflikt: 400 auf 34.0.0, 409 mit `card:no-uid-conflict` ab 35.0.0 und in stable34 heute; ab welcher 34.0.x der Backport kam, ist offen [ASSUMED, messen gegen die laufende 34]. Praktisch tritt der Fall mit frischer UUID nicht auf, ist aber CONT-03-Pflicht und per Mock zu testen; live nur über einen Harness-`PUT` mit derselben UID unter neuem Dateinamen nachstellbar (Harness in `tests/`, nicht im Produkt).

### Pitfall 4: Steuerzeichen
vobject lässt NUL, BEL, VT, DEL, TAB unverändert in die Zeile (gemessen). Ablehnen, nicht still entfernen (D-31-08 "refused, never quietly changed"). Ob TAB in Namen erlaubt bleiben soll: Empfehlung ablehnen, alles `< 0x20` und `0x7f`, dazu Unicode-Zeilentrenner `U+2028`/`U+2029` und `U+0085` [ASSUMED: sabre behandelt sie nicht als Zeilenende, aber Clients können es].

### Pitfall 5: Werkzeugzahlen in Tests und README
Siehe Abschnitt "Gates, die sich bewegen". `README.md:25` und `:137` nennen "27 tools" ohne Verweis auf `tests/contract/test_tool_surface.py`; `test_a_documented_tool_count_is_the_current_one_or_says_which_run_it_is_from` wird rot, sobald `EXPECTED_TOOLS` 28 hat.

### Pitfall 6: Zusicherungswörter in Laufzeittexten
Neue Meldungen in `carddav.py`/`tools/contacts.py` laufen durch `test_the_runtime_texts_carry_no_assurance`. "never", "no overwrite", "create-only" in einer Meldung oder einem Hinweis sind rot.

### Pitfall 7: Index-Kürzung bei langen Werten
`CardDavBackend::updateProperties` kürzt indizierte Eigenschaftswerte auf 254 Byte [VERIFIED: CardDavBackend master]. Ein längerer Name bleibt in der Karte vollständig, die Nextcloud-Suche (Unified Search, Kontaktmenü) sieht nur den Anfang. Deckel unter 254 Byte je Wert vermeidet das.

### Pitfall 8: Konto ohne Adressbuch
`occ user:add` legt kein `contacts` an (pitfall 3 des Moduls). `discover_addressbooks` wirft dann `_NO_ADDRESSBOOK`; die Schreib-Discovery muss denselben Ausweg liefern.

### Pitfall 9: Paralleles Planen
Im Arbeitsbaum liegen unversionierte Pläne der Phasen 38 und 39 einer anderen Sitzung. Commits nur mit expliziten Pfaden (R8).

## Gates, die sich bewegen (vollständige Liste, gegen Code geprüft)

Standard-Registry 27 auf 28, alle Schalter 32 auf 33, Canary mit `NC_MCP_TASKS_UPDATE` 30 auf 31.

| Datei:Zeile | Heute | Neu | Hinweis |
|-------------|-------|-----|---------|
| `tests/contract/test_tool_surface.py:62` bis `90` `EXPECTED_TOOLS` | 27 Namen | + `contacts_search`-Nachbar `contacts_create` | |
| `test_tool_surface.py:92` bis `107` `CREATE_TOOLS` + Kommentar "create-only tools are seven" | 7 | 8 | Kommentar zu `EXPECTED_PUT_CALLS` mitziehen |
| `test_tool_surface.py:603`, `:608` | "27 tools", `== 27` | 28 | Docstring und Meldung "twenty-seven" |
| `test_tool_surface.py:1046` | Meldung "all 27 schemas" | 28 | nur Text |
| `test_tool_surface.py:291` `test_contacts_search_is_listed_as_a_pure_read` | Docstring "contacts vertical is read only" | Docstring anpassen, Test bleibt | + neuer Test `contacts_create` annotiert `CREATE_ONLY` (Vorbild `:781`) |
| `tests/contract/test_tool_classes.py:21`, `:27`, `:50` | `TOTAL = 27`, `TOTAL_SWITCHED_ON = 32`, Split "13/4/10" | 28, 33, "13/4/11" | Kommentare |
| `tests/contract/tool_classes.py` `UNAFFECTED` | kein Eintrag | `contacts_create` mit Grund und `file:line`-Anker, mindestens 20 Zeichen, ein Satz mit Punkt | antwortet nur eigene Kartenfelder, kein Dateiargument |
| `tests/contract/test_tool_bundles.py:32` | `{"contacts_search"}` | + `contacts_create` | Bundle-Namen bleiben (12) |
| `src/mcp_connector/audit/allowlist.py:53` | kein Eintrag | `"contacts_create": frozenset({"addressbook"})` | `test_every_registered_tool_has_an_allowlist_entry` |
| `audit/allowlist.py:23` `FORBIDDEN_PARAMS` | 8 Namen | Empfehlung + `full_name`, `emails`, `phones`, `organization` | Muster: `description`/`location` stehen dort für `calendar_create_event`; `test_the_block_list_names_parameters_that_really_exist` bleibt grün, die Namen existieren |
| `tests/contract/test_no_destructive_calls.py:500` `EXPECTED_PUT_CALLS` | 7 | 8 | Kommentar mit Begründung; `UNCONDITIONAL_PUTS` bleibt unverändert |
| `test_no_destructive_calls.py:1032` `test_task_writes_keep_create_and_compare_and_swap_puts_distinct` | caldav + tasks | + Pin `carddav.put_new_card` `create_only=True` (eigener Test) | |
| `test_no_destructive_calls.py:272` Kommentar "pattern ... contacts.py has been held to since phase 1" | Text | Text anpassen | nur Kommentar |
| `tests/unit/test_carddav_client.py:371` | Grep-Verbot inkl. Docstring | positive Nadel, siehe Pitfall 1 | T-01-57 bewusst ablösen, neue Threat-Id |
| `tests/unit/test_contacts_tools.py:244` | `.put(`-Verbot | bleibt grün; Docstring "D-07: contacts are read only" anpassen | |
| `src/mcp_connector/nextcloud/clients/carddav.py:23` bis `24` | "This module only reads ... (threat T-01-57)" | ersetzen mit Begründung | Pflicht laut CONTEXT |
| `src/mcp_connector/tools/contacts.py:5` bis `8` | "It only reads. There is no create ..." | ersetzen | Ehrlichkeit |
| `README.md:25` | "27 tools ...; 31 when ..." | 28 / 32 | Zähltest; nur EN ist im Test, DE/FR aus R2 und README-Faktencheck mitziehen |
| `README.md:137` | "27 tools by default, 28 with the switch on" | 28 / 29 | Zähltest |
| `README.md:109`, `README.de.md:123`, `README.fr.md:127` Rechtetabelle | `contacts_search` | + Zeile `contacts_create` mit Stufe `create-only` | `test_the_readme_permission_table_matches_the_live_registry` für alle drei |
| `README*.md:178/194/206` Bundle-Liste `contacts` | `contacts_search` | + `contacts_create` | nicht getestet, Faktentreue |
| `appinfo/info.xml` | "contacts" in Bereichsliste | nicht nötig in Phase 36 | Phase 39 (Store-Text) |
| `CHANGELOG.md`, `.de.md`, `.fr.md` `[Unreleased]` | leer | Eintrag "Added" | R2, `test_changelog_translations.py` |
| `docs/threat-model.md` | T-01-57 "contacts read only" Lage | neue Threat-Einträge (vCard-Injektion, Schreiben in geteiltes Buch, UID-Konflikt, Personenbezug in geteilter URI) | secure-phase |
| `tests/integration/test_canary.py:82` `EXPECTED_TOOLS = 30`, `:99` `WRITE_KINDS`, Aufrufplan ab `:230` | 30 | 31, `"contacts_create": "contact"`, Aufruf mit Stamm-Namen | nur live; `canary_world.register_tool_write` braucht Art `contact` und eine Aufräumfunktion (Harness löscht per DAV, liegt in `tests/`, außerhalb des Destruktiv-Gates) |
| `scripts/acceptance_all_tools.py` | ruft jedes Werkzeug, "never called" ist Exit 1 | Aufruf `contacts_create` plus `contacts_search` danach | live |
| `scripts/check_tool_budget.py` | 22938 Bytes, Budget 26000 | Messung neu, Budget bleibt (Neuverankerung Phase 39) | Decke 1400 |
| `tests/unit/test_account_id_paths.py:209` | Home-URL | + Karten-URL mit `ACCOUNT` | Lehre #60 |
| Unverändert, geprüft | `test_write_promise_truth.py` (zählt nur modifizierende Werkzeuge, `CREATE_ONLY` ist nicht betroffen), `test_disabled_tools.py` (Bundle-Liste gleich), `test_tool_text_style.py`, `test_module_boundaries.py`, `PAIR_CASES` | | `test_no_input_schema_accepts_a_user_parameter`: kein Parametername darf `user`, `owner`, `account`, `principal`, `uid` als Wort enthalten; `addressbook`, `full_name` sind frei |

## Budget

Gemessen im Scratchpad mit einer Wegwerf-`MCPServer`-Instanz und `_strip_schema_titles` des Projekts, nach der Rechenweise von `check_tool_budget.sizes` [VERIFIED: Lauf `measure_contacts_create.py`, nicht die Registry selbst]:

| Variante | Bytes |
|----------|-------|
| `full_name` (Pflicht), `emails`/`phones` als `list[str] \| None`, `organization`, `addressbook`, Beschreibung "Create a new contact in an address book; returns the card the server stored." | 900 |
| schlank (`list[str]` mit Default `[]`, kürzere Texte) | 765 |

Erwarteter Endstand: rund 23840 Bytes mit allen Schaltern (Budget 26000), rund 19510 im Standard. Deckel und Grenzen im Code der Tool-Schicht prüfen, nicht im Schema (`maxItems`/`maxLength` kosten Bytes und liefern pydantic-Fehler statt `ToolError`), wie `tasks_create` mit `tags`. Die schlanke Variante mit Default `[]` weicht vom Hausstil (`list[str] | None`) ab; Empfehlung Hausstil, 900 Bytes reichen.

## Code-Beispiele

### Gemessene vobject-Ausgabe (Injektionsfall, 4.0)

```
Eingabe FN = "Eve\r\nEND:VCARD\r\nBEGIN:VCARD\r\nFN:Mallory", EMAIL = "a@b.c\r\nTEL:666",
        TEL = "1;2,3\\4", ORG = ["Org;Unit,Sub\\x"]
Ausgabe:
BEGIN:VCARD\r\nVERSION:4.0\r\nPRODID:-//Nextcloud MCP Connector//EN\r\nUID:...\r\n
EMAIL:a@b.c\\nTEL:666\r\nFN:Eve\\nEND:VCARD\\nBEGIN:VCARD\\nFN:Mallory\r\n
ORG:Org\\;Unit\\,Sub\\\\x\r\nTEL:1\\;2\\,3\\\\4\r\nEND:VCARD\r\n
Steuerzeichen: FN = "Nul\x00Bell\x07Tab\tVT\x0bDel\x7f" erscheint UNVERÄNDERT in der Zeile.
Faltung: 60 x "Ä" + 30 x "ß" wird bei 75 Byte gefaltet, kein UTF-8-Zeichen getrennt.
```

Folgerung: Zeilenumbrüche würden maskiert statt abgelehnt. CONT-04 erlaubt beides ("maskiert oder abgelehnt"). Empfehlung: in Namen, E-Mail, Telefon und Organisation **ablehnen** (ein Zeilenumbruch ist dort nie eine sinnvolle Eingabe), die Maskierung von vobject bleibt die zweite Sperre.

### Bauer (Skizze, Muster aus der Probe)

```python
# Source: vobject 0.9.9, gemessen im Scratchpad (probe_vobject.py)
card = vobject.vCard()
card.add("version").value = "4.0"
card.add("prodid").value = PRODID
card.add("uid").value = uid
card.add("fn").value = full_name
for address in emails:
    card.add("email").value = address
for number in phones:
    card.add("tel").value = number
if organization:
    card.add("org").value = [organization]   # Liste: ein Bestandteil, ";" wird maskiert
body = card.serialize().encode("utf-8")
```

### Schreiber (Skizze, AST-Gates beachten)

```python
async def put_new_card(client, creds, addressbook_uri, object_name, vcard, label):
    response = await client.put(
        card_url(creds, addressbook_uri, object_name),
        content=vcard,
        headers={"If-None-Match": "*", "Content-Type": "text/vcard; charset=utf-8"},
        auth=creds.auth(),
    )
    _check_new_card(response, label, object_name)
```

### Unabhängiger Gegenparser für Tests (R9)

Nicht vobject: im Test eine kleine Entfaltung nach RFC 6350 3.2 (CRLF gefolgt von Leerzeichen oder TAB entfernen), Trennung jeder Zeile am ersten `:` außerhalb von Anführungszeichen, dann prüfen: genau eine Zeile `BEGIN:VCARD` und eine `END:VCARD`, Eigenschaftsnamen genau die erwarteten (`VERSION`, `PRODID`, `UID`, `FN`, `EMAIL`, `TEL`, `ORG`), keine Zeile länger als 75 Byte, kein Byte `< 0x20` außer CR/LF. Positivkontrolle: dieselbe Prüfung gegen eine von Hand geschriebene Karte mit eingeschleuster Eigenschaft muss anschlagen. Live ist sabre selbst der unabhängige Parser (Rücklesen, `contacts_search`).

## Eingabedeckel (Vorschlag, Annahme bis Owner oder Planung entscheidet)

| Feld | Deckel | Begründung |
|------|--------|------------|
| `full_name` | 1 bis 200 Zeichen, nach `strip` nicht leer | unter 254 Byte Index-Kürzung bei Umlauten knapp, also eher 120 Zeichen wählen [ASSUMED] |
| `emails` | höchstens 10, je 3 bis 254 Zeichen, genau ein `@`, kein Leerraum | RFC 5321 Pfadlänge 254 [CITED: RFC 5321 4.5.3.1] |
| `phones` | höchstens 10, je 1 bis 64 Zeichen | [ASSUMED] |
| `organization` | bis 200 Zeichen | [ASSUMED] |
| alle | kein Zeichen `< 0x20`, `0x7f`, `U+0085`, `U+2028`, `U+2029` | Pitfall 4 |
| Dubletten | gleiche E-Mail oder Nummer zweimal: Empfehlung ablehnen statt still zusammenführen | D-31-08 |

Gesamtgröße liegt damit weit unter `card_size_limit` 5 MB.

## Live-Validierung (CONT-06), Fallliste für den Plan

Gegen 34 (`nc-mcp-exapp`) und 35 (`nc35-*`), Impersonation (`MODE_APPAPI`) und App-Passwort, seriell nach R7 und 35-RULES Abschnitt 5/6.

1. Messung vor dem Bau: frisches Konto, PROPFIND mit dem neuen Rumpf; Zahl der Bücher, Props je Buchart, `oc:read-only`-Text bei Lese- und Schreibfreigabe, `current-user-privilege-set` je Art, `oc:invite` eines eigenen geteilten Buchs. Ergebnis geht an den Owner (Q-36-01).
2. Anlegen im eigenen `contacts`: 201, Rücklesen, Gleichheit aller Felder inklusive Umlaute, `;`, `,`, `\`; `contacts_search` findet die Karte; Kopf `X-Sabre-Ew-Gross` fehlt (keine Reparatur).
3. Zweites `PUT` auf dieselbe Adresse (Harness, gleicher Dateiname): 412, Karte unverändert.
4. Gleiche UID unter neuem Dateinamen (Harness): 400 auf 34.0.x vor dem Backport, 409 mit `card:no-uid-conflict` danach; Karte unverändert.
5. System-Buch genannt: Ablehnung vor jeder Anfrage (respx/Log zeigt null `PUT`); Harness-Gegenprobe direkter `PUT`: erwartet 404 [ASSUMED nach Quellcode].
6. Geteilt nur lesend genannt: Ablehnung vor der Anfrage; Harness-Gegenprobe direkter `PUT`: erwartet 404, nicht 403.
7. Geteilt mit Schreibrecht: ohne Nennung nie Ziel; mit Nennung 201; Antwort nennt den Namen ohne Eigentümer-URI.
8. Zwei-Konten-Negativbeweis: bob kann über das Werkzeug kein Buch von alice treffen (Pfad baut immer `creds.account`); Harness-`PUT` mit bobs Zugang auf alices Pfad ergibt 404 oder 403, Karte entsteht nicht.
9. Konto ohne Adressbuch (`occ user:add`): Fehler mit Ausweg.
10. Optional: Contacts-App zeigt die Karte (Playwright), auch ohne `N`.

Freigabe für die Harness-Teilung: `share_body` aus `tests/integration/test_tasks_live.py:461` funktioniert für Adressbücher, weil `AddressBook` `IShareable` implementiert und derselbe Sharing-Plugin den `POST` verarbeitet [VERIFIED: Quellcode; live ASSUMED].

## Environment Availability

| Abhängigkeit | Wofür | Verfügbar | Version | Ersatz |
|--------------|-------|-----------|---------|--------|
| uv | alle Gates | ja | 0.11.7 | |
| vobject im venv | Bau | ja | 0.9.9 | |
| Docker | Live-Validierung | ja (CLI) | 29.5.2 | nur seriell, R7; nicht in der Planung genutzt |
| Nextcloud 34/35 Stapel | CONT-06 | nicht geprüft (Regel: kein Zugriff in der Recherche) | | in der Ausführung `docker ps` |

## Security Domain

| ASVS | Gilt | Maßnahme |
|------|------|----------|
| V4 Zugriff | ja | Pfad aus `creds.account`, nie aus Argumenten; Ziel nur aus der Discovery; Server-ACL letzte Instanz |
| V5 Eingaben | ja | Deckel, Steuerzeichen ablehnen, vobject maskiert, unabhängige Gegenprobe |
| V7 Protokoll | ja | Audit nur `addressbook`-Name, Payload-Namen in `FORBIDDEN_PARAMS` |
| V2, V3, V6 | nein | unverändert (OAuth, Sessions, Krypto nicht berührt) |

| Bedrohung | STRIDE | Gegenmaßnahme |
|-----------|--------|---------------|
| vCard-Injektion (zweite Eigenschaft, zweite Karte) | Tampering | Ablehnen + vobject-Maskierung, Gegenparser |
| Überschreiben einer Karte | Tampering | `If-None-Match: *`, frische UUID, AST-Pin, keine Wiederholung |
| stilles Schreiben in ein Buch, das andere sehen | Information Disclosure | Zielregel CONT-02, geteilt nur bei Nennung, Frage zu `shared_out` |
| Eigentümer-Id in Antwort (geteilte URI) | Information Disclosure | Name statt URI, Muster D-32-06 |
| Kontaktinhalt im Audit | Information Disclosure | Allowlist + Blockliste |
| Confused Deputy über Parameter | Elevation | kein Kontoparameter (Gate `test_no_input_schema_accepts_a_user_parameter`) |

## Assumptions Log

| # | Annahme | Abschnitt | Risiko, wenn falsch |
|---|---------|-----------|---------------------|
| A1 | `PUT` in nur lesend geteiltes Buch und System-Buch antwortet 404 (nach `DavAclPlugin`-Quellcode) | Summary, Statustabelle | Meldung und CONT-06 falsch; Plan muss beides akzeptieren und messen |
| A2 | `oc:read-only` false serialisiert als leerer Text | Muster 1 | `writable` falsch; `_NOT_READ_ONLY` deckt "", "0", "false" |
| A3 | ab welcher 34.0.x UID-Konflikt 409 statt 400 liefert | Pitfall 3 | nur Wortlaut; beide Fälle abdecken |
| A4 | sabre repariert eine Karte mit VERSION, UID, FN nicht (ETag kommt) | Muster 4 | nur ETag fehlt, Rücklesen bleibt |
| A5 | Adressbücher haben keinen öffentlichen Link | Muster 2 | `shared_out` nur über `oc:invite` |
| A6 | `ContactsInteraction`-Buch ist nur lesend | Tabelle Buchart | ohne Folge, Präfix schließt es ohnehin aus |
| A7 | Deckelwerte (200/10/254/64) | Eingabedeckel | Nutzbarkeit; Owner oder Planung legt fest |
| A8 | Contacts-App zeigt und sortiert eine Karte ohne `N` sauber | Muster 4 | Sichtprüfung; sonst `N` mit leeren Bestandteilen ergänzen |
| A9 | Byte-Schätzung 900 aus Wegwerf-Server entspricht der Registry | Budget | Abweichung um Annotationen/Reihenfolge gering; Gate misst echt |

## Open Questions

1. **Q-36-01 Standardbuch** (Owner): A, B oder C, plus `shared_out`-Regel. Empfehlung B, mit "eigenes, selbst geteiltes Buch nur bei Nennung" wie D-32-18. ROUTED: 36-02 Task 3 (Owner)
2. **CONT-05 "Anzahl der Felder"**: das Audit kennt nur Namen gesetzter Parameter, keine Zählung. Empfehlung: kein neues Audit-Feld; Eintrag trägt `addressbook`, falls gesetzt, Werkzeugname und Ergebnis; Requirement-Wortlaut im Plan auf "Namen, keine Werte" präzisieren oder Owner fragen. ROUTED: 36-02 Task 3 (Owner)
3. **CONT-06 "403"**: nach Messung auf den gemessenen Status (vermutlich 404) richtigstellen; das ist eine Änderung an REQUIREMENTS.md und braucht einen Satz an den Owner. ROUTED: 36-02 Task 3 (Owner)
4. **Antwortname geteilter Bücher**: `contacts_search` gibt heute den rohen Anzeigenamen samt "(Eigentümer)" aus. Für `contacts_create` gleich halten (Konsistenz: "use the name contacts_search reports") oder wie Aufgaben kürzen? Empfehlung: gleich wie `contacts_search`, die URI eines geteilten Buchs nie; Änderung an `contacts_search` gehört nicht in diese Phase. ROUTED: 36-02 Task 3 (Owner)
5. **Q-36-02**: weitere Felder nein (Empfehlung bleibt). ROUTED: 36-02 Task 3 (Owner)

## Sources

### Primär (HIGH)
- Codebasis main f640002c: `nextcloud/clients/carddav.py`, `caldav.py:338` bis `563`, `tasks.py:1` bis `370`, `tools/calendar.py`, `tools/tasks.py:758` bis `1045`, `tools/contacts.py`, `server/__init__.py`, `server/reg_*.py`, `audit/allowlist.py`, Tests unter `tests/contract` und `tests/unit` (Zeilen oben).
- Nextcloud server stable34, stable35, v34.0.0, v35.0.0 (raw.githubusercontent.com): `apps/dav/lib/CardDAV/CardDavBackend.php`, `AddressBook.php`, `SystemAddressbook.php`, `UserAddressBooks.php`, `Plugin.php`, `Validation/CardDavValidatePlugin.php`, `Exception/UidConflict.php`, `Connector/Sabre/DavAclPlugin.php`, `DAV/Sharing/Plugin.php`, `Server.php`.
- sabre/dav master `lib/CardDAV/Plugin.php` (validateVCard, negotiateVCard, httpAfterGet); sabre/vobject 4.5.6 `lib/Component/VCard.php`.
- nextcloud/3rdparty stable35 `composer.lock` (sabre/dav 4.7.0, sabre/vobject 4.5.6).
- nextcloud/contacts main `src/views/Contacts.vue`, `src/models/contact.js`, `src/store/contacts.js`; nextcloud/cdav-library `src/models/addressBook.js`.
- vobject 0.9.9 im venv (`base.py` foldOneLine, backslashEscape; `vcard.py`), Probe `probe_vobject.py`.

### Sekundär
- RFC 6350 (Escaping 3.4, TEL 6.4.1), RFC 6352 6.3.2.1 (no-uid-conflict), RFC 5321 4.5.3.1 [CITED, aus Wissen, nicht abgerufen].

## Metadata

- Standard-Stack: HIGH (Lock und venv gelesen)
- Architektur: HIGH (Vorbilder im Code)
- Statuscodes und Rechte live: MEDIUM (Quellcode gelesen, nicht gemessen)
- Pitfalls und Gates: HIGH (gegen Testdateien geprüft)

**Gültig bis:** 2026-12-27 (Code-Lage ändert sich mit jedem Merge; Gates vor dem Plan erneut zählen)

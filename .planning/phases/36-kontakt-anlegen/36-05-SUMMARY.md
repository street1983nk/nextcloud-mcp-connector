---
phase: 36-kontakt-anlegen
plan: 05
subsystem: contacts
tags: [carddav, contacts_create, tdd, zielwahl, sicherheit]
requires: [36-04]
provides:
  - tools.contacts.create
affects: [36-06, 36-07, 36-09]
tech-stack:
  added: []
  patterns: [Ablehnung vor jeder Anfrage mit REASON_GUARD_TRIPPED, Zielwahl nur gegen die Discovery, Rücklesen als confirmed statt Fehler, eigener Zeilenleser im Test statt vobject (R9), Mutations-Gegenproben über eine Kopie]
key-files:
  created:
    - tests/unit/test_contacts_create.py
  modified:
    - src/mcp_connector/tools/contacts.py
    - tests/unit/test_contacts_tools.py
    - vulture_whitelist.py
decisions:
  - "Zielregel nach ENTSCHEID q-36-01 antwort=b selbst_geteilt=nur-nennung: contacts (eigen, beschreibbar, nicht generiert, nicht selbst geteilt), sonst genau ein eigenes beschreibbares nicht generiertes Buch, das niemand sonst sieht, sonst Fehler mit Namen"
  - "Ein selbst geteiltes contacts neben einem zweiten eigenen Buch ist 'mehr als eins' (Fehler), nicht die nächste Stufe; gleiche Regel wie tasks D-32-18"
  - "Geteilte Bücher lösen nur über den Anzeigenamen auf, nie über ihre URI (Konto-Id des Eigentümers), wie tasks._resolve_list"
  - "Fehlt einem geteilten Buch der Anzeigename (Rückfall auf die URI in der Discovery), heißt es in Antwort und Meldung 'a shared address book'"
  - "Unbekannt und mehrdeutig sind ToolError ohne Grundkennung (wie tasks), nicht beschreibbar und generiert sind REASON_GUARD_TRIPPED"
metrics:
  duration: "ca. 50 min"
  completed: 2026-11-27
---

# Phase 36 Plan 05: Tool-Schicht von contacts_create Summary

`tools/contacts.py` legt jetzt genau eine neue Karte an: alle fünf Eingaben werden vor jeder Anfrage nach 36-RULES.md Abschnitt 10 geprüft, das Ziel folgt der Regel des Owners (contacts, sonst genau ein eigenes privates Buch, sonst Fehler mit Namen; geteilt nur bei Nennung), geschrieben wird über `carddav.put_new_card` mit dem Anzeigenamen als Label, und ein gescheitertes Rücklesen wird `confirmed: false`, nie ein Fehler. Das Werkzeug ist noch nicht registriert (36-06).

## Commits

| Schritt | Commit | Inhalt |
|---------|--------|--------|
| RED | 72d609a6 | `test(36-05): input checks and target rule of contacts_create`: tests/unit/test_contacts_create.py (neu, Tests beider Tasks) |
| GREEN | fca19b06 | `feat(36-05): create a contact, only where the rule or the caller says`: tools/contacts.py, test_contacts_tools.py (nur Docstring), vulture_whitelist.py, test_contacts_create.py (ein Testfehler korrigiert, siehe Abweichungen) |

RED war rot: 86 Fälle fehlgeschlagen, alle mit `AttributeError: module 'mcp_connector.tools.contacts' has no attribute 'create'`. Kein REFACTOR-Schritt.

## Signatur

```python
async def create(
    clients: NcClients,
    *,
    full_name: str,
    emails: list[str] | None = None,
    phones: list[str] | None = None,
    organization: str | None = None,
    addressbook: str | None = None,
) -> dict[str, Any]
```

Ablauf: `_validated` (Deckel, Steuerzeichen über `carddav.has_forbidden_char`, Präfix aus `GENERATED_PREFIXES` casefolded und ohne Leerraum) vor jeder Anfrage; `carddav.discover_write_targets`; `_pick_target`; `uid = str(uuid.uuid4())`, Objektname `f"{uid}.vcf"`; `carddav.build_vcard(..., prodid=calendar.PRODID)`; `carddav.put_new_card(..., label=_shown(target))`; `_read_back` mit `carddav.get_card` und `carddav.parse_vcard`. Gesendet werden die Werte unverändert (kein Strip), nur `addressbook` wird zum Auflösen gestrippt und casefolded.

## Zielregel

Grundlage: `ENTSCHEID q-36-01 antwort=b selbst_geteilt=nur-nennung datum=2026-11-27 quelle=owner zitat="Wie empfohlen"` und `ENTSCHEID name-geteilt antwort=wie-contacts-search datum=2026-11-27`.

Ohne `addressbook`:
1. Eigenes, beschreibbares, nicht generiertes Buch mit URI `contacts`, das das Konto nicht selbst teilt: Ziel.
2. Sonst genau ein eigenes, beschreibbares, nicht generiertes Buch: Ziel, wenn es nicht selbst geteilt ist; ist es selbst geteilt, Ablehnung mit Ausweg `addressbook=<name>`.
3. Sonst Fehler mit den Namen aller beschreibbaren, nicht generierten Bücher (geteilte mit Zusatz "(shared)"); ohne ein einziges solches Buch der Ausweg aus `_NO_ADDRESSBOOK`.

Nie Positionswahl, nie "genau ein Buch insgesamt", nie ein geteiltes oder generiertes Buch ohne Nennung. Jeder Zielfall läuft mit vertauschter Multistatus-Reihenfolge.

Mit `addressbook`: Treffer über den Anzeigenamen oder, nur bei eigenen Büchern, über die URI (casefolded, ohne Leerraum). Kein Treffer oder mehrere: Fehler. Generiert: Ablehnung. Nicht beschreibbar: Ablehnung vor dem PUT. Ein selbst geteiltes eigenes Buch ist bei Nennung erlaubt. 403 und 404 des Servers bleiben die letzte Instanz (Sätze aus `CARD_WORDING` mit dem Anzeigenamen).

## Meldungstexte

Ablehnungen vor jeder Anfrage (`REASON_GUARD_TRIPPED`):

| Fall | message | hint |
|------|---------|------|
| leer | `{field} is empty.` | `Give a value for {field}, or leave it out.` |
| Steuerzeichen | `{field} contains a control character or a line separator.` | `Remove line breaks, tabs and other control characters from {field}.` |
| zu lang (full_name, organization) | `{field} is longer than 120 characters or 254 bytes.` | `Shorten {field}; Nextcloud cuts longer values in its search index.` |
| zu viele Einträge | `{field} has {n} entries; at most 10 are allowed.` | `Give at most 10 entries in {field}.` |
| leerer Listeneintrag | `emails entry {i} is empty.` / `phones entry {i} is empty.` | `Leave empty entries out of emails.` / `... of phones.` |
| keine Mailadresse | `emails entry {i} is not a mail address.` | `Give each address as name@domain, without spaces.` |
| Mail-Dublette | `emails entry {i} repeats an earlier address.` | `Give each address once.` |
| keine Telefonnummer | `phones entry {i} is not a phone number.` | `Give each number with at least one digit and at most 64 characters, for example '+49 40 123456'.` |
| Telefon-Dublette | `phones entry {i} repeats an earlier number.` | `Give each number once.` |
| addressbook leer | `addressbook is empty.` | `Name an address book as contacts_search reports it, or leave addressbook out.` |
| addressbook zu lang | `addressbook is longer than 255 characters.` | `Name an address book as contacts_search reports it.` |
| addressbook generiertes Präfix | `That address book is generated by Nextcloud and does not take new contacts.` | `Name one of your own address books, or leave addressbook out.` |

`{field}` ist `full_name`, `organization`, `addressbook`, `emails entry {i}` oder `phones entry {i}`; Werte des Aufrufers werden in keiner Eingabemeldung wiederholt.

Nach der Discovery, vor dem PUT:

| Fall | Grund | message | hint |
|------|-------|---------|------|
| benannt, generiert | guard_tripped | `The address book {name!r} is generated by Nextcloud and does not take new contacts.` | Liste |
| benannt, nicht beschreibbar | guard_tripped | `The address book {name!r} does not allow writing for this account.` | Liste |
| einziges eigenes Buch selbst geteilt | guard_tripped | `The only own address book to write to, {name!r}, is shared with others, and an address book others can see is only written to when it is named.` | `To create the contact there, name it with addressbook={name!r}.` |
| unbekannt | unspecified | `This account has no address book called {wanted!r}.` | Liste |
| mehrdeutig | unspecified | `{wanted!r} matches more than one address book.` | `Matching address books: {kandidaten}. Name an own one by its uri, or rename one of them in the Contacts app.` |
| mehr als ein eigenes | unspecified | `This account has more than one own address book to write to, so addressbook has to be named.` | Liste |
| nur geteilte beschreibbare | unspecified | `This account has no own address book to write to, and a shared address book is only written to when it is named.` | Liste |
| nichts Beschreibbares (frisches Konto) | unspecified | `This account has no own address book to write to.` | `_NO_ADDRESSBOOK`-Ausweg (Contacts-App öffnen oder `occ dav:create-addressbook <user> contacts`) |
| Discovery ohne Buch | unspecified | `No address book found for this account.` (aus dem Client) | derselbe Ausweg |

Liste = `Name the address book with addressbook=<name>. Writable address books: {namen}.` (sortiert, geteilte als `{name} (shared)`, ohne generierte; leer: der Ausweg). Kandidaten = eigene als `{name} (uri {uri})`, geteilte als `{name} (shared)`. Ein Wunschname mit `_shared_by_` wird als `that name` wiedergegeben. Keine Meldung trägt die URI eines geteilten Buchs; jeder Fehlerfall im Test prüft `_shared_by_` und die fremde Konto-Id.

## Antwortform

```python
{"full_name": str, "addressbook": <Anzeigename>, "emails": [...], "phones": [...],
 "organization": str, "uid": <uuid>, "created": True, "confirmed": bool}
```

Projektion über `_as_output` wie bei `contacts_search`: leere `emails`, `phones`, `organization` fehlen. Bei `confirmed: true` stammen die Felder aus dem Rücklesen (3.0 von sabre, `parse_vcard`), sonst die gesendeten. `confirmed` ist wahr nur bei genau einer gelesenen Karte mit derselben UID; ToolError (GET 404/500, unlesbare Karte), `TimeoutError`, `httpx.TimeoutException` und `httpx.RequestError` ergeben `confirmed: false`. `addressbook` ist der Anzeigename wie in `contacts_search`.

## Tests (tests/unit/test_contacts_create.py, 86 Fälle)

- Eingaben: full_name leer, Leerraum, 121 Zeichen, 85 mal U+20AC (255 Bytes); neun Steuerzeichen (LF, TAB, NUL, DEL, U+0085, U+2028, U+2029, CR, ESC) je in full_name, organization, phones, emails, addressbook; einzelne Surrogate; emails 11, leer, Leerraum, "a b@c.d", "ab", "a@@b", "@b.c", "a@", 255 Zeichen, Dublette nach casefold; phones 11, leer, Leerraum, "abc", 65 Zeichen, Dublette; organization leer, Leerraum, 121; addressbook leer, Leerraum, 256; vier generierte Präfixe (auch Großschreibung, führender Leerraum). Jeder Fall: Zählung 0 auf einer Auffangroute und `REASON_GUARD_TRIPPED`. Positivkontrolle: 120 Zeichen, 254 Bytes, 10 Einträge, Mail mit 254 Zeichen gehen durch.
- Zielwahl wie oben, mit beiden Reihenfolgen; frisches Konto (System plus Interaktion) und leere Discovery mit Ausweg.
- Benannt: URI, Anzeigename, casefolded, mit Leerraum; geteilt beschreibbar per Name (Antwort ohne URI); geteilt per URI löst nicht auf; geteilt lesend, generiert per Anzeigename, unbekannt, unbekannt mit Marker, gleicher Anzeigename zweimal, selbst geteilt bei Nennung.
- Schreiben: genau ein PROPFIND, ein PUT (`If-None-Match: *`, kein `If-Match`, Name `<uuid4>.vcf`, UID im Rumpf gleich dem Namen, gelesen mit eigenem Zeilenleser), ein GET; volle Antwort; leere Felder fehlen; Umlaute, ß, `;`, `,`, `\` kommen unverändert zurück.
- Rücklesen GET 500, GET 404, unlesbar, andere UID, ohne UID, leer, Timeout, Netzfehler: created true, confirmed false, gesendete Felder.
- 412 und 409 mit `card:no-uid-conflict`: `ConflictError`, genau ein PUT, kein GET. Server-404 und -403 auf das PUT bei geteiltem Ziel: Satz aus `CARD_WORDING` mit Anzeigenamen, ohne URI, Gründe `unknown_id` und `permission_denied`.
- Zwei gleiche Aufrufe: zwei UIDs. Rundlauf: `contacts_tools.search` liest die gespeicherte Karte als 3.0 im REPORT und liefert dieselben sechs Felder.

## Gegenproben (R9)

Mutationen an einer Kopie von tools/contacts.py, danach byte-gleich zurückgeschrieben (`cmp`):

| Gepflanzt | Ergebnis |
|-----------|----------|
| contacts als Standard auch, wenn selbst geteilt | 3 Fälle rot |
| erstes eigenes Buch statt "genau eins" | 4 Fälle rot |
| Rücklesen ohne UID-Vergleich | 2 Fälle rot |
| geteiltes Buch löst über seine URI auf | 1 Fall rot |

Die Karte im Test wird mit einem eigenen Zeilenleser (Entfaltung nach RFC 6350 3.2) geprüft und für das Rücklesen per Zeilenersatz in die 3.0-Form gebracht, nicht mit vobject.

## Gate-Bewegungen (36-RULES.md Abschnitt 7)

| Datei | alt | neu | Grund |
|-------|-----|-----|-------|
| tests/unit/test_contacts_tools.py | Docstring `D-07: contacts are read only, and that stays greppable in the tool layer too.` | `The tool layer sends nothing itself; the one contact write lives in carddav.put_new_card.` | Der alte Satz ist mit contacts_create falsch; die Prüfung (kein `.put(`, `.delete(`, `.patch(` im Tool-Modul) ist unverändert und grün |

vulture_whitelist.py: `build_vcard`, `discover_write_targets`, `generated` (36-03) und `put_new_card`, `get_card` (36-04) entfernt, jetzt benutzt; `create` vorübergehend "until 36-06 registers contacts_create".

## Gates (36-RULES.md Abschnitt 3, vor dem GREEN-Commit)

- pytest unit und contract (`-p no:xdist`): 8829 passed, 35 skipped, Exit 0 (349,5 s). Gegenüber 36-04 (8743) 86 Fälle mehr, alle in test_contacts_create.py. Der Lauf trug wie in 36-04 zusätzlich `-W ignore::DeprecationWarning` (pyproject.toml hat keine `filterwarnings`, nur die Warnliste ändert sich).
- `check_tool_budget.py`: Exit 0; Standard 18611 Bytes mit 27 Werkzeugen, alle Schalter 22938 Bytes mit 32 Werkzeugen, Budget 26000 (unverändert, Werkzeug noch nicht registriert)
- `ruff check .`: All checks passed
- `ruff format --check .`: 426 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture `src scripts vulture_whitelist.py`: Exit 0
- Einzellauf test_contacts_create.py plus test_contacts_tools.py: 97 passed

Diff-Beweis gegen B 133ef319: Filter leer (unter `src/` nur `nextcloud/clients/carddav.py` und `tools/contacts.py`). Strich-Prüfung mit Positivkontrolle: 0 Treffer in den vier geänderten Dateien. tools/contacts.py ohne `It only reads`, ohne `.put(`, `.delete(`, `.patch(`, ohne DELETE, MOVE, COPY, PROPPATCH. Zusicherungswörter: keines in Laufzeittexten (ein `never` nur im Docstring von `_resolve`, wie in tasks.py); `test_tool_text_assurances.py`, `test_no_destructive_calls.py`, `test_module_boundaries.py` grün (130 passed). Kein Docker.

## Deviations from Plan

**1. Tests beider Tasks in einem RED-Commit**
- Der Plan sieht einen RED-Commit für Task 1 und einen roten Testschritt für Task 2 ohne eigenen Commit vor. Alle Fälle stehen in einer Datei und gingen gemeinsam rot in 72d609a6; die Umsetzung beider Tasks folgte in einem grünen Commit, wie im Plan ("Noch kein Commit der Umsetzung, Task 2 folgt").

**2. [Rule 1 - Testfehler] Mail mit 254 Zeichen**
- Der Fall "too-long" bestand aus `"x" * 250 + "@b.c"` = 254 Zeichen, also erlaubt; GREEN hat ihn zu Recht nicht abgelehnt. Korrigiert auf 251 (255 Zeichen) und die Positivkontrolle um eine Mail mit genau 254 Zeichen ergänzt. Teil des GREEN-Commits.

**3. Selbst geteiltes contacts neben einem zweiten eigenen Buch**
- Der Plan lässt "Fehler oder nächste Stufe nach Regel" offen. Gewählt: Fehler "more than one", weil die nächste Stufe sonst vom Freigabezustand des anderen Buchs abhinge (Regel D-32-18 aus tasks). Test `test_target_contacts_shared_by_this_account_next_to_another_own_book_is_an_error`.

**4. [Rule 2 - Sicherheit] Geteilte Bücher nicht über die URI, Rückfallname verdeckt**
- Die URI eines geteilten Buchs löst nicht auf (sie trägt die Konto-Id des Eigentümers; contacts_search zeigt sie nie). Und weil `parse_write_targets` ohne Anzeigenamen auf die URI zurückfällt, zeigt `_shown` dann `a shared address book`. Der Plan verlangt "Treffer auf URI oder Anzeigename"; für eigene Bücher gilt das unverändert.

**5. Casefold statt "exakt"**
- Der Plan sagt "exakt, wie calendar._select"; `_select` und `tasks._resolve_list` vergleichen casefolded und ohne Leerraum. Übernommen wie die Vorbilder: ganzer Name, kein Teilstring.

## Threat-Abdeckung

| Threat | Umsetzung |
|--------|-----------|
| T-36-05-01 | Zielregel nach q-36-01 und selbst_geteilt; geteilt nur bei Nennung; jeder Zielfall in beiden Reihenfolgen; Mutationen 1 und 2 rot |
| T-36-05-02 | Auflösung nur gegen `discover_write_targets` des eigenen Kontos (URL über `creds.account`); kein Kontoparameter; geteilte URI löst nicht auf; 403/404 des Servers als letzte Instanz getestet |
| T-36-05-03 | `_validated` vor jeder Anfrage, ablehnen statt ändern; je Fall Zählung 0 |
| T-36-05-04 | Rücklesefehler wird `confirmed: false`; nach 412 und UID-Konflikt genau ein PUT, kein GET |
| T-36-05-05 | Anzeigename statt URI in Antwort, Label und Meldung; Prüfung auf `_shared_by_` und die fremde Konto-Id in jedem Fehlerfall |
| T-36-05-06 | Präfixprüfung vor jeder Anfrage (auch Großschreibung, Leerraum); `generated` aus der Discovery nie Standard und bei Nennung abgelehnt |

Keine neue Angriffsfläche außerhalb des Registers: das Werkzeug ist noch nicht registriert, Netzpfade nur über die Client-Funktionen aus 36-03/36-04.

## Für 36-06

- Nichts blockiert. `create` steht vorübergehend in vulture_whitelist.py und fällt mit der Registrierung von `contacts_create` weg.
- Parameternamen für das Schema: `full_name`, `emails`, `phones`, `organization`, `addressbook` (kein `user`, `owner`, `account`, `principal`, `uid`).
- Deckel stehen im Code, nicht im Schema (36-RULES.md Abschnitt 10).
- Die Antwort ist nicht idempotent (neue UID je Aufruf): Annotation `CREATE_ONLY`.

## Self-Check: PASSED

- Dateien vorhanden: tools/contacts.py, test_contacts_create.py, diese SUMMARY
- Commits vorhanden: 72d609a6 (RED), fca19b06 (GREEN); Autor und Committer `street1983nk <k.cherif@outlook.de>`, ohne Trailer, ohne Schließwort vor einer Nummer, keine `.env*` im Index, keine Löschung
- Kein Docker, kein Push; STATE.md, ROADMAP.md, REQUIREMENTS.md nicht berührt
- Verify-Zeilen beider Tasks grün (`ENTSCHEID q-36-01` vorhanden, `It only reads` weg, alle Gates Exit 0)
- UMLAUT 36-05-SUMMARY.md geprueft=69 fehler=0

---
phase: 36-kontakt-anlegen
plan: 04
subsystem: contacts
tags: [carddav, put, create-only, tdd, gates, sicherheit]
requires: [36-03]
provides:
  - carddav.card_url
  - carddav.CARD_WORDING
  - carddav.put_new_card
  - carddav.get_card
affects: [36-05, 36-09]
tech-stack:
  added: []
  patterns: [eigene AST-Nadel statt Grep-Halter (R9, unabhängig von _put_pin_findings), Gegenprobe über Kopie des SRC-Baums in tmp_path, Fehlerrumpf höchstens 64 KiB mit gehärtetem Parser]
key-files:
  created:
    - tests/unit/test_carddav_writer.py
  modified:
    - src/mcp_connector/nextcloud/clients/carddav.py
    - tests/unit/test_carddav_client.py
    - tests/unit/test_account_id_paths.py
    - tests/contract/test_no_destructive_calls.py
    - vulture_whitelist.py
decisions:
  - "UID-Konflikt: 409 zählt nur mit card:no-uid-conflict als Kind von d:error (gehärteter Parser, DTD abgelehnt); 400 nur mit dem Satz von 34.0.0; sonst 409 als 'nicht gefunden oder nicht beschreibbar'"
  - "get_card verlangt 200; ein 207 oder anderer Erfolg ohne Karte ist ein Fehler, keine leere Karte"
  - "safe_segment für den Objektnamen mit what='object' statt 'contact' (Grammatik der vorhandenen Sätze 'an {what} name')"
  - "Die AST-Nadel T-36-01 ist strenger als der Plan: zusätzlich kein .post(/.send(/.build_request(/.stream(, request nur mit PROPFIND oder REPORT, kein method=-Schlüssel, kein timeout= am PUT"
metrics:
  duration: "ca. 60 min"
  completed: 2026-11-27
---

# Phase 36 Plan 04: Der eine Schreiber des Kontakt-Clients Summary

Der CardDAV-Client schreibt jetzt genau eine neue Karte pro Aufruf (`put_new_card`, ein PUT mit literalem `If-None-Match: *` unter der Konto-Id), übersetzt jeden in 36-02 gemessenen Status ehrlich und ohne die URI eines geteilten Buchs, und liest die Karte ohne Versionswunsch zurück (`get_card`). Die zwei Halter, die "Kontakte schreiben nie" bewiesen, sagen jetzt "genau ein create-only-Schreibvorgang" und haben je eigene Gegenproben.

## Commits

| Schritt | Commit | Inhalt |
|---------|--------|--------|
| RED | ea125605 | `test(36-04): create-only writer of the contacts client`: test_carddav_writer.py (neu), test_account_id_paths.py (neuer Fall) |
| GREEN | 5512ce96 | `feat(36-04): one create-only write in the contacts client, gates moved with counter-proof`: carddav.py, vulture_whitelist.py, test_carddav_client.py, test_no_destructive_calls.py |

RED war rot: 62 Fälle in test_carddav_writer.py und 2 in test_account_id_paths.py fehlgeschlagen (Attribute `card_url`, `put_new_card`, `get_card` fehlten), die 37 vorhandenen Fälle von test_account_id_paths.py grün. Task 1 und Task 2 liegen wie geplant in einem grünen Commit, weil der Grep-Halter T-01-57 und `EXPECTED_PUT_CALLS = 7` mit dem Schreiber rot gewesen wären. Kein REFACTOR-Schritt.

## Signaturen

```python
CARD_WORDING: caldav.WriteWording
def card_url(creds: Credentials, addressbook_uri: str, object_name: str) -> str
async def put_new_card(client: httpx.AsyncClient, creds: Credentials, addressbook_uri: str,
                       object_name: str, vcard: bytes, label: str) -> dict[str, Any]
    # -> {"object_name": object_name, "etag": <ETag oder "">, "created": True}
async def get_card(client: httpx.AsyncClient, creds: Credentials, addressbook_uri: str,
                   object_name: str) -> str
def _check_new_card(response: httpx.Response, label: str, object_name: str) -> None
def _is_uid_conflict(status: int, head: bytes) -> bool
```

`card_url` = `addressbook_url(creds, uri)` (Konto-Id, `safe_segment`, `quote`) plus `quote(safe_segment(object_name, "object"), safe="")`. Der PUT trägt den literalen Kopf `{"If-None-Match": "*", "Content-Type": "text/vcard; charset=utf-8"}`, kein `If-Match`, keinen eigenen Timeout, keine Wiederholung. `get_card` sendet GET ohne eigenen `Accept`-Kopf, prüft über `_check(response, "the new contact card")` und verlangt danach Status 200.

## CARD_WORDING wörtlich

| Feld | Text |
|------|------|
| replaced | `Nextcloud reports that the write replaced an existing contact {name} (status {status}).` |
| replaced_hint | `This server sends If-None-Match: * and expects a refusal instead. Report this instance: it does not honour the precondition.` |
| exists | `A contact named {name} already exists in {label}.` |
| exists_hint | `Create the contact again; it gets a new name.` |
| forbidden | `No permission to write to the address book {label}.` |
| forbidden_hint | `Name one of your own address books, or ask the owner of this one for write permission.` |
| missing | `The address book {label} was not found or does not allow writing.` |
| missing_hint | `Name an address book of this account that allows writing; an address book shared read only answers like a missing one.` |
| unsupported | `Nextcloud rejected the contact card as an unsupported media type.` |
| unsupported_hint | `This is a bug in this connector; please report it with the contact data.` |
| what | `the address book {label}` |
| unexpected | `Nextcloud answered the new contact with an unexpected status {status}.` |
| unexpected_hint | `Check the Nextcloud log for that request; the contact was probably not created.` |

Eigener Satz für die belegte UID (in `_check_new_card`, als f-String, damit das Zusicherungs-Gate ihn sieht): `A contact with this UID already exists in {label}; nothing was written.`, Hinweis `Create the contact again; it gets a new UID.`

## Statusübersetzung und ihre Tests

| Status | Ergebnis | Beleg | Test |
|--------|----------|-------|------|
| 201 | Rückgabe mit ETag, ohne ETag `""` | 36-02 | `test_a_201_is_a_creation_with_its_etag`, `..._without_an_etag_...` |
| 200, 204 | `ToolError` replaced | Vorbild caldav | `test_a_replacing_answer_is_an_error_with_the_replaced_sentence` |
| 412 | `ConflictError` exists | 36-02 zweites PUT | `test_a_412_is_a_conflict_with_the_exists_sentence` |
| 409 mit `card:no-uid-conflict` | `ConflictError` UID | 36-02 auf 34.0.3 und 35 | `test_a_409_with_the_uid_conflict_element_is_a_conflict` |
| 400 mit "VCard object with uid already exists" | `ConflictError` UID | Recherche (34.0.0), nicht gemessen | `test_a_400_with_the_uid_sentence_of_34_0_0_is_a_conflict` |
| 400 sonst | `_check` (unerwarteter Status mit Label) | | `test_a_400_with_another_body_goes_through_the_general_checker` |
| 409 sonst (nur Text, DAV-Namensraum, DTD, kein XML, leer) | `REASON_UNKNOWN_ID` missing | sabre | `test_a_409_without_the_uid_conflict_element_...` (5 Fälle) |
| 404 | `REASON_UNKNOWN_ID` "not found or does not allow writing" | 36-02 | `test_a_404_says_not_found_or_not_writable` |
| 403 | `REASON_PERMISSION_DENIED` | 36-02 Interaktions-Buch | `test_a_403_is_permission_denied_with_the_label` |
| 415 | unsupported, "bug in this connector" | sabre | `test_a_415_says_it_is_a_bug_in_this_connector` |
| 500, 503, 401, 302 | `_check` | 36-02 (401) | drei Tests |
| 207 | unexpected | | `test_any_other_status_uses_the_unexpected_sentence` |

Jeder Fehlerfall läuft gegen das geteilte Buch `team_shared_by_x9` mit Label `Team (Owner)`; der gemeinsame Helfer prüft `route.call_count == 1` und dass weder die URI noch `_shared_by_` noch `x9` noch die Href der belegenden Karte in Meldung oder Hinweis stehen. Deckel 64 KiB: ein `no-uid-conflict` und der 400-Satz hinter 64 KiB werden nicht gelesen, die Positivkontrolle knapp unter 64 KiB wird erkannt.

## Gate-Bewegungen (36-RULES.md Abschnitt 7)

| Datei | alt | neu | Grund |
|-------|-----|-----|-------|
| tests/unit/test_carddav_client.py | `test_the_module_has_no_write_path_at_all` (T-01-57, Grep über die ganze Datei: kein PUT, DELETE, MOVE, PROPPATCH, `.put(`, `.delete(`, `.patch(`) | `test_the_module_has_exactly_one_create_only_write` (T-36-01, AST ohne Docstrings) mit eigener Prüffunktion `_write_findings`, 17 Gegenproben (16 gepflanzte Formen, ein Anhang an die echte Datei) und einer Kontrolle der ehrlichen Form | CONT-03 verlangt genau einen Schreibvorgang; der Grep wäre mit jedem Schreiber rot und hätte den Docstring gelesen (Pitfall 1). Ersetzt im selben Commit, nicht gelöscht |
| tests/contract/test_no_destructive_calls.py | `EXPECTED_PUT_CALLS = 7` | `= 8`, Kommentar nennt `carddav.put_new_card` (CONT-03, D-36-01) und warum kein Eintrag in `UNCONDITIONAL_PUTS` | der neue PUT ist ein Review-Ereignis und wird bewusst gezählt |
| tests/contract/test_no_destructive_calls.py | kein Pin für Kontakte | `test_contact_writes_are_create_only` (`_put_pin_findings(..., "put_new_card", create_only=True) == []`) | positiver Pin der einen Schreibstelle |
| tests/contract/test_no_destructive_calls.py | Zählschleife inline in `test_every_put_carries_a_usable_precondition` | Funktion `_put_gate(root)`, vom Gate mit `SRC` aufgerufen | damit die Gegenprobe über eine Kopie des Baums dieselbe Funktion nutzt; Verhalten des Gates gleich |
| tests/contract/test_no_destructive_calls.py | `test_a_planted_eighth_put_changes_the_count`, Docstring "seven plus one" | `test_a_planted_ninth_put_changes_the_count`, "eight plus one" | Name und Text wären mit 8 falsch geworden; die Prüfung (`EXPECTED_PUT_CALLS + 1`) ist unverändert |
| tests/contract/test_no_destructive_calls.py | Kommentar "pattern ... ``contacts.py`` has been held to since phase 1 (D-07)" | nennt `tools/contacts.py`, und dass die eine Schreibstelle im Client liegt und das Tool-Modul kein `.put(` ruft | Kommentar bleibt wahr |
| tests/unit/test_account_id_paths.py | | `test_the_card_url_uses_the_account_id` | neuer Fall nach Abschnitt 7 |

`UNCONDITIONAL_PUTS` ist unverändert (zwei Einträge). Keine andere Datei aus Abschnitt 7 bewegt; `test_contacts_tools.py` bleibt unberührt (Docstring "D-07" folgt in 36-05).

## Gegenproben und Ergebnis

Unit (`_write_findings`, eigene Funktion, ruft `_put_pin_findings` nicht auf):

| Gepflanzt | Ergebnis |
|-----------|----------|
| zweites `.put(` in anderer Funktion | gemeldet |
| `.put(` mit `If-Match` | gemeldet |
| Kopf in Variable statt literal | gemeldet |
| `If-None-Match` auf einer Variable | gemeldet |
| `**more` im Kopf | gemeldet |
| `timeout=` am PUT | gemeldet |
| PUT nur in anderer Funktion | gemeldet |
| `client.request("PUT", ...)` | gemeldet |
| `client.request("DELETE", ...)` | gemeldet |
| `client.request(verb, ...)` | gemeldet |
| `client.request(method=...)` | gemeldet |
| `.delete(` | gemeldet |
| `.patch(` | gemeldet |
| `send(build_request(...))` | gemeldet |
| `"MOVE"` als String | gemeldet |
| `f"COPY"` | gemeldet |
| zweites `.put(` an die echte carddav.py angehängt | gemeldet |
| ehrliche Form mit Docstring, der alle Verben nennt | kein Befund |
| echte carddav.py | kein Befund |

Contract (Funktionen des Gates):

| Gepflanzt | Ergebnis |
|-----------|----------|
| Kopie von `SRC` in tmp_path unverändert | `([], 8)` |
| Kopie mit neuntem create-only PUT in carddav.py | Zählung 9, ungleich `EXPECTED_PUT_CALLS`, Gate schlägt an |
| Kopie mit PUT ohne Vorbedingung in carddav.py | Zählung 9 und Befund für `nextcloud/clients/carddav.py` |
| `put_new_card` mit `If-Match` neben `If-None-Match` | Befund |
| `put_new_card` mit `If-Match` statt `If-None-Match` | Befund |
| `put_new_card` ohne Vorbedingung | Befund |
| `put_new_card` mit Kopf in Variable | Befund |
| `put_new_card` mit zwei PUTs | Befund |
| ehrliche `put_new_card` | kein Befund |

## Gates (36-RULES.md Abschnitt 3, vor dem GREEN-Commit)

- pytest unit und contract (`-p no:xdist`): 8743 passed, 35 skipped, Exit 0 (267 s). Gegenüber 36-03 (8652) 91 Fälle mehr: 62 test_carddav_writer.py, 2 test_account_id_paths.py, 18 netto test_carddav_client.py (1 alt entfernt, 19 neu), 9 test_no_destructive_calls.py. Der Lauf trug zusätzlich `-W ignore::DeprecationWarning`; pyproject.toml hat keine `filterwarnings`, die Option ändert also kein Ergebnis, nur die Warnliste.
- `check_tool_budget.py`: Exit 0; Standard 18611 Bytes mit 27 Werkzeugen, alle Schalter 22938 Bytes mit 32 Werkzeugen, Budget 26000 (unverändert, noch kein neues Werkzeug)
- `ruff check .`: All checks passed
- `ruff format --check .`: 425 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture `src scripts vulture_whitelist.py`: Exit 0
- `EXPECTED_PUT_CALLS`: 8, gezählt vom Gate über `SRC` (Gegenprobe Kopie: 9)
- Einzellauf der Verify-Zeile aus Task 1: 101 passed

Diff-Beweis gegen B 133ef319: Filter leer (nur `nextcloud/clients/carddav.py` unter `src/`). `uv.lock` und `pyproject.toml` unverändert. Strich-Prüfung mit Positivkontrolle: 0 Treffer in allen sechs geänderten Dateien. carddav.py enthält keinen der Großbuchstaben-Teilstrings DELETE, MOVE, COPY, PROPPATCH (auch nicht im neuen Docstring). Kein Docker.

## Deviations from Plan

**1. [Rule 2 - strengere Prüfung] AST-Nadel T-36-01 weiter als geplant**
- Der Plan verlangt genau ein `.put(` in `put_new_card` mit literalem `If-None-Match: *` ohne `If-Match`, kein `.delete(`/`.patch(` und keine Verb-Strings. Zusätzlich meldet die Nadel `timeout=` und `**`-Schlüssel am PUT, `.post(`, `.send(`, `.build_request(`, `.stream(`, ein `request` mit anderem Verb als PROPFIND/REPORT oder mit `method=`. Grund: der Plan verbietet einen eigenen Timeout, und ein Verb in einer Variable wäre sonst an der Stringprüfung vorbeigegangen. Gegenproben für jeden Fall.

**2. [Rule 1 - Wahrhaftigkeit] get_card verlangt 200**
- `_check` lässt 207 durch; ein GET auf eine Karte mit 207 hätte den Multistatus-Rumpf als Karte zurückgegeben. Jetzt ein eigener Fehler "unexpected status"; Test im Parameterfall 207.

**3. [Rule 1 - Grammatik] Objektname über `safe_segment(..., "object")`**
- Der Plan nennt `safe_segment(object_name, "contact")`; die vorhandenen Sätze lauten "is not an {what} name", also "an contact". Der Objektname kommt in 36-05 immer aus `uuid4`, nie vom Nutzer.

**4. Gegenprobe über Kopie des Baums braucht eine Zählfunktion mit Wurzel**
- `test_every_put_carries_a_usable_precondition` zählte inline über `_source_files()` (fest an `SRC`). Die Schleife ist jetzt `_put_gate(root)`, das Gate ruft sie mit `SRC`; Verhalten unverändert, die Gegenprobe läuft über dieselbe Funktion (R9).

**5. Der 400-Satz ist Recherche, nicht Messung**
- Der Plan spricht vom "gemessenen Wortlaut aus 36-02"; 36-02 hat auf 34.0.3 und 35 nur 409 gemessen. Der Satz "VCard object with uid already exists" stammt aus 36-RESEARCH.md (CardDavBackend v34.0.0). So im Test-Docstring vermerkt.

## Threat-Abdeckung

| Threat | Umsetzung |
|--------|-----------|
| T-36-04-01 | literales `If-None-Match: *`; 412 und UID-Konflikt (409/400) als `ConflictError`; `call_count == 1` in jedem Fehlerfall |
| T-36-04-02 | AST-Nadel T-36-01 mit 16 gepflanzten Formen plus Anhang an die echte Datei; `EXPECTED_PUT_CALLS = 8`; Pin `create_only=True` mit 5 Gegenproben; Kopie-des-Baums-Gegenprobe |
| T-36-04-03 | Ersatz im selben Commit; Docstring von carddav.py nennt T-01-57 als in Phase 36 durch T-36-01 abgelöst und beide Halter; docs/threat-model.md folgt in 36-09 |
| T-36-04-04 | `label` statt URI in jedem Satz; Rückgabe ohne URI; Test mit `team_shared_by_x9` / `Team (Owner)` in allen Fehlerfällen von PUT und GET |
| T-36-04-05 | `card_url` baut über `addressbook_url` aus `creds.account`, beide Segmente `safe_segment` und `quote`; Tests in test_account_id_paths.py und test_carddav_writer.py (9 schlechte Segmente je Seite, 0 Anfragen) |
| T-36-04-06 | `response.content[:65536]`, `xml.hardened_parser()`, DTD verworfen; Tests über und unter der Grenze |

Keine neue Angriffsfläche außerhalb des Registers: ein PUT und ein GET auf die Karten-URL unter dem eigenen Home.

## Für 36-05

- Nichts blockiert. `put_new_card` und `get_card` stehen vorübergehend in vulture_whitelist.py ("until 36-05 calls them"), ebenso weiter `build_vcard`, `discover_write_targets`, `generated` aus 36-03; alle fallen mit dem Werkzeug weg.
- 36-05 übergibt als `label` den `display_name` des `WriteTarget`, nie `uri`; `object_name` als `f"{uuid4()}.vcf"`, UID gleich der UUID.
- `get_card` wirft bei jedem Fehler `ToolError`; laut Recherche macht die Tool-Schicht daraus `confirmed: false`, nie einen Fehler (sonst legt das Modell doppelt an).
- `tests/unit/test_contacts_tools.py` (Docstring "D-07: contacts are read only") bleibt für 36-05.
- Offen aus 36-02, nicht für 36-04: Impersonation auf NC35 (401), Nachmessung in 36-08.

## Self-Check: PASSED

- Dateien vorhanden: carddav.py, test_carddav_writer.py, diese SUMMARY
- Commits vorhanden: ea125605 (RED), 5512ce96 (GREEN); Autor und Committer `street1983nk <k.cherif@outlook.de>`, ohne Trailer, ohne Schließwort vor einer Nummer, keine `.env*` im Index
- Keine Löschung in beiden Commits; kein Docker; STATE.md, ROADMAP.md, REQUIREMENTS.md nicht berührt; kein Push
- Verify-Zeilen beider Tasks grün (`^EXPECTED_PUT_CALLS = 8$`, `T-36-01` vorhanden, alter Halter weg)
- UMLAUT 36-04-SUMMARY.md geprueft=33 fehler=0

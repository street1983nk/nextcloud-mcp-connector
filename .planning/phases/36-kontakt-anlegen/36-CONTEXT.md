# Phase 36: Kontakt anlegen, Kontext

**Erstellt:** 2026-11-27 in der Planung von v1.9 (statt discuss-phase: die Entscheide stammen aus Issue #62, der Owner-Antwort vom 26.11.2026 und dem Auftrag des Owners an die Planungssitzung; was dort offen ist, steht unten als Owner-Frage, nicht als Entscheid).

## Phase Boundary

Ein neues Werkzeug `contacts_create` im vorhandenen Bundle `contacts`. Es legt genau eine neue vCard an. Kein Ändern, kein Löschen, kein Zusammenführen, keine Adressbuchverwaltung, keine Fotos, keine Gruppen. Release, Store-Text und Budget-Neuverankerung gehören in Phase 39, nicht hierher; diese Phase misst die Bytes des neuen Werkzeugs und hält die Decke von 1400 ein.

## Implementation Decisions

### Gesperrt (Owner)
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

## Bekannte Stolperstellen (aus dem Code, vor dem Planen gelesen)
- `src/mcp_connector/nextcloud/clients/carddav.py` Zeile 24: "tests assert by grep: contacts have no write path in this phase (threat T-01-57)". Dieser Halter muss bewusst und mit Begründung ersetzt werden, nicht gelöscht.
- `tests/contract/test_no_destructive_calls.py`: `EXPECTED_PUT_CALLS = 7`; das neue `PUT` ist genau eine neue Aufrufstelle (8), mit Gegenprobe.
- Konto-Id statt Login im DAV-Pfad (Issue #60, Release 0.9.1, Quick 261126-i60): `addressbooks/users/<account id>/...`.
- System-Adressbuch `z-server-generated--system` und andere generierte Bücher (Präfix-Liste in carddav.py Zeile 53) sind nie Schreibziel.
- vCard-Injektion: CRLF, `;`, `,`, `\`, Zeilenfaltung, Steuerzeichen; zweites `BEGIN:VCARD`. Gegenprobe mit unabhängigem Parser, nicht mit dem Bauer.
- Audit-Allowlist: nur Ziel und Ergebnis, kein Name, keine Adresse, keine Nummer.
- Schreibzusage-Tests (`tests/contract/test_write_promise_truth.py`) und README-Werkzeugtabellen: in dieser Phase nur so weit, wie die Gates es erzwingen; die Texte zieht Phase 39 nach (DOC-06). Hält ein Test eine Werkzeugzahl (27/28/31/32), wird er hier auf die neue Zahl gezogen und Phase 39 prüft die Texte.

## Live-Validierung
- Gegen echte Nextcloud 34 (Stapel `nc-mcp-exapp`) und 35 (Stapel `nc35-*`) unter AppAPI-Impersonation, Regeln aus `.planning/phases/35-release-0-9-0-profile-fields/35-RULES.md` Abschnitt 5 und 6 (seriell, RAM-Gate, fremde Container nie anfassen; parallel plant eine Findling-Sitzung 1.7.1). Docker nur in der Ausführung, nie in der Planung.
- Fälle: eigenes Buch anlegen, zweites `PUT` auf dieselbe Adresse 412, System-Buch abgelehnt, geteiltes Buch nur lesend 403, geteiltes Buch mit Schreibrecht nur bei Nennung, Zwei-Konten-Negativbeweis, `contacts_search` findet die neue Karte, Contacts-App zeigt sie (Sichtprüfung per Playwright optional).

## Canonical References
- Issue #62 (Text und Kommentare, nur lesen)
- `src/mcp_connector/nextcloud/clients/carddav.py`, `src/mcp_connector/tools/contacts.py`, `src/mcp_connector/server/reg_contacts.py`
- Vorbild Anlegen: `src/mcp_connector/nextcloud/clients/caldav.py` (Zeilen um 370 bis 415, `If-None-Match: *`), `src/mcp_connector/server/reg_calendar.py`, `src/mcp_connector/tools/calendar.py`
- Vorbild Schreibziel-Regel: Phase 32 (`tasks_create`, E4), `src/mcp_connector/nextcloud/clients/tasks.py`
- Rahmenregeln: `.planning/phases/35-release-0-9-0-profile-fields/35-RULES.md`, `.planning/REQUIREMENTS.md` (R1 bis R9)

## Deferred Ideas
- Kontakt ändern oder löschen; Kontakt-Id über `fetch`; Adresse, Notiz, Geburtstag (falls Q-36-02 nein).

## Owner-Entscheide 27.11.2026 (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04)
- Q-36-01: Option B. Ohne `addressbook` das Buch `contacts`, wenn vorhanden, eigen und beschreibbar; sonst genau ein eigenes beschreibbares; sonst Fehler mit Namen. Ein vom Nutzer selbst geteiltes eigenes Buch nur bei ausdrücklicher Nennung.
- Q-36-02: keine zusätzlichen Felder.
- Wortlaut: CONT-06 von 403 auf 404 nach der Messung (36-02); CONT-05 ohne "Anzahl der Felder".
- Name geteilter Bücher in der Antwort: wie `contacts_search` (Empfehlung, mit "alle Empfehlungen" übernommen).
- Plan 36-10: Weg B (nur lokaler Fast-Forward von main, Push zusammen mit Phase 39).
- Der Checkpoint 36-02 Task 3 trägt diese Entscheide nach der Messung als ENTSCHEID-Zeilen mit `quelle=owner-entscheide-v1.9` ein; widerspricht die Messung einem Entscheid, wird der Owner erneut gefragt.

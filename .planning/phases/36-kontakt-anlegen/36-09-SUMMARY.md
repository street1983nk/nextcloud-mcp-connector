---
phase: 36-kontakt-anlegen
plan: 09
subsystem: contacts
tags: [security, threat-model, sicherheitsvertrag, checkpoint]
requires: [36-08]
provides:
  - docs/threat-model.md mit dem Kontakt-Schreibweg (bc483423)
  - 36-SECURITY.md, 50 Einträge, threats_open 1 (6e990878)
affects: [36-10, 39]
tech-stack:
  added: []
  patterns: [Belege am audited_head geöffnet, Gegenprobe mit eigenem Programm statt den Tests der Umsetzung]
key-files:
  created:
    - .planning/phases/36-kontakt-anlegen/36-SECURITY.md
    - .planning/phases/36-kontakt-anlegen/36-09-SUMMARY.md
  modified:
    - docs/threat-model.md
decisions:
  - "Eigentümername in contacts_search (T-36-F-02) als OPEN eingetragen, nicht selbst akzeptiert; Owner-Entscheid nötig (Checkpoint Task 3)"
  - "docs/threat-model.md beschreibt das heutige Verhalten von contacts_search sachlich (Eigentümer im Anzeigenamen, Rückfall auf die URI), ohne es als akzeptiert zu bezeichnen"
metrics:
  duration: "ca. 75 min"
  completed: 2026-11-27
status: checkpoint-offen
---

# Phase 36 Plan 09: Sicherheitsabschluss Summary

Bedrohungsmodell um `contacts_create` ergänzt und 36-SECURITY.md mit 50 am Code geprüften Einträgen geschrieben; 49 CLOSED, 1 OPEN (T-36-F-02, Eigentümername in `contacts_search`), daher hält der Plan am Owner-Checkpoint von Task 3.

## Stand

| Task | Ergebnis | Commit |
|------|----------|--------|
| 1 docs/threat-model.md | Tampering, Repudiation, Information disclosure, Elevation of privilege und Residual risk 2 nachgezogen; T-36-01 löst T-01-57 ab | bc483423 |
| 2 36-SECURITY.md | 50 Einträge (47 aus den Registern, 3 aus der Ausführung), 49 CLOSED, 1 OPEN, audited_head bc483423 | 6e990878 |
| 3 Checkpoint | abgeschlossen nach Owner-Entscheid gap (b80082d0): Gap-Fix RED 06c1aba4, GREEN 9f725756; threats_open 0 (siehe Nachtrag) | 06c1aba4, 9f725756, Vertrag und Doku im Abschlusscommit |

Keine DE- oder FR-Fassung von threat-model.md vorhanden (`ls docs | grep -i threat` nur `threat-model.md`), daher nur EN. Die Datei ist CRLF und bleibt CRLF (`git diff --numstat` 54/5). Testhalter: tests/unit/test_docs_tasks_truth.py liest die Datei, grün.

## Gates (36-RULES.md Abschnitt 3, an bc483423, alle Exit 0)

- pytest unit+contract `-p no:xdist`: 8854 passed, 35 skipped
- check_tool_budget: 33 Werkzeuge 23876 Bytes (Budget 26000), Standard 28 Werkzeuge 19549 Bytes
- ruff check: All checks passed; ruff format --check: 428 Dateien
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture: 0 Funde
- Strichprüfung threat-model.md und 36-SECURITY.md: 0 Treffer, Positivkontrolle mit gepflanztem U+2014 gemeldet

## Threats

- Gesamt 50: 48 mitigate CLOSED, 1 accept CLOSED (T-36-SC, AR-36-01), 1 OPEN (T-36-F-02).
- Behobener Befund aus 36-08: T-36-F-01 (Eigentümer in Meldungen von contacts_create, c9b67d0f), CLOSED.
- Umfeldprüfung T-36-F-03 ohne Befund: src/ ändert sich seit B nur an den vier erlaubten Dateien; Netzaufrufe im Kontaktpfad nur PROPFIND (2), REPORT (unverändert), GET (Rücklesen) und der eine PUT carddav.py:624.
- Sichtprüfung A8 (optional in 36-08): nicht durchgeführt, keine `SICHT`-Zeile; kein Befund, keine eigene Frage.

## Offener Checkpoint (Task 3)

**Frage an den Owner zu T-36-F-02:** `contacts_search` meldet ein geteiltes Adressbuch unter dem Namen, den Nextcloud liefert, also `<Buchname> (<Anzeigename des Eigentümers>)`, und fiele ohne Anzeigenamen auf die URI mit der Konto-Id des Eigentümers zurück (carddav.py:269, live nicht gemessen). `contacts_create` zeigt seit c9b67d0f keinen Eigentümer mehr. Soll das (a) per Gap-Plan vor 36-10 geschlossen werden (contacts_search zeigt geteilte Bücher wie contacts_create ohne Eigentümer, ohne Anzeigenamen generisch; contacts_create löst weiter beide Schreibweisen auf; braucht eine Ausnahme vom Leseverhalten-Pin in 36-RULES.md Abschnitt 4) oder (b) als akzeptiertes Risiko mit Begründung eingetragen werden (Nextcloud liefert diesen Namen dem Konto selbst; Rückfall auf die URI nur ohne Anzeigenamen)?

Empfehlung: (a), weil beide Werkzeuge sonst uneinheitlich sind und 36-08 denselben Namen in contacts_create als Datenschutzbefund behoben hat.

Antwortformat nach dem Plan: `ENTSCHEID threat-T-36-F-02 antwort=<gap|akzeptiert> datum=...` in raw/36-freigaben.txt; bei "akzeptiert" AR-36-02 in 36-SECURITY.md, threats_open neu zählen (dann 0), `status: verified`, Commit "docs(36-09): owner decision on open threats"; bei "gap" Gap-Plan durch die Hauptsitzung, danach Nachprüfung des Vertrags.

## Übergabe (gilt nach dem Owner-Entscheid)

(1) Hauptsitzung führt `/gsd:secure-phase 36` aus (State A), und zwar auf `main` NACH 36-10 (der Audit-Trail-Eintrag muss nach der letzten SUMMARY der Phase liegen und im Hauptrepo stehen, 39-RULES.md Abschnitt 1), bevor ROADMAP und STATE die Phase abhaken.

(2) Requirement-Wortlaut CONT-05 und CONT-06 nach `ENTSCHEID wortlaut-cont-05` und `ENTSCHEID wortlaut-cont-06` mit dem in 36-08 gemessenen Status in REQUIREMENTS.md eintragen (Hauptsitzung). Stand: raw/36-freigaben.txt:4 `ENTSCHEID wortlaut-cont-06 antwort=vorschlag status=404`, :5 `ENTSCHEID wortlaut-cont-05 antwort=vorschlag` (ohne Anzahl der Felder); 36-08 misst 404 für das nur lesend geteilte Buch, das System-Buch und den Pfad eines anderen Kontos (raw/36-08-live34-08b.txt:47-57, :71-73; raw/36-08-live35-08.txt gleich).

(3) Für Phase 39: Livetest-Aufrufe (`tests/integration/test_contacts_create_live.py`, Aufrufe in 36-07-SUMMARY), Rohprotokolle (raw/36-08-live34-08b.txt, raw/36-08-live35-08.txt, raw/36-08-canary34b.txt, raw/36-08-canary35.txt, raw/36-08-acc34.txt, raw/36-08-acc35.txt, erster Lauf raw/36-08-nc34-*.txt), Budget-Zahlen (33 Werkzeuge 23876 Bytes, 28 Werkzeuge 19549 Bytes, contacts_create 937 Bytes, BUDGET_BYTES 26000 unverändert), CHANGELOG-Zeilen (`[Unreleased]` in CHANGELOG.md, CHANGELOG.de.md, CHANGELOG.fr.md, Commit 762317ce), Zielregel (contacts.py:353-402 nach `ENTSCHEID q-36-01 antwort=b selbst_geteilt=nur-nennung`). Dazu aus 36-08: Aufgabenliste des NC34-Testkontos vor dem Volltest bereinigen.

(4) Branch plan/v1.9-0100 ist lokal, nichts gepusht (`git rev-parse --abbrev-ref @{u}`: no upstream configured).

(5) Weg nach `main`: 36-10 bringt den Branch auf `main`, je Schritt mit eigener Owner-Freigabe als FREIGABE-Zeile (Weg A: Push des Branches, PR, CI grün, Fast-Forward von origin/main und lokalem main; Weg B: nur lokaler Fast-Forward von main, Push zusammen mit Phase 39), damit 39-01 `code_auf_main=ja` findet und 36-SECURITY.md samt Audit Trail im Hauptrepo liest.

## Belege der neuen Doku-Aussagen (docs/threat-model.md an bc483423)

| Aussage | Beleg |
|---------|-------|
| contacts_create fügt eine neue Karte an, kein Weg zum Ändern oder Entfernen | contacts.py:5-8, :175-228; carddav.py:23-27 |
| genau ein Schreibvorgang, der PUT von put_new_card mit `If-None-Match: *` | carddav.py:608-629; Gegenprobe G2 (AST: einziges `put` @624) |
| Name aus frischer UUID, gleich der UID | contacts.py:202-203 |
| 412 statt Ersetzen; 412 und belegte UID als Konflikt, kein zweiter Versuch | carddav.py:679-688, :616-622; tests/unit/test_contacts_create.py:897; live raw/36-08-live34-08b.txt:35-41 |
| Steuerzeichen (TAB, CR, LF), U+007F, C1, U+2028, U+2029, Surrogat abgelehnt, nicht bereinigt | carddav.py:299-315, :363-367; contacts.py:266-271 |
| vobject maskiert und faltet, kein zweites Property, keine zweite Karte | carddav.py:331-335, :347-360; Gegenprobe G3 |
| Tests lesen die Karte mit eigenem Zeilenleser | tests/unit/test_carddav_vcard_builder.py:192-223 |
| Halter T-36-01 (löst T-01-57 ab) | tests/unit/test_carddav_client.py:481; tests/contract/test_no_destructive_calls.py:508, :1062; carddav.py:29-35 |
| Audit: höchstens Parametername `addressbook`, Inhalt auf der Sperrliste | audit/allowlist.py:22-35, :59; live raw/36-08-live34-08b.txt:83-85 |
| Zielregel ohne `addressbook` (contacts, sonst genau ein privates eigenes Buch, sonst Fehler mit Liste) | contacts.py:390-402, :432-464 |
| geteilte und selbst geteilte Bücher nur bei Nennung | contacts.py:368-388, :390-399 |
| generierte und nicht beschreibbare genannte Bücher vor jedem Schreiben abgelehnt | contacts.py:345-349, :370-387 |
| geteiltes Buch in Antworten ohne Eigentümer, nie mit URI | contacts.py:473-503, :523-527; live raw/36-08-live34-08b.txt:87 |
| contacts_search nennt den Eigentümer, Rückfall auf die URI, seit dem ersten Release | contacts.py:86-99, :138; carddav.py:268-269; 05361569 (milestone-v1.0); Gegenprobe G1 (gleich wie B) |
| kein Kontoparameter | reg_contacts.py:36-63 |
| URL aus der Konto-Id, jedes Segment als ein Segment geprüft | carddav.py:115-123, :126-148, :602-605 |
| genanntes Buch nur in der Liste des eigenen Kontos gesucht | contacts.py:198-199, :405-429 |
| gemessen auf 34.0.3 und 35.0.0: PUT in nur lesend geteiltes Buch, System-Buch, fremden Pfad -> 404, keine Karte | raw/36-08-live34-08b.txt:47-57, :71-73; raw/36-08-live35-08.txt:47-57, :71-73 |
| Residual 2: neue Kontakte erreichen ein geteiltes Buch nur bei Nennung | contacts.py:368-399 |

## Abweichungen

- **[Regel 11 / Auftrag] threats_open 1 statt 0:** T-36-F-02 ist ein Owner-Entscheid und wurde nicht selbst akzeptiert; der Plan stoppt am Checkpoint. Die Muss-Wahrheit "threats_open: 0" ist damit noch nicht erfüllt.
- **Einträge aus der Ausführung (T-36-F-01 bis T-36-F-03)** zusätzlich zu den Plan-Registern, nach dem Muster T-35-PF-xx in 35-SECURITY.md.
- **Arbeitsbaum:** README.md, README.de.md, README.fr.md und tests/unit/test_live_requirement.py stehen in `git status` als geändert, `git diff` zeigt keinen Inhalt (nur Zeilenende-Status). Nicht angefasst, nicht gestaged.
- STATE.md, ROADMAP.md, REQUIREMENTS.md nicht angefasst (36-RULES.md Abschnitt 4); Phase-28-Rohdateien nicht angefasst.

## Self-Check: PASSED

- docs/threat-model.md, 36-SECURITY.md, 36-09-SUMMARY.md vorhanden
- Commits bc483423 und 6e990878 im Log
- Plan-Verify Task 1 und Task 2 grün; Task 3 Verify absichtlich noch rot (threats_open 1, keine ENTSCHEID-Zeile abschluss/threat-)

## Nachtrag 2026-11-27: Owner-Entscheid und Gap-Fix T-36-F-02

- Owner "Ja" zu (a): `ENTSCHEID threat-T-36-F-02 antwort=gap` mit Ausnahme vom Lese-Pin in 36-RULES.md Abschnitt 4 (Commit b80082d0, vom Koordinator eingetragen).
- RED 06c1aba4: tests/unit/test_contacts_search_shared_names.py (11 Fälle), vorher 5 rot aus dem erwarteten Grund (Eigentümer in Treffern, URI ohne Anzeigenamen, Eigentümer in `degraded`, URI in der Meldung bei Ausfall aller Bücher, fehlende gemeinsame Hilfsfunktion).
- GREEN 9f725756: `carddav.public_name` als gemeinsame Hilfsfunktion (die Logik zog aus tools/contacts.py um, keine Kopie), `AddressBookRef.label` für Treffer und `degraded` in contacts_search, `query_contacts` nennt in Fehlern den Namen statt der URI; contacts_create unverändert im Verhalten.
- Gates vor GREEN (im Vordergrund, allein): pytest 8865 passed, 35 skipped; Budget 23876 Bytes bei 33 Werkzeugen (26000), Standard 19549 bei 28; ruff check grün, ruff format nach Formatierung der neuen Testdatei grün (429 Dateien); pyright 0; vulture grün; Strichprüfung mit Positivkontrolle 0 Treffer.
- Gegenprobe R9: Kopie von src mit `label` auf den rohen Anzeigenamen zurückgedreht: 4 failed, 7 passed; Original unverändert.
- docs/threat-model.md: der Absatz zu contacts_search sagt jetzt das neue Verhalten (CRLF erhalten). 36-SECURITY.md: T-36-F-02 CLOSED, 50 von 50 CLOSED, `threats_open: 0`, `status: verified`, Prüfspur ergänzt.
- Offen: Livebeleg von contacts_search mit geteiltem Buch durch die Hauptsitzung (Docker); danach 36-10 mit Halt an den Freigaben.
- Der Abschnitt "Offener Checkpoint (Task 3)" oben ist damit erledigt; die Übergabepunkte (1) bis (5) gelten unverändert.

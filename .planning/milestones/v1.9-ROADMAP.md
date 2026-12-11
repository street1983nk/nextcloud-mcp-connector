# Roadmap: MCP Connector für Nextcloud

## Milestones

- **v1.0 MVP im Store**: Phasen 1-5 (shipped 2026-08-20, Release 0.1.2 live im Nextcloud App Store)
- **v1.1 Verwaltungs-Clients und Härtungs-Reste**: Phase 6 (shipped 2026-08-20; Phase 7 deferred, extern getaktet)
- **v1.2 Kuratierte Breite**: Phasen 8-11 (shipped 2026-08-25, Release 0.1.8 live im Store; Talk, Tables und Mail dazu, ohne das Sicherheitsversprechen oder die Schlankheit aufzugeben)
- **v1.3 Pflege und 0.1.9**: Phasen 12-13 (shipped 2026-08-26, Release 0.1.9 live im Store; Konsistenz- und Härtungs-Schulden abgeräumt, CIMD live nachgemessen, Enterprise-Fake-Door)
- **v1.4 Pflege und 0.1.10**: Phasen 14-15 (shipped 2026-08-28, Release 0.1.10 live im Store; gekürzter Enterprise-Text und Kontaktwechsel zu admin@infranode.dev, Doku-Reste aus v1.3 abgeräumt)
- **v1.5 Vorlauf openDesk**: Phasen 16-19 (shipped 2026-08-31, Abschluss nachgetragen 2026-09-18; Release 0.1.11, openDesk-Spike, Audit-Log als erster Enterprise-Baustein)
- **v1.6 F13 Token Exchange Identity Mapper**: Phasen 20-24 (shipped 2026-09-26; ein zweiter, ab Werk ausgeschalteter Prüfpfad nimmt ein nach RFC 8693 getauschtes Keycloak-Token an und handelt unter dem gemappten Nextcloud-Konto; die vier F13-Entscheidungen bleiben extern getaktet)
- **v1.7 Ausschluss-Tag kein-ki**: Phasen 25-29 (shipped 2026-10-01; eine Datei oder ein Ordner mit dem System-Tag `kein-ki` erscheint in keiner Tool-Antwort mehr, fail-closed, ein REPORT je Antwort; noch nicht released, reist mit 0.4.0)
- **v1.8 Tasks-Bundle und Ordner anlegen**: Phasen 30-34 (shipped 2026-11-14, Release 0.8.0 live im Store; Ordner anlegen nach Issue #44, Aufgaben suchen, lesen, anlegen, abhaken, ändern und verschieben nach Issue #32, kein Löschen; nebenläufig 0.7.0 bis 0.7.3)
- **v1.9 Forms und Kontakte anlegen**: Phasen 36-39 (gestartet 2026-11-27, Ziel Release 0.10.0; Kontakt anlegen nach Issue #62, Forms lesen und anlegen nach Issue #61 aus dem PR von Excauboi, Kandidat PR #54; dazwischen Einzelphase 35 mit 0.9.0 und Quick-Release 0.9.1)

## Phases

<details>
<summary>v1.0 MVP im Store (Phasen 1-5), SHIPPED 2026-08-20</summary>

- [x] Phase 1: Server-Kern (14/14 Pläne), completed 2026-08-14
- [x] Phase 2: ExApp-Shell (7/7 Pläne), completed 2026-08-15
- [x] Phase 3: OAuth 2.1 (9/9 Pläne), completed 2026-08-16
- [x] Phase 4: Per-User-Verwaltung und prepare_context (4/4 Pläne), completed 2026-08-17
- [x] Phase 5: Hardening und Store-Einreichung (16/16 Pläne inkl. Gap-Closure), completed 2026-08-20

Volle Phasendetails: [milestones/v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md)
Audit: [milestones/v1.0-MILESTONE-AUDIT.md](milestones/v1.0-MILESTONE-AUDIT.md) (passed, 27/27 Requirements)

</details>

<details>
<summary>v1.1 Verwaltungs-Clients und Härtungs-Reste (Phase 6), SHIPPED 2026-08-20</summary>

- [x] Phase 6: Härtung, Eigennachweise und Conference-Reife (11/11 Pläne inkl. Gap-Closure), completed 2026-08-20
- [ ] Phase 7: Verwaltungs-Clients live verprobt, DEFERRED per Owner-Entscheid 2026-08-20 (extern getaktet: it@M-Antwort, Owner-Kontakte; CLIENT-01..03 als Future Requirements vorgemerkt, Protokoll in docs/client-setup.md bleibt einlösbar)

Volle Phasendetails: [milestones/v1.1-ROADMAP.md](milestones/v1.1-ROADMAP.md)
Audit: [milestones/v1.1-MILESTONE-AUDIT.md](milestones/v1.1-MILESTONE-AUDIT.md) (passed, 7/7 Requirements)

</details>

<details>
<summary>v1.2 Kuratierte Breite (Phasen 8-11), SHIPPED 2026-08-25</summary>

- [x] Phase 8: Erreichbarkeits-Spike und Tables (5/5 Pläne), completed 2026-08-21
- [x] Phase 9: Talk (5/5 Pläne), completed 2026-08-21
- [x] Phase 10: Mail strikt lesend und die Trifecta-Grenze (8/8 Pläne), completed 2026-08-24
- [x] Phase 11: Bündelung, Budget und Release 0.1.8 (10/10 Pläne; der Phasentitel "0.1.6" war überholt), completed 2026-08-25

Volle Phasendetails: [milestones/v1.2-ROADMAP.md](milestones/v1.2-ROADMAP.md)
Audit: [milestones/v1.2-MILESTONE-AUDIT.md](milestones/v1.2-MILESTONE-AUDIT.md) (passed, 17/17 Requirements)

</details>

<details>
<summary>v1.3 Pflege und 0.1.9 (Phasen 12-13), SHIPPED 2026-08-26</summary>

- [x] Phase 12: Konsistenz und Härtungs-Nachzieher (4/4 Pläne), completed 2026-08-25
- [x] Phase 13: CIMD-Nachmessung und Release 0.1.9 (6/6 Pläne, davon 2 mit Owner-Gate), completed 2026-08-25

Volle Phasendetails: [milestones/v1.3-ROADMAP.md](milestones/v1.3-ROADMAP.md)
Audit: [milestones/v1.3-MILESTONE-AUDIT.md](milestones/v1.3-MILESTONE-AUDIT.md) (passed, 6/6 Requirements)

</details>

<details>
<summary>v1.4 Pflege und 0.1.10 (Phasen 14-15), SHIPPED 2026-08-28</summary>

- [x] Phase 14: Doku-Reste und Gate-Entscheid (2/2 Pläne), completed 2026-08-27
- [x] Phase 15: Release 0.1.10 (4/4 Pläne, davon 2 mit Owner-Gate), completed 2026-08-28

Volle Phasendetails: [milestones/v1.4-ROADMAP.md](milestones/v1.4-ROADMAP.md)
Audit: [milestones/v1.4-MILESTONE-AUDIT.md](milestones/v1.4-MILESTONE-AUDIT.md) (passed, 4/4 Requirements)

</details>

<details>
<summary>v1.5 Vorlauf openDesk (Phasen 16-19), SHIPPED 2026-08-31 (Abschluss nachgetragen 2026-09-18)</summary>

- [x] Phase 16: Release 0.1.11 (4/4 Pläne), completed 2026-08-28
- [x] Phase 17: openDesk-Spike (9/9 Pläne), completed 2026-08-29
- [x] Phase 18: Audit-Log Kern (10/10 Pläne), completed 2026-08-29
- [x] Phase 19: Audit-Log Bedienung und Textnachzug (9/9 Pläne), completed 2026-08-31

Volle Phasendetails: [milestones/v1.5-ROADMAP.md](milestones/v1.5-ROADMAP.md)
Kein Milestone-Audit: `/gsd:complete-milestone` lief erst am 2026-09-18 nach, das Audit wurde nicht nachgefahren (siehe MILESTONES.md).

</details>

<details>
<summary>v1.6 F13 Token Exchange Identity Mapper (Phasen 20-24), SHIPPED 2026-09-26</summary>

- [x] Phase 20: JWKS-Schicht und PyJWT-Stand (2/2 Pläne), completed 2026-09-19
- [x] Phase 21: Exchange-Verifier (2/2 Pläne), completed 2026-09-19
- [x] Phase 22: Konfiguration, Kette und Drosselung (3/3 Pläne), completed 2026-09-19
- [x] Phase 23: Konto-Mapping und Credential-Wege (6/6 Pläne), completed 2026-09-23
- [x] Phase 24: Audit-Anschluss und Nachweis (9/9 Pläne), completed 2026-09-24, secure-phase 2026-09-26 (38/38)

Volle Phasendetails: [milestones/v1.6-ROADMAP.md](milestones/v1.6-ROADMAP.md)
Kein Milestone-Audit (wie v1.5): Aussagen aus den fünf Phase-Verifikationen, dem Phase-24-Review und der secure-phase 24; siehe MILESTONES.md.

</details>

<details>
<summary>v1.7 Ausschluss-Tag kein-ki (Phasen 25-29), SHIPPED 2026-10-01</summary>

- [x] Phase 25: Mess-Spike Tag-Abfrage (5/5 Pläne), completed 2026-09-27
- [x] Phase 26: Guard-Kern (2/2 Pläne), completed 2026-09-27
- [x] Phase 27: Familien-Anschluss und Sandbox-Parität (10/10 Pläne inkl. zwei Lückenplänen), completed 2026-09-28, SBX-01 per CI 2026-10-01
- [x] Phase 28: Gates und Beweise (12/12 Pläne), gebaut 2026-09-28, completed 2026-10-01
- [x] Phase 29: Prüfkommando und Doku (9/9 Pläne), completed 2026-10-01

Volle Phasendetails: [milestones/v1.7-ROADMAP.md](milestones/v1.7-ROADMAP.md)
Phasenordner bleiben unter .planning/phases/ (Doku und Tests verlinken die Befunde dorthin).
Kein Milestone-Audit (wie v1.5 und v1.6): Aussagen aus den fünf Phase-Verifikationen (alle passed), den Code-Reviews und den fünf secure-phase-Läufen (alle threats_open 0); siehe MILESTONES.md.

</details>

<details>
<summary>v1.8 Tasks-Bundle und Ordner anlegen (Phasen 30-34), SHIPPED 2026-11-14</summary>

- [x] Phase 30: Mess-Spike Aufgaben und Ordner (5/5 Pläne), completed 2026-11-12
- [x] Phase 31: Ordner anlegen (9/9 Pläne inkl. drei Zusatzplänen), completed 2026-11-13
- [x] Phase 32: Tasks-Bundle suchen, lesen, anlegen (12/12 Pläne inkl. zwei Lückenplänen), completed 2026-11-13
- [x] Phase 33: Aufgaben ändern (13/13 Pläne inkl. Zusatzplan 33-11), completed 2026-11-14
- [x] Phase 34: Doku, Store, Release 0.8.0 (11/11 Pläne), completed 2026-11-14, Release 0.8.0 im Store

Volle Phasendetails: [milestones/v1.8-ROADMAP.md](milestones/v1.8-ROADMAP.md)
Requirements: [milestones/v1.8-REQUIREMENTS.md](milestones/v1.8-REQUIREMENTS.md) (33/33 erledigt, TMOD-07 seit 2026-11-12 Out of Scope)
Phasenordner bleiben unter .planning/phases/ (Doku, Tests und Skripte verlinken Befunde und Rohprotokolle dorthin).
Kein Milestone-Audit (wie v1.5 bis v1.7): Aussagen aus den Phase-Verifikationen 31 bis 33 (passed) und 34 (48/48 must-haves, human_needed nur für eine Runbook-Zeile), dem Messbericht der Phase 30 und den CI-Läufen; siehe MILESTONES.md.

</details>

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Server-Kern | v1.0 | 14/14 | Complete | 2026-08-14 |
| 2. ExApp-Shell | v1.0 | 7/7 | Complete | 2026-08-15 |
| 3. OAuth 2.1 | v1.0 | 9/9 | Complete | 2026-08-16 |
| 4. Per-User-Verwaltung und prepare_context | v1.0 | 4/4 | Complete | 2026-08-17 |
| 5. Hardening und Store-Einreichung | v1.0 | 16/16 | Complete | 2026-08-20 |
| 6. Härtung, Eigennachweise und Conference-Reife | v1.1 | 11/11 | Complete | 2026-08-20 |
| 7. Verwaltungs-Clients live verprobt | v1.1 | 0/0 | Deferred (extern getaktet) | - |
| 8. Erreichbarkeits-Spike und Tables | v1.2 | 5/5 | Complete | 2026-08-21 |
| 9. Talk | v1.2 | 5/5 | Complete | 2026-08-21 |
| 10. Mail strikt lesend und die Trifecta-Grenze | v1.2 | 8/8 | Complete | 2026-08-24 |
| 11. Bündelung, Budget und Release 0.1.8 | v1.2 | 10/10 | Complete | 2026-08-25 |
| 12. Konsistenz und Härtungs-Nachzieher | v1.3 | 4/4 | Complete | 2026-08-25 |
| 13. CIMD-Nachmessung und Release 0.1.9 | v1.3 | 6/6 | Complete | 2026-08-25 |
| 14. Doku-Reste und Gate-Entscheid | v1.4 | 2/2 | Complete | 2026-08-27 |
| 15. Release 0.1.10 | v1.4 | 4/4 | Complete | 2026-08-28 |
| 16. Release 0.1.11 | v1.5 | 4/4 | Complete | 2026-08-28 |
| 17. openDesk-Spike | v1.5 | 9/9 | Complete | 2026-08-29 |
| 18. Audit-Log Kern | v1.5 | 10/10 | Complete | 2026-08-29 |
| 19. Audit-Log Bedienung und Textnachzug | v1.5 | 9/9 | Complete | 2026-08-31 |
| 20. JWKS-Schicht und PyJWT-Stand | v1.6 | 2/2 | Complete   | 2026-09-19 |
| 21. Exchange-Verifier | v1.6 | 2/2 | Complete   | 2026-09-19 |
| 22. Konfiguration, Kette und Drosselung | v1.6 | 3/3 | Complete   | 2026-09-19 |
| 23. Konto-Mapping und Credential-Wege | v1.6 | 6/6 | Complete | 2026-09-23 |
| 24. Audit-Anschluss und Nachweis | v1.6 | 9/9 | Complete    | 2026-09-24 |
| 25. Mess-Spike Tag-Abfrage | v1.7 | 5/5 | Complete    | 2026-09-27 |
| 26. Guard-Kern | v1.7 | 2/2 | Complete    | 2026-09-27 |
| 27. Familien-Anschluss und Sandbox-Parität | v1.7 | 10/10 | Complete    | 2026-09-28 |
| 28. Gates und Beweise | v1.7 | 12/12 | Complete    | 2026-10-01 |
| 29. Prüfkommando und Doku | v1.7 | 9/9 | Complete    | 2026-10-01 |
| 30. Mess-Spike Aufgaben und Ordner | v1.8 | 5/5 | Complete    | 2026-11-12 |
| 31. Ordner anlegen | v1.8 | 9/9 | Complete    | 2026-11-13 |
| 32. Tasks-Bundle suchen, lesen, anlegen | v1.8 | 12/12 | Complete    | 2026-11-13 |
| 33. Aufgaben ändern | v1.8 | 13/13 | Complete    | 2026-11-14 |
| 34. Doku, Store, Release 0.8.0 | v1.8 | 11/11 | Complete    | 2026-11-14 |
| 35. Release 0.9.0 Profile Fields | Einzelphase | 10/10 | Complete    | 2026-11-21 |
| 36. Kontakt anlegen | v1.9 | 10/10 | Complete (secure-phase durch: 36-SECURITY.md `status: closed`, `threats_open: 0`) | 2026-11-27 |
| 36.1 Geteilte Kalender und Listen ohne Eigentümer | v1.9 | 13/13 | Complete (8 geplant, 5 aus Befunden der Ausführung nachgezogen; unabhängige secure-phase am 09.12.2026 gelaufen: `status: verified`, `threats_open: 0`, 61 Registerzeilen alle geschlossen; auf `main` seit PR #70) | 2026-11-28 |
| 37. Forms aus PR #61 | v1.9 | 10/12 | Complete (Teil A geprüft und geschlossen, 37-07 und 37-08 gefahren, 37-08 zweimal: `option-b` im Prozess und `option-a` über die installierte Kette; 37-06 und 37-09 gegenstandslos; secure-phase 09.12.2026, `threats_open: 0`, FORM-07 vollständig belegt) | 2026-12-09 |
| 38. Anhang-Ersatz aus PR #54 | v1.9 | 0/7 | Zurückgestellt (Q-38-01 option-c, 10.12.2026: PR #54 nicht in 0.10.0, Kandidat 0.10.1) | - |
| 39. Doku, Store, Release 0.10.0 | v1.9 | 0/12 | Planned (Tor 39-01 wartet auf 36 bis 38) | - |

## v1.9 Forms und Kontakte anlegen (Phasen 36-39)

Requirements: [REQUIREMENTS.md](REQUIREMENTS.md) (24, alle zugeordnet; SHARE-01 bis SHARE-03 seit 27.11.2026 für die eingefügte Phase 36.1). Reihenfolge: 36 und 38 sind sofort baubar und voneinander unabhängig; 37 beginnt mit der eigenen Referenzmessung (FORM-01) und wartet für den Rest auf den PR von Excauboi; 39 setzt 36, 37 und, falls bestätigt, 38 voraus. Jede Phase ist abtrennbar: fehlt der Forms-PR zum vom Owner gesetzten Stichtag, entscheidet der Owner, ob 0.10.0 ohne Forms geht (offene Frage 4 in REQUIREMENTS.md).

- [x] Phase 36: Kontakt anlegen (`contacts_create`, Issue #62, wir), completed 2026-11-27, lokal auf main (ef89aef2), Push mit Phase 39
- [x] Phase 36.1: Geteilte Kalender und Aufgabenlisten ohne Eigentümer (eingefügt, Owner 27.11.2026), completed 2026-11-28, auf `main` mit PR #70 (`20a4b356`, 06.12.2026)
- [x] Phase 37: Forms aus PR #61 (Referenzmessung, Review, Aufnahme), completed 2026-12-09, auf `main` mit PR #77 (22 Commits, gemergt 09.12.2026)
- [ ] Phase 38: Anhang-Ersatz aus PR #54 (ZURÜCKGESTELLT 10.12.2026, Q-38-01 option-c: kein Rebase, Befunde ungeklärt; Kandidat 0.10.1)
- [x] Phase 39: Doku, Budget, Store, Release 0.10.0, completed 2026-12-11: 0.10.0 im Store (Tag v0.10.0 auf fd75afa2, Submit HTTP 201 Lauf 48723113975, alle fuenf Nachweise zu, Nachtrag auf main 2c0c5fb6)

### Phase 36: Kontakt anlegen

**Goal:** Ein Assistent legt mit `contacts_create` einen neuen Kontakt an, ohne je eine vorhandene Karte zu überschreiben, ohne still in ein geteiltes oder generiertes Adressbuch zu schreiben und ohne dass Eingaben die vCard aufbrechen.
**Requirements:** CONT-01, CONT-02, CONT-03, CONT-04, CONT-05, CONT-06
**Depends on:** Phase 35 (Stand 0.9.1, Konto-Id in DAV-Pfaden)
**Success Criteria:**
1. `contacts_create` legt live auf Nextcloud 34 und 35 unter Impersonation eine neue Karte an, die `contacts_search` danach findet; das Werkzeug misst unter 1400 Bytes.
2. Ein zweiter `PUT` auf dieselbe Adresse wird mit 412 abgelehnt, ohne Überschreiben; System-Adressbuch und geteiltes Buch ohne Schreibrecht werden abgelehnt (live belegt).
3. Eingeschleuste Zeilenumbrüche, Trenner und Steuerzeichen erzeugen keine zusätzliche vCard-Eigenschaft (Negativtests mit unabhängigem Parser als Gegenprobe).
4. Destruktiv-Gate auf 8 `PUT`-Aufrufstellen umgestellt, Grep-Halter T-01-57 bewusst ersetzt, Audit ohne Kontaktinhalt; alle Gates grün.

**Plans:** 10 plans, 10 Wellen seriell (36-RULES.md; geprüft vom Plan-Checker, Revision a11e42d7)
- [x] 36-01 Worktree `contacts-0100`, Ausgangszahlen, bewegliche Gates, Messprogramm `scripts/contacts_measure.py`
- [x] 36-02 Kurze Livemessung NC34 und NC35, Owner-Checkpoint Q-36-01, Q-36-02, Wortlaut CONT-05/CONT-06
- [x] 36-03 TDD vCard-Bauer (4.0) mit Steuerzeichen-Ablehnung, unabhängiger Gegenparser, Schreibziel-Discovery
- [x] 36-04 `put_new_card` mit `If-None-Match: *`, AST-Nadel statt Grep-Halter T-01-57, `EXPECTED_PUT_CALLS` 8
- [x] 36-05 `tools/contacts.create`: Deckel, Zielwahl nach Owner-Entscheid, Rücklesen
- [x] 36-06 Registrierung, Audit, Budget-Messzeile, Oberflächen-Gates, READMEs, CHANGELOG [Unreleased] EN/DE/FR
- [x] 36-07 Livetest, Kanarie, Abnahmeskript, CI-Schritte
- [x] 36-08 Livevalidierung NC34, dann NC35 unter Impersonation und App-Passwort
- [x] 36-09 Threat Model, 36-SECURITY.md, Übergabe secure-phase
- [x] 36-10 Weg nach main (Owner wählt Push mit PR oder lokalen Fast-Forward, je Schritt Freigabe)

### Phase 36.1: Geteilte Kalender und Aufgabenlisten ohne Eigentümer (INSERTED)

**Goal:** Kein Kalender- oder Aufgabenwerkzeug nennt einen fremd geteilten Kalender oder eine fremd geteilte Aufgabenliste mit Eigentümer, Konto-Id oder `_shared_by_`-URI; dieselbe Regel und Hilfsfunktion wie bei den Kontakten.
**Requirements:** SHARE-01, SHARE-02, SHARE-03
**Depends on:** Phase 36 (Fixes T-36-F-04/05/06 grün committet)
**Success Criteria:**
1. Unit-Tests mit geteilten Kalendern und Listen (inklusive der Fehl-Beispiele unpaariger Klammern und Backslash-URIs) sind grün; keine Ausgabe enthält Konto-Id oder `_shared_by_`.
2. Eine gemeinsame Hilfsfunktion trägt die Namensregel für Kontakte, Kalender und Aufgaben.
3. Livebeleg auf NC34 und NC35 (Hauptsitzung) und unabhängige secure-phase 36.1 mit `threats_open: 0`.

**Plans:** 13 plans (8 geplant in 7 Wellen, 36.1-RULES.md, Plan-Checker passed d23e7675; 5 während der Ausführung aus eigenen Befunden nachgezogen)
- [x] 36.1-01 Eingangstor, Inventur aller Ausgabewege, Owner-Fragen q-361-01..03, zustand-361
- [x] 36.1-02 TDD gemeinsame Hilfsfunktion `nextcloud/clients/shared_names.py`, Kontakte delegieren
- [x] 36.1-03 TDD Kalenderwerkzeuge (caldav, calendar, ids)
- [x] 36.1-04 TDD Aufgaben über die Hilfsfunktion, D-32-14 bleibt
- [x] 36.1-05 TDD fetch, search, unified_search, prepare_context; drei Familien, eine Regel
- [x] 36.1-06 Livetestcode Kalender und Aufgaben, volle Gates
- [x] 36.1-07 Livelauf NC34, dann NC35 durch die Hauptsitzung, Auswertung
- [x] 36.1-08 CHANGELOG EN/DE/FR, threat-model.md, 36.1-SECURITY.md, Übergabe an die unabhängige secure-phase
- [x] 36.1-09 Meldungen zum Parameter `calendar=` in `calendar_list_events` und `calendar_create_event` (nachgezogen)
- [x] 36.1-10 Eine Echo-Regel für `ids`, `tasks` und `contacts`, auch für kodierte Marken (nachgezogen)
- [x] 36.1-11 Meldungen aller Werkzeuge, die einen Wert des Aufrufers zitieren (nachgezogen)
- [x] 36.1-12 Wegwerf-Eigentümer der gemessenen Aufgabenlisten, Livelauf nach 36.1-10 und 36.1-11 (nachgezogen)
- [x] 36.1-13 Messquelle des Kontingent-Tests, Rückbau der Livetest-Module, Maskierung von Geheimnissen in pytest-Berichten (nachgezogen)

**Stand 09.12.2026 (Nachzug der Buchführung).** Die Phase war seit dem 28.11.2026 inhaltlich fertig und liegt mit PR #70 auf `main`, die ROADMAP führte sie aber weiter als `0/8 Planned`. Nachgeprüft statt übernommen: alle 13 Pläne haben eine SUMMARY, die gemeinsame Hilfsfunktion ist `src/mcp_connector/nextcloud/clients/shared_names.py` und wird von `caldav`, `carddav`, `tasks` und `contacts` benutzt, der Livelauf auf NC 34 und NC 35 steht in 36.1-07 und 36.1-12, und der Sicherheitsvertrag ist geschlossen. **Berichtigung 09.12.2026:** dass die unabhängige secure-phase gelaufen sei, stand hier zuerst allein auf dem Frontmatter; die Prüfspur enthielt keinen solchen Eintrag und zwei Registerzeilen sagten noch `OPEN`. Der Lauf ist am 09.12.2026 nachgeholt, beide Einträge sind am Code mit eigener Probe geprüft, `status` steht auf `verified`. Damit sind die drei Erfolgskriterien erfüllt. **Nicht erfüllt und bewusst offen:** `test_content_hit_fidelity` wird auf beiden Instanzen übersprungen, weil der Suchprovider der Findling-App fehlt; das ist **BL-02** im Backlog und kein Kriterium dieser Phase.

### Phase 37: Forms aus PR #61

**Goal:** `forms_browse` und `forms_create` aus dem PR von Excauboi sind aufgenommen, nachdem eine eigene Referenzmessung belegt, dass Antworten genau mit den Rechten der Ergebnisseite von Forms sichtbar sind und kein Aufruf eine Freigabe oder einen öffentlichen Link erzeugt.
**Requirements:** FORM-01, FORM-02, FORM-03, FORM-04, FORM-05, FORM-06, FORM-07
**Depends on:** Phase 35; für FORM-02 bis FORM-07 der PR von Excauboi (Stand 27.11.2026: nicht eröffnet, angekündigt "on top of 0.9.1 ... against 0.10.0")
**Success Criteria:**
1. Referenzmessung FORM-01 liegt vor dem Review als Rohprotokoll vor (Rechtematrix sechs Rollen laut 37-RESEARCH.md, Routen, Verhalten ohne Forms-App).
2. Live-Vergleich: jedes Konto sieht über `forms_browse` genau die Antworten, die ihm die Ergebnisseite von Forms zeigt, auch in den Negativfällen.
3. Nadel mit Gegenprobe: kein Aufruf der Share-Route, kein Veröffentlichungsfeld, kein ändernder oder löschender Aufruf auf bestehende Formulare.
4. Review-Befunde als Entwurf beim Owner; Merge nur nach Antwort des Beitragenden und Owner-Freigabe; Integrationstests mit Forms grün.

Hinweis: Die Recherche (37-RESEARCH.md) ergab sechs statt fünf Rollen (Einreichende ohne Ergebnisrecht sehen ihre eigene Antwort) und dass `forms_create` `PATCH` braucht (erster PATCH im Projekt, Positivliste `title`, `description`, `isRequired`, Owner-Frage Q-37-04). Wird das Budget-Gate mit dem PR rot, verankert 37-10 das Budget vor dem Merge (Owner-Freigabe `budget-e1`).

**Plans:** 12 plans, 12 Wellen seriell (37-RULES.md; geprüft vom Plan-Checker, Revision 2b218cc2)
- [x] 37-01 Teil A: Worktree `forms-37`, Owner-Fragen Q-37-01 bis Q-37-04, Freigaben der Messung
- [x] 37-02 Teil A: Messprogramm `scripts/forms_measure.py` mit Unit-Tests
- [x] 37-03 Teil A: Livemessung NC34 (Forms 5.3.8, dann 5.4.4), sechs Rollen, Ergebnisseite per Playwright
- [x] 37-04 Teil A: Livemessung NC35 (Forms 5.4.4), Basis ohne Forms
- [x] 37-05 Teil A: Referenzmatrix FORM-01, Review-Checkliste A bis G, 37-SECURITY.md partial
- [ ] 37-06 Teil B: PR-Gate (nur lesend), Abgleich mit dem echten PR, Lese-Worktree, Gates und Budget → **gegenstandslos**, es sollte den Stichtag an einem offenen PR prüfen; #65 war am 02.12.2026 gemergt
- [x] 37-07 Teil B: statisches Review mit eigenen Proben, an den PR-Head gebunden
- [x] 37-08 Teil B: Live-Rechtevergleich NC34 und NC35 gegen FORM-01
- [ ] 37-09 Teil B: Befund-Entwurf DE und Kommentar-Entwurf EN (Owner postet), Antwort des Beitragenden → **gegenstandslos**, kein offener PR; die Befunde stehen in den SUMMARYs von 37-07 und 37-08, keiner ist ein Muss-Befund
- [x] 37-10 Teil B: Budget am Merge-Stand, gegebenenfalls Neuverankerung nach E1 (Freigabe)
- [x] 37-11 Teil B: Vorprüfung, Merge nur mit Freigabe, Nachprüfung auf main
- [x] 37-12 Teil B: Threat Model, 37-SECURITY.md, Übergabe secure-phase (`status: partial` statt `verified`, weil Teil B nicht als Planlauf gefahren ist; `threats_open: 0`)

**Stand 09.12.2026 (Abschluss).** Die Phase ist inhaltlich durch. Teil A ist vollständig gefahren und mit der Referenzmatrix FORM-01 belegt; eine einzige Tabelle gilt für NC 34 mit Forms 5.3.8, NC 34 mit 5.4.5 und NC 35 mit 5.4.5. Der Live-Vergleich 37-08 ist **144 von 144 Zellen gleich**, Parität 72 von 72, `MEHR_SICHT` 0, kein Sicherheitsbefund. Erfolgskriterium 4 ist **anders erfüllt als geplant**: der Owner hat PR #65 am 02.12.2026 selbst geprüft, gehärtet und gemergt, ein Befund-Entwurf an den Beitragenden war danach gegenstandslos; dass Review und Merge in einer Hand lagen, steht als akzeptiertes Risiko AR-37-02 im Sicherheitsvertrag. **Nachtrag 09.12.2026, Runde 2 mit `option-a`:** die installierte ExApp-Kette ist jetzt gemessen, auf NC 34 und NC 35, **72 von 72 Zellen gleich** und beide Instanzen zeichengleich; **FORM-07 ist damit vollständig belegt** und T-37-35 geschlossen. Dabei kam heraus, dass die Kette auf beiden Instanzen überhaupt nicht benutzbar war (auf NC 34 seit dem 06.12.: der Deploy-Daemon hält einen älteren HaRP-Schlüssel als der HaRP-Container, Image-Pull 401, kein App-Container). **Offen bleibt** nur noch die Admin-Parität, solange `.env.exapp` kein Admin-App-Kennwort führt. Budget am ausgelieferten Stand grün, aber knapp: 25899 von 26000 Bytes, Rest 101 Bytes.

### Phase 38: Anhang-Ersatz aus PR #54 (zurückgestellt 10.12.2026, Q-38-01 option-c)

**Goal:** `files_update` kann hinter dem eigenen Schalter `NC_MCP_FILES_UPDATE_ATTACHMENT` eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang ersetzen; mit dem Schalter aus bleibt alles byte-gleich zu 0.9.x.
**Requirements:** FUPD-01, FUPD-02, FUPD-03
**Depends on:** Phase 35; Owner-Bestätigung, dass PR #54 in 0.10.0 reist
**Success Criteria:**
1. Schema von `files_update` mit Schalter aus byte-gleich zu 0.9.1 (Test), mit Schalter an unter 1400 Bytes.
2. Eigene bösartige Dateien (ZIP-Bombe, ZIP64, DTD/Entity, falscher Typ hinter richtiger Endung) werden abgelehnt, unabhängig von den Tests des PR.
3. Live-Rundlauf gegen Nextcloud grün; Review-Entwurf beim Owner, Merge nur mit Freigabe.

**Plans:** 7 plans, 7 Wellen seriell (38-RULES.md; geprüft vom Plan-Checker, Revision 0642f261)
- [ ] 38-01 Tor Q-38-01, Lese-Worktree auf dem PR-Kopf, Gates wie eingereicht
- [ ] 38-02 Lokaler Rebase auf origin/main (nie gepusht), Byte-Vergleich gegen 0.9.1, Budget mit vier Schaltern
- [ ] 38-03 Eigene bösartige Dateien über den ganzen Weg mit PUT-Zähler
- [ ] 38-04 Live-Rundlauf NC34, dann NC35
- [ ] 38-05 Sprach- und Faktenprüfung, Befund-Entwurf DE, Kommentar und Rebase-Bitte EN (Owner postet)
- [ ] 38-06 Neuer Kopf des Beitragenden: range-diff, Prüfungen erneut, 38-SECURITY.md
- [ ] 38-07 Merge nur mit Freigabe (eigene Squash-Nachricht ohne fremde Trailer), Nachkontrolle

### Phase 39: Doku, Budget, Store, Release 0.10.0

**Goal:** Release 0.10.0 steht im Store, ohne Folge-Release wegen eines Fehlers, mit wahren Texten in drei Sprachen und einem am Endstand verankerten Budget.
**Requirements:** BUDG-01, DOC-06, EXAPP-16, EXAPP-17, EXAPP-18
**Depends on:** Phase 36, Phase 36.1, Phase 37 (oder Owner-Entscheid ohne Forms), Phase 38 (falls bestätigt)
**Success Criteria:**
1. Budget-Messzeile und neues Budget im Kopf von `scripts/check_tool_budget.py`; README-Faktencheck EN/DE/FR, CHANGELOG EN/DE/FR im Gleichschritt.
2. Volltest DE/EN/FR auf Nextcloud 34 und 35 mit Forms; Owner-Abnahme.
3. secure-phase mit `threats_open: 0` vor dem Tag; CI grün einschließlich `canary-nc35`.

**Plans:** 12 plans, 12 Wellen seriell (39-RULES.md; geprüft vom Plan-Checker, Revision eee1d0e9)
- [x] 39-01 Eingangstor: Vorphasen mit secure-phase-Lauf auf main, Umfang, Worktree `release-0100`
- [x] 39-02 Faktencheck README EN/DE/FR, docs, Server-Instruktion, CHANGELOG
- [x] 39-03 Budget nach E1 (Freigabe `budget`)
- [x] 39-04 Store-Text "New in 0.10.0", Freigabe, SHA-256-Pin
- [x] 39-05 Version, CHANGELOG EN/DE/FR, Release-Notiz, PR-Text, Antwortentwürfe #61, #62, PR #54
- [x] 39-06 Volltest NC34 mit Contacts und Forms
- [x] 39-07 Sprachdurchsicht DE/EN/FR
- [x] 39-08 Volltest NC35, Sichtprüfung, Owner-Abnahme
- [x] 39-09 39-SECURITY.md, secure-phase 39, Push des Branches, PR, CI
- [x] 39-10 Fast-Forward main, Tag v0.10.0 (je Freigabe)
- [x] 39-11 Signatur über das heruntergeladene Asset, Store-Submit über `store-submit.yml` (direct mode)
- [x] 39-12 Runbook-Nachweise, Push des Nachtrags, Übergabe der Antwortentwürfe
4. Tag v0.10.0, Signatur über das heruntergeladene Asset, Store-Einreichung über `store-submit.yml` im Findling-Repo (direct mode), Katalog zeigt 0.10.0; jeder Schritt mit eigener Owner-Freigabe.

## Next

Aktiv: Milestone v1.9 (Phasen 36-39, oben). Vorher, Stand vor v1.9: v1.8 ist abgeschlossen, Release 0.8.0 steht seit 2026-11-14 im Store. Am 2026-11-19 als Einzelphase ohne Milestone (wie die Releases 0.7.0 bis 0.7.3) dazugekommen: Phase 35, Release 0.9.0 mit dem Profile-Fields-Tool aus PR #49 (main 66ffa30d); abgeschlossen 2026-11-21, 0.9.0 im Store (Tag v0.9.0 auf b70a860f, store-submit HTTP 201, Katalog 0.9.0), dazu Fix für Issue #53. Vorgemerkt für 0.10.0: PR #54 mit eigenem Schalter; danach `files_move` (Issue #52). Der nächste Zyklus startet mit `/gsd:new-milestone`, sobald das Owner-Thema feststeht. Vorgemerkt: Tag-Alias `no-ai` neben `kein-ki` als eigene kleine Phase (Schreibweise beim Owner erfragen), Audit-Grund "unspecified" bei veraltetem ETag. files_update-Weiterentwicklung und die F13-Spur bleiben außerhalb (milestones/v1.6-REQUIREMENTS.md).

### Phase 35: Release 0.9.0 Profile Fields

**Goal:** Release 0.9.0 mit dem optionalen, lesenden Profile-Fields-Tool aus PR #49 (main 66ffa30d) steht im Store, ohne Folge-Release wegen eines Fehlers. Ablauf nach dem Muster der Phase 34 (34-RULES.md, raw/34-07-volltest.txt): Versionssprung in info.xml, `__version__`, pyproject und uv.lock; CHANGELOG DE/EN/FR mit Datum; README-Faktencheck DE/EN/FR (Tool-Zahlen 27, 28, 31); Store-Texte-Entwurf mit Owner-Freigabe und danach SHA-Pin in test_store_texts_frozen.py; Volltest DE/EN/FR gegen die ExApp-Testinstanz; Tag v0.9.0, release.yml, Signatur und Store-Abgabe je Einzelfreigabe des Owners.
**Requirements**: keine eigenen (Release-Phase)
**Depends on:** Phase 34
**Plans:** 10/10 plans complete (2026-11-21)

Plans:
- [x] 35-01 bis 35-10 (Faktencheck, Store-Texte, Version und CHANGELOG, Volltest NC34 und NC35, Sicherheit und Push, Tag, Signatur und Store-Abgabe, Nachweise, Tool-Texte #53); Zusatzschritte 35-11 und 35-12 per Owner-Freigabe

---
*Roadmap created: 2026-08-14 (granularity: coarse, mode: mvp); v1.0 abgeschlossen: 2026-08-20; v1.1 abgeschlossen: 2026-08-20 (Phase 7 deferred); v1.2 abgeschlossen: 2026-08-25 (Release 0.1.8 live); v1.3 abgeschlossen: 2026-08-26 (Release 0.1.9 live); v1.4 abgeschlossen: 2026-08-28 (Release 0.1.10 live); v1.5 abgeschlossen: 2026-08-31 (Release 0.1.11, openDesk-Spike, Audit-Log; Abschluss nachgetragen 2026-09-18); v1.6 aufgesetzt: 2026-09-18 (Phasen 20-24, 15 Requirements, granularity coarse); v1.6 abgeschlossen: 2026-09-26 (Token-Exchange-Pfad komplett, 15/15 Requirements, kein Release); v1.7 aufgesetzt: 2026-09-26 (Phasen 25-29, 14 Requirements, granularity coarse); v1.7 abgeschlossen: 2026-10-01 (kein-ki-Filter komplett, 14/14 Requirements, kein Release; Release 0.4.0 nach PR #14); v1.8 Roadmap geschrieben: 2026-11-11 (Phasen 30-34, 34 Requirements, granularity coarse; Owner-Entscheide E1 bis E14); v1.8 abgeschlossen: 2026-11-14 (Ordner anlegen und Tasks-Bundle, 33/33 Requirements, TMOD-07 Out of Scope; Release 0.8.0 live)*

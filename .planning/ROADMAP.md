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
- **v1.9 Forms und Kontakte anlegen**: Phasen 36-39 (shipped 2026-12-11, Release 0.10.0 live im Store; Kontakt anlegen nach Issue #62, Forms lesen und anlegen nach Issue #61 aus PR #65 von Excauboi, geteilte Sammlungen ohne Eigentuemernamen; Phase 38/PR #54 zurueckgestellt auf 0.10.1; nebenlaeufig Einzelphase 35 mit 0.9.0, Quick-Releases 0.9.1 und 0.9.2)
- **v1.10 Community-Nacharbeiten (Release 0.10.1)**: Phasen 40-42 (in Arbeit seit 2026-12-12; PR #54 nach vollem Review, Melder-Themen #84, #59 und ETag-Mitigation, drei kleine Befunde aus Phase 39, danach Release 0.10.1 und Antworten an die Melder)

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

<details>
<summary>v1.9 Forms und Kontakte anlegen (Phasen 36-39), SHIPPED 2026-12-11</summary>

- [x] Phase 36: Kontakt anlegen (10/10 Plaene), completed 2026-11-27
- [x] Phase 36.1: Geteilte Kalender und Aufgabenlisten ohne Eigentuemer (13/13 Plaene, eingefuegt), completed 2026-11-28
- [x] Phase 37: Forms aus PR #61 (10/12 Plaene, 37-06 und 37-09 gegenstandslos nach dem Merge von PR #65), completed 2026-12-09
- [ ] Phase 38: Anhang-Ersatz aus PR #54, ZURUECKGESTELLT (Q-38-01 option-c, 10.12.2026; Kandidat 0.10.1)
- [x] Phase 39: Doku, Budget, Store, Release 0.10.0 (12/12 Plaene), completed 2026-12-11, Release 0.10.0 im Store

Volle Phasendetails: [milestones/v1.9-ROADMAP.md](milestones/v1.9-ROADMAP.md)
Requirements: [milestones/v1.9-REQUIREMENTS.md](milestones/v1.9-REQUIREMENTS.md) (24 Requirements; 21 complete, FUPD-01 bis FUPD-03 mit Phase 38 zurueckgestellt)
Phasenordner bleiben unter .planning/phases/ (Doku, Tests und das Runbook verlinken Befunde und Rohprotokolle dorthin).
Kein Milestone-Audit (wie v1.5 bis v1.8): Aussagen aus den Phase-Verifikationen, den Rohprotokollen und VIER secure-phase-Laeufen (36, 36.1, 37, 39, alle threats_open 0; 39 zweimal, mit je am selben Tag berichtigten Belegfehlern); siehe MILESTONES.md.

</details>

### v1.10 Community-Nacharbeiten (Phasen 40-42), in Arbeit

- [x] **Phase 40: PR #54 Anhang-Ersatz, Review und Merge** - `files_update` ersetzt eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang, hinter `NC_MCP_FILES_UPDATE_ATTACHMENT`, nach vollem Review gemergt
- [ ] **Phase 41: Melder-Themen und kleine Befunde** - Server-Instructions halten den Assistenten auf den Tools (#84), Lesetools antworten mit `text` (#59), ETag-Mitigation für `files_update`, drei kleine Befunde aus Phase 39
- [ ] **Phase 42: Release 0.10.1** - Doku und Faktencheck DE/EN/FR, Volltest, Tag, Store-Submit, Nachweise, danach Antworten an die Melder
- [ ] **Phase 43: notes_update und files_move, die zwei zugesagten Schreibwerkzeuge**

## Phase Details

### Phase 40: PR #54 Anhang-Ersatz, Review und Merge
**Goal**: Ein Assistent kann mit beiden Schaltern an eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang ersetzen, nur mit gelesenem ETag, und jede als falscher Typ oder bösartig gebaute Datei wird vor dem ersten geschriebenen Byte abgelehnt; mit dem neuen Schalter aus verhält sich `files_update` byte-gleich zu 0.10.0. PR #54 von Excauboi ist nach vollem Review mit Owner-Freigabe gemergt.
**Depends on**: Phase 39 (Release 0.10.0 auf main); Review-Material aus der zurückgestellten Phase 38 (.planning/phases/38-anhang-ersatz-aus-pr-54/, 38-CONTEXT.md, 38-RULES.md, Pläne 38-01 bis 38-07) wird übernommen, Phase 38 bleibt unverändert liegen
**Requirements**: FUPD-01, FUPD-02, FUPD-03
**Success Criteria** (what must be TRUE):
  1. Mit `NC_MCP_FILES_UPDATE` und `NC_MCP_FILES_UPDATE_ATTACHMENT` an ersetzt `files_update` live gegen eine echte Nextcloud eine vorhandene Office-, OpenDocument-, PDF- oder Bilddatei aus einem ChatGPT-Anhang; mit veraltetem ETag wird der Ersatz abgelehnt und die Datei bleibt unverändert.
  2. Mit `NC_MCP_FILES_UPDATE_ATTACHMENT` aus ist das Schema von `files_update` byte-gleich zu 0.10.0 (Schema-Vergleich gegen den Tag v0.10.0), und `tools/list` wächst im Standard nicht.
  3. Selbst gebaute bösartige Dateien des Reviews (ZIP64, Grenzverletzung vor `zipfile`, Hauptpart über 64 MiB nach dem Inflatieren, doppelte Member-Namen in ASCII-Case-Faltung, XML mit DTD, Typ laut Name gegen Bytes vertauscht) werden alle abgelehnt, und keine davon erreicht Nextcloud.
  4. Der Review des Kopfes e774fae (attachment_type.py, DAV-Änderungen, Tests) ist mit Befunden und Antworten dokumentiert, alle Gates und CI sind grün, `files_update` steht im Klassifikations-Freeze, und der Merge erfolgt erst nach wörtlicher Owner-Freigabe.
**Plans**: TBD

### Phase 41: Melder-Themen und kleine Befunde
**Goal**: Die offenen Melder-Themen und die kleinen Befunde aus Phase 39 sind im Produkt geschlossen: der Assistent bleibt auf den Connector-Tools statt die Weboberfläche zu öffnen, die Lesetools antworten in derselben Form wie `fetch`, `files_update` nimmt einen veralteten ETag aus derselben Sekunde nicht mehr still an, und Kommentar, Adressfeld und Deprecation-Warnung sind bereinigt.
**Depends on**: Phase 40 (ETAG-01 setzt auf dem gemergten `files_update` samt Anhang-Pfad auf; INST, READK und FIX hängen nicht an Phase 40, laufen aber auf demselben Stand, damit Gate-Dateien und Tool-Zahlen nur einmal nachgezogen werden)
**Requirements**: INST-01, INST-02, READK-01, ETAG-01, FIX-01, FIX-02, FIX-03, ATTH-01, ATTH-02, ATTH-03, TESTH-01 (41-05, Befunde-Eingang #88/#89 + docx-Rest, Owner 15./16.12.2026)
**Success Criteria** (what must be TRUE):
  1. Die Server-Instructions sagen direkt nach dem ersten Satz, dass der Assistent nur über diese Tools arbeitet, bei Lücken benennt und stoppt und die Nextcloud-Weboberfläche nur auf ausdrückliche Bitte öffnet; der Satz steht mit allen Schaltern in den ersten 512 Zeichen, `tools/list` wächst nicht, und die beiden Hinweise "Open the file in Nextcloud" in documents/ sind geprüft, mit dokumentiertem Ergebnis.
  2. `files_read`, `files_read_as_markdown` und `notes_read` antworten mit dem Schlüssel `text` statt `content`, in derselben Form wie `fetch`; `files_download` antwortet unverändert (Ausgangspunkt Branch test/261211-issue59-text-key).
  3. Zwei Schreibvorgänge auf dieselbe Datei in derselben Sekunde: der zweite mit dem vor dem ersten gelesenen ETag wird abgelehnt statt still angenommen, live gemessen; die verbleibende ehrliche Grenze steht in Threat-Model, Privacy- und Hardening-Doku.
  4. Die Beschreibung des Feldes "Public address of this connector" bleibt unter 480 px im Inhaltsbereich, belegt mit Playwright in drei Breiten, hell und dunkel.
  5. Ein voller Suite-Lauf zeigt keine MCPDeprecationWarning zu `validate_token_resource` mehr (Ursache behoben, nicht unterdrückt), und der Kommentar in src/mcp_connector/server/__init__.py nennt die gemessene Werkzeuglage statt "frozen 27-tool".
**Plans**: TBD
**UI hint**: yes

### Phase 42: Release 0.10.1
**Goal**: Release 0.10.1 steht im Nextcloud App Store, mit Doku, die in allen drei Sprachen die ausgelieferten Fakten sagt, und mit derselben Beleg-Disziplin wie 0.10.0; danach sind die Melder beantwortet.
**Depends on**: Phase 40, Phase 41; Ablauf nach dem erprobten Muster der Phase 39 (.planning/phases/39-*/raw/39-*, Runbook docs/store-submission.md)
**Requirements**: REL-01, REL-02, REL-03, REL-04, FIXL-01, FIXL-02, FIXL-03, FIXL-04 (REL-04 und FIXL am 16.12.2026 nach Owner-Entscheid "volle Liste": LOW-Befunde L-41-01 bis L-41-04 und Doku-Nachträge aus Phase 41 in 0.10.1)
**Success Criteria** (what must be TRUE):
  0. Die LOW-Befunde aus 41-SECURITY.md sind im Code geschlossen: kein Hinweis fordert das Modell zum Öffnen der Weboberfläche auf (15 gemessene Stellen, Vertragstest), der Hostlisten-Parser verwirft jede IPv4-Schreibweise und Nicht-ASCII vor der Kleinschreibung und arbeitet linear.
  1. READMEs, CHANGELOGs und Doku in DE/EN/FR tragen die 0.10.1-Fakten, jede Tool-Zahl ist vorher gemessen und an allen Stellen gleich, das Budget-Gate ist grün, das Umlaut-Audit ist durch, und der Volltest DE/EN/FR lief vor dem Tag gegen eine echte Instanz.
  2. Tag v0.10.1 existiert, der Release-Workflow ist grün (Image amd64 und arm64), die Signatur über das heruntergeladene Asset meldet Verified OK, der Store-Submit antwortet HTTP 201, und Katalog und Detailseite zeigen 0.10.1.
  3. Die Nachweise liegen mit Gegenprobe vor wie bei 0.10.0, jede Außenwirkung (Merge, Tag, Signatur, Submit, Push) hat eine eigene Owner-Freigabe in der Freigabe-Datei.
  4. Nach dem Store-Release sind PR #54 (Dank und Merge-Hinweis), #84 (angenommen, Release-Hinweis, Bitte um Nachmessung) und #59 (Fix im Release, Rückfrage zum Testbuild) beantwortet, dazu #88 und #89; jeder Entwurf lag vor dem Posten dem Owner vor.
**Plans**: 13 plans

Plans:
- [x] 42-01-PLAN.md - Eingang, Referenzmessung, Hostlisten-Parser ohne IPv4-Schlupfloch, ASCII zuerst, linear (FIXL-02..04, TDD)
- [x] 42-02-PLAN.md - Öffnen-Hinweise an den Nutzer richten, Vertragstest (FIXL-01)
- [x] 42-03-PLAN.md - Doku-Nachträge: n8n, exchange-evidence, client-setup, exapp-install, hardening EN/DE/FR, threat-model (REL-04)
- [x] 42-04-PLAN.md - README-Faktencheck EN/DE/FR und CHANGELOG-Nachträge (REL-01, REL-04)
- [x] 42-05-PLAN.md - Budget am Endstand, Store-Text-Entwurf mit Owner-Freigabe, Pin (REL-01)
- [x] 42-06-PLAN.md - Version 0.10.1, CHANGELOG-Block, Sprachdurchsicht, Release-Notiz, PR-Text, fünf Antwortentwürfe (REL-01, REL-03)
- [x] 42-07-PLAN.md - Volltest NC34 mit Owner-Freigabe (REL-01)
- [x] 42-08-PLAN.md - Volltest NC35 mit Neuregistrierung, gemeinsame Sichtprüfung, Owner-Abnahme (REL-01)
- [x] 42-09-PLAN.md - 42-SECURITY.md, secure-phase 42, Push-Frage, Release-Branch, Draft-PR, CI grün (REL-02)
- [x] 42-10-PLAN.md - Datum, Fast-Forward main, CI main, Tag v0.10.1, release-Workflow (REL-02)
- [x] 42-11-PLAN.md - Signatur über das heruntergeladene Asset, Store-Submit (REL-02)
- [x] 42-12-PLAN.md - Fünf Nachweise, Runbook-Zeilen, Sicherheitsnachtrag, Push des Nachtrags (REL-02)
- [x] 42-13-PLAN.md - Antworten an PR #54, #84, #59, #88, #89 nach Owner-Wort, Aufräumen der Bildordner (REL-03)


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
| 38. Anhang-Ersatz aus PR #54 | v1.9 | 0/7 | Zurückgestellt (Q-38-01 option-c, 10.12.2026: PR #54 nicht in 0.10.0, Kandidat 0.10.1; am Milestone-Close als Deferred dokumentiert) | - |
| 39. Doku, Store, Release 0.10.0 | v1.9 | 12/12 | Complete (0.10.0 im Store, fuenf Nachweise zu, secure-phase zweimal: vor dem Push und nach dem Release, threats_open 0) | 2026-12-11 |
| 40. PR #54 Anhang-Ersatz, Review und Merge | v1.10 | 0/TBD | Not started | - |
| 41. Melder-Themen und kleine Befunde | v1.10 | 0/TBD | Not started | - |
| 42. Release 0.10.1 | v1.10 | 7/13 | In progress (16.12.2026) | - |

## Next

v1.10 läuft (aufgesetzt 2026-12-12): drei Phasen 40 bis 42, 13 Requirements; nächster Schritt `/gsd:discuss-phase 40` bzw. `/gsd:plan-phase 40`. Phase 38 bleibt als zurückgestellte v1.9-Phase stehen, ihr Material geht in Phase 40 auf. Der Text darunter ist der Stand vor v1.10.

v1.9 ist abgeschlossen (0.10.0 im Store, 2026-12-11). Der naechste Zyklus startet mit /gsd:new-milestone, sobald das Owner-Thema feststeht. Kandidatenliste 0.10.1: PR #54 nach Rebase (Phase 38 reaktivieren), ETag-Mitigation files_update, Kommentarfix frozen 27-tool, Adressfeld-Ueberlauf unter 480 px, Issue #59 content-zu-text (Testbuild dem Melder zugesagt), MCPDeprecationWarning validate_token_resource; danach files_move (Issue #52, zugesagt als opt-in) und notes_update (Issue #58). Stand davor: v1.8 ist abgeschlossen, Release 0.8.0 steht seit 2026-11-14 im Store. Am 2026-11-19 als Einzelphase ohne Milestone (wie die Releases 0.7.0 bis 0.7.3) dazugekommen: Phase 35, Release 0.9.0 mit dem Profile-Fields-Tool aus PR #49 (main 66ffa30d); abgeschlossen 2026-11-21, 0.9.0 im Store (Tag v0.9.0 auf b70a860f, store-submit HTTP 201, Katalog 0.9.0), dazu Fix für Issue #53. Vorgemerkt für 0.10.0: PR #54 mit eigenem Schalter; danach `files_move` (Issue #52). Der nächste Zyklus startet mit `/gsd:new-milestone`, sobald das Owner-Thema feststeht. Vorgemerkt: Tag-Alias `no-ai` neben `kein-ki` als eigene kleine Phase (Schreibweise beim Owner erfragen), Audit-Grund "unspecified" bei veraltetem ETag. files_update-Weiterentwicklung und die F13-Spur bleiben außerhalb (milestones/v1.6-REQUIREMENTS.md).

### Phase 35: Release 0.9.0 Profile Fields

**Goal:** Release 0.9.0 mit dem optionalen, lesenden Profile-Fields-Tool aus PR #49 (main 66ffa30d) steht im Store, ohne Folge-Release wegen eines Fehlers. Ablauf nach dem Muster der Phase 34 (34-RULES.md, raw/34-07-volltest.txt): Versionssprung in info.xml, `__version__`, pyproject und uv.lock; CHANGELOG DE/EN/FR mit Datum; README-Faktencheck DE/EN/FR (Tool-Zahlen 27, 28, 31); Store-Texte-Entwurf mit Owner-Freigabe und danach SHA-Pin in test_store_texts_frozen.py; Volltest DE/EN/FR gegen die ExApp-Testinstanz; Tag v0.9.0, release.yml, Signatur und Store-Abgabe je Einzelfreigabe des Owners.
**Requirements**: keine eigenen (Release-Phase)
**Depends on:** Phase 34
**Plans:** 10/10 plans complete (2026-11-21)

Plans:
- [x] 35-01 bis 35-10 (Faktencheck, Store-Texte, Version und CHANGELOG, Volltest NC34 und NC35, Sicherheit und Push, Tag, Signatur und Store-Abgabe, Nachweise, Tool-Texte #53); Zusatzschritte 35-11 und 35-12 per Owner-Freigabe

### Phase 43: notes_update und files_move, die zwei zugesagten Schreibwerkzeuge
**Goal**: Die beiden letzten offenen Zusagen an Melder sind eingeloest, und zwar so, dass keine der bestehenden Sicherheitsaussagen dabei stillschweigend kippt: eine bestehende Notiz laesst sich nur mit gueltigem ETag aendern, eine Datei nur verschieben, wenn sie seit dem Lesen unveraendert ist und das Ziel frei ist. Beide Werkzeuge sind opt-in und per Vorgabe aus.
**Depends on**: Phase 42
**Requirements**: MEAS-01, NUPD-01, NUPD-02, FMOV-01, FMOV-02
**Success Criteria** (what must be TRUE):
  0. Vor jeder Zeile Produktcode ist gemessen, was beide Zusagen voraussetzen: ob die Notes-REST-API v1 einen ETag liefert und `If-Match` auf `PUT /notes/{id}` auswertet, und ob Files-DAV auf `MOVE` mit `If-Match` dieselben Antworten gibt wie CalDAV. Beide Messungen liegen als Spike-Doku mit Rohmessungen vor; faellt eine aus, wird die betroffene Zusage dem Melder gegenueber korrigiert statt umgebaut. Für files_move nachträglich, weil PR 95 (4284eab2) vor der Messung gemergt wurde (D-43-10).
  1. Das Versprechen in `nextcloud/clients/notes.py`, es gebe absichtlich keine Update-Funktion (TOOL-09, T-01-41), ist nicht ueberschrieben, sondern ersetzt: der neue Wortlaut sagt, was jetzt gilt und was weiterhin nicht geht (kein Loeschen), und das Bedrohungsmodell traegt den neuen Eintrag samt Gegenmassnahme.
  2. `notes_update` aendert eine Notiz nur mit genau einem starken ETag, weist den Fall "gleiche Sekunde" ab wie `files_update`, und `notes_read` liefert den ETag ueberhaupt erst aus, ohne dass dadurch ein Inhaltsfeld in den Audit-Eintrag geraet.
  3. `files_move` verschiebt nur bei unveraenderter Quelle, verlangt einen vorhandenen und schreibbaren Zielordner, ueberschreibt nie (`Overwrite: F`, nur 201 gilt als Erfolg) und antwortet bei veralteter Quelle, belegtem Ziel, getaggter Quelle und getaggtem Ziel mit demselben Satz, damit die Antwort kein Existenz-Orakel wird. Die dritte Ausnahme im Vertragstor `tests/contract/test_no_destructive_calls.py` traegt eine schriftliche Begruendung.
  4. Beide Werkzeuge haben je einen Admin-Schalter nach dem Muster von `files_update`, in allen vier Listen eingetragen, mit Schaltertest; die Werkzeugzahl ist gemessen und in allen drei READMEs an jeder Stelle gleich; jedes Werkzeug bleibt unter `MAX_TOOL_BYTES`; der Kanarie-Lauf kennt die neue Zahl.
  5. Fuer jedes der beiden Werkzeuge liegt ein Live-Beweis gegen eine echte Instanz mit Rohmessungen vor, nach dem Muster der Phasen 27 und 28, inklusive Gegenprobe. Ohne diese Messung gilt nichts als belegt.
**Owner-Entscheidung (24.12.2026)**: files_move verschiebt nur, kein Umbenennen (D-43-04); PR 95 hat keinen Zielnamen-Parameter. Umbenennen kommt als eigenes Werkzeug files_rename in einer eigenen Phase nach 43 (BACKLOG BL-23).
**Owner-Entscheidung (25.12.2026, D-43-11)**: Mit dem nächsten Store-Release wird Nextcloud 33 die Untergrenze (`appinfo/info.xml` min-version 33, Nextcloud 32 seit 2026-09-10 ohne Pflege); das NC32-Verhalten unter Sperre (PUT wartet bis Sperrende, dann 412) wird nicht eingebaut. Mess- und Testkanten sind 33 und 35, NC32 bleibt dokumentierte Altmessung. Teil A wird vor 43-13 auf Nextcloud 33 nachgemessen (Sperre mit Positivkontrolle, Vorbedingung 43-13 c, M-N2 bis M-N4) und erneut abgenommen (43-26 bis 43-29). Der NC33-Stapel mit fünfter Env-Datei ist Entscheidungspunkt D-43-12 in 43-26.
**Release-Bedingung (25.12.2026)**: notes_update erscheint erst im selben Store-Release, das min-version auf 33 hebt; README DE/EN/FR und Store-Texte nennen dieselbe Untergrenze (43-24, Wächtertest `tests/contract/test_version_window.py`). Zwischen 43-15 und 43-24 wird aus main kein Store-Release gebaut.
**Melder**: Harlekink (#58, Zusage 23.11.2026), budachst (#52, Zusage 17.11.2026). Beide Issues erst nach dem Store-Release beantworten und nie ohne Owner-Freigabe schliessen.
**Plans**: 10/21 plans executed (21 aktiv; 43-05 Teil 1 erledigt, Rest in 43-25; 43-06 Task 1 und 2 erledigt, Abnahme nach der Nacharbeit auf NC33 in 43-29; 43-08 bis 43-11 in 43-07 und 43-22 aufgegangen, 43-17 und 43-18 durch PR 95 erledigt). Reihenfolge ab 25.12.2026: 43-26, 43-27, 43-28, 43-29, 43-22, 43-12, 43-13 bis 43-16, 43-19, 43-21, 43-24, 43-23, 43-20

Plans:
- [x] 43-01-PLAN.md: Messrahmen aufsetzen und auf M-N1 ueber die ganze Strecke beweisen (Eingangs-Gate, Fast-forward, Startzahlen)
- [x] 43-02-PLAN.md: Nextcloud 32 als eigene Messinstanz herstellen, M-N8 und sabre-Version beider Kanten (A12-Entscheidungspunkt)
- [x] 43-03-PLAN.md: M-N2, M-N3, M-N4: Notes-If-Match aktuell, veraltet, Stern und ohne Kopf; abort_notes_if_match() als Funktion
- [x] 43-04-PLAN.md: M-N5: wechselt der Notes-ETag in derselben Sekunde (A3), mit Positivkontrolle und dem Satz fuer die Doku
- 43-05-PLAN.md: Teil 1 erledigt (M-N6, D-43-03 bestätigt), Rest in 43-25 erledigt, SUMMARY 25.12.2026
- [x] 43-07-PLAN.md: Rahmen-Erweiterung: Destination, Date, SCHALTER, Wege für Freigabe (shareWith), Sperre (files_lock) und Standardkontingent, Negativtests, unabhängige Prüfung, Laufreigabe
- [x] 43-25-PLAN.md: Rest von 43-05: M-N7 mit erweitertem Rahmen (NC35 readonly, Sperre mit Sperrdauer, Kontingent), BEFUND A9-NOTES, SUMMARY für 43-05
- 43-06-PLAN.md: Task 1 und 2 erledigt (Spike-Doku Teil A, Vollständigkeit, Annahmen; fe443724, 5fb82ff8), Owner-Antwort nacharbeit:sperrmessung-nc33 (e557df39), Rest in 43-26 bis 43-29, superseded by 43-29 (25.12.2026)
- [x] 43-26-PLAN.md: NC33 vorbereiten ohne Instanz: lesende Vorprüfung, Owner-Entscheid D-43-12 (Neuaufbau, fünfte Env-Datei, Befehle, files_lock, Umfang), Rahmenfassung 43-26 (nc33, Zeitgrenze, Hintergrundanfrage), Compose-Datei, Aufbauskript, AppAPI-Programm
- [x] 43-27-PLAN.md: unabhängige Prüfung und Freigaben, NC33 genau einmal aufbauen, AppAPI manual-install eintragen, Versionslage und M-N8
- [x] 43-28-PLAN.md: Teil A auf NC33 nachmessen (M-N1 direkt, M-N2 bis M-N4, M-N7 a bis c, Sperre transaktional und files_lock, Vorbedingung 43-13 c), Gegenprobe auf NC35, BEFUND A9-NOTES-33 und VORBEDINGUNG-C
- [x] 43-29-PLAN.md: Teil A um NC33 ergänzen, Vollständigkeit und Abbruch über den ganzen Rohbestand, erneute Abnahme FREIGABE teil-a und Entscheid zu den Vorbedingungen a bis d, SUMMARY von 43-06
- [ ] 43-22-PLAN.md: files_move nachträglich messen: M-F1 bis M-F7 und M-F10 auf NC35 und NC33 (NC32 und NC34 entfallen seit D-43-11), Statusmatrix, abort_files_move(), Befund mit Halt; M-F5b nicht messbar
- 43-08-PLAN.md: entfallen, aufgegangen in 43-22 (Rahmen dafür: 43-07) (24.12.2026)
- 43-09-PLAN.md: entfallen, aufgegangen in 43-22 (Rahmen dafür: 43-07) (24.12.2026)
- 43-10-PLAN.md: entfallen, aufgegangen in 43-22 (Rahmen dafür: 43-07) (24.12.2026)
- 43-11-PLAN.md: entfallen, D-43-04 entschieden, M-F9 entfällt, M-F8 nicht mehr tragend (24.12.2026)
- [ ] 43-12-PLAN.md: Spike-Doku Teil B (nachträglich), Statusmatrix, A6 bis A13, Abnahme des Belegs und Entscheid zu zwei Abweichungen
- [ ] 43-13-PLAN.md: notes_update in der Transportschicht: Kopfzwang, Ein-Feld-Rumpf, 412 ohne Rumpfverwertung, Vorbedingungen 43-13 a bis d, kein Versionszweig, erst mit BEFUND A9-NOTES-33 und FREIGABE teil-a aus 43-29
- [ ] 43-14-PLAN.md: notes_read liefert den Validator, Vorpruefung der Aenderung, ein Konfliktsatz, Audit-Liste
- [ ] 43-15-PLAN.md: Schalter NC_MCP_NOTES_UPDATE in allen zwoelf Fundstellen, Registrierung, Budget und Byte-Gleichheit, samt TOTAL_SWITCHED_ON
- [ ] 43-16-PLAN.md: NUPD-02: das Versprechen in clients/notes.py ersetzen, Bedrohungsmodell und Privacy nachziehen
- 43-17-PLAN.md: entfallen, erledigt durch PR 95 (4284eab2)
- 43-18-PLAN.md: entfallen, erledigt durch PR 95 (4284eab2)
- [ ] 43-19-PLAN.md: Notes-Hälfte: Schalter-Weitergabe in der ExApp, Kanarie auf 33, Kette mit 14 Fundstellen, Werkzeugzahl 34/37
- [ ] 43-21-PLAN.md: Tests unabhängig von jedem Schreibschalter (4 Knoten und 21 Vertragstests), CI-Pflichtschritt für den files_move-Live-Test
- [ ] 43-24-PLAN.md: Store-Texte DE/EN/FR samt Pin, Release-Bedingung (min-version 33, README DE/EN/FR, CHANGELOG, Wächtertest) und Dank an jlipworth (Entwurf vor Freigabe)
- [ ] 43-23-PLAN.md: N23 und N24 schließen auf der Rahmenfassung 43-26, Produktcode-Läufe an nc33 oder nc35 binden, Kanarie ohne Shell-Env, unabhängige Prüfung als Abnahme
- [ ] 43-20-PLAN.md: Live-Beweis beider Werkzeuge auf NC33 und NC35 (files_move samt HaRP), Release-Bedingung belegt, Kanarie-Lauf, Bedrohungsmodell, Doku in DE, EN und FR, Abschlussgates und Uebergabe, über das Laufprogramm aus 43-23

---
*Roadmap created: 2026-08-14 (granularity: coarse, mode: mvp); v1.0 abgeschlossen: 2026-08-20; v1.1 abgeschlossen: 2026-08-20 (Phase 7 deferred); v1.2 abgeschlossen: 2026-08-25 (Release 0.1.8 live); v1.3 abgeschlossen: 2026-08-26 (Release 0.1.9 live); v1.4 abgeschlossen: 2026-08-28 (Release 0.1.10 live); v1.5 abgeschlossen: 2026-08-31 (Release 0.1.11, openDesk-Spike, Audit-Log; Abschluss nachgetragen 2026-09-18); v1.6 aufgesetzt: 2026-09-18 (Phasen 20-24, 15 Requirements, granularity coarse); v1.6 abgeschlossen: 2026-09-26 (Token-Exchange-Pfad komplett, 15/15 Requirements, kein Release); v1.7 aufgesetzt: 2026-09-26 (Phasen 25-29, 14 Requirements, granularity coarse); v1.7 abgeschlossen: 2026-10-01 (kein-ki-Filter komplett, 14/14 Requirements, kein Release; Release 0.4.0 nach PR #14); v1.8 Roadmap geschrieben: 2026-11-11 (Phasen 30-34, 34 Requirements, granularity coarse; Owner-Entscheide E1 bis E14); v1.8 abgeschlossen: 2026-11-14 (Ordner anlegen und Tasks-Bundle, 33/33 Requirements, TMOD-07 Out of Scope; Release 0.8.0 live); v1.9 aufgesetzt: 2026-11-27 (Phasen 36-39, 24 Requirements); v1.9 abgeschlossen: 2026-12-11 (Release 0.10.0 live, 21/24 Requirements, FUPD-01 bis FUPD-03 mit Phase 38 auf 0.10.1 zurueckgestellt); v1.10 aufgesetzt: 2026-12-12 (Phasen 40-42, 13 Requirements, granularity coarse)*

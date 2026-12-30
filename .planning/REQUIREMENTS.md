---
milestone: v1.10
name: Community-Nacharbeiten (Release 0.10.1)
created: 2026-12-12
---

# Requirements: MCP Connector, Milestone v1.10 (Release 0.10.1)

Fortschreibung aus v1.9: FUPD-01 bis FUPD-03 reisen unveraendert aus
milestones/v1.9-REQUIREMENTS.md mit (dort Pending, Phase 38 zurueckgestellt).
Neue IDs setzen die bestehende Systematik fort.

## Milestone-Entscheide am Start (2026-12-12)

- Owner-Auftrag im Chat: "erledige alles im connector danach ist Pii wieder dran".
  Umfang = Kandidatenliste 0.10.1 aus PROJECT.md plus das neue Issue #84.
- `files_move` (#52) und `notes_update` (#58) bleiben draussen (eigene spaetere
  Milestones): Umfang klein halten, PII wartet.
- Research uebersprungen: alle Punkte sind bekannte, gemessene Nacharbeiten
  (PR-Review-Stand, Issue-Messungen, eigene Phase-39-Befunde), kein neues Fachgebiet.
- phases.clear uebersprungen: Phasenordner 25 bis 39 bleiben liegen
  (Projektlinie seit v1.7, PROJECT.md nennt den Entscheid).

## v1.10 Requirements

### Ersetzen aus einem ChatGPT-Anhang, PR #54 (FUPD)

- [x] **FUPD-01**: Mit `NC_MCP_FILES_UPDATE` und `NC_MCP_FILES_UPDATE_ATTACHMENT` an kann `files_update` eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang ersetzen, nur mit ETag; mit dem neuen Schalter aus ist `files_update` byte-gleich zu 0.10.0 (Schema-Vergleich).
- [x] **FUPD-02**: Die Typpruefung liest die Bytes (Office/OpenDocument ueber `[Content_Types].xml` bzw. Manifest, PDF und Bilder ueber die ersten Bytes), ZIP-Grenzen vor `zipfile`, ZIP64 abgelehnt, XML ueber expat ohne DTD, doppelte Member-Namen (ASCII-case-gefaltet) abgelehnt, Hauptpart real inflatiert mit 64-MiB-Deckel; vom Review mit eigenen boesartigen Dateien gegengeprueft.
- [x] **FUPD-03**: Voller Review des Kopfes e774fae (605 neue Zeilen attachment_type.py, DAV-Aenderungen, Tests), Gates und Live-Rundlauf gegen Nextcloud; Merge nur mit Owner-Freigabe.

### Server-Instructions halten den Assistenten auf den Tools, Issue #84 (INST)

- [x] **INST-01**: Die Server-Instructions sagen direkt nach dem ersten Satz, dass der Assistent nur ueber diese Tools arbeitet, bei Luecken benennt und stoppt, und die Nextcloud-Weboberflaeche nur auf ausdrueckliche Nutzer-Bitte oeffnet; Wortlaut bleibt in den ersten 512 Zeichen mit allen Schaltern, `tools/list` waechst nicht, `BASE_INSTRUCTION` in tests/contract/test_tool_surface.py zieht mit.
- [x] **INST-02**: Die Hinweise "Open the file in Nextcloud to check it" (documents/__init__.py, documents/zipguard.py) sind geprueft und so formuliert, dass sie ein Modell nicht selbst zum Oeffnen der Weboberflaeche auffordern; Ergebnis dokumentiert, auch wenn der Wortlaut bleibt.

### Lesetools antworten mit text statt content, Issue #59 (READK)

- [x] **READK-01**: `files_read`, `files_read_as_markdown` und `notes_read` antworten mit dem Top-Level-Schluessel `text` statt `content`, gleiche Form wie `fetch`; `files_download` bleibt unangetastet (Blob-Resource); beide fetch-Leser ziehen mit (Stand Testbuild-Branch test/261211-issue59-text-key).

### ETag-Mitigation fuer files_update, Befund 39-06 (ETAG)

- [x] **ETAG-01**: `files_update` nimmt einen veralteten ETag aus derselben Sekunde nicht mehr stillschweigend an; die Mitigation ist gemessen (Zwei-Writes-in-einer-Sekunde-Szenario) und die ehrliche Restgrenze in Threat-Model/Privacy/Hardening nachgezogen.

### Kleine Befunde aus Phase 39 (FIX)

- [x] **FIX-01**: Der Kommentar "frozen 27-tool" in src/mcp_connector/server/__init__.py (Zeilen um 280/283) nennt die heutige Werkzeuglage korrekt (Zahl vorher messen, Regel: alle Stellen pruefen).
- [x] **FIX-02**: Die Beschreibung des Feldes "Public address of this connector" laeuft unter 480 px nicht mehr rechts aus dem Inhaltsbereich (Playwright-Beleg in drei Breiten, hell und dunkel).
- [x] **FIX-03**: Der Lauf der Suite erzeugt keine MCPDeprecationWarning zu validate_token_resource mehr; die Ursache ist behoben, nicht unterdrueckt.

### Anhang-Hosts aus Issues #88/#89 und Testbefund (ATTH, TESTH), Plan 41-05

- [x] **ATTH-01**: Admins koennen zusaetzliche EXAKTE HTTPS-Anhang-Hosts pflegen (Umgebungsvariable `NC_MCP_ATTACHMENT_HOSTS` und Admin-Feld `attachment_hosts`, dieselbe Pruefregel, fail-closed: ein ungueltiger Eintrag verwirft den ganzen Wert, nie protokolliert, max. 20 reine Hostnamen, kein Wildcard); Owner-Entscheid a vom 15.12.2026, Benennung bestaetigt 16.12.2026.
- [x] **ATTH-02**: eastus2 und eastus3 stehen als exakte Namen in der eingebauten Liste (Owner-Entscheid b, extern korroboriertes oaisdmntpr<region>-Muster aus #88/#89).
- [x] **ATTH-03**: Die Beschreibungen von files_upload und files_update stellen den Anhang-Modus klar (files_upload: content_type kommt aus dem Anhang; files_update: only path, etag and file); Budget-Gate bleibt gruen.
- [x] **TESTH-01**: test_files_roundtrip.py laesst keine docx im Testkonto zurueck, und die rest-Zaehlung ist ehrlich (Positivkontrolle: eine gepflanzte Datei wird gezaehlt).

### Release 0.10.1 (REL)

- [x] **REL-01**: READMEs, CHANGELOGs und Doku in DE/EN/FR tragen die 0.10.1-Fakten (Faktencheck je Datei, Tool-Zahlen gemessen), Budget-Gate gruen, Volltest DE/EN/FR vor dem Tag, Umlaut-Audit.
- [ ] **REL-02**: Tag v0.10.1, Release-Workflow gruen (Image amd64+arm64, Signatur Verified OK), Store-Submit HTTP 201, Nachweise mit Gegenprobe wie bei 0.10.0.
- [x] **REL-03**: Nach dem Store-Release sind die Melder beantwortet: PR #54 (Dank + Merge-Hinweis), #84 (angenommen + Release-Hinweis + Bitte um Nachmessung), #59 (Fix im Release, Rueckfrage Testbuild), Entwuerfe vor dem Posten dem Owner zeigen. Ergänzt 16.12.2026 (Owner-Entscheid "volle Liste", D-42-09): auch #88 und #89 (eastus2/eastus3 eingebaut, Admin-Liste für weitere Regionen); wer postet, entscheidet der Owner je Ziel.
- [x] **REL-04**: Die Doku- und CHANGELOG-Nachträge aus Phase 41 sind erledigt (Owner 16.12.2026, D-42-05 bis D-42-08): docs/n8n-setup.md ohne "23 tools" (gemessene Zahl), docs/exchange-evidence.md mit datiertem Hinweis über den unveränderten Mitschnitten, docs/client-setup.md Hostliste mit eastus2/eastus3 und Admin-Liste, docs/exapp-install.md Zeile NC_MCP_ATTACHMENT_HOSTS und Instructions-Satz, hardening EN/DE/FR und threat-model mit Admin-Liste und Restgrenze T-41-24, README DE/EN/FR mit Hostliste und Anhang-Modus von files_upload, CHANGELOG-Nachträge INST/FIX-02/FIX-03/ATTH/FIXL in DE/EN/FR.

### LOW-Befunde aus 41-SECURITY.md (FIXL), Owner-Entscheid 16.12.2026: in 0.10.1 beheben

- [x] **FIXL-01**: Kein Fehler- oder Folgehinweis unter src/ fordert das Modell mehr auf, die Nextcloud-Weboberfläche, eine App oder einen Browser zu öffnen; die gemessenen 15 Hinweise in 7 Dateien (L-41-01 plus Bestand, gezählt bei der Planung mit zwei Mustern) richten sich an den Nutzer und behalten ihre Diagnose; ein Vertragstest mit Positivkontrolle hält das. Grenzfälle "Check the share permissions" nach Q-42-01.
- [x] **FIXL-02**: Der Hostlisten-Parser (Variable und Admin-Feld) verwirft jede IPv4-Schreibweise, auch Hex-, Oktal- und Kurzformen wie 127.0x1 oder 1.2.3.0x4 (letztes Label muss mit einem Buchstaben beginnen) (L-41-02).
- [x] **FIXL-03**: Die ASCII-Prüfung läuft vor der Kleinschreibung; ein Eintrag mit Kelvinzeichen U+212A verwirft den ganzen Wert (L-41-03).
- [x] **FIXL-04**: Die Prüfung der Liste ist linear: Set statt Liste, Abbruch beim 21. eindeutigen Eintrag vor der Label-Prüfung, belegt mit Messung vorher/nachher (L-41-04).


## Future Requirements (nicht in v1.10)

- `files_move` als Opt-in (Issue #52, Owner-Zusage 17.11.)
- `notes_update` (Issue #58)
- Tag-Alias `no-ai` (Schreibweise beim Owner erfragen)
- Audit-Grund "unspecified" bei veraltetem ETag (Phase 34-11); beruehrt ETAG-01, wird dort nur mitgeloest, wenn es ohne Mehrumfang geht

## Out of Scope

| Was | Warum |
|-----|-------|
| files_move / notes_update | Owner-Entscheid 22.12.2026: wird als Phase 43 gebaut, eigene Security-Abnahme bleibt |
| Forum-Post 0.10.1 | Dauerregel: Forum-Posts gebuendelt, der Owner postet |
| ghcr-Testimage fuer #59 | Nur auf Wunsch des Melders (braucht Versionssprung wegen image-tag==version-Test) |

### Die zwei zugesagten Schreibwerkzeuge, Phase 43 (MEAS, NUPD, FMOV)

- [x] **MEAS-01**: Vor jeder Zeile Produktcode ist gemessen und als Spike-Doku mit Rohmessungen belegt, ob die Notes-REST-API v1 einen ETag liefert und `If-Match` auf `PUT /notes/{id}` auswertet, und ob Files-DAV auf `MOVE` mit `If-Match` dieselben Antworten gibt wie CalDAV (gemessen ist bisher nur CalDAV, `docs/spike-tasks.md`). Faellt eine der beiden Messungen aus, wird die betroffene Zusage dem Melder gegenueber korrigiert statt umgebaut. Für files_move nachträglich, weil PR 95 (4284eab2) vor der Messung gemergt wurde (D-43-10).
- [ ] **NUPD-01**: Mit `NC_MCP_NOTES_UPDATE` an kann `notes_update` eine vorhandene Notiz aendern, nur mit genau einem starken ETag, mit Abweisung des Falls "gleiche Sekunde" wie bei `files_update`; mit dem Schalter aus ist die Werkzeugliste byte-gleich zu 0.10.1 (Schema-Vergleich). Per Vorgabe aus.
- [ ] **NUPD-02**: Das Versprechen in `nextcloud/clients/notes.py`, es gebe absichtlich keine Update- und keine Delete-Funktion (TOOL-09, T-01-41), ist ersetzt statt ueberschrieben: der neue Wortlaut nennt, was jetzt gilt und was weiterhin nicht geht (kein Loeschen), das Bedrohungsmodell traegt den neuen Eintrag samt Gegenmassnahme, und `notes_read` liefert den ETag aus, ohne dass ein Inhaltsfeld in den Audit-Eintrag geraet.
- [ ] **FMOV-01**: Mit `NC_MCP_FILES_MOVE` an verschiebt `files_move` eine Datei nur, wenn sie seit dem Lesen unveraendert ist, der Zielordner vorhanden und schreibbar ist und das Ziel frei ist (`Overwrite: F`, nur 201 gilt als Erfolg, 204 wird laut gemeldet). Vorbild ist `tasks.move_todo`. Per Vorgabe aus.
- [ ] **FMOV-02**: Veraltete Quelle, belegtes Ziel, getaggte Quelle und getaggtes Ziel bekommen dieselbe Konfliktmeldung, damit die Antwort kein Existenz-Orakel wird; die dritte Ausnahme im Vertragstor `tests/contract/test_no_destructive_calls.py` traegt eine schriftliche Begruendung; bei nicht pruefbarer Sicht wird fail-closed ohne jeden Request abgebrochen.

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| FUPD-01 | Phase 40 | Complete (14.12.2026, Merge d8fc506d; verbucht 16.12.) |
| FUPD-02 | Phase 40 | Complete (14.12.2026, Merge d8fc506d; verbucht 16.12.) |
| FUPD-03 | Phase 40 | Complete (14.12.2026, Merge d8fc506d; verbucht 16.12.) |
| INST-01 | Phase 41 | Complete (16.12.2026, 41-01) |
| INST-02 | Phase 41 | Complete (16.12.2026, 41-01) |
| READK-01 | Phase 41 | Complete (16.12.2026, 41-02; Live-Beleg folgt in 41-03/42) |
| ETAG-01 | Phase 41 | Complete (16.12.2026, 41-03; 158/158 abgelehnt, Restgrenze dokumentiert) |
| FIX-01 | Phase 41 | Complete (16.12.2026, 41-01) |
| FIX-02 | Phase 41 | Complete (16.12.2026, 41-04; Owner-Abnahme, 30/30 Messwerte ohne Ueberlauf) |
| FIX-03 | Phase 41 | Complete (16.12.2026, 41-04; Warnung an der Ursache, 0 neue Warnungen) |
| ATTH-01 | Phase 41 | Complete (41-05, 16.12.2026) |
| ATTH-02 | Phase 41 | Complete (41-05, 16.12.2026) |
| ATTH-03 | Phase 41 | Complete (41-05, 16.12.2026) |
| TESTH-01 | Phase 41 | Complete (41-05, 16.12.2026) |
| REL-01 | Phase 42 | Complete |
| REL-02 | Phase 42 | Pending |
| REL-03 | Phase 42 | Complete |
| REL-04 | Phase 42 | Complete (42-03/42-04, 16.12.2026) |
| FIXL-01 | Phase 42 | Complete (42-02, 16.12.2026) |
| FIXL-02 | Phase 42 | Complete (42-01, 16.12.2026) |
| FIXL-03 | Phase 42 | Complete (42-01, 16.12.2026) |
| FIXL-04 | Phase 42 | Complete (42-01, 16.12.2026) |

Abdeckung: 22/22 v1.10-Requirements genau einer Phase zugeordnet, keine Waisen, keine Doppelungen (ATTH/TESTH am 16.12.2026 aus dem Befunde-Eingang ergaenzt; REL-04 und FIXL-01 bis FIXL-04 am 16.12.2026 bei der Planung der Phase 42 nach Owner-Entscheid "volle Liste" ergänzt).
| MEAS-01 | Phase 43 | Complete |
| NUPD-01 | Phase 43 | Pending |
| NUPD-02 | Phase 43 | Pending |
| FMOV-01 | Phase 43 | Pending |
| FMOV-02 | Phase 43 | Pending |

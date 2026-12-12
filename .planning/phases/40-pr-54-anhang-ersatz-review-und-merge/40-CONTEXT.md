# Phase 40: PR #54 Anhang-Ersatz, Review und Merge - Context

**Gathered:** 2026-12-12
**Status:** Ready for planning
**Source:** Fortschreibung aus Phase 38 (38-CONTEXT.md, 38-RULES.md, Owner-Entscheide) plus Stand 12.12.2026; Owner-Auftrag im Chat: "erledige alles im connector danach ist Pii wieder dran".

<domain>
## Phase Boundary

PR #54 (Excauboi) voll pruefen und mergen: `files_update` ersetzt eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang, hinter `NC_MCP_FILES_UPDATE_ATTACHMENT` (nur zusammen mit `NC_MCP_FILES_UPDATE`). Mit dem neuen Schalter aus ist das Schema byte-gleich zu 0.10.0. Kein Release in dieser Phase (das ist Phase 42), keine weiteren Features.

</domain>

<decisions>
## Implementation Decisions

### Stand 12.12.2026 (gemessen in dieser Sitzung)
- Kopf des PR: `e774faec88124adb5dcebe19ed5446cb511eea72`, EIN Commit, rebased auf main `78042dc8`, MERGEABLE. CI und Security scans liefen auf diesem Kopf und sind gruen (Laeufe 48981250158, 48981250172).
- Der Beitragende meldet alle vier Lesebefunde behoben: (1) Schalter aus byte-gleich (etag in files_download nur mit Schalter an, Hinweistext 0.9.x wiederhergestellt, test_files_read.py identisch zu main), (2) AI-Trailer aus der Commit-Message entfernt, (3) doppelte ZIP-Member-Namen ASCII-case-gefaltet abgelehnt (CVE-2025-31672-Klasse), (4) Hauptpart real inflatiert, 64-MiB-Deckel, deflateBound, Stream-Ende exakt, Groesse+CRC geprueft. Ein Code-Vorab-Review der Hauptsitzung (12.12.) bestaetigt alle vier im Diff; der formale Beleg gehoert in diese Phase.
- Seine Gate-Meldung: pytest 9968 passed, ruff, pyright 0 errors, vulture, Budget 26372 von 30000, matrix 8 passed, Roundtrip 10 passed gegen NC 34.0.7.
- Budget auf main ist 30000 (E1, Phase 39); Werkzeugzahlen 28 Standard / 35 mit allen Schaltern; der PR fuegt KEIN Werkzeug hinzu, er aendert das Schema von files_update und die Admin-Form (zwoelf Felder, sieben Schalter).
- Der PR aendert scripts/check_tool_budget.py nur um den neuen Schalter in SWITCHES (legitim, kein Anfassen des Budget-Werts).

### Uebernommene Entscheide (Phase 38, gelten weiter)
- D-38-01: Review-Hoheit beim Owner; Claude kommentiert, reviewt, labelt und approved NICHTS auf GitHub. Entwuerfe entstehen in raw/. Antworten an den Melder kommen erst nach dem Store-Release (Phase 42, REL-03).
- D-38-02: Der Branch des Beitragenden wird nie veraendert, nie gepusht; kein Patch, kein Force-Push, kein "Allow edits by maintainers".
- Owner-Zusage im PR (11.12., oeffentlich): der PR landet in 0.10.1; die Tool-Beschreibung bleibt wie sie ist (NICHT kuerzen, Budget ist unsere Seite).
- Merge NUR nach woertlicher Owner-Freigabe (`FREIGABE merge antwort=... datum=...` in raw/40-freigaben.txt); der Owner entscheidet die Merge-Methode und die endgueltige Commit-Message am Checkpoint. Jede andere Aussenwirkung (Workflow-Approve noetig? Kommentar?) ebenso nur mit eigener FREIGABE-Zeile.
- 38-RULES.md gilt sinngemaess weiter (Worktree-Disziplin, keine Aenderung an src/tests/docs im Hauptrepo durch diese Phase vor dem Merge, R6 boesartige Dateien nur im Scratchpad, Gates R1, Docker seriell); die Zahlen sind fortgeschrieben: Kopf e774fae statt f1acacaf, Ziel-Basis 78042dc8, Budget 30000, Zellen 28/35, pytest-Stand des PR 9968.

### Gegenpruefung (R9, unveraendert verbindlich)
- Eigene boesartige Dateien ausserhalb von src/ und tests/ (Scratchpad p40/evil/): ZIP-Bombe (hohe Rate im Hauptpart), ZIP64, verschachtelte ZIPs, XML mit DTD/Entity, Polyglot (z.B. PDF-Bytes hinter .docx-Ziel), doppelte Member-Namen in zwei Schreibungen, falsch deklarierte Groesse/CRC, Deflate-Strom laenger als deflateBound, application/octet-stream mit passender Endung, Hauptpart knapp ueber 64 MiB. Erwartung: Ablehnung mit klarer Meldung, kein Schreiben nach Nextcloud.
- NIE die Testhelfer des PR (tests/unit/attachment_bytes.py usw.) als Quelle der Angriffsdateien; Referenz fuer "byte-gleich" ist ein eigener Messlauf gegen v0.10.0 (Tag fd75afa2), nie ein Literal aus dem PR.
- SWITCHES in scripts/check_tool_budget.py und tests/contract/optional_surface.py umfassen den neuen Schalter (im Diff gesehen, im Lauf belegen).
- Admin-Formular zwoelf Felder gegen tests/unit/test_docs_admin_form_truth.py; strings.py-Texte lesen (Versprechen nur, was der Code haelt).

### Live-Validierung
- Rundlauf gegen NC 34 und NC 35: echte Office-, OpenDocument-, PDF- und Bilddatei ersetzen; ETag-Pflicht (veralteter ETag lehnt ab, Datei unveraendert); Schalter aus und an; kombinierter Aufruf content+file lehnt ab. Docker-Regeln aus 38-RULES.md Abschnitt 5 (streng seriell, fremde Container nie anfassen); Fallen aus feedback_connector_testaufbau_fallen.md beachten (Schalter greifen erst nach App-Neustart, Registrierung/HaRP-Schluessel).
- Klassifikations-Freeze: files_update bleibt in seiner Klasse; kein neues Werkzeug.

### Claude's Discretion
- Reihenfolge der Pruefschritte, Aufbau der Angriffsdateien, Wahl der Messpunkte, Aufteilung in Plaene.
- Ob der Review-Worktree wie in 38-RULES.md ueber refs/review/pr54/* laeuft oder einen frischen Namen (z.B. refs/review/pr54/v2 fuer e774fae) bekommt: v2 empfohlen, Methode aus 38-RULES.md Abschnitt 1.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Verfahren und Vorentscheide
- `.planning/phases/38-anhang-ersatz-aus-pr-54/38-RULES.md` - verbindlicher Rahmen (Worktree, Commits, GitHub-Verbote, Gates, Docker, Freigabezeilen); Zahlen wie oben fortgeschrieben
- `.planning/phases/38-anhang-ersatz-aus-pr-54/38-CONTEXT.md` - Owner-Entscheide D-38-01/D-38-02, Q-38-01, die vier Lesebefunde
- `.planning/phases/38-anhang-ersatz-aus-pr-54/raw/` - Freigabezeilen und Antwort-Entwurf aus Phase 38

### Code (PR-Kopf e774fae)
- `src/mcp_connector/tools/attachment_type.py` (neu, 605 Zeilen) - Typpruefung
- `src/mcp_connector/tools/files.py` - update_attachment, _staged_attachment
- `src/mcp_connector/nextcloud/clients/dav.py` - update_file mit Stream, count_versions
- `src/mcp_connector/server/reg_files.py` - zweigeteilte Registrierung
- `src/mcp_connector/config.py`, `entry_exapp.py`, `exapp/admin_settings.py`, `exapp/config_values.py`, `exapp/ui/strings.py` - Schalter-Kette

### Release-Disziplin (fuer spaeter, nicht diese Phase)
- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt` - Form der Freigabezeilen

</canonical_refs>

<specifics>
## Specific Ideas

- PR-Kommentar des Beitragenden vom 12.12. 13:43 ist die Faktenliste, gegen die geprueft wird (vier Punkte plus OPC-Override/Default-Fix mit 2910-Dateien-Messung).
- Der Beitragende hat 16 Dateien im Rebase angefasst und unsere Formulierungen uebernommen (Form zwoelf Felder, test_docs_admin_form_truth "thirteen", test_echo_rule_guard vier Eintraege).

</specifics>

<deferred>
## Deferred Ideas

- ETag-Mitigation (sekundengenaue ETags) ist Phase 41 (ETAG-01), nicht hier; der Anhang-Pfad erbt die dokumentierte Restgrenze zunaechst unveraendert.
- Antworten an den Melder: Phase 42 nach dem Store-Release (REL-03).

</deferred>

---

*Phase: 40-pr-54-anhang-ersatz-review-und-merge*
*Context gathered: 2026-12-12 (Fortschreibung Phase 38 plus Messungen dieser Sitzung)*

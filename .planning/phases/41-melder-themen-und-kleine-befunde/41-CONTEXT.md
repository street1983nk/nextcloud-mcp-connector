# Phase 41: Melder-Themen und kleine Befunde - Context

**Gathered:** 2026-12-12
**Status:** Ready for planning
**Source:** Issue #84 (Excauboi, 12.12.), Issue #59, Befunde der Phase 39 (AR-39-04, 39-08, 39-10/39-12), Owner-Auftrag im Chat "erledige alles im connector".

<domain>
## Phase Boundary

Sieben klar umrissene Nacharbeiten auf dem Stand nach dem Merge von PR #54 (Phase 40): der Instructions-Satz aus #84, die content-zu-text-Umbenennung aus #59, die ETag-Mitigation fuer files_update, und drei kleine Befunde (Kommentar, 480-px-Ueberlauf, Deprecation-Warnung). Kein Release (Phase 42), keine neuen Features.

</domain>

<decisions>
## Implementation Decisions

### INST-01: Server-Instructions-Satz (Issue #84)
- Vorschlag des Melders (gemessen, 3/3 Browser-Spruenge ohne Satz, 0/3 mit Satz, ChatGPT Work-Modus GPT-6.2 Sol): ein Satz direkt nach dem ersten Satz der Instructions. Sein Wortlaut: "Work on this Nextcloud only through these tools. If a request needs something they do not offer, such as sharing details or file versions, tell the user what is missing and stop. Do not open the Nextcloud web interface in a browser unless the user explicitly asks for it: opening a file there can modify it."
- Er stellt uns die Formulierung frei. Vorgabe: so nah wie moeglich an seinem gemessenen Wortlaut bleiben (die Messung gilt fuer DIESEN Text), nur aendern, wenn ein Test oder eine Stilregel es verlangt; Instructions bleiben englisch.
- Harte Grenzen aus dem Issue: mit allen Schaltern bleibt der Satz innerhalb der ersten 512 Zeichen (OpenAI developer-mode guide), tools/list waechst nicht, Tool-Beschreibungen unveraendert.
- Ort: src/mcp_connector/server/__init__.py, instructions=, nach "Read and create content in the user's own Nextcloud."; BASE_INSTRUCTION in tests/contract/test_tool_surface.py zieht mit. Zeichenzahl mit allen Schaltern MESSEN und protokollieren (sein Wert: Satz endet bei Zeichen 361, gesamt 689; nach PR #54 aendert sich der files_update-Zweig der Instructions, also neu messen).
- Die Antwort an den Melder (Dank, angenommen, Bitte um Nachmessung im Workspace) ist Phase 42 (REL-03), nicht hier.

### INST-02: die zwei "Open the file in Nextcloud"-Hinweise
- Fundstellen: src/mcp_connector/documents/zipguard.py:36 (hint="Open the file in Nextcloud to check it; it may be damaged or renamed.") und src/mcp_connector/documents/__init__.py:65 (_DAMAGED_HINT = "Open the file in Nextcloud to check it; it may be damaged or mislabelled.").
- Melder-Hinweis: ein Modell koennte das als Aufforderung lesen, die Weboberflaeche selbst zu oeffnen. Entscheid: Hinweise so umformulieren, dass sie sich eindeutig an den NUTZER richten (z.B. "Ask the user to check the file in Nextcloud ..."), ohne die Diagnose-Information zu verlieren; wenn Tests Hinweistexte pinnen, Tests nachziehen. Ergebnis in beiden Faellen protokollieren.

### READK-01: text statt content (Issue #59)
- Fertiger Stand existiert: Branch test/261211-issue59-text-key (Commit f5006912, Worktree ...-worktrees/issue59): files_read, files_read_as_markdown, notes_read antworten mit text statt content, beide fetch-Leser ziehen mit; files_download bewusst unangetastet (Draht ist Blob-Resource). Suite war 9694/35 gruen.
- Der Branch sitzt auf dem Stand vor PR #54: auf den neuen main rebasen oder cherry-picken (eigener Entscheid des Ausfuehrers), Ergebnis muss gegen den Stand NACH Phase 40 gruen sein.
- Der Melder hat den Testbuild noch nicht bestaetigt; wir liefern trotzdem (Zusage im Issue, Code-Check bestaetigt die Struktur-These: fetch mit text funktioniert in seinem Workspace, die drei Tools mit content nicht). Kein ghcr-Testimage ohne seinen Wunsch.
- CHANGELOG-Hinweis als Breaking-Change-Notiz fuer Clients, die content lesen (Schluessel-Umbenennung in drei Tools).

### ETAG-01: Mitigation sekundengenaue ETags (AR-39-04)
- Befund 39-06: Nextcloud vergibt sekundengenaue ETags; zwei Writes in derselben Sekunde teilen den ETag, files_update nimmt dann einen veralteten ETag an (ab 1 s Abstand korrekt 412). Dokumentiert in docs/threat-model.md:265-269, docs/privacy.md:261, docs/hardening.md:80 plus Sprachfassungen; Abnahmeprogramm kennt ETAG_SECONDS_APART.
- Auftrag: Produktgegenmittel BAUEN, erst messen (Zwei-Writes-Szenario nachstellen), dann Gegenmittel, dann Gegenmessung. Richtungsoffen (z.B. Zweitpruefung ueber getlastmodified/size/fileid-Versionszahl vor dem PUT, oder engere Kopplung an die gelesene Version); Wahl begruenden und die Restgrenze ehrlich dokumentieren (Doku-Stellen oben nachziehen). Der Anhang-Pfad aus PR #54 nutzt dieselben Vorpruefungen (files.py _update_preconditions) und erbt die Mitigation mit; beide Pfade messen.
- Nebenpunkt nur wenn ohne Mehrumfang moeglich: Audit-Grund "unspecified" bei veraltetem ETag (Befund 34-11).

### FIX-01: Kommentar "frozen 27-tool"
- src/mcp_connector/server/__init__.py Zeilen 280 und 283 sagen "frozen 27-tool default registry"; der Standard hat seit 0.10.0 28 Werkzeuge. Zahl VORHER messen (Registry-Count), dann ALLE Stellen pruefen (grep ueber src, tests, docs, READMEs nach "27-tool" und "27 tool"), Regel feedback_tool_aenderung_readme_alle_stellen.

### FIX-02: Adressfeld-Ueberlauf unter 480 px
- Befund 39-08: bei 360 px laeuft die Beschreibung des Feldes "Public address of this connector" rechts aus dem Inhaltsbereich (347 gegen 300 px), weil die Beispieladresse nicht umbricht; ab 480 px weg; alle drei Sprachen; nicht neu in 0.10.0.
- Die Form ist Declarative Settings (Nextcloud rendert, wir liefern nur Text aus strings.py/admin_settings.py): Loesung ueber den Text (umbruchfaehige Beispieladresse, z.B. kuerzen oder Leerstellen/Umbruchgelegenheiten schaffen), KEIN eigenes CSS-Gebastel in fremder UI. Beleg per Playwright in drei Breiten (360/768/1280), hell und dunkel, vorher/nachher (Regeln feedback_nextcloud_ui_screenshots, feedback_owner_abnahme_gemeinsam_playwright fuer die Abnahme am Checkpoint).

### FIX-03: MCPDeprecationWarning validate_token_resource
- Fundort laut 39-10/39-12: deps.py:247-Umgebung (AuthSettings-Aufbau); die Warnung kommt aus dem MCP-SDK (validate_token_resource). Ursache verstehen (SDK-Changelog/Quelle lesen: was ersetzt validate_token_resource, welches Verhalten aendert sich), dann beheben, NICHT per Warnfilter unterdruecken. Gegenprobe: Gesamtlauf der Suite zeigt die Warnung nicht mehr, und die zweite bekannte Warnung (anyio CallSpec2, fremd) bleibt unangetastet dokumentiert.

### Reihenfolge und Querschnitt
- Phase 41 beginnt erst nach dem Merge von Phase 40 (ETAG-01 und INST-01 haengen am neuen Stand; Instructions-Zeichenzahl haengt am files_update-Zweig).
- Gates je Plan wie ueblich (pytest -p no:xdist, Budget, ruff, format, pyright latest, vulture); Tool-Zahlen und Instructions-Laengen messen, nie abschreiben.
- Alle Aenderungen auf main-Arbeitszweigen des Hauptrepos; Push nur mit Owner-Freigabe (Dauerregel), GitHub-Antworten erst Phase 42.
- Threat-Model-Block je Plan (security_enforcement an): u.a. Instructions-Aenderung darf keine Zusage abschwaechen, ETag-Mitigation darf keinen neuen stillen Fehlerpfad oeffnen, Hint-Umformulierung darf Diagnose nicht verlieren.

### Claude's Discretion
- Schnitt der Plaene (sinnvoll: Instructions+Hints zusammen; #59-Rebase eigen; ETag eigen; die drei kleinen Fixes gebuendelt), Waves, konkrete Mess-Skripte.
- Wortfeinheiten der Hints und des Satzes im Rahmen oben.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Issues und Befunde
- Issue #84 (GitHub, Volltext): Vorschlag, Messung, Grenzen, Fundstellen
- Issue #59 (GitHub): Verlauf inkl. unseres Testbuild-Kommentars 7614768161
- `.planning/phases/39-doku-budget-store-release-0-10-0/39-SECURITY.md` (AR-39-04)
- `.planning/phases/39-doku-budget-store-release-0-10-0/39-08-SUMMARY.md` (480-px-Befund, Messwerte)
- `.planning/phases/39-doku-budget-store-release-0-10-0/39-12-SUMMARY.md` (Kandidatenliste mit deps.py:247)

### Code
- `src/mcp_connector/server/__init__.py` (instructions=, Kommentar 280/283)
- `tests/contract/test_tool_surface.py` (BASE_INSTRUCTION)
- `src/mcp_connector/documents/__init__.py:65`, `src/mcp_connector/documents/zipguard.py:36` (Hints)
- `src/mcp_connector/tools/files.py` (_update_preconditions, update, update_attachment)
- `src/mcp_connector/nextcloud/clients/dav.py` (update_file, count_versions)
- `src/mcp_connector/deps.py` (AuthSettings, Umgebung Zeile 247)
- `src/mcp_connector/exapp/ui/strings.py`, `src/mcp_connector/exapp/admin_settings.py` (Adressfeld-Beschreibung)
- Branch `test/261211-issue59-text-key` (f5006912), Worktree `C:/Users/Student/nextcloud-mcp-connector-worktrees/issue59`

</canonical_refs>

<specifics>
## Specific Ideas

- #84-Messtabelle: 3/3 Spruenge ohne Satz je Anfrage, 0/3 mit; Papierkorb-Anfrage generalisiert 0/2; normale Tool-Anfragen unveraendert korrekt.
- Der Melder will nach einem Release mit dem Satz in seinem Workspace nachmessen; das stuetzt REL-03 in Phase 42.

</specifics>

<deferred>
## Deferred Ideas

- files_move (#52), notes_update (#58): eigene spaetere Milestones.
- ghcr-Testimage fuer #59: nur auf Melder-Wunsch.
- Instructions-Lokalisierung: v1 bleibt englisch.

</deferred>

---

*Phase: 41-melder-themen-und-kleine-befunde*
*Context gathered: 2026-12-12*

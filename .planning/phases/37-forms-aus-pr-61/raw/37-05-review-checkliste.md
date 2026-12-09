# Review-Checkliste Forms, Entwurf für den Owner

Raster für die Prüfung der Forms-Familie. Bleibt lokal in `raw/`, geht nicht auf GitHub.

**Wichtig zum Stand:** Diese Liste war als Prüfliste vor dem Review eines kommenden PR
gedacht. Der Forms-Code ist aber längst da: Pull Request #65 (Autor Excauboi) ist als
`aa163e0e` gemergt, der Sicherheitsvertrag dazu liegt seit `01186995` auf `main`. Die Liste
ist deshalb kein Vorab-Raster mehr, sondern das Raster, gegen das 37-07 (statische Prüfung)
und 37-08 (Live-Vergleich) den **gemergten** Code prüfen. Wo das Audit vom 06./07.12.2026
einen Punkt schon belegt hat, steht die Eintrags-Id aus `37-SECURITY.md` dabei. Das ersetzt
die eigene Gegenprobe nicht (R9), es sagt nur, was schon einmal geprüft wurde.

Owner-Entscheide, die in dieser Liste stecken, wörtlich aus `raw/37-freigaben.txt`:

- `ENTSCHEID Q-37-01 antwort=ja, Forms ohne eigenen Admin-Schalter, abschaltbar nur über das Bundle forms (E-v1.9-04)`
- `ENTSCHEID Q-37-03 antwort=ja, Datei-Antworten von Forms gegen kein-ki prüfen wie Tables-Linkzellen (D-28-14)`
- `ENTSCHEID Q-37-04 antwort=ja, PATCH nur mit Positivliste title, description, isRequired und Zähl-Pin EXPECTED_PATCH_CALLS`
- `ENTSCHEID Q-37-04-nachtrag antwort=Positivliste title, description am Formular und isRequired, name an der Frage`

## A. Keine Freigabe, kein öffentlicher Link (FORM-05, D-37-01)

- [ ] Kein Pfad mit `/shares` oder `/share` in `src/`, die vorhandene Nadel bleibt grün, ohne neue Ausnahme für Forms.
  - Wie wir es prüfen: eigener AST-Lauf über `src/`, dazu `FORMS_ROUTES` im Gate `tests/contract/test_no_destructive_calls.py` (drei Nadeln, jede mit Gegenbeweis-Zeile).
  - Was ein Fund heißt: Muss-Befund. Eine Freigaberoute im Connector widerspricht FORM-05 unmittelbar.
- [ ] Kein `/api/v3/token`, kein `shareHash`, kein `permitAllUsers`, `showToAllUsers`, `access`, `isAnonymous`, `embed` als gesendeter Schlüssel.
  - Wie wir es prüfen: Verbotsliste über die gesendeten Schlüssel, nicht über Vorkommen im Text.
  - Was ein Fund heißt: Muss-Befund, wenn gesendet; Hinweis, wenn nur gelesen und nicht projiziert.
- [ ] Antwortprojektion von `forms_browse` ohne `shares`, Link-Tokens und `access`.
  - Wie wir es prüfen: gepflanzte Link-Freigabe in der Fixture, Gegenprobe, dass der Token nicht in der Antwort steht (37-07).
  - Was ein Fund heißt: Muss-Befund. Vorbelegt durch `T-37-PR-*`, aber eigenständig zu wiederholen.
- [ ] Positivbeleg nach `forms_create`: `GET forms/{id}` liefert dem Eigentümer `shares == []` und `access` false/false.
  - Wie wir es prüfen: Integrationslauf, nicht nur Abwesenheit von Code.
  - Was ein Fund heißt: Muss-Befund. Ein neues Formular darf nie veröffentlicht entstehen.

## B. Antworten an die Forms-Rechte gebunden (FORM-03, D-37-02)

- [ ] Antworten nur über `GET /api/v3/forms/{id}/submissions` und `.../submissions/{sid}`, kein `fileFormat`, kein `/export`, kein Lesen der verknüpften Datei.
  - Wie wir es prüfen: Positivliste der erlaubten Aufrufformen, Muster `ALLOWED_FORMS_ROUTES`.
  - Was ein Fund heißt: Muss-Befund, weil ein Export die Rechteprüfung je Antwort umgeht.
- [ ] Keine eigene Rechteentscheidung: kein Verzweigen auf `permissions`, `ownerId` oder Gruppen.
  - Wie wir es prüfen: die Referenzmatrix zeigt, dass `permissions` geschönt ist (`subself` trägt `results` und sieht trotzdem nur die eigene Antwort). Wer darauf verzweigt, baut auf Sand.
  - Was ein Fund heißt: Muss-Befund. 403 von Forms wird zu einem Satz ohne Wiederholung.
- [ ] Kein Admin- oder Systemkontext, nur `deps.resolve_clients(ctx)`.
  - Wie wir es prüfen: Aufrufpfad des Clients, keine zweite Kennwortquelle.
  - Was ein Fund heißt: Muss-Befund.
- [ ] `limit` immer gesetzt, Höchstwert im Connector, `truncated` und `next` aus `filteredSubmissionsCount`.
  - Wie wir es prüfen: Lesen des Clients plus Gegenprobe mit großer Antwortmenge.
  - Was ein Fund heißt: Soll-Befund. **Achtung Lücke:** Seiten und Kappung sind in FORM-01 nicht gemessen (A6), die erwarteten Werte stehen also nicht in der Referenzmatrix.
- [ ] Rollen-Abdeckung deckungsgleich mit der Referenzmatrix, mit `subself` und `admin` als Negativfällen.
  - Wie wir es prüfen: Live-Vergleich in 37-08 gegen `raw/37-05-referenzmatrix.md`, Abschnitt "Rolle gegen Route". Die erwarteten Werte gelten zeichengleich für NC 34 und NC 35 und für Forms 5.3.8 und 5.4.5.
  - Was ein Fund heißt: Zeigt der Connector in einer Zelle **mehr** als die Matrix, ist das ein Sicherheitsbefund, der Teil B anhält (37-RULES Abschnitt 11). Weniger Sicht ist ein Hinweis.

## C. Nur Neuanlage, nichts Bestehendes ändern (FORM-04, FORM-06, D-37-03)

- [ ] Schreibende Aufrufe nur `POST forms` (ohne `fromId`), `PATCH forms/{neue id}`, `POST forms/{neue id}/questions`, `PATCH .../questions/{neue qid}`, `POST .../options`.
  - Wie wir es prüfen: Positivliste plus Nachweis, dass jede Id aus der Antwort desselben Aufrufs stammt.
  - Was ein Fund heißt: Muss-Befund, sobald ein Parameter eine bestehende Formular- oder Frage-Id annehmen kann.
- [ ] PATCH-Schlüssel als feste Positivliste.
  - Wie wir es prüfen: gepflanzte Schlüssel `ownerId`, `access`, `state`, `path`, `confirmationEmailEnabled` müssen das Gate rot machen. Maßstab ist `ENTSCHEID Q-37-04-nachtrag`: `title` und `description` am Formular, `isRequired` und `name` an der Frage. Im Code sind das `FORM_PATCH_KEYS` und `QUESTION_PATCH_KEYS`.
  - Was ein Fund heißt: Jeder Schlüssel außerhalb dieser Liste ist ein Muss-Befund. Der zusätzliche Schlüssel `name` ist durch den Nachtrag vom 30.11. gedeckt und steht als `T-37-F-05` CLOSED.
- [ ] **Fragenbeschreibung** (Open Question 6): Forms kennt an der Frage ein Feld `description` bis 4096 Zeichen, #61 nennt es nicht.
  - Wie wir es prüfen: Suche nach `description` in den Fragenparametern und in der PATCH-Positivliste.
  - Was ein Fund heißt: Wird das Feld angeboten, ohne begründet zu sein, ist das ein Soll-Befund. Als PATCH-Schlüssel an der Frage ist es nur zulässig, wenn ein Owner-Entscheid es ausdrücklich nennt; `Q-37-04-nachtrag` nennt es **nicht**, also wäre es dort ein Muss-Befund.
- [ ] Zähl-Pin für den ersten PATCH im Projekt.
  - Wie wir es prüfen: `ENTSCHEID Q-37-04` verlangt `EXPECTED_PATCH_CALLS` nach dem Muster `EXPECTED_PUT_CALLS` (heute 8). Geliefert ist etwas anderes: `PATCH_HOME` und `PATCH_CALLER` binden die eine PATCH-Stelle an `nextcloud/clients/forms.py` und `create_form`.
  - Was ein Fund heißt: Kein Muss-Befund, weil die gelieferte Bindung strenger ist als ein Zähler (so auch `T-37-F-06` CLOSED). Zu prüfen bleibt, dass die Gegenprobe "eine PATCH mehr wird rot" wirklich greift.
- [ ] Vorprüfung aller Eingaben vor dem ersten POST: acht Typen, Optionen nur bei `multiple`, `multiple_unique`, `dropdown` und dort Pflicht, Längengrenzen, leere Texte. Ein Fehler kostet null Anfragen.
  - Wie wir es prüfen: Gegenprobe mit ungültiger Eingabe, Zählung der ausgehenden Anfragen.
  - Was ein Fund heißt: Soll-Befund, wenn eine ungültige Eingabe Anfragen auslöst.
- [ ] Teilerfolg: Abbruch an Schritt k nennt `form_id`, Link, Zahl und Indizes der angelegten Fragen und den fehlgeschlagenen Schritt, ohne DELETE und ohne zweiten Versuch.
  - Wie wir es prüfen: Unit-Test je Abbruchstelle. **Achtung Lücke:** der Abbruch mitten in der Kette ist live nicht gemessen; aus FORM-01 ist nur der Normalfall belegt (F1 mit 8 Fragen kostet 14 Anfragen, F2 bis F5 je 4).
  - Was ein Fund heißt: Ein DELETE oder ein zweiter Versuch ist ein Muss-Befund.
- [ ] Annotationen: `forms_create` als `CREATE_ONLY` in `CREATE_TOOLS`, `forms_browse` `READ_ONLY`, die PATCHes im Docstring begründet.
  - Wie wir es prüfen: Lesen der Registrierung und der Annotationen.
  - Was ein Fund heißt: Soll-Befund.
- [ ] Keine Einreich-Route (`POST .../submissions`, `.../submissions/files`), kein `PUT`.
  - Wie wir es prüfen: Verbotsliste, `EXPECTED_PUT_CALLS` bleibt bei 8.
  - Was ein Fund heißt: Muss-Befund.

## D. Budget (Muss-Punkt 4)

Live gemessen am **2026-12-09** im Worktree `forms-37` mit
`uv run --no-sync python scripts/check_tool_budget.py`:

| Größe | Wert |
|---|---|
| alle Schalter an | 25899 Bytes, 35 Werkzeuge, Budget 26000 |
| Rest bis zur Decke | **101 Bytes** |
| Standardzustand | 19549 Bytes, 28 Werkzeuge |
| größtes Werkzeug | `files_upload` 1377 Bytes |
| `forms_create` | 1305 Bytes, also unter der Decke von 1400 |

- [ ] Beide Forms-Werkzeuge je unter 1400 Bytes.
  - Wie wir es prüfen: die Messung oben, erneut am Prüfstand von 37-07.
  - Was ein Fund heißt: erfüllt. `forms_create` liegt mit 1305 Bytes 95 Bytes unter der Decke.
- [ ] Gesamtbudget nicht rot.
  - Wie wir es prüfen: dieselbe Messung. Mit 101 Bytes Rest ist das Budget praktisch voll; A7 aus 37-RESEARCH.md (25900 bis 26700 erwartet) ist damit bestätigt.
  - Was ein Fund heißt: Jede weitere Werkzeugbeschreibung kippt das Gate. Die Decke von 1400 wird nicht gehoben, die Neuverankerung ist der Checkpoint `budget-e1` in 37-10 (E-v1.9-03, Hausregel E1: gemessener Endstand plus 15 Prozent, auf die nächsten 500 aufgerundet). Ohne diesen Checkpoint ist jede Budgetänderung ein R1-Bruch.

## E. Fremdtext und Injektion (Muss-Punkt 5, FORM-06)

- [ ] `docs/threat-model.md` nennt Antwort-, Fragen- und Optionstexte fremder Formulare und Anzeigenamen als nicht vertrauenswürdige Eingabe, dazu was eine eingeschleuste Anweisung erreichen kann und was nicht.
  - Wie wir es prüfen: Lesen des Absatzes gegen das Muster "Text from shared task lists".
  - Was ein Fund heißt: Soll-Befund. Stand: `T-37-F-03` CLOSED, der fehlende vierte Punkt ist nachgezogen.
- [ ] Datei-Antworten gegen den `kein-ki`-Guard, Tabellenpfad nie ausgegeben (`ENTSCHEID Q-37-03`).
  - Wie wir es prüfen: eigene Probe mit getaggter Datei; eine Datei-Antwort auf eine getaggte Datei muss wie eine leere Antwort aussehen, wie bei Tables-Linkzellen (D-28-14).
  - Was ein Fund heißt: Muss-Befund, weil der Entscheid ausdrücklich ja sagt. Stand: `T-37-F-02` CLOSED.
- [ ] Werkzeugtexte ohne Zusicherungen (Issue #53), `test_tool_text_assurances.py` grün.
  - Wie wir es prüfen: Gate-Lauf.
  - Was ein Fund heißt: Soll-Befund.

## F. Bundle, Audit, Struktur (FORM-02)

- [ ] Kein eigener Admin-Schalter, `BUNDLE_TOOLS["forms"] == {"forms_browse", "forms_create"}`, `NC_MCP_DISABLED_TOOLS=forms` getestet.
  - Wie wir es prüfen: Prüfung mit frischem Interpreter wie in `test_tool_bundles.py`.
  - **Stand 09.12.2026, geprüft: es gibt einen Schalter.** `ENV_FORMS = "NC_MCP_FORMS"` in `config.py` mit `forms_enabled()`, Auslieferungszustand aus, fail-closed, dazu `server/opt_forms.py` (dasselbe Muster wie `opt_profile_fields.py`). `ENTSCHEID Q-37-01` sagte "kein eigener Admin-Schalter, abschaltbar nur über das Bundle".
  - Was ein Fund heißt: Das ist eine Abweichung, aber **in die strenge Richtung**, und sie ist im Sicherheitsvertrag bereits so bewertet ("geliefert ist ein eigener Schalter plus Admin-Haken, also die strengere Fassung"). Also **kein** neuer Befund. Die frühere Fassung dieses Punkts ("ein Schalter ist ein Abweichungsbefund") war zu grob und hätte einen Fehlalarm erzeugt.
- [ ] `capabilities.has("forms")` plus `apiVersions` enthält `v3`, Hinweissatz bei fehlendem Forms, Unit-Test ohne Forms-Anfrage.
  - Wie wir es prüfen: Lesen plus Unit-Test. **Achtung Lücke:** der Zustand "Forms nicht installiert" ist in FORM-01 **nicht** gemessen (A2, Lücke 1 der Referenzmatrix). Der Hinweistext hat damit keine Messgrundlage, nur eine Annahme.
  - Was ein Fund heißt: Soll-Befund. Zusätzlich offen: `T-37-F-08` (eine negative Capabilities-Antwort wird 60 s gehalten) wartet auf einen Owner-Entscheid.
- [ ] `PARAM_ALLOWLIST` und `FORBIDDEN_PARAMS` passend gesetzt.
  - Wie wir es prüfen: Abgleich der Namen in `audit/allowlist.py`, Inhaltsfelder gehören in `FORBIDDEN_PARAMS`.
  - **Stand 09.12.2026, geprüft und strenger als verlangt:** `forms_browse` zeichnet genau `form_id`, `submissions`, `limit`, `offset` auf, `forms_create` **keinen einzigen** Parameternamen.
  - Was ein Fund heißt: erfüllt, kein Befund.
- [ ] Die Provider-Id `forms` ist klassifiziert.
  - Wie wir es prüfen: `tests/contract/provider_classes.py` beschreibt je Provider-Id, was ein Treffer nennt; `tests/integration/test_provider_classes_live.py` hält die Liste der Instanz dagegen und wird rot, sobald ein live gemeldeter Anbieter dort fehlt. Die Kategorien der Id-Auflösung stehen getrennt davon in `src/mcp_connector/provider_map.py` (`PROVIDER_KINDS`).
  - **Stand 09.12.2026, live geprüft: erfüllt.** `forms` ist in `provider_classes.py` klassifiziert ("nennt ein Formular mit Titel und verlinkt auf /apps/forms/<hash>, ohne Attribute"). Auf NC 35 ist der Live-Test grün. `PROVIDER_KINDS` führt `forms` nicht, das ist richtig und die sichere Seite: ein unbekannter Anbieter wird zu `url`, statt geraten zu werden.
  - **Berichtigung zweier früherer Fassungen dieses Punktes:** die erste nannte nur `provider_classes.py` ohne Pfad; die zweite (37-07) behauptete, die Datei gebe es nicht, weil ich nur unter `src/` gesucht hatte. Sie liegt unter `tests/contract/`.
  - Was ein Fund heißt: Rot wird der Live-Test, wenn ein Anbieter der Instanz dort fehlt. Auf NC 34 ist er rot, aber durch `profile_fields.directory` der Profile-Fields-App, nicht durch Forms.
- [ ] R1-Gates grün, DE/EN/FR in README und CHANGELOG, Fakten in den READMEs stimmen.
  - Wie wir es prüfen: Gate-Lauf plus README-Faktencheck.
  - Was ein Fund heißt: Soll-Befund.

## G. Gegenproben, die Claude selbst fährt

Vorschau auf 37-07 und 37-08, nach R9 immer mit eigenem Programm und nie mit den Tests der
Umsetzung:

- [ ] Nadel-Scan mit eigenem AST-Scanner über `src/`, kein Import eines Forms- oder OCS-Moduls des Connectors.
- [ ] Gepflanzter Link-Token in der Projektion von `forms_browse`, Gegenprobe, dass er nicht austritt.
- [ ] Gepflanzte PATCH-Schlüssel außerhalb der Positivliste, Gegenprobe, dass das Gate rot wird.
- [ ] Live-Vergleich je Rolle gegen `raw/37-05-referenzmatrix.md`, auf NC 34 und NC 35.
- [ ] Jede Gegenprobe mit Positivkontrolle im selben Lauf, damit ein stummer Test nicht als grün durchgeht.

Zur Drosselung (Fallgrube 5) gibt es **keine** eigene Messung: auf beiden Testinstanzen stand
`BRUTEFORCE schutz=false`. Wie streng `forms_browse` mit unbekannten Ids umgehen muss, ist
damit nicht aus eigener Messung beantwortet, sondern nur aus dem Forms-Quelltext
(`ThrottleFormAccessMiddleware`). Das ist in 37-07 als Annahme zu kennzeichnen.

---

Dieser Entwurf geht nicht auf GitHub. Befunde zum Pull Request schreibt 37-09 als eigenen
Entwurf, und der Owner postet selbst.

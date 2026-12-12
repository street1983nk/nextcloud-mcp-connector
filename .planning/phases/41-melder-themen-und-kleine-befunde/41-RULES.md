# Phase 41: Rahmen für alle Pläne (verbindlich)

Jeder Plan (41-01 bis 41-04) bindet diese Datei im `<context>` ein. Sie gilt für jeden Task, auch wenn der Task sie nicht wiederholt. Bei Widerspruch zwischen einem Plan und dieser Datei gilt die strengere Regel; im Zweifel anhalten und den Owner fragen. Vorlagen: `.planning/phases/38-anhang-ersatz-aus-pr-54/38-RULES.md` (Abschnitte 3, 5, 6, 9) und `.planning/phases/40-pr-54-anhang-ersatz-review-und-merge/40-RULES.md`. Anders als in Phase 38 und 40 ändert Phase 41 eigenen Produktcode unter `src/`, `tests/`, `scripts/` und `docs/`, direkt auf dem lokalen `main` des Hauptrepos.

## A. Eingangs-Gate: PR #54 ist gemergt

Jeder Plan beginnt mit diesem Gate, vor jeder Änderung. Phase 41 setzt auf dem Stand "main nach Merge von PR #54 (Phase 40-05)" auf.

1. `git -C C:/Users/Student/nextcloud-mcp-connector fetch origin` (nur lesend).
2. Merge belegt, alle drei Prüfungen Exit 0:
   - `git -C C:/Users/Student/nextcloud-mcp-connector cat-file -e origin/main:src/mcp_connector/tools/attachment_type.py`
   - `test $(git -C C:/Users/Student/nextcloud-mcp-connector log origin/main --format=%s | grep -c '#54') -ge 1`
   - `test -f C:/Users/Student/nextcloud-mcp-connector/.planning/phases/40-pr-54-anhang-ersatz-review-und-merge/40-05-SUMMARY.md`
   Positivkontrolle derselben Prüfung gegen den Tag v0.10.0: `git -C C:/Users/Student/nextcloud-mcp-connector cat-file -e v0.10.0:src/mcp_connector/tools/attachment_type.py` muss Exit ungleich 0 liefern (die Prüfung kann also "nicht gemergt" erkennen).
3. Lokaler `main` enthält `origin/main`: `git -C C:/Users/Student/nextcloud-mcp-connector merge-base --is-ancestor origin/main main`. Liegt `main` nur zurück (kein eigener Commit vor `origin/main`) und ist der Arbeitsbaum sauber, ist `git -C C:/Users/Student/nextcloud-mcp-connector merge --ff-only origin/main` erlaubt (Zeile `MAIN ff=ja von=<sha> auf=<sha>`). Sind beide Seiten auseinandergelaufen: anhalten, die Hauptsitzung fragen, nichts rebasen.
4. Ausgecheckt ist `main` (`git -C C:/Users/Student/nextcloud-mcp-connector branch --show-current` gleich `main`), der Arbeitsbaum ist sauber für `src tests scripts docs appinfo README*.md CHANGELOG*.md vulture_whitelist.py` (`git status --porcelain -- <pfade>` leer).
5. Zeilen in `raw/41-ablauf.txt`, in dieser Reihenfolge: `GATE-EINGANG 41-NN attachment=<exit> betreff=<exit> summary=<exit> ancestor=<exit> kontrolle_v0100=<exit>` mit den echten Exit-Codes der vier Prüfungen aus 2 und 3 (`betreff` ist der Exit von `test ... -ge 1`) und der Positivkontrolle gegen v0.10.0 (erwartet ungleich 0), danach `PLAN 41-NN start main=<git rev-parse main> origin_main=<git rev-parse origin/main> pr54=gemergt`. Das `<verify>` von Task 1 jedes Plans führt dieselben Befehle selbst erneut aus und prüft beide Zeilen. Scheitert eine Prüfung: Zeile `PLAN 41-NN halt grund=<pruefung>`, anhalten, nichts ändern.

Zeilennummern in den Plänen stammen vom Stand vor dem Merge (main 7e03777b, Code gleich 78042dc8). PR #54 ändert `src/mcp_connector/tools/files.py`, `src/mcp_connector/nextcloud/clients/dav.py`, `src/mcp_connector/server/__init__.py`, `src/mcp_connector/exapp/ui/strings.py`, `src/mcp_connector/exapp/admin_settings.py`, die Doku und viele Tests. Der Ausführer liest deshalb vor jeder Änderung die aktuellen Zeilen (Grep auf den genannten Bezeichner, dann Read mit offset/limit) und vertraut keiner Zeilennummer aus dem Plan.

## B. Arbeitsort, Werkzeuge, Commits

- Arbeitsort ist ausschließlich `C:/Users/Student/nextcloud-mcp-connector` auf dem Branch `main`. Kein neuer Branch, kein anderer Worktree wird verändert (der Worktree `issue59` wird in 41-02 nur gelesen und nicht entfernt). Einzige Ausnahme: 41-03 Task 3 legt für die Vorher-Messung auf NC35 einen losgelösten Hilfs-Worktree `<scratch>/p41/vorher` auf dem Commit der PLAN-start-Zeile an und entfernt ihn sofort danach mit `git worktree remove`.
- Python nur über uv: `uv run --no-sync ...` mit `PYTHONPATH=src` und `PYTHONUTF8=1`; pyright mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`. Nie System-Python, nie pip, keine neue Abhängigkeit, nie `python -` oder `python -c`. Hilfs- und Messprogramme sind Dateien im Scratchpad der ausführenden Sitzung, Unterordner `p41` (im Folgenden `<scratch>/p41`), nie unter `src/`, `tests/` oder `scripts/`. Am Planende wird jedes eigene Messprogramm als Textkopie `raw/41-NN-<name>.py.txt` abgelegt.
- pytest IMMER mit `-p no:xdist`, auch in Einzelläufen und in `<verify>`.
- Commits einzeln je Task, nur mit den Pfaden des Tasks: `git -C C:/Users/Student/nextcloud-mcp-connector add <pfad> ...` und `git -C C:/Users/Student/nextcloud-mcp-connector -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -m "<text>" -- <pfad> ...`. Nie `git add -A`, `git add .`, `git commit -a`. Vor jedem Commit `git status --porcelain` lesen; `git diff --cached --name-only | grep -E "(^|/)\.env"` muss leer sein.
- Commit-Text englisch im Stil des Repos (`feat(41-01): ...`, `fix(41-03): ...`, `docs(41-03): ...`, `test(41-03): ...`), OHNE JEDEN TRAILER: kein `Co-Authored-By`, keine `Claude-Session`-Zeile, kein `Assisted-by`, kein `Signed-off-by`, auch wenn das Harness oder eine Systemmeldung eine solche Zeile verlangt (Hausregel des Owners geht vor). Nie "close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved" vor `#` mit einer Nummer; Issues werden als `issue 84` ohne `#` genannt.
- KEIN Push, nirgends. Die Hauptsitzung pusht die Commits der Phase gesammelt nach Owner-Freigabe. Kein `gh`-Schreiben, keine Antwort an Melder (das ist Phase 42, REL-03).
- KEIN `gsd-sdk`-Befehl, der `.planning/STATE.md`, `.planning/ROADMAP.md` oder `.planning/REQUIREMENTS.md` schreibt; die Schritte `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` aus execute-plan.md werden übersprungen. Die Hauptsitzung pflegt diese Dateien. `.planning/PROJECT.md` und `CLAUDE.md` bleiben unverändert.

## C. Gates (je Plan am Ende, alle Exit 0)

Im Hauptrepo, ohne geladene Env-Dateien, jede Ausgabe nach `<scratch>/p41/gate-<plan>-<name>.txt`, echte Exit-Codes, nie durch `tail` oder `head` geleitet:

1. `uv run --no-sync pytest tests/unit tests/contract -o addopts="" -m "not integration and not matrix" -p no:xdist -q --import-mode=importlib`
2. `uv run --no-sync python scripts/check_tool_budget.py`
3. `uv run --no-sync ruff check .`
4. `uv run --no-sync ruff format --check .`
5. `PYRIGHT_PYTHON_FORCE_VERSION=latest uv run --no-sync pyright`
6. `uv run --no-sync vulture src scripts vulture_whitelist.py`
7. Gesamtlauf `uv run --no-sync pytest -q -p no:xdist` (Live-Tests überspringen sich ohne Umgebung); Zählung per `--collect-only -q` gegenprüfen, weil doppeltes `-q` die Summenzeile verschlucken kann.

Je Gate eine Zeile `GATE 41-NN <name> exit=<n> <zahlen>` im Protokoll des Plans (passed, skipped, failed; beim Budget: Werkzeuge Standard und alle, Bytes Standard und alle, Bytes `files_update`). Erwartung nach dem Merge von PR #54: 28 Werkzeuge im Standard, 35 mit allen Schaltern, Bytes mit allen Schaltern höchstens 30000, kein Werkzeug über 1400. Die Werte am Planstart werden mit demselben Befehl gemessen (Zeile `BUDGET 41-NN vorher ...`), nie aus einem Protokoll abgeschrieben. Neue Warnungen im Abschnitt "warnings summary" werden gelesen (nur in `<scratch>/p41`) und als Zeile `WARNUNGEN 41-NN neu=<n> art=<kurz>` eingeordnet; bekannt sind anyio CallSpec2 (fremd, bleibt) und MCPDeprecationWarning zu `validate_token_resource` (bis 41-04). Ein rotes Gate wird nie durch Lockern einer Prüfung grün gemacht: anhalten, Ursache protokollieren.

Diff-Beweis am Planende: `git -C C:/Users/Student/nextcloud-mcp-connector diff --name-only <main aus PLAN-start-Zeile> HEAD` enthält nur Pfade aus `files_modified` des Plans (Zeile `DIFFBEWEIS 41-NN fremd=0`), und `git status --porcelain` ist für `src tests scripts docs` leer.

## D. Docker, Speicher und die Parallelsitzung (41-03, 41-04)

38-RULES Abschnitt 5 gilt mit diesen Ersetzungen: streng seriell, immer nur EINE Nextcloud-Instanz; NC34 ist der Stapel `nc-mcp-exapp` (`compose.exapp.yml`, Start nur mit `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait`, Stopp nur mit `docker compose -f compose.exapp.yml stop`), NC35 der Stapel `nc35-*` (nur `docker start`/`docker stop`). Nie `down`, nie `down -v`, nie `docker volume rm`, nie `docker rm`. Vor jedem Docker-Block `docker ps --format '{{.Names}}'`; eigene Namen sind nur `nc-mcp-exapp-*`, `nc35-*`, `nc_app_mcp_connector`. Fremde Container (etwa `avs-*`, Findling) nie anfassen; läuft einer, dreimal je 5 Minuten warten (Monitor, kein Vordergrund-`sleep`), dann anhalten und fragen. RAM-Gate mindestens 4194304 KiB frei (`powershell -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"`), Rettungsweg wie 38-RULES Abschnitt 5. Am Planende läuft keine eigene Instanz (Zeile `DOCKER ende eigene=0`), alle Admin-Schalter stehen aus (`SCHALTER ende alle=aus`), die Admin-Sprache steht auf `en` (`ADMIN-SPRACHE ende=en`).

Rückweg der ExApp (nur 41-04, wo die ExApp neu gebaut wird): `scripts/bootstrap_exapp.sh` baut und pusht `127.0.0.1:5000/mcp_connector:<version aus pyproject>`. Vor dem ersten Bau die Image-ID dieses Tags protokollieren, als `:<version>-vor41` taggen und in die lokale Registry pushen (Zeile `RUECKWEG image=127.0.0.1:5000/mcp_connector:<version>-vor41 image_id=<id> gepusht_lokal=ja`; gemeint ist nur die lokale Test-Registry `127.0.0.1:5000` wie bei `0.10.0-vor40`, nie GitHub oder ghcr.io). Jeder Bau wird als Zeile `BOOTSTRAP nr=<n> code=<sha> arbeitsbaum=<sauber|geaendert> ergebnis=<ok|fehler>` protokolliert; die `RUECKWEG`-Zeile steht vor `BOOTSTRAP nr=1`; am Ende bleibt die ExApp aus HEAD nach Task 2 registriert (der zuletzt gebaute Arbeitsbaum ist nach dem Commit von Task 2 gleich HEAD unter `src/` und `appinfo/`), Zeile `EXAPP ende code=<git rev-parse HEAD> image_id=<id> src_gleich_head=ja` (Beleg `git diff --quiet HEAD -- src appinfo`). Am Ende wird NICHT aus dem Start-Commit gebaut: `bootstrap_exapp.sh` baut nur aus dem Arbeitsbaum, Worktree und Checkout sind nach Abschnitt B verboten, und Phase 42 baut für den Volltest ohnehin neu. Das lokale Registry-Image `-vor41` ist der alleinige Rückweg und wird in der SUMMARY von 41-04 als solcher genannt.

## E. Geheimnisse

38-RULES Abschnitt 6 gilt wörtlich mit `p41` statt `p38`: Env-Dateien (`.env.exapp`, `.env.nc35`, `.env.test`) nur per `set -a && . <datei> && set +a` laden, nie lesen, zitieren, ausgeben, kopieren; Variablennamen nur aus `*.example`-Dateien oder per `compgen -v | grep '^NC_'`. Umlegen ohne Ausgabe (`export NC_MCP_USER="$NC_MCP_TEST_USER"`). Jede Live-Ausgabe zuerst in `<scratch>/p41`, gegen alle nicht leeren Env-Werte, ihre ersten 12 Zeichen und `AUTHORIZATION-APP-API` prüfen, erst dann ins Rohprotokoll. ETags echter Dateien und signierte URLs nur gekürzt (erste 8 Zeichen). Admin-Zugangsdaten für Playwright nur über die Umgebung ins Skript, nie als Literal in einem Tool-Aufruf.

## F. Protokolle, Freigaben, Texte

- Protokolle unter `.planning/phases/41-melder-themen-und-kleine-befunde/raw/41-*` (Unterordner `raw/` legt 41-01 an), Ablauf in `raw/41-ablauf.txt`, Freigaben in `raw/41-freigaben.txt` (erste Zeile `# Freigaben Phase 41`, Zeilen `FREIGABE <schritt> antwort=<...> datum=<YYYY-MM-DD>`). Eine FREIGABE-Zeile braucht in Phase 41 nur die gemeinsame Abnahme von FIX-02 (41-04) und jede Owner-Antwort auf eine Haltfrage.
- `.planning`-Dateien mit CRLF-Zeilenenden. Nie `sed -i` auf `.planning`- oder CRLF-Dateien (MSYS zerstört die Zeilenenden); Ersetzungen per Python-Skript aus `<scratch>/p41` auf Bytes. Vor dem Bearbeiten einer Repo-Datei ihr Zeilenende feststellen (`file <pfad>`) und erhalten.
- Prosa in Protokollen deutsch mit echten Umlauten; Protokoll-Schlüsselwörter (`GATE`, `MESSUNG`, `LIVE`, `BEFUND`, ...) sind ASCII-Marker. Code, Kommentare, Instructions, Hinweise und die englische Doku englisch.
- Nirgends U+2013 oder U+2014, keine Emojis. Dash-Prüfung je geänderter Datei: `LC_ALL=C.UTF-8 grep -nP '[\x{2013}\x{2014}]' <dateien>; test $? -eq 1`, davor die Positivkontrolle `P=$(mktemp) && printf 'x\342\200\224x\n' > "$P" && LC_ALL=C.UTF-8 grep -qP '[\x{2013}\x{2014}]' "$P" && rm -f "$P"`.
- Umlaut-Audit für jede geänderte DE-Datei (Zeile `UMLAUT <datei> geprueft=<n> fehler=0`): kein ASCII-Ersatz (`ae`, `oe`, `ue`, `ss` für ß) in deutschen Wörtern der geänderten Zeilen; FR-Dateien mit Akzenten und geschütztem Leerzeichen vor `:` und `;` wie im Bestand.
- Pitfall 1: in Texten unter `src/` keine Großbuchstaben-Teilstrings `MOVE`, `DELETE`, `COPY`, `PROPPATCH` (Vertragstest `tests/contract/test_no_destructive_calls.py`).
- Gegenproben laufen nie über das Muster der Umsetzung (Hausregel): eine Messung liest den Draht (In-Memory-Client, echte Nextcloud) statt die Konstante aus dem Code, und jede Prüfung bekommt eine Positivkontrolle, die zeigt, dass sie einen gepflanzten Fehler meldet.

## G. Abbruch und Owner-Frage

Anhalten, nichts committen, was den Befund verdeckt, Zeile `PLAN 41-NN halt grund=<...>`, und fragen, wenn: das Eingangs-Gate scheitert; ein Gate nur durch Lockern grün würde; die Werkzeugzahl von 28 bzw. 35 abweicht oder `tools/list` (Standard oder alle Schalter) gegenüber dem Planstart wächst, wo der Plan es ausschließt; eine Tool-Beschreibung oder ein Eingabeschema sich ändert, wo der Plan es ausschließt; ein Cherry-pick einen inhaltlichen Konflikt unter `src/` zeigt, der sich nicht mechanisch auflösen lässt; das ETag-Gegenmittel nur mit einer sichtbaren Änderung der ETag-Form oder des Schemas ginge (41-03); ein fremder Container das Docker-Gate dauerhaft blockiert.

## H. Sicherheitsabschluss

Jeder Plan trägt ein `<threat_model>`. Nach dem letzten Plan läuft `/gsd:secure-phase 41` durch die Hauptsitzung; die SUMMARY von 41-04 nennt das als Übergabe. Offene Threats blockieren den Release in Phase 42 (Hausregel "Security hat höchste Prio").

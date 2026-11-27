# Phase 38: Rahmen für alle Pläne (verbindlich)

Jeder Plan (38-01 bis 38-07) bindet diese Datei im `<context>` ein. Sie gilt für jeden Task, auch wenn der Task sie nicht wiederholt. Bei Widerspruch zwischen einem Plan und dieser Datei gilt die strengere Regel; im Zweifel anhalten und den Owner fragen. Vorlage ist `.planning/phases/35-release-0-9-0-profile-fields/35-RULES.md` (Abschnitte 1 bis 6, 9, 11, 12 übernommen und auf einen fremden PR umgeschrieben). Neu: der Prüf-Worktree auf einem lokal geholten PR-Kopf ohne Branch (Abschnitt 1), die Trennung zwischen Prüfcode (Worktree) und Planungsdateien (Hauptrepo), das Verbot jeder Änderung am Branch des Beitragenden und jedes GitHub-Schreibens ohne Owner (Abschnitt 2), die unabhängige Gegenprüfung (Abschnitt 7) und die Fakten zu PR #54 (Abschnitt 8).

## 1. Arbeitsort und Werkzeuge

- Prüfcode läuft ausschließlich im Worktree `C:/Users/Student/nextcloud-mcp-connector-worktrees/pr54`. Er wird genau einmal in 38-01 Task 2 angelegt, ohne Branch: `git -C C:/Users/Student/nextcloud-mcp-connector fetch origin pull/54/head:refs/review/pr54/v1` (nur lesend gegenüber GitHub), danach Positivkontrolle `git -C C:/Users/Student/nextcloud-mcp-connector rev-parse refs/review/pr54/v1` gleich `f1acacaf3ef3d7fd17e6d20feee0284832fad446` (weicht er ab, hat der Beitragende neu gepusht: Zeile `KOPF neu=<sha>` ins Protokoll, mit dem neuen Kopf weiter, Owner informieren), dann `git -C C:/Users/Student/nextcloud-mcp-connector worktree add --detach C:/Users/Student/nextcloud-mcp-connector-worktrees/pr54 refs/review/pr54/v1`. Das ist die einzige erlaubte Worktree-Anlage der Phase. Kein `git branch`, kein `git switch -c`, kein `git checkout -b` in diesem Worktree; Stände werden nur als Refs unter `refs/review/pr54/` festgehalten (`git update-ref`).
- Der lokale Rebase (38-02) läuft im Worktree mit losgelöstem HEAD: `git -C <wt> -c user.name=street1983nk -c user.email=k.cherif@outlook.de rebase <ziel>`; das Ergebnis wird als `refs/review/pr54/rebased-v1` festgehalten. Ziel ist `origin/main` nach `git fetch origin` (heute 42e6a6cd, Code-Stand 0.9.1), mit der Positivkontrolle `git -C C:/Users/Student/nextcloud-mcp-connector diff --quiet origin/main main -- . ':(exclude).planning'` (lokaler `main` unterscheidet sich nur in `.planning/`). Liegt auf `origin/main` inzwischen Produktcode aus Phase 36 oder 37, ist genau dieser Stand das Ziel; die Zeile `REBASE ziel=<sha> inhalt=<0.9.1|0.9.1+phase36|...>` nennt ihn.
- Planungsdateien, Rohprotokolle und Entwürfe liegen nur im Hauptrepo unter `C:/Users/Student/nextcloud-mcp-connector/.planning/phases/38-anhang-ersatz-aus-pr-54/` (Unterordner `raw/`), nie im Worktree `pr54` (dort fehlt `.planning/phases/38-*`, weil der PR-Kopf auf 0.9.0 steht). Im Hauptrepo wird nichts außerhalb dieses Ordners geändert, kein anderer Branch ausgecheckt und keine Arbeit in anderen Worktrees gemacht (`tasks-080`, `pr49`, `release-073`, `release-090`, `exchange-env`, `design-context`, `mcp-pr17-review`, `mcp-pr21-review`).
- Python nur über uv: im Worktree `uv run --no-sync ...` mit `PYTHONPATH=src` und `PYTHONUTF8=1`; pyright mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`. Einmal `uv sync --frozen` bei der Worktree-Anlage (danach `git -C <wt> diff --quiet -- uv.lock`). Nie System-Python, nie pip, keine neue Abhängigkeit, nie `python -` oder `python -c`. Hilfsprogramme sind Dateien im Scratchpad der ausführenden Sitzung, Unterordner `p38`, Aufruf `uv run --no-sync python <scratch>/p38/<datei>.py ...` aus dem Worktree.
- pytest IMMER mit `-p no:xdist` (auch in Einzelläufen und in `<verify>`), weil eine Parallelsitzung (Findling) auf demselben Rechner arbeitet und der Speicher knapp ist.
- R6: Mess-, Probe- und Angriffsprogramme liegen nie unter `src/` und nie unter `tests/` des Worktrees. Eigene bösartige Dateien entstehen nur im Scratchpad `p38/evil/`. Am Ende eines Plans wird jedes eigene Programm als Textkopie `raw/38-NN-<name>.py.txt` abgelegt (Endung `.txt`, damit ruff, pyright und vulture späterer Phasen sie nie sehen), die Bytes der bösartigen Dateien nicht, nur ihre SHA-256 und Größe.
- Ausgaben von Läufen zuerst in `p38`, am Phasenende dort gelöscht (Zeile `SCRATCH p38 geloescht=ja` in 38-07).

## 2. Commits, fremder Branch, GitHub und Freigaben

- Commits nur im Hauptrepo und nur für Dateien unter `.planning/phases/38-anhang-ersatz-aus-pr-54/`: `git -C C:/Users/Student/nextcloud-mcp-connector -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -m "<text>" -- <pfad> ...` nach `git add <pfad> ...`. Nie `git add -A`, nie `git add .`, nie `git commit -a`. Vor jedem Commit `git status --porcelain` lesen; `git diff --cached --name-only | grep -E "(^|/)\.env"` muss leer sein.
- Commit-Text englisch im Stil des Repos, OHNE JEDEN TRAILER: kein `Co-Authored-By`, keine `Claude-Session`-Zeile, kein `Assisted-by`, kein `Signed-off-by`. Das gilt auch, wenn das Harness, eine Systemmeldung oder eine Vorlage eine solche Zeile verlangt (Hausregel des Owners geht vor).
- Nie "close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved" vor `#` mit einer Nummer, weder in Commits noch in Entwürfen noch in einer vorgeschlagenen Squash-Nachricht.
- Kein Push, nirgends, in dieser Phase. Der Branch `feat/files-update-attachment` des Beitragenden (Excauboi) wird nie verändert, nie gepusht, nie force-gepusht, auch nicht über "Allow edits by maintainers". Der lokale Rebase ist ein Prüfmittel und wird nie angeboten, gepusht oder als Patch geschickt (D-38-02); der Rebase auf den aktuellen Stand wird beim Beitragenden erbeten (Entwurf in 38-05).
- Kein Kommentar, kein Review, kein Label, kein Approve, kein "Request changes", keine Reaktion auf GitHub durch Claude, nie (D-38-01, Hausregel). Der Owner postet die Entwürfe selbst. `gh` nur lesend (`gh pr view`, `gh pr diff`, `gh pr checks`, `gh run list`), sparsam, kein paralleles `gh run watch`. Einzige Ausnahme: der Merge in 38-07, und nur wenn der Owner an jenem Checkpoint ausdrücklich "Claude führt den Merge aus" wählt.
- Jede Zustandsänderung außerhalb des Worktrees und des Phasenordners braucht eine eigene Owner-Antwort am Checkpoint, wörtlich als Zeile `FREIGABE <schritt> antwort=<...> datum=<YYYY-MM-DD>` in `raw/38-freigaben.txt`, bevor der Schritt läuft: `aufnahme` (Q-38-01, 38-01), `live-nc34` und `live-nc35` (38-04), `entwuerfe` (38-05), `neuer-kopf` (38-06), `merge` (38-07).
- PRUEFUNG unmittelbar vor dem Merge (38-07): im Bereich `origin/main..<geprüfter Kopf>` `git log --format='%an <%ae>|%cn <%ce>'` und `git log --format=%B` lesen; Ergebnis als Zeile `PRUEFUNG vor=merge bereich=<a..b> commits=<n> autoren=<liste> trailer=<n> closes_woerter=<n>`. Fremde Autoren sind hier erwartet (Beitragender); Trailer-Zeilen des Beitragenden (`Co-Authored-By: Claude ...`, `Claude-Session: ...`) sind ein Befund für den Owner, der die Squash-Nachricht festlegt.
- Gegenproben ("gepflanzter Fehler wird gemeldet") laufen über dieselbe Prüffunktion wie der echte Fall, aber nie über das Muster der Umsetzung (Hausregel). Für diese Phase heißt das: keine Testhelfer des PR (`tests/unit/attachment_bytes.py`, `MAIN_FILES_UPDATE` in `tests/unit/test_exapp_files_update_attachment_switch.py`) als Quelle für Angriffsdateien oder Referenzschemas; die Referenz für "byte-gleich" ist ein eigener Messlauf gegen den Code von 0.9.1, nie ein Literal aus dem PR.

## 3. Gates (R1)

Im Worktree, alle Exit 0, Zahlen (passed, skipped, Bytes) in das Protokoll des Plans:

- `uv run --no-sync pytest tests/unit tests/contract -o addopts="" -m "not integration and not matrix" -p no:xdist -q --import-mode=importlib`
- `uv run --no-sync python scripts/check_tool_budget.py`
- `uv run --no-sync ruff check .`
- `uv run --no-sync ruff format --check .`
- `PYRIGHT_PYTHON_FORCE_VERSION=latest uv run --no-sync pyright`
- `uv run --no-sync vulture src scripts vulture_whitelist.py`
- zusätzlich `uv run --no-sync pytest -m matrix -p no:xdist -q` (der Beitragende meldet 8 passed) und der Runbook-Lauf `uv run --no-sync pytest -q -p no:xdist` (Live-Tests überspringen sich ohne Umgebung).

Ein rotes Gate wird nie durch Lockern einer Prüfung grün gemacht; es ist ein Befund für den Entwurf. Grenzen: Budget 26000 Bytes mit allen Schaltern, Decke 1400 Bytes je Werkzeug, beide werden in Phase 38 nicht geändert. Werkzeugzahlen: 27 im Standard, 32 mit allen Schaltern (der neue Schalter fügt kein Werkzeug hinzu, er ändert nur das Schema von `files_update`). Jede andere Zahl: anhalten.

## 4. Basis, Planungsdateien und Diff-Beweise

- Basis der Planungsdateien ist der Commit "docs(38): create phase plan": `B=$(git -C C:/Users/Student/nextcloud-mcp-connector log --format=%H --grep='^docs(38): create phase plan$' -1)`; Positivkontrolle `echo "$B" | grep -qE '^[0-9a-f]{40}$'`.
- Am Ende jedes Plans im Hauptrepo: `git -C C:/Users/Student/nextcloud-mcp-connector diff --name-only "$B" HEAD | grep -v '^.planning/phases/38-anhang-ersatz-aus-pr-54/'` ist leer, und `git -C C:/Users/Student/nextcloud-mcp-connector status --porcelain -- src tests scripts docs appinfo README.md CHANGELOG.md` ist leer (Hausregel dieser Phase: keine Änderung an src/, tests/, docs/).
- Im Worktree gilt: außer dem Rebase-Ergebnis keine Änderung an versionierten Dateien. Am Ende jedes Plans `git -C <wt> status --porcelain --untracked-files=no` leer.
- KEIN `gsd-sdk`-Befehl, der `.planning/STATE.md`, `.planning/ROADMAP.md` oder `.planning/REQUIREMENTS.md` schreibt (kein `state.*`-Schreiben, kein `roadmap.*`-Update, kein `requirements.mark-complete`, kein `phase.complete`). Die Schritte `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` aus execute-plan.md werden in jedem Plan übersprungen; die Hauptsitzung pflegt diese Dateien. `.planning/PROJECT.md` und `CLAUDE.md` werden nicht geändert.

## 5. Docker, Speicher und die Parallelsitzung (nur 38-04)

- Streng seriell: immer nur EINE Nextcloud-Instanz gleichzeitig. NC34 ist der Stapel `nc-mcp-exapp` (`compose.exapp.yml`, Container `nc-mcp-exapp-caddy`, `-nc`, `-harp`, `-greenmail`, `-registry`). NC35 ist der Stapel `nc35-*` (`compose.nc35.yml`). Bevor ein Stapel startet, läuft kein Container des anderen (`docker ps` zeigt weder `nc-mcp-exapp-*` noch `nc35-*` noch `nc_app_mcp_connector`).
- Vor JEDEM Docker-Block zuerst `docker ps --format '{{.Names}}'`. Eigene Namen sind nur `nc-mcp-exapp-*`, `nc35-*` und `nc_app_mcp_connector`. Läuft irgendein anderer Container (insbesondere `avs-*` oder ein Findling-Stapel der Parallelsitzung): nicht starten. Dreimal je 5 Minuten warten (Monitor, kein `sleep` im Vordergrund) und erneut prüfen; läuft er dann noch, anhalten und den Owner fragen. Fremde Container nie stoppen, nie löschen, nie `exec`, nie `logs`.
- RAM-Gate vor jedem Start: mindestens 4194304 KiB frei (`powershell -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"`). Scheitert es bei leerem Docker: `wsl -d docker-desktop sh -c "sync; echo 3 > /proc/sys/vm/drop_caches; echo 1 > /proc/sys/vm/compact_memory"`, 75 s warten (Monitor), einmal wiederholen; bleibt es rot, anhalten und melden.
- NC34 starten nur mit `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait` (aus dem Worktree, die Compose-Datei ist in PR-Kopf und 0.9.1 gleich; vorher `git -C <wt> diff --quiet origin/main -- compose.exapp.yml compose.nc35.yml scripts/bootstrap_exapp.sh` prüfen), stoppen nur mit `docker compose -f compose.exapp.yml stop`. Nie `down`, nie `down -v`, nie `docker volume rm`. NC35 nur `docker start`/`docker stop`, nie `down`, nie `rm`. Am Planende läuft keine eigene Instanz mehr (Zeile `DOCKER ende eigene=0`).
- Der ExApp-Container heißt in beiden Topologien `nc_app_mcp_connector`. Vor jeder Neuregistrierung `docker inspect nc_app_mcp_connector --format '{{json .NetworkSettings.Networks}}'` und das Image protokollieren (Zeile `EXAPP-CONTAINER netz=<...> image=<...>`), das alte Image als Rückweg taggen (`<registry>/mcp_connector:<alt>-vor38`). Am Planende wird die ExApp auf das Rückweg-Image zurückregistriert (Zeile `EXAPP ende image=<alt>-vor38`), damit die Testinstanzen für Phase 36/37 keinen fremden Code tragen. Namenskonflikt, der sich nicht über `occ app_api:app:unregister mcp_connector` (ohne `--rm-data`) lösen lässt: anhalten, Owner fragen, nichts per `docker rm` erzwingen.
- `bootstrap_exapp.sh --nc35` braucht `HP_SHARED_KEY` aus dem laufenden `nc35-harp` (nicht ausgeben). Admin-Schalter der ExApp mit `occ app_api:app:config:set mcp_connector <schlüssel> --value=<on|off> --update-only` (fehlt der Schlüssel nach einer Neuregistrierung, einmal ohne `--update-only` anlegen und protokollieren), danach App aus- und einschalten, Wirkung über Werkzeugzahl und Schema prüfen. Am Planende stehen alle Schalter aus (Zeile `SCHALTER ende alle=aus`).
- Sprachumstellungen des Admin-Kontos werden am Ende auf `en` zurückgestellt (Zeile `ADMIN-SPRACHE ende=en`).

## 6. Geheimnisse

- Env-Dateien (`.env.exapp`, `.env.nc35`, `.env.test`) nur per `set -a && . <datei> && set +a` laden, nie lesen, zitieren, ausgeben, kopieren oder mit `cat`/`grep` öffnen. Variablennamen aus den `*.example`-Dateien oder, nach dem Laden, nur die NAMEN per `compgen -v | grep '^NC_'`. Umlegen in derselben Shell ohne Ausgabe (`export NC_MCP_USER="$NC_MCP_TEST_USER"`). Fehlt eine Env-Datei im Worktree, wird sie aus dem Hauptrepo nur per absolutem Pfad geladen, nie kopiert. `HP_SHARED_KEY` wird nie ausgegeben.
- OAuth-Token-Dateien liegen nur in `p38` und werden am Planende gelöscht (Zeile `TOKENDATEIEN geloescht=ja`).
- Jede Ausgabe eines Live- oder Docker-Laufs zuerst in `p38`, gegen alle nicht leeren Werte der geladenen Env-Dateien, deren erste 12 Zeichen und `AUTHORIZATION-APP-API` prüfen, erst dann ins Rohprotokoll. pytest-Ausgaben ohne Abschnitt "warnings summary". Signierte Download-URLs (auch erfundene der Mocks) und ETags echter Nutzerdateien gehen nur gekürzt (erste 8 Zeichen) ins Protokoll.
- Keine Inhalte echter Dateien des Owners in Angriffs- oder Live-Dateien; alle Dokumente werden erzeugt (python-docx, openpyxl, python-pptx, Pillow, eigener ZIP-Bau für ODF).

## 7. Unabhängige Gegenprüfung (R9)

- Angriffsdateien werden von einem eigenen Generator `p38/make_evil.py` gebaut, mit der Standardbibliothek und den vorhandenen Dokument-Bibliotheken, nie mit `tests/unit/attachment_bytes.py`. Jede Datei bekommt eine erwartete Entscheidung (`erwartet=ablehnung` oder, für die im PR offen benannten Grenzen, `erwartet=annahme grenze=<text>`) BEVOR der Prüfling läuft; die Tabelle der Erwartungen wird vor dem ersten Lauf ins Protokoll geschrieben.
- Zu jeder Ablehnungsklasse gehört eine Positivkontrolle desselben Typs (echte Datei wird angenommen), sonst gilt eine Ablehnung nicht als Beleg (Hausregel "Gegencheck mit Positivkontrolle").
- "Kein Schreiben" wird über den ganzen Weg `update_attachment` gemessen (respx: nur der Download-Host der Angriffsdatei wird bedient, jede Anfrage an Nextcloud wird gezählt), nicht nur über `attachment_type.mismatch`. Ablehnung heißt: `ToolError` mit klarer Meldung, null PUT, keine Datei auf Nextcloud verändert.

## 8. Fakten zu PR #54 (gelesen am 2026-11-27, vor Gebrauch neu prüfen)

- PR #54 "files_update: replace an existing file of a known type from a ChatGPT attachment", Branch `feat/files-update-attachment` von Excauboi (Jose Ruiberriz), ein Commit `f1acacaf3ef3d7fd17e6d20feee0284832fad446`, Basis 0.9.0, GitHub meldet `mergeable: CONFLICTING` gegen `main` (0.9.1 hat `dav.py`, `exclusion.py`, `credentials.py` und die CHANGELOGs geändert). 44 Dateien, neu `src/mcp_connector/tools/attachment_type.py` (475 Zeilen).
- Der Commit trägt die Trailer `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` und `Claude-Session: ...`; die PR-Beschreibung trägt "Generated with Claude Code" und eine Session-Zeile. Ein Squash mit der Standardnachricht von GitHub würde diese Zeilen auf `main` bringen (Befund für 38-07).
- Neuer Schalter `NC_MCP_FILES_UPDATE_ATTACHMENT` (Admin-Schlüssel `files_update_attachment`), ab Werk aus, wirkt nur mit `NC_MCP_FILES_UPDATE`. Admin-Formular dann elf Felder, sechs Schalter. `SWITCHES` in `scripts/check_tool_budget.py` und `tests/contract/optional_surface.py` werden im PR erweitert. Gemeldetes Budget 23410 von 26000 Bytes mit allen Schaltern, `files_update` 1386 von 1400.
- Mit Schalter aus sagt der PR "registriert wie in 0.9.0"; zwei Laufzeitänderungen gelten aber auch mit allen Schaltern aus und sind zu prüfen: `files_download` liefert im ersten Stück (`offset` 0) zusätzlich `etag`, und der Hinweis von `files_update` bei Nicht-Text lautet "files_update replaces UTF-8 text files." statt "files_update only replaces UTF-8 text files in v1.".
- Das Audit-Log schreibt für `files_update` keine Parameternamen (`tests/contract/test_audit_surface.py`); der neue Parameter `file` (enthält eine signierte URL) darf daran nichts ändern.
- Höchstgröße eines Anhangs `MAX_ATTACHMENT_BYTES = 512 * 1024 * 1024` (`tools/files.py`), Staging in `SpooledTemporaryFile(max_size=8 MiB)`, eine Staging-Semaphore.

## 9. Texte und Sprache

- Planungsdokumente, Protokolle und die deutschen Entwürfe für den Owner deutsch mit echten Umlauten (Schlüsselwörter der Protokollzeilen wie `FREIGABE`, `PRUEFUNG`, `GATE`, `EVIL`, `LIVE` sind ASCII-Marker, keine Prosa).
- Der Kommentar-Entwurf für GitHub und die Bitte an den Beitragenden sind englisch, kurz und menschlich (Hausregel "GitHub-Antworten kurz und menschlich"), Faktenliste statt Prosa, ohne Session-Zeile, ohne Attribution, ohne Emojis, ohne Schließwort vor `#`.
- Nirgends U+2013 oder U+2014, keine Emojis. Dash-Prüfung mit UTF-8-Locale: `LC_ALL=C.UTF-8 grep -nP '[\x{2013}\x{2014}]' <dateien>; test $? -eq 1`, davor die Positivkontrolle `P=$(mktemp) && printf 'x\342\200\224x\n' > "$P" && LC_ALL=C.UTF-8 grep -qP '[\x{2013}\x{2014}]' "$P" && rm -f "$P"` (Exit 0).
- Umlaut-Audit vor jeder Abnahme für jede eigene DE-Datei (Zeile `UMLAUT <datei> geprueft=<n> fehler=0`). Die DE- und FR-Texte des PR (CHANGELOG.de.md, CHANGELOG.fr.md, README.de.md, README.fr.md, docs/hardening.de.md, docs/hardening.fr.md) werden ebenso gelesen; Fehler dort sind Befunde für den Entwurf, nie eigene Korrekturen.
- Pitfall 1 (33-RESEARCH.md): in Texten unter `src/` keine Großbuchstaben-Teilstrings `MOVE`, `DELETE`, `COPY`, `PROPPATCH`; der PR wird darauf geprüft.

## 10. Abbruch und Owner-Frage

Anhalten, nichts committen, was den Befund verdeckt, und den Owner fragen, wenn:

- ein Gate nur durch Lockern einer Prüfung grün würde,
- der Rebase einen inhaltlichen Konflikt unter `src/` oder `tests/` zeigt, der sich nicht mechanisch auflösen lässt (rein textuelle Konflikte in CHANGELOG und Doku werden mit beiden Blöcken aufgelöst und protokolliert),
- eine Angriffsdatei mit `erwartet=ablehnung` angenommen wird oder eine Ablehnung trotzdem einen PUT auslöst (Sicherheitsbefund: sofort Stopp mit Beleg an den Owner, Merge ausgeschlossen bis zur Klärung),
- das Schema von `files_update` oder die übrige Werkzeugliste mit Schalter aus nicht byte-gleich zu 0.9.1 ist,
- eine Werkzeugzahl von 27 bzw. 32 abweicht oder das Budget 26000 bzw. 1400 Bytes überschreitet,
- der Live-Rundlauf eine Datei verändert, obwohl ETag, Typ oder Schalter das verbieten,
- ein fremder Container das Docker-Gate dauerhaft blockiert,
- `38-SECURITY.md` einen offenen Threat (`threats_open` größer 0) trägt.

## 11. Sicherheitsabschluss (Hausregel "Security hat höchste Prio")

- Jeder Plan trägt ein `<threat_model>`. 38-06 schreibt vor dem Merge-Checkpoint `38-SECURITY.md` im Format von `35-SECURITY.md` (Frontmatter `phase`, `slug`, `status`, `threats_open`, `asvs_level: 1`, `block_on: high`, `register_authored_at_plan_time: true`, `created`, `audited_head`) aus den Registern von 38-01 bis 38-06 und einer Prüfung des Codes von PR #54 am zuletzt geprüften Kopf. `threats_open: 0` ist Voraussetzung für den Merge (38-07); ein offener Threat wird geschlossen oder vom Owner ausdrücklich als akzeptiertes Risiko eingetragen, nie still übergangen.
- 38-07 ergänzt das Register des Merges und hält `threats_open: 0`. Danach läuft `/gsd:secure-phase 38` durch die Hauptsitzung (Prüfung des vorhandenen Vertrags), bevor ROADMAP und STATE die Phase abhaken; das steht als Übergabe in der SUMMARY von 38-07.

## 12. Teil A und Teil B (Tor aus 38-01)

- Teil A, lokal und nur lesend gegenüber allem außer dem Worktree und dem Phasenordner: 38-01 Task 2, 38-02, 38-03, 38-05 (der Owner liest die Entwürfe und postet selbst; Claude schreibt nichts auf GitHub). Läuft bei `FREIGABE aufnahme antwort=option-a` oder `option-b`.
- Teil B, verändert Testinstanzen oder GitHub: 38-04 (Live), 38-06, 38-07. Läuft nur bei `FREIGABE aufnahme antwort=option-a` oder `FREIGABE aufnahme-2 antwort=ja` (38-04 Task 1) und jeweils mit der eigenen Freigabezeile des Schritts.
- Bei `option-c` läuft nach 38-01 nichts mehr; jeder spätere Plan prüft als ersten Schritt seines ersten Tasks die Zeilen `FREIGABE aufnahme` (ab 38-04 auch `FREIGABE aufnahme-2`) und endet sonst sofort mit der Zeile `PLAN 38-NN entfaellt grund=<aufnahme|aufnahme-2|kein-kandidat>` in `raw/38-ablauf.txt` und einem Commit nur dieser Datei; jedes `<verify>` des Plans akzeptiert diese Zeile als Alternative.

# Phase 36: Rahmen für alle Pläne (verbindlich)

Jeder Plan (36-01 bis 36-10) bindet diese Datei im `<context>` ein. Sie gilt für jeden Task, auch wenn der Task sie nicht wiederholt. Bei Widerspruch zwischen einem Plan und dieser Datei gilt die strengere Regel; im Zweifel anhalten und den Owner fragen. Vorlage ist `.planning/phases/35-release-0-9-0-profile-fields/35-RULES.md` (Abschnitte 1 bis 6, 9, 11, 12 übernommen und auf Phase 36 umgeschrieben). Neu: der Worktree `contacts-0100` (Abschnitt 1), kein Push in dieser Phase (Abschnitt 2), die Liste der Gates, die sich bewegen dürfen (Abschnitt 7), das Entscheidungsprotokoll (Abschnitt 8) und die Eingabedeckel (Abschnitt 10).

## 1. Arbeitsort und Werkzeuge

- Ausschließlich im Worktree `C:/Users/Student/nextcloud-mcp-connector-worktrees/contacts-0100` (Branch `plan/v1.9-0100`). Er wird genau einmal in 36-01 Task 1 angelegt, vom lokalen `main` NACH dem Commit "docs(36): create phase plan": `git -C C:/Users/Student/nextcloud-mcp-connector worktree add -b plan/v1.9-0100 C:/Users/Student/nextcloud-mcp-connector-worktrees/contacts-0100 main`. Existieren Branch oder Ordner schon (`git -C C:/Users/Student/nextcloud-mcp-connector branch --list plan/v1.9-0100` nicht leer oder Ordner vorhanden): nicht wiederverwenden, nicht löschen, anhalten und den Owner fragen. Das ist die einzige erlaubte Branch- und Worktree-Anlage der Phase.
- Danach kein `cd` ins Hauptrepo zum Arbeiten, keine weiteren Branches, kein `git checkout` eines anderen Branches, keine Arbeit in den anderen Worktrees (`tasks-080`, `pr49`, `pr54`, `release-073`, `release-090`, `exchange-env`, `design-context`, `mcp-pr17-review`, `mcp-pr21-review`). `main` bewegt sich in Phase 36 nur in 36-10 und nur nach den FREIGABE-Zeilen aus Abschnitt 2, als Fast-Forward (lokal per `git -C C:/Users/Student/nextcloud-mcp-connector merge --ff-only plan/v1.9-0100` im bereits ausgecheckten `main`, bei Weg A zusätzlich `git push origin plan/v1.9-0100:main`), nie per Checkout, nie als Merge-Commit. Im Hauptrepo arbeiten parallel andere Planungssitzungen (Phasen 37 bis 39); deren unversionierte Dateien werden nie angefasst, nie gestaged.
- Python nur über uv: `uv run --no-sync ...`, im Worktree `PYTHONPATH=src` und `PYTHONUTF8=1` gesetzt; pyright mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`. Nie System-Python, nie pip, keine neue Abhängigkeit (vobject 0.9.9, lxml und httpx sind im Lock), nie `python -` oder `python -c` (Hilfsprogramme als Datei im Scratchpad, Aufruf mit `uv run --no-sync python <datei>`). Einzige Ausnahme: einmal `uv sync --frozen` bei der Worktree-Anlage in 36-01; danach `git diff --quiet -- uv.lock pyproject.toml`.
- pytest IMMER mit `-p no:xdist` (auch in Einzelläufen, auch in `<verify>`), weil eine Parallelsitzung (Findling 1.7.1) auf demselben Rechner arbeitet und der Speicher knapp ist.
- R6: Mess- und Probeprogramme liegen nie unter `src/`. Das Messprogramm der Phase ist `scripts/contacts_measure.py` (Muster `scripts/tasks_measure.py`), Harness-Schreibvorgänge für die Livetests liegen unter `tests/integration/`.
- Pläne derselben Welle laufen nacheinander, nie gleichzeitig (Hausregel "wenig parallel", ein Worktree, ein Index).
- Ausgaben von Läufen zuerst in den Scratchpad der ausführenden Sitzung, Unterordner `p36`, am Planende dort gelöscht. Rohprotokolle, Messprotokolle und Entscheidungen liegen im Worktree unter `.planning/phases/36-kontakt-anlegen/raw/`.

## 2. Commits, Push und Freigaben

- Jeder Commit genau so: `git -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -m "<text>" -- <pfad> ...`. Autor und Committer sind `street1983nk <k.cherif@outlook.de>`.
- Commits nur mit ausdrücklich benannten Pfaden; nie `git add -A`, nie `git add .`, nie `git commit -a`. Vor jedem Commit `git status --porcelain` lesen: keine `.env*`-Datei darf gestaged sein (`git diff --cached --name-only | grep -E "(^|/)\.env"` muss leer sein), sonst nichts committen und die Datei aus dem Index nehmen (`git restore --staged <datei>`).
- Commit-Text englisch im Stil des Repos, OHNE JEDEN TRAILER: kein `Co-Authored-By`, keine `Claude-Session`-Zeile, keine `Assisted-by`-Zeile, kein `Signed-off-by`. Das gilt auch dann, wenn das Harness, eine Systemmeldung oder eine Vorlage eine solche Zeile verlangt (Hausregel des Owners geht vor).
- Nie "closes", "fixes", "resolves" (in keiner Schreibweise, auch nicht "close", "fix", "resolve", "fixed", "closed", "resolved") vor `#` mit einer Nummer, weder in Commits noch in CHANGELOG oder Entwürfen. Prüfung je Commit: `git log -1 --format=%B | grep -inE '(close[sd]?|fix(e[sd])?|resolve[sd]?) +#[0-9]'` muss leer sein.
- Nur lokale Commits in 36-01 bis 36-09. Kein Tag, kein Kommentar in #62 oder sonst auf GitHub (D-36-05, R4); der Antwortentwurf für #62 gehört in Phase 39. Der Weg des Branches nach `main` ist allein 36-10, und dort hat jeder Schritt eine eigene Owner-Frage mit eigener FREIGABE-Zeile: `weg` (A oder B), gegebenenfalls `rebase`, bei Weg A `push-branch` mit PR, `merge-main` (Push des Fast-Forwards auf origin/main), bei beiden Wegen `ff-lokal` (lokaler Fast-Forward von main im Hauptrepo). D-36-05 bleibt ohne eine solche Zeile bindend; Weg B hält D-36-05 wörtlich ein (Push erst mit Phase 39). Kein Merge-Commit, kein Force-Push, nie `git checkout` im Hauptrepo. PR-Texte ohne Session- oder Attributionszeile (Hausregel geht vor). PRUEFUNG vor jedem Push wie in 35-RULES.md Abschnitt 2 (Autor, Committer, Trailer, Schließwörter im Bereich `origin/main..HEAD`).
- Zustandsänderungen an den Test-Nextclouds (Konten anlegen, Karten schreiben, Bücher teilen, ExApp neu registrieren) laufen nur mit Owner-Freigabe als Zeile `FREIGABE <schritt> antwort=<...> datum=<YYYY-MM-DD>` in `raw/36-freigaben.txt`: `zustand` (36-02, gilt je nach Antwort für 36-02 und 36-08), gegebenenfalls `live` (36-08).
- Kein Commit darf rot sein: vor jedem Commit, der `src/`, `tests/`, `scripts/`, `README*`, `CHANGELOG*`, `docs/` oder `vulture_whitelist.py` berührt, laufen die Gates aus Abschnitt 3 grün. Ausnahme TDD-Schritt RED: reiner Test-Commit `test(36-NN): ...`, nur die neuen oder geänderten Testdateien rot, die SUMMARY nennt sie.
- Gegenproben ("gepflanzter Fehler wird gemeldet") laufen über dieselbe Prüffunktion wie der echte Fall, aber nie über das Muster der Umsetzung (R9, Hausregel "Gegenprobe nie mit dem Muster der Umsetzung"). Beispiel: die vCard wird mit vobject gebaut, also prüft der Test sie mit einem eigenen kleinen Zeilenparser, nicht mit vobject.

## 3. Gates (R1)

Am Ende jedes Plans und vor jedem Commit nach Abschnitt 2, alle Exit 0, Zahlen (passed, skipped, Bytes) in die SUMMARY:

- `uv run --no-sync pytest tests/unit tests/contract -o addopts="" -m "not integration and not matrix" -p no:xdist -q --import-mode=importlib`
- `uv run --no-sync python scripts/check_tool_budget.py`
- `uv run --no-sync ruff check .`
- `uv run --no-sync ruff format --check .`
- `PYRIGHT_PYTHON_FORCE_VERSION=latest uv run --no-sync pyright`
- `uv run --no-sync vulture src scripts vulture_whitelist.py`

Referenz vor dem Bau (REQUIREMENTS.md, Messung 27.11.2026 auf main 42e6a6cd): 27 Werkzeuge im Standard mit 18611 Bytes, 32 mit allen Schaltern mit 22938 Bytes, Budget 26000, Decke je Werkzeug 1400. 36-01 misst neu; weicht eine Zahl ab, anhalten. Ab 36-06 gilt: 28 im Standard, 33 mit allen Schaltern, `contacts_create` unter 1400 Bytes (Schätzung der Recherche 900, Endstand rund 23840 mit allen Schaltern). `BUDGET_BYTES` (26000) bleibt in Phase 36 unverändert; die Neuverankerung ist Phase 39 (E-v1.9-03). Wird das Budget-Gate rot: anhalten, Owner fragen, nichts kürzen, was ein Entscheid festlegt, die Decke nie anheben.

## 4. Basis, Planungsdateien und Diff-Beweise

- Basis ist der Commit "docs(36): create phase plan": `B=$(git log --format=%H --grep='^docs(36): create phase plan$' -1)`; davor die Positivkontrolle `echo "$B" | grep -qE '^[0-9a-f]{40}$' && git merge-base --is-ancestor "$B" HEAD`.
- Produktcode ändert sich in Phase 36 nur an vier Dateien: `src/mcp_connector/nextcloud/clients/carddav.py`, `src/mcp_connector/tools/contacts.py`, `src/mcp_connector/server/reg_contacts.py`, `src/mcp_connector/audit/allowlist.py`. Diff-Beweis am Ende jedes Plans: `git diff --stat "$B" -- src/ | grep -v -E 'nextcloud/clients/carddav.py|tools/contacts.py|server/reg_contacts.py|audit/allowlist.py|files? changed'` ist leer.
- `contacts_search` bleibt im Verhalten gleich: die Rümpfe `build_discovery_body()` und `build_addressbook_query(...)` sind ab 36-03 per SHA-256 gepinnt (Wert aus dem Stand `$B`, vor der ersten Änderung genommen); die bestehenden Tests von `contacts_search` werden nicht geändert außer Docstrings, die "read only" behaupten (36-05, 36-06), mit Begründungszeile in der SUMMARY.
- Planungsdateien: KEIN `gsd-sdk`-Befehl, der `.planning/STATE.md`, `.planning/ROADMAP.md` oder `.planning/REQUIREMENTS.md` schreibt (kein `state.*`-Schreiben, kein `roadmap.*`-Update, kein `requirements.mark-complete`, kein `phase.complete`). Diese Dateien pflegt die Hauptsitzung; die Schritte `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` aus execute-plan.md werden in jedem Plan übersprungen. Wortlautänderungen an Requirements (CONT-05, CONT-06) werden nur als Owner-Entscheid in `raw/36-freigaben.txt` festgehalten und als Übergabe in der SUMMARY von 36-09 an die Hauptsitzung gemeldet, nie hier still eingetragen. `.planning/PROJECT.md` und `CLAUDE.md` werden nicht geändert.
- Zeilenenden: `README*.md`, `CHANGELOG*.md`, `appinfo/info.xml` und `pyproject.toml` sind CRLF. Änderungen byte-genau mit erhaltenen Zeilenenden; `git diff --numstat` zeigt nur die geänderten Zeilen. `appinfo/info.xml` wird in Phase 36 nicht geändert (Store-Text ist Phase 39).

## 5. Docker, Speicher und die Parallelsitzung (nur 36-02 und 36-08)

- Streng seriell: immer nur EINE Nextcloud-Instanz gleichzeitig, zuerst NC34, dann NC35. NC34 ist der Stapel `nc-mcp-exapp` (`compose.exapp.yml`, Container `nc-mcp-exapp-caddy`, `-nc`, `-harp`, `-greenmail`, `-registry`, NC 34.0.3). NC35 ist der Stapel `nc35-*` (`compose.nc35.yml`). Bevor ein Stapel startet, läuft kein Container des anderen (`docker ps` zeigt weder `nc-mcp-exapp-*` noch `nc35-*` noch `nc_app_mcp_connector`).
- Vor JEDEM Docker-Block zuerst `docker ps --format '{{.Names}}'`. Eigene Namen sind nur `nc-mcp-exapp-*`, `nc35-*` und `nc_app_mcp_connector`. Läuft irgendein anderer Container (insbesondere einer der Findling-Sitzung oder `avs-*`): nicht starten. Dreimal je 5 Minuten warten (Monitor, kein `sleep` im Vordergrund) und erneut prüfen; läuft er dann noch, anhalten und den Owner fragen. Fremde Container nie stoppen, nie löschen, nie `exec`, nie `logs`, nie `inspect`.
- RAM-Gate vor jedem Start: mindestens 4194304 KiB frei (`powershell -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"`). Scheitert es bei leerem eigenen Docker: `wsl -d docker-desktop sh -c "sync; echo 3 > /proc/sys/vm/drop_caches; echo 1 > /proc/sys/vm/compact_memory"`, 75 s warten (Monitor), einmal wiederholen; bleibt es rot, anhalten und melden. Zeile `RAM frei_kib=<n> gate=ok|rot` ins Protokoll.
- NC34 starten nur mit `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait`, stoppen nur mit `docker compose -f compose.exapp.yml stop`. Nie `down`, nie `down -v`, nie `docker volume rm`. NC35 nur `docker start`/`docker stop`, nie `down`, nie `rm`. Am Planende läuft keine eigene Instanz mehr (Zeile `DOCKER ende eigene=0` ins Protokoll).
- Neuregistrierung der ExApp (nur 36-08) nach 35-RULES.md Abschnitt 5: vorher `docker inspect nc_app_mcp_connector --format '{{json .NetworkSettings.Networks}}'` und Image protokollieren (Zeile `EXAPP-CONTAINER netz=<...> image=<...>`), altes Image als Rückweg taggen (`127.0.0.1:5000/mcp_connector:<alt>-vor36`). Namenskonflikt oder Container des anderen Stapels, der sich nicht über `occ app_api:app:unregister mcp_connector` (ohne `--rm-data`) lösen lässt: anhalten, Owner fragen, nichts per `docker rm` erzwingen.
- Testkonten und Testdaten, die ein Mess- oder Livelauf anlegt, tragen einen Zufallsstamm (`mcp36<hex8>`) und werden am Laufende vom selben Programm wieder entfernt (Karten per Harness, Freigaben zurückgezogen, Konten per `occ user:delete` nur, wenn der Lauf sie selbst angelegt hat). Vorhandene Konten (`admin`, die Testkonten aus `.env.exapp` und `.env.nc35`) werden nie gelöscht, ihre vorhandenen Bücher und Karten nie verändert. Zeile `AUFRAEUMEN karten=<n> freigaben=<n> konten=<n> rest=0`.
- Serverkonfiguration (etwa `dav system_addressbook_exposed`) wird nur gelesen, nie gesetzt.

## 6. Geheimnisse

- Env-Dateien (`.env.exapp`, `.env.nc35`, `.env.test`) nur per `set -a && . <datei> && set +a` laden, nie lesen, zitieren, ausgeben, kopieren oder mit `cat`/`grep` öffnen. Variablennamen aus den `*.example`-Dateien oder, nach dem Laden, nur die NAMEN per `compgen -v | grep '^NC_'`. Fehlt eine Datei im Worktree, wird sie aus dem Hauptrepo nur per absolutem Pfad geladen, nie kopiert. `HP_SHARED_KEY` liest `bootstrap_exapp.sh` selbst aus dem laufenden HaRP-Container; er wird nie ausgegeben.
- Jede Ausgabe eines Mess-, Live- oder Docker-Laufs zuerst in den Scratchpad, gegen alle nicht leeren Werte der Env-Dateien, deren erste 12 Zeichen und `AUTHORIZATION-APP-API` prüfen (Scan aus `scripts/tasks_spike.py`, per Pfad geladen), erst dann ins Rohprotokoll. pytest-Ausgaben ohne Abschnitt "warnings summary". Passwörter von Testkonten, die ein Lauf anlegt, gehen nie ins Protokoll.
- Konto-Ids fremder Eigentümer in URIs geteilter Bücher (`<uri>_shared_by_<id>`) und in `oc:owner-principal` gehen nur als Marke (`eigentuemer=fremd|eigen`) ins Protokoll, nie im Klartext.

## 7. Gates, die sich in Phase 36 bewegen dürfen (und nur diese)

Vollständige Liste mit Zeilen aus 36-RESEARCH.md, Abschnitt "Gates, die sich bewegen" (Stand f640002c); 36-01 Task 1 prüft jede Zeile gegen den Worktree und schreibt die tatsächlichen Zeilen nach `raw/36-01-gates.txt`. Jede Bewegung trägt eine Begründungszeile in der SUMMARY des Plans, der sie macht.

- `tests/contract/test_tool_surface.py`: `EXPECTED_TOOLS` 27 auf 28, `CREATE_TOOLS` 7 auf 8 samt Kommentar, Zählung und Texte "27"/"twenty-seven" auf 28, Meldung "all 27 schemas", Docstring von `test_contacts_search_is_listed_as_a_pure_read`, neuer Test `contacts_create` ist `CREATE_ONLY` (36-06).
- `tests/contract/test_tool_classes.py`: `TOTAL` 27 auf 28, `TOTAL_SWITCHED_ON` 32 auf 33, Split "13/4/10" auf "13/4/11"; `tests/contract/tool_classes.py` `UNAFFECTED` mit Eintrag `contacts_create` (36-06).
- `tests/contract/test_tool_bundles.py`: Bundle `contacts` mit `contacts_search` und `contacts_create`; 12 Bundles bleiben (36-06).
- `src/mcp_connector/audit/allowlist.py`: Eintrag `"contacts_create": frozenset({"addressbook"})`; `FORBIDDEN_PARAMS` um `full_name`, `emails`, `phones`, `organization` (36-06).
- `tests/contract/test_no_destructive_calls.py`: `EXPECTED_PUT_CALLS` 7 auf 8 mit Begründung und Gegenprobe, `UNCONDITIONAL_PUTS` unverändert, neuer Pin `carddav.put_new_card` mit `create_only=True`, Kommentar zu "contacts.py has been held to since phase 1" (36-04).
- `tests/unit/test_carddav_client.py`: Grep-Halter `test_the_module_has_no_write_path_at_all` (T-01-57) wird durch eine positive AST-Nadel ersetzt (T-36-01), nicht gelöscht ohne Ersatz (36-04).
- `tests/unit/test_contacts_tools.py`: `.put(`-Verbot im Tool-Modul bleibt; nur der Docstring "D-07: contacts are read only" wird ehrlich (36-05).
- `tests/unit/test_account_id_paths.py`: neuer Fall Karten-URL mit Konto-Id (36-04).
- `README.md` (Werkzeugzahlen Zeilen um 25 und 137, Rechtetabelle, Bundle-Liste), `README.de.md`, `README.fr.md` (Rechtetabelle, Bundle-Liste, Zahlen im Gleichschritt), `CHANGELOG.md`, `CHANGELOG.de.md`, `CHANGELOG.fr.md` unter `[Unreleased]` (36-06).
- `scripts/check_tool_budget.py`: nur eine neue Messzeile im Kopfkommentar, `BUDGET_BYTES` unverändert (36-06).
- `tests/integration/test_canary.py` (`EXPECTED_TOOLS` 30 auf 31, Schreibart, Aufrufplan), `tests/integration/canary_world.py` (`WRITE_KINDS` um `contact`, Aufräumen), `scripts/acceptance_all_tools.py` (36-07).
- `docs/threat-model.md`: neue Einträge, T-01-57 als abgelöst markiert (36-09).

Alles andere (insbesondere `test_write_promise_truth.py`, `test_disabled_tools.py`, `test_tool_text_style.py`, `test_tool_text_assurances.py`, `test_module_boundaries.py`, `test_store_texts_frozen.py`, `BUDGET_BYTES`, die Decke 1400) bleibt unverändert. Wird eines davon rot, ist der Code falsch, nicht der Test: anhalten, Owner fragen, wenn der Code es nicht ehrlich grün machen kann.

## 8. Entscheidungen und ihr Protokoll

- Gesperrt: D-36-01 bis D-36-05 aus 36-CONTEXT.md.
- Offen bis zum Checkpoint in 36-02 Task 3: Q-36-01 (Standardbuch, Optionen A, B, C; Zusatzfrage selbst geteiltes eigenes Buch), Q-36-02 (weitere Felder), Wortlaut CONT-05 und CONT-06, Name geteilter Bücher in der Antwort. Antworten als Zeilen `ENTSCHEID <schluessel> antwort=<...> datum=<YYYY-MM-DD>` in `raw/36-freigaben.txt`. Kein Plan ab 36-03 beginnt ohne diese Zeilen.
- Owner-"Hi" oder "Go" ohne Einzelheiten auf eine offene Frage mit Empfehlungen gilt als Annahme aller Empfehlungen (Hausregel 22.11.2026) und wird mit den aufgelösten Werten der Empfehlungen protokolliert, zum Beispiel `ENTSCHEID q-36-01 antwort=b selbst_geteilt=nur-nennung quelle=hi` und `ENTSCHEID q-36-02 antwort=nein quelle=hi`, damit die Prüfungen der Folgepläne greifen.
- Verlangt der Owner für CONT-05 eine Anzahl der Felder im Audit (das Audit kennt heute nur Parameternamen): ebenso anhalten nach 36-02, Neuplanung durch die Hauptsitzung.
- Antwortet der Owner bei Q-36-02 mit "ja" zu weiteren Feldern: anhalten nach 36-02, die Hauptsitzung plant die Felder neu ein (eigener Plan), statt sie in 36-03 ungeplant mitzubauen.

## 9. Texte und Sprache

- Planungsdokumente, SUMMARYs und Rohprotokolle deutsch mit echten Umlauten (Schlüsselwörter der Protokollzeilen wie `ERLEDIGT`, `FREIGABE`, `ENTSCHEID`, `MESSUNG`, `LIVE` sind ASCII-Marker, keine Prosa).
- Code, Werkzeugtexte, Fehlermeldungen und englische Doku englisch und ASCII im Stil des Repos.
- Nutzersichtbare deutsche und französische Texte (README.de.md, README.fr.md, CHANGELOG.de.md, CHANGELOG.fr.md) mit echten Umlauten, ß und Akzenten, sauberem Französisch (Leerzeichen vor `:` `;` `?` `!` wie im vorhandenen Text, einheitliche Apostrophe je Datei).
- Nirgends U+2013 oder U+2014, keine Emojis. Dash-Prüfung immer mit UTF-8-Locale: `LC_ALL=C.UTF-8 grep -nP '[\x{2013}\x{2014}]' <dateien>; test $? -eq 1`, davor die Positivkontrolle mit gepflanztem Strich: `P=$(mktemp) && printf 'x\342\200\224x\n' > "$P" && LC_ALL=C.UTF-8 grep -qP '[\x{2013}\x{2014}]' "$P" && rm -f "$P"` (muss Exit 0 geben).
- Umlaut-Audit vor jeder Abnahme: in jeder geänderten DE-Datei jede Fundstelle von `ae`, `oe`, `ue`, `ss` in hinzugefügten Zeilen gelesen und als echt oder Fehler eingestuft; Zeile `UMLAUT <datei> geprueft=<n> fehler=0`; für FR `FRANZ <datei> geprueft=<n> fehler=0`.
- Laufzeittexte (`ToolError`-Meldungen und Hinweise in `tools/contacts.py` und `nextcloud/clients/carddav.py`) tragen keine Zusicherungswörter (`never`, `no delete|move|share|overwrite`, `create-only`, `guarantee`, `only ever`, `reads only`; Gate `tests/contract/test_tool_text_assurances.py`). Vorbild ist die Wortwahl von `caldav.EVENT_WORDING` und `tasks.TASK_WORDING`.
- Pitfall 1 aus 33-RESEARCH.md gilt weiter: in Texten unter `src/` keine Großbuchstaben-Teilstrings `MOVE`, `DELETE`, `COPY`, `PROPPATCH`, auch nicht in Docstrings.
- Die URI eines geteilten Buchs (trägt die Konto-Id des Eigentümers) steht in keiner Antwort, keiner Meldung und keinem Hinweis.

## 10. Eingabedeckel (Planungsentscheid, Claude's Discretion; am Checkpoint 36-02 dem Owner zur Kenntnis)

- `full_name`: Pflicht, nach Abzug von Leerraum nicht leer, höchstens 120 Zeichen und höchstens 254 Bytes UTF-8 (Index-Kürzung von Nextcloud bei 254 Bytes, Pitfall 7 der Recherche); geschrieben wird der Wert unverändert (ablehnen statt still ändern, D-31-08).
- `emails`: höchstens 10; je 3 bis 254 Zeichen, genau ein `@` mit nicht leerem Teil davor und danach, kein Leerraum; Dublette (nach `casefold`) wird abgelehnt.
- `phones`: höchstens 10; je 1 bis 64 Zeichen, mindestens eine Ziffer; Dublette (exakt) wird abgelehnt.
- `organization`: optional, nicht leer, wenn gesetzt; höchstens 120 Zeichen und 254 Bytes.
- `addressbook`: optional, nicht leer, wenn gesetzt; höchstens 255 Zeichen; Präfix aus `GENERATED_PREFIXES` wird vor jeder Anfrage abgelehnt.
- Alle Textwerte: kein Zeichen unter U+0020 (auch TAB, CR, LF), kein U+007F, kein C1-Zeichen U+0080 bis U+009F (damit auch U+0085), kein U+2028, kein U+2029, kein einzelnes Surrogat (Wert muss sich als UTF-8 kodieren lassen). Ablehnen, nie still entfernen. Leere Einträge in Listen werden abgelehnt.
- Deckel stehen im Code der Tool-Schicht, nicht im Schema (kein `maxItems`, kein `maxLength`: kostet Bytes und liefert pydantic-Fehler statt `ToolError`).

## 11. Abbruch und Owner-Frage

Anhalten, nichts committen, was den Befund verdeckt, und den Owner fragen, wenn:

- ein Text nur durch Lockern eines Tests wahr würde oder ein Gate außerhalb von Abschnitt 7 nur durch Lockern einer Prüfung grün würde,
- die Messung in 36-02 ein Verhalten zeigt, das der Recherche widerspricht und einen Entscheid berührt (zum Beispiel ein frisches Konto ohne Buch `contacts` auch nach dem ersten Login, `oc:owner-principal` auch bei eigenen Büchern, ein erfolgreicher `PUT` in ein nur lesend geteiltes Buch oder in das System-Buch),
- ein Schreibvorgang live eine vorhandene Karte verändert, in ein nicht genanntes geteiltes Buch schreibt oder ein Konto das Buch eines anderen trifft: Sicherheitsbefund, sofort Stopp mit Beleg an den Owner,
- das Budget-Gate rot wird oder `contacts_create` 1400 Bytes erreicht und sich nicht ehrlich kürzen lässt,
- ein fremder Container das Docker-Gate dauerhaft blockiert,
- `36-SECURITY.md` einen offenen Threat (`threats_open` größer 0) trägt.

## 12. Sicherheitsabschluss (Hausregel "Security hat höchste Prio")

- Jeder Plan trägt ein `<threat_model>`. 36-09 schreibt `36-SECURITY.md` im Format von `35-SECURITY.md` (Frontmatter `phase`, `slug`, `status`, `threats_open`, `asvs_level: 1`, `block_on: high`, `register_authored_at_plan_time: true`, `created`, `audited_head`) aus den Registern von 36-01 bis 36-09 und einer Prüfung des Codes gegen HEAD. `threats_open: 0` ist Voraussetzung dafür, dass Phase 39 die Phase übernimmt (39-RULES.md Abschnitt 1); ein offener Threat wird geschlossen oder vom Owner ausdrücklich als akzeptiertes Risiko eingetragen, nie still übergangen.
- 36-10 bringt den Code samt 36-SECURITY.md auf `main`. Danach läuft `/gsd:secure-phase 36` durch die Hauptsitzung auf `main` im Hauptrepo (State A, Prüfung des vorhandenen Vertrags); ihr Audit-Trail-Eintrag liegt damit nach der letzten SUMMARY der Phase (36-10), wie 39-RULES.md Abschnitt 1 verlangt. Das steht als Übergabe in den SUMMARYs von 36-09 und 36-10.

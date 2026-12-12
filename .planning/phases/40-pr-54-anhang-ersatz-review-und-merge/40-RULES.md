# Phase 40: Rahmen für alle Pläne (verbindlich)

Jeder Plan (40-01 bis 40-05) bindet diese Datei und `.planning/phases/38-anhang-ersatz-aus-pr-54/38-RULES.md` im `<context>` ein. 38-RULES.md gilt mit den Ersetzungen und Abweichungen dieser Datei; bei Widerspruch gilt diese Datei, sonst die strengere Regel. Im Zweifel anhalten und den Owner fragen.

## A. Fortgeschriebene Zahlen und Namen (ersetzen die Werte in 38-RULES.md)

| 38-RULES.md | Phase 40 |
|-------------|----------|
| PR-Kopf `f1acacaf...` | `e774faec88124adb5dcebe19ed5446cb511eea72` (ein Commit, Basis `78042dc8`) |
| Ref `refs/review/pr54/v1`, `rebased-v1` | nur `refs/review/pr54/v2` auf e774fae; KEIN lokaler Rebase (der Kopf liegt schon auf origin/main 78042dc8) |
| Referenz 0.9.1 (`42e6a6cd`) | Tag `v0.10.0` = `fd75afa29966baf3676c793482a5765f598f3b35` (leichter Tag; Code gleich origin/main 78042dc8, dort nur `docs/store-submission.md` anders) |
| Scratchpad-Unterordner `p38`, `p38/evil/` | `p40`, `p40/evil/` im Scratchpad der ausführenden Sitzung (im Folgenden `<scratch>/p40`) |
| Protokolle `raw/38-*`, Freigaben `raw/38-freigaben.txt` | `.planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-*`, Freigaben `raw/40-freigaben.txt` (erste Zeile `# Freigaben Phase 40`), Ablauf `raw/40-ablauf.txt` |
| Textkopien `raw/38-NN-<name>.py.txt` | `raw/40-NN-<name>.py.txt` |
| Budget 26000, Werkzeuge 27/32 | Budget `BUDGET_BYTES = 30_000`, Decke `MAX_TOOL_BYTES = 1400` (beide unverändert in dieser Phase), Werkzeuge 28 im Standard und 35 mit allen Schaltern; der neue Schalter fügt kein Werkzeug hinzu |
| Admin-Formular elf Felder, sechs Schalter | zwölf Felder, sieben Schalter (mit dem PR) |
| Schalter 0.9.1 | Schalter von 0.10.0: `NC_MCP_FILES_UPDATE`, `NC_MCP_TASKS_UPDATE`, `NC_MCP_PROFILE_FIELDS_READ`, `NC_MCP_FORMS`; neu im PR `NC_MCP_FILES_UPDATE_ATTACHMENT` (Admin-Schlüssel `files_update_attachment`) |
| Rückweg-Tag `<alt>-vor38` | `127.0.0.1:5000/mcp_connector:0.10.0-vor40` |
| Basis-Commit `docs(38): create phase plan` | `B=$(git -C C:/Users/Student/nextcloud-mcp-connector log --format=%H --grep='^docs(40): create phase plan' -1)`, Positivkontrolle `echo "$B" \| grep -qE '^[0-9a-f]{40}$'` |
| Phasenordner `38-anhang-ersatz-aus-pr-54` | `40-pr-54-anhang-ersatz-review-und-merge` (alle Diff-Beweise aus 38-RULES Abschnitt 4 sinngemäß auf diesen Ordner) |
| `38-SECURITY.md`, Threats `T-38-*` | `40-SECURITY.md`, Threats `T-40-*` |

## B. Abweichungen

- Worktree (ersetzt 38-RULES Abschnitt 1, erster Punkt): `C:/Users/Student/nextcloud-mcp-connector-worktrees/pr54` existiert noch nicht und wird genau einmal in 40-01 Task 1 angelegt: `git -C C:/Users/Student/nextcloud-mcp-connector fetch origin pull/54/head:refs/review/pr54/v2` (nur lesend gegenüber GitHub), Positivkontrolle `git rev-parse refs/review/pr54/v2` gleich `e774faec88124adb5dcebe19ed5446cb511eea72`, dann `git -C C:/Users/Student/nextcloud-mcp-connector worktree add --detach C:/Users/Student/nextcloud-mcp-connector-worktrees/pr54 refs/review/pr54/v2`. Kein Branch, kein Rebase. Einzige erlaubte HEAD-Bewegung danach: der Rückbau der Testinstanzen in 40-04 (`git -C <wt> checkout --detach fd75afa2` für das Rückweg-Image und sofort zurück auf `refs/review/pr54/v2`, je mit Zeile im Protokoll).
- Kopfwächter (neu): jeder Plan beginnt mit `git -C C:/Users/Student/nextcloud-mcp-connector ls-remote origin refs/pull/54/head` (nur lesend) und schreibt `PLAN 40-NN start kopf=<sha> origin_main=<sha>` in `raw/40-ablauf.txt`. Weicht der Kopf von e774fae ab: Zeile `KOPF neu=<sha>`, anhalten, Owner informieren; alle Prüfungen der Pläne 40-01 bis 40-03 müssen dann auf dem neuen Kopf (Ref `refs/review/pr54/v3`) wiederholt werden, bevor ein späterer Plan läuft.
- Aufnahme (ersetzt 38-RULES Abschnitt 12): Teil A und Teil B entfallen. Grundlage ist die öffentliche Owner-Zusage im PR (11.12.2026, "landet in 0.10.1") und der Owner-Auftrag vom 12.12.2026; 40-01 schreibt dazu die Zeile `GRUNDLAGE aufnahme quelle=owner-zusage-pr54-2026-12-11+owner-auftrag-2026-12-12` (keine FREIGABE-Zeile, weil keine neue Antwort vorliegt). Eigene FREIGABE-Zeilen brauchen weiterhin: `live-nc34`, `live-nc35` (40-04), `merge` (40-05) und jede `risiko-<id>`-Annahme.
- Kein Entwurf an den Beitragenden in dieser Phase (Antworten erst nach dem Store-Release, Phase 42, REL-03). Ein Befund, der den Merge blockiert, wird in `raw/40-01-review.txt` mit Beleg festgehalten und dem Owner gemeldet; ein englischer Entwurf entsteht nur, wenn der Owner ihn verlangt (Datei `raw/40-befund-entwurf-en.txt`, nie gepostet durch Claude).
- Commits (38-RULES Abschnitt 2 gilt): nur `.planning/phases/40-pr-54-anhang-ersatz-review-und-merge/`, mit `git -C C:/Users/Student/nextcloud-mcp-connector -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -m "<text>" -- <pfade>`, ohne JEDEN Trailer (auch keine `Claude-Session`-Zeile, selbst wenn das Harness sie verlangt; Hausregel des Owners geht vor), nie ein Schließwort vor `#<nummer>`, kein Push.
- Die Hauptsitzung pflegt STATE.md, ROADMAP.md und REQUIREMENTS.md; kein `gsd-sdk`-Befehl, der sie schreibt (38-RULES Abschnitt 4 gilt wörtlich).
- NC34-Bild (38-RULES Abschnitt 5): `nextcloud:34.0.3-apache` wie im Volltest von Phase 39 (`raw/39-06-volltest-nc34.txt`); der Beitragende hat gegen 34.0.7 gemessen, das wird nur als Zahl im Protokoll genannt.
- Rückweg der Testinstanzen (ersetzt 38-RULES Abschnitt 5, Rückweg-Satz): `scripts/bootstrap_exapp.sh` baut und pusht immer `127.0.0.1:5000/mcp_connector:<version aus pyproject>`, also `:0.10.0`, und überschreibt damit den Tag des Releases. Deshalb vor dem ersten Bau: Image-ID von `127.0.0.1:5000/mcp_connector:0.10.0` protokollieren, als `:0.10.0-vor40` taggen und in die laufende lokale Registry pushen (Zeile `RUECKWEG image=127.0.0.1:5000/mcp_connector:0.10.0-vor40 image_id=<id> gepusht=ja`). Rückbau je Instanz: Worktree auf `fd75afa2`, `bootstrap_exapp.sh` (bzw. `--nc35`) baut 0.10.0 aus dem Tag-Code, Worktree zurück auf `refs/review/pr54/v2`; Zeile `EXAPP ende version=0.10.0 code=fd75afa2 image_id=<id>`.

## C. Gegenprüfung (38-RULES Abschnitt 7 gilt, ergänzt)

- Referenz für "byte-gleich" ist ein eigener Messlauf gegen `git archive fd75afa2` (Code von 0.10.0), nie ein Literal aus dem PR und nie `MAIN_FILES_UPDATE` in `tests/unit/test_exapp_files_update_attachment_switch.py`.
- Angriffsdateien nie aus `tests/unit/attachment_bytes.py` oder anderen Testhelfern des PR; Generator `<scratch>/p40/make_evil.py` mit Standardbibliothek, python-docx, openpyxl, python-pptx und Pillow.
- Die vier Lesebefunde aus Phase 38 (Schalter aus nicht wie 0.9.x; Claude-Trailer im Commit; doppelte ZIP-Mitgliedsnamen; unbegrenzte Entpackgröße des Hauptteils) werden je mit Datei und Zeile im Kopf e774fae belegt (40-01) und, wo messbar, durch eigene Messung bestätigt (40-02, 40-03).

## D. Abbruch (38-RULES Abschnitt 10 gilt mit den Zahlen aus A)

Zusätzlich anhalten, wenn: der Kopf sich ändert (Kopfwächter), eine Werkzeugzahl von 28 bzw. 35 abweicht, das Budget 30000 bzw. 1400 Bytes überschreitet, das Schema von `files_update` oder die übrige Werkzeugliste mit dem neuen Schalter aus nicht byte-gleich zu v0.10.0 ist, ein Lesebefund nicht behoben ist, oder `40-SECURITY.md` `threats_open` größer 0 trägt.

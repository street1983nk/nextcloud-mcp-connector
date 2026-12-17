---
phase: 42-release-0-10-1
plan: 10
subsystem: Runbook-Schritte 4 und 5 für 0.10.1: Changelog-Datum, Fast-Forward von main, CI auf main, Tag v0.10.1, release-Workflow, Release-Notiz
tags: [rel-02, release, fast-forward, tag, ci, ghcr, github-release, owner-freigabe]
requires:
  - phase: 42-09 (CI_SHA cdf7875e, Draft-PR 90 auf plan/release-0101, 42-SECURITY.md mit threats_open 0)
provides:
  - öffentliches main auf dem Release-Stand 37d32e6d5b06754ac19fd098d397424285dd5a12, PR 90 MERGED ohne Merge-Commit
  - acht grüne CI-Jobs auf main (Läufe 50043257724 und 50043257734)
  - Tag v0.10.1 (leichtgewichtig) auf genau diesem Stand
  - Image ghcr.io/street1983nk/mcp_connector:0.10.1 als OCI-Index mit linux/amd64 und linux/arm64
  - Release-Asset mcp_connector-0.10.1.tar.gz (82774 Bytes, sha256 7711c760) und die englische Release-Notiz am GitHub-Release
affects: [42-11 (Signatur über das heruntergeladene Asset und Store-Submit, je eigene Owner-Frage), 42-12 (Nachweise und Nachtrag des Sicherheitsvertrags), 42-13 (Antworten an die Melder)]
tech-stack:
  added: []
  patterns:
    - "Zwei getrennte Owner-Fragen für zwei Außenwirkungen: merge-main und tag-v0.10.1, keine davon aus der anderen abgeleitet"
    - "Der Wortlaut der Owner-Antwort wird unverändert festgehalten, auch wenn er von der Option abweicht (zweimal 'Ja' statt 'merge' beziehungsweise 'tag')"
    - "Jede Prüfung bekommt eine Positivkontrolle, die einen gepflanzten Fehler meldet; eine stumme Prüfung gilt nicht als Entwarnung"
    - "Der 200-Beleg der Store-Bild-URLs wird nach dem Fast-Forward und vor dem Tag gemessen, samt Byte-Gleichheit mit den Dateien im Repo"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-10-release.txt
    - .planning/phases/42-release-0-10-1/raw/42-10-datum.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-10-zaehle.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-10-index.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-10-tocrlf.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-10-pflanze.py.txt
  modified:
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
key-decisions:
  - "Das Changelog-Datum wurde vor dem Fast-Forward vom 16.12. auf den 17.12. gesetzt, weil das Datum im signierten Archiv mitreist; am Tag-Tag erneut geprüft, gleich=ja"
  - "Der Owner hat beide Außenwirkungen einzeln freigegeben, beide Male wörtlich mit 'Ja'; der Unterschied zur Option wurde im Protokoll nicht geglättet"
  - "Der Push wurde zunächst vom globalen Schutzhaken check-no-master-push.sh abgelehnt; der Haken wurde nicht abgeschaltet und nicht umgangen, sondern der Befehl in die normale Form gebracht, worauf der Haken seine eigene GitHub-Ausnahme anwandte"
  - "Die Release-Notiz ging unverändert an das Release; der Owner hat sie mit der Tag-Antwort ohne Änderungswunsch abgenommen"
requirements-completed: [REL-02]
duration: ca. 2 h über zwei blockierende Owner-Checkpoints
completed: 2026-12-17
---

# Phase 42 Plan 10: main auf dem Release-Stand, Tag v0.10.1 und grüner release-Workflow

**0.10.1 ist veröffentlicht: `main` steht per Fast-Forward auf `37d32e6d`, PR 90 ist dadurch MERGED, alle acht CI-Jobs auf `main` sind im ersten Versuch grün, der leichtgewichtige Tag `v0.10.1` zeigt auf genau diesen Stand, und der release-Workflow hat das Multi-Arch-Image nach ghcr.io und das Store-Archiv mit der abgenommenen englischen Notiz an das GitHub-Release gebracht.**

## Ablauf

- Eingangs-Gate 42-RULES A: `branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1`, Start `main=96cd6f1b`, `origin/main=2d3f5564`, 72 Commits ungepusht.
- Task 1: Das Datum des 0.10.1-Blocks stand in allen drei Changelogs auf dem 16.12., heute ist der 17.12. Die drei Kopfzeilen wurden auf Byte-Ebene gesetzt (CRLF und Dateigröße unverändert), danach liefen alle sieben Gates grün. Die Voraussetzungen stehen als fünf VORAUS-Zeilen im Protokoll, dann ging die Vorlage an den Owner.
- Task 2: Antwort "Ja", festgehalten als `FREIGABE merge-main antwort=merge`. `gh pr ready 90`, Pflichtprüfung unmittelbar vor dem Push (75 Commits, eine einzige Autor- und Committer-Paarung, keine Trailer, keine Schließwörter), dann Fast-Forward von `plan/release-0101` und `main` auf `37d32e6d`. PR 90 wurde dadurch MERGED, `git log --merges` im Bereich ergibt 0 Zeilen. Acht CI-Jobs auf `main` grün, kein abgebrochener Job.
- Zwischen Fast-Forward und Tag: beide `<screenshot>`-URLs aus `appinfo/info.xml` antworten 200 und liefern byteweise die Dateien aus dem Repo. Vor dem Fast-Forward antwortete das neue Hauptbild noch 404, der Wechsel ist also gemessen und nicht angenommen.
- Task 3: Antwort "Ja", festgehalten als `FREIGABE tag-v0.10.1 antwort=tag`, zusammen mit der Abnahme der Release-Notiz.
- Task 4: Datum am Tag-Tag erneut gegen `git show 37d32e6d:CHANGELOG*.md` geprüft (gleich=ja), Tag leichtgewichtig gesetzt wie `v0.10.0`, `PRUEFUNG vor=tag` mit leerem Bereich, Tag gepusht. Der release-Workflow lief im ersten Versuch grün, danach wurden Asset und Notiz geprüft.

## Ergebnisse in Zahlen

| Gegenstand | Wert |
| --- | --- |
| Release-Stand | `37d32e6d5b06754ac19fd098d397424285dd5a12` (main, plan/release-0101 und Tag) |
| PR 90 | MERGED, 2026-12-17T11:33:51Z, mergeCommit gleich dem Release-Stand |
| CI auf main | 8 von 8 success, Läufe 50043257724 (CI) und 50043257734 (Security scans), 0 Wiederholungen |
| Tag | `v0.10.1`, leichtgewichtig (`git cat-file -t` ergibt `commit`, wie bei `v0.10.0`) |
| release-Workflow | Lauf 50046679984, Job `publish`, conclusion success |
| Image | `ghcr.io/street1983nk/mcp_connector:0.10.1`, OCI-Index `sha256:253b0643`, `linux/amd64` `sha256:575ed923`, `linux/arm64` `sha256:44618090` |
| Asset | `mcp_connector-0.10.1.tar.gz`, 82774 Bytes, sha256 `7711c7605e9f4df274b921313e947634b057c67a602c65bba71b429008bfde3b` |
| Store-Bilder | `connections-0101.png` 200 mit 853509 Bytes, `connections-page-v2.png` 200 mit 41825 Bytes |
| Gates vor dem Datums-Commit | pytest 10238 passed und 35 skipped, Budget 28 Werkzeuge mit 19571 Bytes und 35 mit 26394 Bytes bei Decke 30000, ruff, pyright 0/0/0, vulture leer, Gesamtlauf 10273 gegen `--collect-only` 10273 |

## Task-Commits

1. Task 1 Datum: `0da67871` docs(42-10): date of the 0.10.1 changelog block
2. Task 1 Protokoll und Voraussetzungen: `e731bc8c` docs(42-10): changelog date and the prerequisites of the fast-forward
3. Task 2 Owner-Antwort: `37d32e6d` docs(42-10): owner answer on the fast-forward of main; das ist zugleich der Release-Stand, auf den der Tag zeigt
4. Task 2 Abschluss: `4b19c6f3` docs(42-10): main fast-forwarded to the release state (lokal, liegt über origin/main)
5. Task 4: `1fcfdc0e` docs(42-10): tag v0.10.1 and release workflow (lokal)
6. Abschluss dieses Plans: docs(42-10): tag v0.10.1 published and release workflow green (dieser Commit, lokal)

Die Commits ab `4b19c6f3` liegen bewusst über `origin/main` und sind nicht gepusht; der Tag zeigt ausdrücklich auf `37d32e6d` und nicht auf einen von ihnen. Der Push dieser Planungs-Commits ist der Nachtrag in 42-12 mit eigener Owner-Frage.

## Abweichungen vom Plan

### Rule 3, blockierende Lage, ohne Umgehung behoben

**1. Der erste Push-Aufruf wurde vom globalen Schutzhaken abgelehnt**

- **Gefunden in:** Task 2, unmittelbar vor dem Fast-Forward
- **Lage:** `~/.claude/hooks/check-no-master-push.sh` meldete "BLOCKED: Direct push to master/main ist verboten". Das Skript trägt in Zeile 17 eine ausdrückliche GitHub-Ausnahme (Owner-Entscheid vom 11.06.2026) und liest dafür in Zeile 21 das Remote aus dem Verzeichnis, das es aus dem Befehl parst. Der Zusatz `|| exit 1` hinter dem `cd` hat diese Erkennung zerlegt, worauf der Haken ein leeres Remote sah und sperrte.
- **Behandlung:** Der Haken wurde nicht abgeschaltet, nicht verändert und nicht umgangen. Derselbe Push lief in der normalen Form (`cd` ohne Zusatz, wie in 42-09), der Haken wertete seine eigene GitHub-Regel aus und ließ durch. Lage und Behandlung stehen als `PUSH-HINWEIS` im Protokoll.
- **Commit:** kein eigener, der Vorgang ist in `raw/42-10-release.txt` dokumentiert.

### Eigener Fehler, offen benannt

**2. Ein Aufruf in der verbotenen Form `python -`**

- **Gefunden in:** Task 4, beim Lesen des Image-Index
- **Fehler:** Ich habe einmal `uv run --no-sync python -` mit einem Here-Dokument abgesetzt, was die Hausregel vom 14.11. verbietet. Der Aufruf blieb erwartungsgemäß an stdin hängen.
- **Behandlung:** Prozess beendet, das Messprogramm als Datei `42-10-index.py` im Scratchpad geschrieben und mit Pfad aufgerufen, Textkopie als `raw/42-10-index.py.txt`. Aus dem fehlerhaften Aufruf ist kein Messwert in ein Protokoll geflossen.

Sonst wurde der Plan ausgeführt wie geschrieben.

## Owner-Freigaben dieses Plans

| Schritt | Antwort | Wortlaut | Fundstelle |
| --- | --- | --- | --- |
| `merge-main` | merge | "Ja" | raw/42-freigaben.txt:27 und :28 |
| `tag-v0.10.1` | tag | "Ja" | raw/42-freigaben.txt:29 und :30 |

Beide Fragen wurden einzeln gestellt und einzeln beantwortet; keine wurde aus der anderen abgeleitet. Die Abnahme der Release-Notiz steckt ausdrücklich in der Antwort auf die Tag-Frage.

## Grenzen dieses Plans

Keine Signatur, keine Store-Einreichung, keine Antwort an einen Melder. Kein Asset gelöscht, kein Tag umgeschrieben, kein zweiter Tag, keine Wiederholung eines CI-Laufes. `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` sind nach 42-RULES B übersprungen; STATE.md, ROADMAP.md und REQUIREMENTS.md pflegt die Hauptsitzung.

## Offene Punkte für 42-11

- Signatur über das **heruntergeladene** Asset, nie über `dist/`, mit eigener Owner-Frage `signatur`.
- Store-Einreichung wie bei 0.10.0 über `store-submit.yml` im Repo `street1983nk/nextcloud-search`, eigene Owner-Frage `submit`; dabei das Hauptbild im Store ersetzen (FREIGABE 42-09-hauptbild).
- Der Befund B-42-09-02, der Store-Pin deckt die `<screenshot>`-Einträge nicht ab, bleibt nach Owner-Entscheid bis 0.10.2 offen.

## Self-Check: PASSED

Geprüft am 2026-12-17, je mit Positivkontrolle (eine erfundene Datei und ein erfundener Hash werden als fehlend gemeldet):

- Dateien vorhanden: raw/42-10-release.txt, raw/42-10-datum.py.txt, raw/42-10-zaehle.py.txt, raw/42-10-index.py.txt, raw/42-10-tocrlf.py.txt, raw/42-10-pflanze.py.txt, 42-10-SUMMARY.md
- Commits vorhanden: 0da67871, e731bc8c, 37d32e6d, 4b19c6f3, 1fcfdc0e
- `git ls-remote --tags origin v0.10.1` liefert `refs/tags/v0.10.1` auf 37d32e6d5b06754ac19fd098d397424285dd5a12
- `gh release view v0.10.1` liefert das Release mit dem Asset mcp_connector-0.10.1.tar.gz

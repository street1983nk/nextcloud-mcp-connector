---
phase: 36-kontakt-anlegen
plan: 01
subsystem: contacts
tags: [carddav, messung, worktree, gates]
requires: []
provides:
  - Worktree contacts-0100 auf Branch plan/v1.9-0100
  - raw/36-01-basis.txt (Basis-SHA, Ausgangszahlen)
  - raw/36-01-gates.txt (Gate-Inventur mit Datei:Zeile)
  - scripts/contacts_measure.py (Messprogramm für 36-02)
affects: [36-02, 36-04, 36-05, 36-06, 36-07, 36-09]
tech-stack:
  added: []
  patterns: [Spike-Helfer per Pfad laden, Marken statt Konto-Ids, Scan jeder Protokollzeile]
key-files:
  created:
    - scripts/contacts_measure.py
    - tests/unit/test_contacts_measure.py
    - .planning/phases/36-kontakt-anlegen/raw/36-01-basis.txt
    - .planning/phases/36-kontakt-anlegen/raw/36-01-gates.txt
  modified: []
decisions:
  - "Konto-Ids der beiden Laufkonten werden zusätzlich beim Geheimnis-Scan registriert (zweite Sperre neben owner_mark/uri_form)"
  - "teardown als eigener Unterbefehl löscht nur Konten der Namensform mcp36<hex8>[ab]; Karten und Freigaben verschwinden mit den Konten"
  - "Testdaten mit Umlauten stehen als \\u-Escapes im Code, damit Programm und Test ASCII bleiben"
metrics:
  duration: "ca. 75 min"
  completed: 2026-11-27
---

# Phase 36 Plan 01: Arbeitsort, Ausgangslage und Messprogramm Summary

Worktree `contacts-0100` angelegt, Ausgangszahlen (32/22938, 27/18611, Budget 26000) bestätigt, 47 bewegliche Gates mit Datei:Zeile belegt und das Messprogramm `scripts/contacts_measure.py` für die Livemessung in 36-02 gebaut, mit 44 Unit-Tests der reinen Helfer.

## Basis

- `BASIS sha=133ef3191a1003892c720b8958ef983f700cacaa` (Commit "docs(36): create phase plan"), Positivkontrolle ok, Vorfahre von HEAD.
- Worktree `C:/Users/Student/nextcloud-mcp-connector-worktrees/contacts-0100`, Branch `plan/v1.9-0100`, angelegt von `main@7bce62c1`. `uv.lock` und `pyproject.toml` unverändert.

## Gate-Zahlen

| Gate | Vor dem Bau | Am Planende |
|------|-------------|-------------|
| pytest unit+contract | 8431 passed, 35 skipped | 8475 passed, 35 skipped |
| check_tool_budget | 22938 Bytes / 32 (alle Schalter), 18611 / 27 (Standard), Budget 26000 | unverändert |
| ruff check | grün | grün |
| ruff format --check | 420 Dateien | 422 Dateien |
| pyright | 0 Fehler | 0 Fehler |
| vulture | grün | grün |

Diff-Beweis: `git diff --stat "$B" -- src/` ist leer.

## Gate-Inventur (raw/36-01-gates.txt)

47 `GATE-ZEILE`-Einträge, jeder einem Plan zugeordnet (36-04, 36-05, 36-06, 36-07, 36-09), kein `GATE-OFFEN`. Zusatzfunde, die die Recherche nicht nennt:

- `tests/integration/test_canary.py:16` Docstring "n == 30: the 27 standard tools": 36-07.
- `tests/contract/test_no_destructive_calls.py:1192` Docstring "seven plus one" und Modul-Docstring Z. 11 (Aufzählung der PUT-Stellen): 36-04.
- `tests/contract/test_tool_surface.py:301` Meldung "contacts_search only reads": bleibt wahr, 36-06 nur prüfen.
- `tests/integration/test_canary_world.py:243` prüft `cw.WRITE_KINDS`: folgt der Erweiterung um `contact` in 36-07.
- `tests/integration/test_contacts_search.py:1` Docstring "read only": gilt nur für `contacts_search`, bleibt wahr.
- `docs/threat-model.md` hat keinen Eintrag T-01-57 (T-01-57 steht nur in `carddav.py:24`, `tools/contacts.py:6`, `test_carddav_client.py:372`); 36-09 legt die neuen Einträge an.
- `FAKT write_kind_card=deck`: `card` in `WRITE_KINDS` ist die Deck-Karte, die neue Art heißt `contact`.
- `test_disabled_tools.py` liegt unter `tests/unit`, nicht `tests/contract`.

## Messprogramm für 36-02

Unterbefehle (Fallnamen fest, wie im Plan verlangt):

```
uv run --no-sync python scripts/contacts_measure.py up --instance nc34 --out <scratch>/p36/up-nc34.txt
uv run --no-sync python scripts/contacts_measure.py live --instance nc34 --env-file <pfad>/.env.exapp \
    --steps buecher,eigenschaften,schreiben,lesen --out <scratch>/p36/live-nc34.txt
uv run --no-sync python scripts/contacts_measure.py teardown --instance nc34 --env-file <pfad>/.env.exapp --out <scratch>/p36/teardown-nc34.txt
uv run --no-sync python scripts/contacts_measure.py stop --instance nc34 --out <scratch>/p36/stop-nc34.txt
# danach dasselbe mit --instance nc35 und .env.nc35
uv run --no-sync python scripts/contacts_measure.py classify --fixture <xml> --own <id>
```

- `up`: `docker ps`-Gate (nur `nc-mcp-exapp-*`, `nc35-*`, `nc_app_mcp_connector` erlaubt; anderer Stapel läuft: Abbruch), RAM-Gate mit Zeile `RAM frei_kib=<n> gate=ok|rot` (Schwelle 4194304 KiB), NC34 per `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait`, NC35 per `docker start nc35-nc nc35-harp nc35-caddy`.
- `stop`: NC34 `docker compose -f compose.exapp.yml stop`, NC35 `docker stop`; Zeile `DOCKER ende eigene=<n>`.
- `live`: zwei Konten `mcp36<hex8>a/b` (Passwort zufällig, nur im Speicher, App-Passwort per occ), Fälle `buecher-vor-login`, `buecher-nach-login`, `buch-eigen`, `buch-geteilt-lesend`, `buch-geteilt-schreibend`, `buch-selbst-geteilt`, `buch-system`, `buch-interaktion`, `anlegen`, `zweites-put`, `uid-belegt`, `geteilt-lesend`, `geteilt-schreibend`, `system`, `interaktion`, `zwei-konten`, `rueckleser-ohne-accept`, `rueckleser-v4`, `suche`, `gleichheit`, je Art `appapi` und `apppw`; nicht herstellbare Fälle als `ergebnis=nicht-messbar grund=<...>`. Ein unerwartet angenommener Schreibvorgang (außer `geteilt-schreibend`) erzeugt eine Zeile `BEFUND ...`. Am Ende immer `AUFRAEUMEN karten=<n> freigaben=<n> konten=<n> rest=<n> grundlinie_gleich=ja|nein`.
- `teardown`: zweiter Rückweg, löscht nur Konten der Form `mcp36<hex8>[ab]`.
- Jede Zeile läuft durch `spike.scan_for_secrets`; Werte der Env-Datei (ab 4 Zeichen) und ihre ersten 12 Zeichen sowie beide Konto-Ids sind registriert.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blockierend] Zweites `uv sync --frozen --extra documents`**
- **Gefunden in:** Task 1
- **Problem:** Nach `uv sync --frozen` fehlten die Extras `documents` (python-docx, pypdf, python-pptx, openpyxl); pytest brach mit 4 Sammelfehlern ab, pyright mit 19 Fehlern.
- **Lösung:** einmal `uv sync --frozen --extra documents`, genau wie die CI (`.github/workflows/ci.yml:26`); nur aus dem Lock, keine neue Abhängigkeit, `git diff --quiet -- uv.lock pyproject.toml` danach grün. 36-RULES.md Abschnitt 1 nennt nur ein `uv sync --frozen`; das ist die Abweichung.
- **Commit:** keiner (Umgebung)

**2. [Rule 2] Zusätzliche Tests für die Messkarte**
- `build_card` und `card_version` mit eigenem kleinem Zeilenparser geprüft (R9), weil der `PUT`-Rumpf sonst ungeprüft in die Messung ginge. Im feat-Commit enthalten.

Sonst wie geplant.

## Hinweise für 36-02

- `live` ist ohne Netz nur in den reinen Helfern geprüft; die Netzpfade laufen erst in 36-02 zum ersten Mal. Ein Fehler dort ist ein Korrektur-Commit an `scripts/contacts_measure.py`, nicht am Produkt.
- Die Env-Datei liest das Programm wie `tasks_measure.py` selbst über `spike.read_env_file` (nie ausgegeben). Für `appapi` braucht sie `APP_SECRET` (dazu `APP_ID`, `APP_VERSION`, `AA_VERSION`); fehlt `APP_SECRET`, werden alle appapi-Fälle `nicht-messbar grund=kein-zugang`.
- NC34-Basis-URL ist `http://127.0.0.1:8081` (Standard von `NC_EXAPP_PORT`), NC35 `http://127.0.0.1:8082`.
- `up` startet den ExApp-Container `nc_app_mcp_connector` nicht; die Impersonation prüft Nextcloud selbst. Falls 36-02 zeigt, dass er laufen muss, ist das vor dem Lauf von Hand nach 36-RULES.md Abschnitt 5 zu klären.
- Fehlt einem Konto nach dem Login das Buch `contacts`, legt `live` es per `occ dav:create-addressbook` an und protokolliert `angelegt_per_occ=ja`; der Messwert `buecher-nach-login` steht davor.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche außerhalb des Registers: das Programm liegt unter `scripts/`, wird in diesem Plan nicht gegen eine Instanz ausgeführt.

## Commits

| Task | Commit | Text |
|------|--------|------|
| 1 | 1e73855a | docs(36-01): baseline and gate inventory |
| 2 RED | a0d0a438 | test(36-01): helpers of the contacts measurement |
| 2 GREEN | bc6f90f4 | feat(36-01): measurement program for contacts_create |

## TDD Gate Compliance

RED-Commit `test(...)` (a0d0a438, Test rot wegen fehlendem Programm) vor GREEN-Commit `feat(...)` (bc6f90f4). Kein Refactor-Commit.

## Self-Check: PASSED

Alle vier Dateien vorhanden, Commits 1e73855a, a0d0a438, bc6f90f4 im Log, keine U+2013/U+2014 (Positivkontrolle ok), Umlaut-Audit: UMLAUT 36-01-SUMMARY.md geprueft=31 fehler=0.

---
phase: 42-release-0-10-1
plan: 06
subsystem: Release-Stand 0.10.1 (Versionen, CHANGELOG, Texte, Entwürfe)
tags: [rel-01, rel-03, version, changelog, sprache, entwuerfe]
status: complete
requires:
  - phase: 42-04 (CHANGELOG Unreleased mit 13 Einträgen je Sprache)
  - phase: 42-05 (Store-Text K unverändert, Pin ec397832)
provides:
  - Version 0.10.1 an allen fünf Stellen (pyproject, __init__, info.xml version und image-tag, uv.lock)
  - CHANGELOG-Block 0.10.1 in EN/DE/FR mit Vergleichslinks
  - raw/42-06-sprache.txt (Sprachdurchsicht, 7 Befunde behoben, offen=0)
  - raw/42-06-release-notes.md, raw/42-06-pr-text.md, raw/42-06-antwort-{pr54,84,59,88,89}.md
  - neue tools/list-SHA-Referenz für 42-07 bis 42-09 (nur serverInfo.version geändert)
affects: [42-07, 42-08, 42-09, 42-10, 42-13]
tech-stack:
  added: []
  patterns:
    - "Versionsgleichheit per Import, ElementTree und tomllib statt grep, mit gepflanzter Kontrolle"
    - "SHA-Abweichung von tools/list auf eine einzige Drahtstelle zurückgeführt (Rücksetzen ergibt die Referenz)"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-06-abschluss.txt
    - .planning/phases/42-release-0-10-1/raw/42-06-sprache.txt
    - .planning/phases/42-release-0-10-1/raw/42-06-release-notes.md
    - .planning/phases/42-release-0-10-1/raw/42-06-pr-text.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-pr54.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-84.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-59.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-88.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-89.md
  modified:
    - pyproject.toml
    - uv.lock
    - src/mcp_connector/__init__.py
    - appinfo/info.xml
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "uv.lock nur über uv lock (Auftrag der Hauptsitzung): uv 0.11.7 schreibt zusätzlich revision 5->3 und einen gleichwertigen cffi-Marker; uv lock --check grün, CI nutzt --frozen"
  - "CHANGELOG-Datum 2026-12-16 als vorläufiges Tag-Datum; 42-10 zieht es am Tag-Tag nach"
  - "tools/list-SHA neu verankert, weil nur serverInfo.version im _meta wechselt; Werkzeugfläche und Bytes unverändert"
  - "Stilhinweis 'makes the whole value ignored' (src, info.xml, Doku) nicht geändert, Owner-Frage"
requirements-completed: []
duration: ca. 40 min Arbeit plus ca. 35 min Testläufe (17:39 bis 18:20)
completed: 2026-12-16
---

# Phase 42 Plan 06: Version 0.10.1, CHANGELOG-Block, Sprachdurchsicht und Entwürfe

Version 0.10.1 an allen gemessenen Stellen, CHANGELOG-Block 0.10.1 (13/13/13 Einträge) mit Links, Sprachdurchsicht von 20 Dateien mit 7 behobenen Befunden (DE 1, FR 6), Release-Notiz mit dem Breaking Change zuerst, PR-Text und fünf Antwortentwürfe; alle Gates grün (10232 passed, 35 skipped).

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=7d7ef62b, 42 ungepusht.
- Task 1 (13592fe2): Versionsstellen gemessen (5 aktive, Rest bewusst: Store-Text K, Pin, datierte Kommentare, Historie), Byte-Ersetzung an vier Stellen, `uv lock`, CHANGELOG-Block per Skript, Gegenproben, alle Gates, Commit.
- Task 2 (a063176e): 20 Dateien der Flächenliste gelesen, 7 Befunde behoben, Gates erneut grün, Commit.
- Task 3 (a7474144): Release-Notiz, PR-Text, fünf Antworten aus dem CHANGELOG-Block und den Verläufen (gh, nur lesend), Prüfungen, Commit.

## Prüfungen

- VERSION import=0.10.1 infoxml=0.10.1 imagetag=0.10.1 pyproject=0.10.1 uvlock=0.10.1 gleich=ja; Kontrolle erkannt.
- CHANGELOG-PARITAET 0.10.1 en=13 de=13 fr=13 je_abschnitt=[5, 4, 4]; Blockinhalt gleich dem Unreleased-Inhalt von 7d7ef62b; Kontrolle erkannt.
- Gates: unit/contract 10232 passed, 35 skipped; Gesamtlauf 10232/35 = 10267 gesammelt; Versionstests 189 passed; Budget 28/35, 19571/26394 Bytes, files_upload 1398; ruff, format (467), pyright 0/0, vulture grün; Warnungen nur anyio CallSpec2.
- TOOLS neu: standard f372b656..., alle c012f0af...; Ursache allein `/_meta/io.modelcontextprotocol/serverInfo/version`, Rücksetzen ergibt die 42-01-Referenz.
- Sprache: UMLAUT 52 Fundstellen 0 Fehler, FRANZ 39 Zeichen 0 Fehler, Dash 0 (Kontrolle erkannt).
- Entwürfe: Schließwort 0 (Kontrolle erkannt), kein Claude/Session/Attribution, kein `@` im Posttext, alle fünf Antworten mit Vermerk Store-Release.
- Commits: Autor und Committer nur street1983nk <k.cherif@outlook.de>, keine Trailer, keine Schließwörter.

## Deviations from Plan

1. **[Auftrag] uv.lock nicht nur Projektversion:** Der Auftrag verbietet die Handbearbeitung; `uv lock` (uv 0.11.7) ändert zusätzlich `revision` 5->3 und den cffi->pycparser-Marker (auf CPython gleichwertig). `UVLOCK nur_version=nein`, Wirkung belegt (`uv lock --check` exit 0, CI/Dockerfile `--frozen`). Plan-Verify verlangt das nicht; Rückweg wäre ein uv mit revision 5 oder die Byte-Ersetzung nach Owner-Entscheid.
2. **[Rule 1] tools/list-SHA wich ab:** nicht angehalten, weil die Ursache gemessen auf die Versionszeichenkette in `serverInfo` zurückgeht (wie der Byte-Befund in 39-05); neue Referenz in raw/42-06-abschluss.txt.
3. **Diffbeweis:** `docs/hardening.de.md` und `docs/hardening.fr.md` stehen nicht in files_modified, werden aber von Task 2 ausdrücklich erlaubt (Befunde in Doku direkt beheben); dazu sieben Textkopien der Skripte (42-RULES B) und diese SUMMARY.
4. **Breiter grep traf .env.exapp/.env.nc35** (je eine Zeile `APP_VERSION=0.10.0`); nicht angefasst, Werte keine Geheimnisse, der Bootstrap in 42-07 schreibt 0.10.1.
5. **Commit-Typ Task 1 `chore(42-06)`** wie im Plan (Auftrag nannte docs/fix als Beispiele des Repo-Stils).

## Offene Punkte für 42-07 und später

- Volltest NC34: ExApp aus dem sauberen Stand neu bauen und registrieren (Bootstrap liest 0.10.1 aus info.xml); TOOLS-Referenz ab jetzt f372b656.../c012f0af....
- FREIGABE 42-07-adminbild: Admin-Bild neu aufnehmen mit versioniertem Bildnamen (BEFUND 42-04-01).
- Release-Notiz Abschnitt "Tested" ist bewusst ein Platzhalter und wird aus 42-07/42-08 gefüllt.
- CHANGELOG-Datum 2026-12-16 in 42-10 gegen den Tag-Tag prüfen.
- Owner-Frage (Stil): "an invalid entry makes the whole value ignored" in strings.py, info.xml, CHANGELOG.md und Doku, Vorschlag "causes the whole value to be ignored"; nur mit Owner-Entscheid (src-Text).
- Antworten erst nach dem Store-Release, je eigene FREIGABE kommentar-<ziel> in 42-13.

## Threat-Register

- T-42-06-01 mitigate: Grep plus Import/XML/TOML-Gegenprobe, Versionsgleichheitstests im Gesamtlauf grün.
- T-42-06-02 mitigate: Grep auf Claude/session_/Schließwörter über alle sieben Entwürfe leer; Owner sieht alles vor dem Posten.
- T-42-06-03 mitigate: Antworten nennen nur Fakten aus dem CHANGELOG-Block und dem Code (Satz wörtlich aus server/__init__.py, stdio-Lesepfad config.py); Neuprüfung in 42-13.

## Known Stubs

- raw/42-06-release-notes.md, Abschnitt "Tested": Platzhalter, absichtlich, wird nach 42-07/42-08 gefüllt (vor der Veröffentlichung in 42-10).

## Self-Check: PASSED

Commits 13592fe2, a063176e, a7474144 vorhanden; alle raw/42-06-Dateien vorhanden.

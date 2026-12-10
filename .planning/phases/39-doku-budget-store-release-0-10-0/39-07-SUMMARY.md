---
phase: 39-doku-budget-store-release-0-10-0
plan: 07
subsystem: release
tags: [sprache, de, en, fr, umlaut, dash, DOC-06, EXAPP-17]
requires:
  - raw/39-01-tor.txt (UMFANG contacts=ja forms=ja pr54=nein, BUDGET alle=35)
  - raw/39-06-volltest-nc34.txt (MELDUNG-Zeilen)
  - FREIGABE textfix-src antwort=aenderung-folgepunkte-0.10.1 (raw/39-freigaben.txt)
provides:
  - Sprachprotokoll aller nutzersichtbaren Texte von 0.10.0 (SPRACHE gesamt fehler_offen=0)
  - 13 Sprachkorrekturen in README, CHANGELOG und docs (EN/FR/DE, sprachspezifisch)
  - 7 benannte Folgepunkte unter src/ für 0.10.1
affects: [39-08, 39-09, 0.10.1]
tech-stack:
  added: []
  patterns: [byte-genaue CRLF-Ersetzung mit Eindeutigkeitsprüfung je Fund]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-07-sprache.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-07-SUMMARY.md
  modified:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
    - README.md
    - README.fr.md
    - CHANGELOG.md
    - CHANGELOG.fr.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
    - docs/threat-model.md
decisions:
  - "Owner-Entscheid 'Nach 0.10.1' (2026-12-10): die 7 Fehler unter src/ bleiben in 0.10.0 unverändert und sind benannte Folgepunkte für 0.10.1; kein Rückweg in die Vorphase"
  - "store-text-2 entfällt: keine Fehler in den sechs Store-Texten; info.xml und Pin unberührt"
  - "Die 13 Korrekturen sind sprachspezifisch; die übrigen Sprachfassungen derselben Sätze waren fehlerfrei und bleiben unverändert"
metrics:
  duration: ca. 1 h 30 min (zwei Sitzungen, Checkpoint dazwischen)
  completed: 2026-12-10
---

# Phase 39 Plan 07: Sprachdurchsicht 0.10.0 Summary

Jedes nutzersichtbare Wort von 0.10.0 in DE/EN/FR gelesen (READMEs, CHANGELOG-Block 0.10.0, sechs Store-Texte, elf in v1.9 geänderte docs-Seiten, tools/list mit 35 Werkzeugen, Meldungen aus 39-06, Admin-Felder); 20 Fehler gefunden, 13 in README/CHANGELOG/docs behoben, 7 unter src/ laut Owner als Folgepunkte für 0.10.1 benannt; Store-Text fehlerfrei und unverändert.

## Behobene Fehler (13)

| # | Stelle | alt | neu |
|---|--------|-----|-----|
| 1 | README.md:189 | What they do not: | What they do not do: |
| 2 | README.fr.md:80 | via l'unique site de PATCH | via l'unique appel PATCH |
| 3 | README.fr.md:221 | via l'unique site de PATCH | via l'unique appel PATCH |
| 4 | README.fr.md:225 | avant de répéter l'appel | avant que l'appel soit répété |
| 5 | CHANGELOG.md:21 | its only own address book | the only address book of its own |
| 6 | CHANGELOG.fr.md:41 | via l'unique site de PATCH | via l'unique appel PATCH |
| 7 | CHANGELOG.fr.md:45 | avant de répéter l'appel | avant que l'appel soit répété |
| 8 | CHANGELOG.fr.md:58-59 | avant de répéter l'appel (#61) | avant que l'appel soit répété (#61) |
| 9 | docs/hardening.de.md:118 | Sichtbar wird das unmittelbar nachdem | Sichtbar wird das, unmittelbar nachdem |
| 10 | docs/hardening.fr.md:202-203 | via l'unique site de PATCH | via l'unique appel PATCH |
| 11 | docs/hardening.fr.md:206 | l'apport de la personne | la saisie de la personne |
| 12 | docs/threat-model.md:168-172 | the own book / the one own writable book / an own book the account shares | the account's own book / the one writable book of its own / a book of its own that the account shares |
| 13 | docs/threat-model.md:225-226 (Inhalt) | the hint of the refusal points at listing the forms instead of at a retry | neither refusal hint suggests a retry: a 403 points at the missing permission, a 404 at looking the form up first |

Alle Änderungen byte-genau mit CRLF; `git diff --numstat` nur die 17 geänderten Zeilen. Zusätzliche docs-Pfade gegenüber `files_modified` des Plans: docs/hardening.de.md, docs/hardening.fr.md, docs/threat-model.md.

## Folgepunkte für 0.10.1 (Owner: "Nach 0.10.1")

1. src/mcp_connector/tools/contacts.py:397 "The only own address book" -> "The only address book of its own"
2. src/mcp_connector/tools/contacts.py:437 Hint "Name an own one by its uri" -> "Name one of your own by its uri"
3. src/mcp_connector/tools/contacts.py:453 "has no own address book to write to, and ..." -> "has no address book of its own to write to, and ..."
4. src/mcp_connector/tools/contacts.py:458 "has no own address book to write to." -> "has no address book of its own to write to."
5. src/mcp_connector/exapp/ui/strings.py:866 "the forms of this account" -> "the forms of the connected account", zusammen mit appinfo/info.xml:583 (NC_MCP_FORMS) und tests/unit/test_docs_admin_form_truth.py
6. src/mcp_connector/tools/forms.py:35 zwei U+2014 im Modul-Docstring -> Kommas (nicht nutzersichtbar)
7. src/mcp_connector/nextcloud/clients/forms.py:160 U+2014 im Docstring von create_form -> Doppelpunkt (nicht nutzersichtbar)

## Hinweise (notiert, nicht als Fehler gewertet)

- src/mcp_connector/tools/tasks.py:1035/:1063 "The only own task list", "no own task list" (seit 0.8.0, auch README.md:100 und CHANGELOG.md im Block 0.8.0): passt zum selben Folgepunkt-Paket 0.10.1
- ocs.py:301 allgemeiner 404-Hinweis "Search for it first" passt auf forms_browse nur ungefähr; "the form 12" ist das Muster des Forms-Codes (Stil)
- Store-Summary DE/FR ohne "anlegen"/"créer", EN mit "create"; DE 127 Zeichen am Limit; seit Freigabe store-text unverändert
- frühe Zeilenumbrüche aus [Unreleased] in CHANGELOG/README (Markdown rendert sie als Absatz), bewusst nicht umgebrochen
- forms_create edit_url mit internem Host http://caddy im Volltest NC34: Eigenschaft der Testumgebung, kein Produkttext

## Gates (39-RULES Abschnitt 3)

| Gate | Ergebnis |
|------|----------|
| pytest tests/unit tests/contract | 9694 passed, 35 skipped, Exit 0 |
| check_tool_budget.py | 25900 Bytes, 35 Werkzeuge (Budget 30000); Standard 19550 Bytes, 28 Werkzeuge; Exit 0 |
| ruff check . | All checks passed |
| ruff format --check . | 459 files already formatted |
| pyright (latest) | 0 errors, 0 warnings |
| vulture | Exit 0 |
| Runbook pytest -q -p no:xdist | Exit 0 (mit addopts -q wird es -qq, keine Zählzeile) |
| Dash (mit Positivkontrolle) | treffer=0 |
| src-Diff gegen BASIS | leer |

## Deviations from Plan

- Commit-Identität: die Commits laufen als einfaches `git commit` ohne `-c` (Vorgabe des Orchestrators, Hook-Regel des Owners); `git config` steht auf street1983nk <k.cherif@outlook.de>, das Ergebnis ist identisch mit 39-RULES Abschnitt 2. Keine Trailer.
- Sonst keine: Plan wie geschrieben ausgeführt; der Store-Pfad (Pin neu) entfiel mangels Store-Fehlern.

## Known Stubs

Keine.

## Commits

- 213c2be3 docs(39-07): language fixes from the full review (7 Pfade, 17 Zeilen)
- docs(39-07): language review of every user-visible text (Protokoll, Freigaben, diese SUMMARY)

## Self-Check: PASSED

- raw/39-07-sprache.txt: SPRACHE gesamt fehler_offen=0, DASH treffer=0, STORETEXT unveraendert, UMLAUT/FRANZ fehler=0, 13 ERLEDIGT, 7 HINWEIS mit owner=
- raw/39-freigaben.txt: FREIGABE store-text-2 und textfix-src vorhanden
- Commit 213c2be3 vorhanden; src/ und appinfo/ unberührt

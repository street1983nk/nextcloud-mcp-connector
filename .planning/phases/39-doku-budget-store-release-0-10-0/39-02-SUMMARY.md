---
phase: 39-doku-budget-store-release-0-10-0
plan: 02
subsystem: release
tags: [release, faktencheck, doku, changelog, DOC-06]
requires:
  - raw/39-01-tor.txt (BUDGET, UMFANG, BASIS)
provides:
  - raw/39-02-faktencheck.txt (86 FAKT-Zeilen, ERLEDIGT, UMLAUT, FRANZ, DASH, PUNKTE, GATE, FAKTEN offen=0)
  - raw/39-freigaben.txt mit FREIGABE abweichung-uvsync und FREIGABE instruktion antwort=entfaellt
  - Texte EN/DE/FR auf dem Stand 28/32/35 Werkzeuge, contacts_create in den Schreibgrenzen, Excauboi im CHANGELOG
affects: [39-03, 39-04, 39-05, 39-07]
tech-stack:
  added: []
  patterns: [CRLF-treue Ersetzung per Bytes mit Eindeutigkeitsprüfung, Werkzeugzahlen nur aus BUDGET und Zähltests]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-02-faktencheck.txt
  modified:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - docs/exapp-install.md
    - docs/client-setup.md
    - docs/conference-demo.md
    - docs/hardening.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
    - docs/privacy.md
    - docs/faq.md
decisions:
  - "Server-Instruktion stimmt gegen den Endstand: FREIGABE instruktion antwort=entfaellt grund=stimmt, src/ unverändert"
  - "Forms-Texte folgen dem Code (eigener Schalter NC_MCP_FORMS, kein Bundle forms), nicht dem Wortlaut von E-v1.9-04"
  - "Dank an Excauboi im Fließtext der bestehenden Punkte, ohne @, Punktzahl bleibt 14 je Sprache"
metrics:
  duration: ca. 45 min
  completed: 2026-12-10
---

# Phase 39 Plan 02: Faktencheck der Texte vor Release 0.10.0 Summary

Die READMEs EN/DE/FR stimmten bereits (28 Standard, 32 mit Schreibschaltern, 29 mit Profile Fields, 30 mit Forms, Rechtetabelle, "No share changes"). Korrigiert wurden sechs veraltete Zahlen in docs (27/31/28/29/20 statt 28/32/29/30), die fehlende Nennung von `contacts_create` in den Schreibgrenzen von hardening EN/DE/FR, privacy und faq sowie der fehlende Dank an Excauboi im CHANGELOG [Unreleased] in drei Sprachen. Die Server-Instruktion ist als wahr belegt und blieb unverändert.

## Tasks

| Task | Inhalt | Commit |
|------|--------|--------|
| Vorab | `FREIGABE abweichung-uvsync antwort=bestaetigt datum=2026-12-10` angehängt (LF wie die Datei) | 964f4e07 |
| 1 | Faktencheck: 86 FAKT-Zeilen, 71 stimmt, 6 falsch, 8 fehlt, 1 Feststellung | 964f4e07 |
| 2 | `FAKT instruktion urteil=stimmt`, also `FREIGABE instruktion antwort=entfaellt grund=stimmt` ohne Owner-Frage | 964f4e07 |
| 3 | 17 Ersetzungen in 11 Dateien, Sprachprüfung, Gates | 964f4e07 docs(39-02): fact check of the texts before release 0.10.0 |

## Befunde je Datei

- docs/exapp-install.md:80, :92, :114: 27/31, 28 und 29 waren die Zahlen vor contacts_create; jetzt 28/32, 29, 30.
- docs/client-setup.md:11: "27 by default" auf 28.
- docs/conference-demo.md:143 und :281 (außerhalb files_modified, siehe Abweichungen): "tools=20, which is the number this server publishes" und "twenty since plan 09-04" waren falsche Präsensaussagen; jetzt `tools=<n>` mit 28 im Standard und Verweis auf test_tool_surface.py, die zweite Zahl gestrichen.
- docs/hardening.md/.de.md/.fr.md Abschnitt 6: `contacts_create` als nur anlegend, schreibt in ein Adressbuch, das andere sehen, nur wenn der Aufruf es nennt (Code tools/contacts.py:358-403).
- docs/privacy.md:228 und docs/faq.md:151: `contacts_create` und Adressbücher in der Liste der Schreibwege in geteilte Container.
- CHANGELOG.md/.de.md/.fr.md: Dank an Excauboi für den Wunsch in #62, für den Wunsch in #61 und den Pull Request #65 (Autor laut `gh pr view 65`, `gh issue view 61/62`). Punkte en=14 de=14 fr=14.
- Geprüft und stimmig: README EN/DE/FR (Zahlen, Tabelle, Bundles, Forms-Abschnitt, "No share changes"), docs/threat-model.md (contacts_create, Forms-Antworten als Injektionsfläche), docs/oauth-setup.md (elf Felder, gemessen aus form_scheme), Linkzeilen [Unreleased], kein Treffer zu `NC_MCP_FILES_UPDATE_ATTACHMENT`, keine Statuszeile in den READMEs.

## Für den Owner offen (nicht geändert)

1. `src/mcp_connector/server/__init__.py:280` und `:283`: Kommentar "frozen 27-tool default registry", gemessen 28. Ein Code-Kommentar, nicht die Instruktion; 39-RULES Abschnitt 4 erlaubt in src/ nur `instructions=`. Bitte entscheiden, ob und wo (eigener Commit oder spätere Phase) er berichtigt wird.
2. E-v1.9-04 ("Forms ohne eigenen Admin-Schalter, nur über das Bundle forms") weicht vom Code ab: Der Code nutzt den eigenen Schalter `NC_MCP_FORMS`, ab Werk aus, und `forms` ist kein Bundle-Name. Das ist die strengere Richtung, alle Texte beschreiben den Code. Bitte bestätigen, dass der Entscheid damit überholt ist.
3. Hinweis aus der Zeit vor 0.10.0: privacy.md und threat-model.md nennen `calendar_create_event` und `notes_create` nicht unter den Schreibwegen in geteilte Container. Gehört nicht zum Umfang, nicht geändert.

## Gates (39-RULES Abschnitt 3)

- pytest unit+contract: Exit 0, 9694 passed, 35 skipped (299 s)
- check_tool_budget: Exit 0, alle Schalter 35 Werkzeuge 25899 Bytes, Standard 28 Werkzeuge 19549 Bytes, Budget 26000 (BUDGET unverändert)
- ruff check: Exit 0; ruff format --check: Exit 0, 459 Dateien
- pyright (latest): Exit 0, 0 errors, 0 warnings
- vulture: Exit 0, 0 Funde
- Diff-Beweis: `git diff --stat 28cb32f2 -- src/` außerhalb der benannten Stellen leer (src/ unverändert); DASH treffer=0 mit Positivkontrolle; kein Schließwort vor `#`.

## Deviations from Plan

1. [Rule 1 - Bug] docs/conference-demo.md lag außerhalb von files_modified, trug aber zwei falsche aktuelle Zahlen (20 statt 28). Nach der Planvorgabe "Datei außerhalb von files_modified: in der SUMMARY begründen" berichtigt.
2. Der Plan erwartete ein Bundle `forms` und `NC_MCP_DISABLED_TOOLS` mit `forms`. Laut Code gibt es das nicht; die Texte sagen richtig "forms is not a bundle name". Geprüft als FAKT gegen config.py:336, nicht geändert.
3. Commit ohne `-c user.name/-c user.email` (Repo-Konfiguration ist street1983nk, ein Hook sperrt Übersteuerungen), ohne Trailer, laut Auftrag.
4. Task 2 brauchte keine Owner-Frage (Instruktion stimmt); AST-Beweis entfällt, weil src/ unverändert ist.
5. Die vom Plan genannten Dateien README*.md, src/mcp_connector/server/__init__.py und docs/threat-model.md, docs/oauth-setup.md wurden geprüft, aber nicht geändert (alle Urteile stimmt).

## Known Stubs

Keine.

## Threat Flags

Keine neue Angriffsfläche. T-39-02-01 (jede Aussage als FAKT-Zeile, test_write_promise_truth grün), T-39-02-02 (src/ unverändert, Diff-Beweis leer), T-39-02-03 (kein Schließwort, grep 0 Treffer) umgesetzt.

## Self-Check: PASSED

- raw/39-02-faktencheck.txt und raw/39-freigaben.txt im Commit 964f4e07; Plan-Verify von Task 1, 2 und 3 grün.

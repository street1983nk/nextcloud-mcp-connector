---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 15
subsystem: Schalter und Registrierung von notes_update
tags: [nupd-01, notes, schalter, audit, budget, werkzeugliste]
status: complete
requires:
  - phase: 43-14
    provides: update in tools/notes.py und etag in der Leseantwort
provides:
  - "Werkzeug notes_update(note_id, content, etag) hinter NC_MCP_NOTES_UPDATE, ab Werk aus"
  - "Formularfeld notes_update, Beschriftung Allow editing existing notes"
  - "Audit-Eintrag mit etag und note_id, ohne content"
  - "Abnahmeschritt _update_note in scripts/acceptance_all_tools.py"
affects: [43-16 (Bedrohungsmodell und Datenschutz), 43-19 (Weitergabe des Schalters, Kanarie-Lauf, Zahlen in der Doku), 43-20 (Live-Beweis), 43-24 (info.xml, CHANGELOG, Store)]
tech-stack:
  added: []
  patterns:
    - "Schalterkette per Programm gezählt, mit Positivkontrolle und Gegenlauf auf dem Planstart"
    - "Werkzeugliste samt Reihenfolge und Serveranweisung gegen die Quellen von v0.10.1 verglichen"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-schalter.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-kette.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-drahtvergleich.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-mutationen-1.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-mutationen-2.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-audit-eintrag.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-15-abnahmeprobe.py.txt
  modified:
    - src/mcp_connector/config.py
    - src/mcp_connector/exapp/config_values.py
    - src/mcp_connector/exapp/admin_settings.py
    - src/mcp_connector/exapp/ui/strings.py
    - src/mcp_connector/server/reg_notes.py
    - src/mcp_connector/audit/allowlist.py
    - scripts/check_tool_budget.py
    - scripts/acceptance_all_tools.py
    - tests/contract/optional_surface.py
    - tests/contract/test_tool_bundles.py
    - tests/contract/test_tool_surface.py
    - tests/contract/test_tool_classes.py
    - tests/contract/test_write_promise_truth.py
    - tests/unit/test_config.py
    - tests/unit/test_exapp_config_values.py
    - tests/unit/test_exapp_admin_settings.py
    - tests/unit/test_docs_admin_form_truth.py
    - docs/oauth-setup.md
    - README.md
    - README.de.md
    - README.fr.md
    - vulture_whitelist.py
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Beschriftung im Formular: Allow editing existing notes (43-24 übernimmt sie in info.xml)"
  - "Optionale Werkzeuge bleiben aus BUNDLE_TOOLS heraus, ein eigener Test hält sie am Bündel notes"
  - "Werkzeugzahl 34 in den READMEs schon hier, weil 33 mit dem registrierten Werkzeug falsch wäre"
metrics:
  duration: "31.12.2026"
  completed: 2026-12-31
actuals:
  tokens: 23869    # Zeichen/4 über den ganzen Diff seit Planstart, davon 15620 Quellcode, Tests und Doku
  tasks: 3
  commits: 5
plan_head_before: 3134e0038ac06c99f6484fdcabbef012682189cc
plan_head_after: 084680ab85cab6944ccd0cb3f74c19e2d8d45fdc
---

# Phase 43 Plan 15: Schalter und Registrierung von notes_update Summary

`notes_update` ist registriert, aber nur mit `NC_MCP_NOTES_UPDATE` an. Ohne den Schalter ist die Werkzeugliste byte-gleich zu 0.10.1, samt Reihenfolge und Serveranweisung.

## Ergebnisse

- **Task 1, Schalter** (77ddd356, cb926274):
  - Leer, aus und unverständlich heißen aus. Nur der unverständliche Wert gibt eine Logzeile, und sie nennt den Wert nicht.
  - Das Formular hat jetzt 15 Felder, das neue ist ab Werk aus. `docs/oauth-setup.md` ist mitgezogen.
- **Task 2, Werkzeug** (535a0f1e, 57b6dc61):
  - Drei Pflichtangaben: `note_id`, `content`, `etag`. Kein Titel, keine Kategorie, kein Ordner.
  - Der Audit-Eintrag steht im selben Commit wie die Registrierung und nennt nur `etag` und `note_id`.
  - Mit abgeschaltetem Bündel `notes` ist auch `notes_update` weg.
- **Task 3, Nachweis** (084680ab): siehe unten, Einzelzeilen in `raw/43-15-schalter.txt`.

## Nachweise

| Messung | Vorher | Nachher |
|---|---|---|
| Werkzeuge im Standard | 28, 19571 Bytes | 28, 19571 Bytes |
| Werkzeuge mit allen Schaltern | 36, 26975 Bytes | 37, 27598 Bytes (Grenze 30000) |
| `notes_update` | nicht da | 622 Bytes (Grenze 1400) |
| Prüfsumme Standard | b411b9b9 | b411b9b9, gleich 0.10.1 |
| Prüfsumme alle Schalter | ccda9fec | 4ef7d7a3, verschieden von Planstart und von 0.10.1 |

| Gate auf 57b6dc61 | Ergebnis |
|---|---|
| CI-Befehl, ungeteilt in einem Prozess | Exit 0, 10649 bestanden, 35 übersprungen, Abdeckung 95 Prozent |
| pytest unit und contract, als zwei Teile gleichzeitig | Exit 0, 10173 und 476 bestanden, 35 übersprungen |
| pytest gesamt | Exit 0, 10649 bestanden, 35 übersprungen, 10684 gesammelt |
| Werkzeugbudget, ruff check, ruff format, pyright, vulture | je Exit 0 |

- **Schalterkette:** 10 von 12 gefunden. Stelle 10 gilt nur für `files_move`. Stelle 11, der Kanarie-Lauf, kommt mit 43-19 und fehlt bis dahin wirklich.
- **Rot vor Grün:** 27 von 554 und 19 von 185, danach alles grün.
- **Gegenproben:** 23 Mutationen, alle erkannt.
- **Audit:** Ein Aufruf und ein abgelehnter Aufruf schreiben je einen Eintrag, ohne den Notiztext. Die Positivkontrolle sieht `content`, sobald es auf der Liste steht.
- **verify:** alle drei Ketten aus dem Plan Exit 0.
- **Diff-Beweis:** fremd=0, `pyproject.toml` und `uv.lock` unverändert.

**Rote Läufe unterwegs:** in Task 1 ein Test mit fester Feldzahl 14, in Task 2 ein Zeilenumbruch mitten im geprüften Satz der Beschreibung. Dazu je ein Befund von vulture (Schalter noch ohne Aufrufer), ruff (Zeilenlänge) und pyright (Typangabe im neuen Test). Alle vor dem jeweiligen Commit behoben. Der Zeittest aus DI-43-06 blieb in allen Läufen grün.

## Deviations from Plan

1. **`BUNDLE_TOOLS["notes"]` ohne `notes_update`:** Der Plan verlangt den Namen dort. Ein vorhandener Test verlangt aber, dass die Bündel zusammen genau die Vorgabeoberfläche ergeben, er würde rot. Wie bei `files_move` hält ein eigener Test das Werkzeug am Bündel.
2. **Werkzeugzahl 34 in den READMEs:** eigentlich 43-19, hier vorgezogen, weil die Aussage sonst falsch wäre.
3. **`vulture_whitelist.py` in Task 1:** ein Eintrag für einen Commit, in Task 2 wieder entfernt.
4. **Name in einem Test geändert:** `CONDITIONAL_FILE_TOOLS` heißt jetzt `CONDITIONAL_TOOLS`, weil es nicht mehr nur Dateien sind.
5. **Anweisungslänge:** Statt die 64 Fälle zu verdoppeln, belegt ein neuer Test, dass der Schalter die Serveranweisung nicht verändert.
6. **Sechs Textkopien unter `raw/`** nach 43-RULES B, nicht in `files_modified`.
7. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer.

## Folgen für spätere Pläne

- **43-16:** Bedrohungsmodell, Datenschutztext und Modulkopf von `clients/notes.py` kennen das Werkzeug noch nicht.
- **43-19:** `entry_exapp.py` reicht den gespeicherten Formularwert noch nicht weiter, das Kästchen wirkt in der ExApp also noch nicht. Dazu Kanarie-Lauf, CI-Schalter und die Zahlen in `docs/exapp-install.md` und `docs/n8n-setup.md`. Die Zahl in den READMEs ist erledigt.
- **43-20:** Live-Beweis. Der Abnahmeschritt steht bereit und braucht `NC_MCP_NOTES_UPDATE=on`.
- **43-24:** `appinfo/info.xml` braucht die Variable mit derselben Beschriftung wie das Formular. Die Release-Sperre steht, min-version ist noch 32.

## Offen

- Die Serveranweisung nennt `notes_update` nicht, auch nicht mit Schalter an. Falsch wird dadurch nichts. `server/__init__.py` steht nicht in `files_modified`, und in den gelesenen Plänen deckt es keiner ab.
- Der Abnahmeschritt hat keinen eigenen Test im Repo, anders als `files_move`. Die Probe liegt als Textkopie unter `raw/`, eine neue Testdatei stand nicht in `files_modified`.

## Nicht gemessen

- Kein Lauf gegen eine Nextcloud, kein Docker. Der Abnahmeschritt lief nur gegen einen Client nach Drehbuch.
- Der Geheimnis-Scan lief nicht, weil er Env-Dateien liest. Es gibt keine Live-Ausgabe.

## Auth Gates

Keine.

## Known Stubs

Keine. Das Kästchen im Formular wirkt erst mit 43-19, die Umgebungsvariable wirkt sofort.

## Threat Flags

Keine Fläche außerhalb des Bedrohungsmodells. T-43-34 ist durch Vorgabe aus und gleiche Prüfsumme belegt, T-43-35 durch die gezählte Kette, T-43-SC durch unveränderte Paketdateien.

## Self-Check: PASSED

- Alle genannten Dateien stehen in HEAD, alle fünf Commits sind Vorfahren von HEAD.
- `commits: 5` ist mit `git rev-list --count` vom Planstart bis 084680ab gemessen, der Commit dieser Datei zählt nicht mit.

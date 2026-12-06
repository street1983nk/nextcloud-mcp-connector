---
phase: 36-kontakt-anlegen
plan: 06
subsystem: contacts
tags: [contacts_create, registrierung, audit, budget, readme, changelog]
requires: [36-05]
provides:
  - server.reg_contacts.contacts_create
  - audit.allowlist contacts_create
affects: [36-07, 36-09, 39]
tech-stack:
  added: []
  patterns: [Registrierung mit CREATE_ONLY ohne Schalter, Deckel im Code statt im Schema, Audit nur mit Zielname, Gate-Bewegung nur mit Begründung oder Owner-Entscheid]
key-files:
  created: []
  modified:
    - src/mcp_connector/server/reg_contacts.py
    - src/mcp_connector/audit/allowlist.py
    - tests/contract/test_tool_surface.py
    - tests/contract/test_tool_classes.py
    - tests/contract/tool_classes.py
    - tests/contract/test_tool_bundles.py
    - tests/unit/test_exapp_profile_fields_read_switch.py
    - tests/unit/test_profile_fields_tools.py
    - scripts/check_tool_budget.py
    - vulture_whitelist.py
    - README.md
    - README.de.md
    - README.fr.md
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/36-kontakt-anlegen/raw/36-01-gates.txt
decisions:
  - "contacts_create misst 937 Bytes; BUDGET_BYTES bleibt 26000, die Neuverankerung ist Phase 39 (E-v1.9-03)"
  - "Audit: contacts_create schreibt nur den Namen addressbook; full_name, emails, phones, organization stehen in FORBIDDEN_PARAMS"
  - "Zwei Unit-Tests mit fester Werkzeugzahl 27 fehlten in der Gate-Inventur; nachgezogen nach ENTSCHEID gate-27 (Owner, 2026-11-27)"
metrics:
  duration: "ca. 70 min (mit Owner-Frage)"
  completed: 2026-11-27
---

# Phase 36 Plan 06: contacts_create registriert, Audit, Budget, Doku Summary

`contacts_create` steht im Bundle `contacts` mit `CREATE_ONLY` und ohne eigenen Schalter, misst 937 Bytes, das Audit nennt nur `addressbook`, und alle Oberflächen-Gates, READMEs und CHANGELOGs sagen dasselbe: 28 Werkzeuge im Standard, 33 mit allen Schaltern.

## Commits

| Schritt | Commit | Inhalt |
|---------|--------|--------|
| Task 1 und 2 | 0911f2a5 | `feat(36-06): register contacts_create in the contacts bundle`: Registrierung, Allowlist, Gate-Bewegungen, Budget-Messzeile, vulture, READMEs EN/DE/FR, zwei nachgemeldete Unit-Tests, GATE-ZUSATZ-Zeilen in raw/36-01-gates.txt |
| Task 3 | 762317ce | `docs(36-06): changelog entry for contacts_create in three languages` |

## Messung (scripts/check_tool_budget.py)

| Zustand | Bytes | Werkzeuge |
|---------|-------|-----------|
| alle Schalter an | 23876 | 33 |
| Standard | 19549 | 28 |
| contacts_create allein | 937 | Decke 1400 |

Vorher (36-05): 22938 / 32 und 18611 / 28 minus eins = 27. Zuwachs 938 Bytes in der Summe (937 für das Werkzeug plus ein Trennkomma). Größtes Werkzeug bleibt files_upload mit 1377 Bytes. `git diff "$B" -- scripts/check_tool_budget.py` zeigt nur Kommentarzeilen.

Messzeile im Kopf:

```
#   Measurement 2026-11-27, contacts_create of phase 36: 23876 bytes with every switch on,
#               33 tools; standard state 19549 bytes, 28 tools; contacts_create 937 bytes,
#               below the per tool ceiling, which stays where it is.
#   Budget      unchanged at 26000, because the measurement fits below it; re-anchoring is
#               phase 39 (E-v1.9-03).
```

## Registrierung

`@mcp.tool(annotations=CREATE_ONLY, structured_output=False)`, `@graceful`; Parameter `full_name` (Pflicht), `emails`, `phones`, `organization`, `addressbook`; kein `maxItems`, kein `maxLength`. Beschreibung "Create a new contact in an address book; returns the card the server stored." `addressbook`: "Address book name as contacts_search reports it; default: contacts, else your one private book". Der Modul-Docstring nennt jetzt zwei Tools und begründet, warum die Deckel im Code stehen.

## Audit-Prüfung

- `PARAM_ALLOWLIST["contacts_create"] = frozenset({"addressbook"})`
- `FORBIDDEN_PARAMS` um `emails`, `full_name`, `organization`, `phones` erweitert (alphabetisch), Kommentar nennt sie als Nutzlast von contacts_create (CONT-05)
- tests/contract/test_audit_surface.py grün (jedes registrierte Werkzeug hat einen Eintrag, kein Eintrag trägt einen verbotenen Namen)
- Wortlaut CONT-05 nicht in REQUIREMENTS.md geschrieben (36-RULES.md Abschnitt 4)

## Gate-Bewegungen

| Datei | alt | neu | Grund |
|-------|-----|-----|-------|
| tests/contract/test_tool_surface.py `EXPECTED_TOOLS` | 27 Namen | 28, + contacts_create | neues Werkzeug im Standard (D-36-02) |
| test_tool_surface.py `CREATE_TOOLS` samt Kommentar | 7 | 8, + contacts_create | neue Karte mit neuer UID unter If-None-Match, zweiter Aufruf ist zweiter Kontakt; PUT-Stelle carddav.put_new_card (36-04) |
| test_tool_surface.py Docstring `test_contacts_search_is_listed_as_a_pure_read` | "D-07: the contacts vertical is read only" | "contacts_search reads and nothing else" plus Satz zu contacts_create | alter Satz mit contacts_create falsch; Prüfung unverändert |
| test_tool_surface.py Kurationstest | "27 tools, diet holds for 25", `== 27`, "twenty-seven" | 28, 26, twenty-eight | ein Werkzeug mehr, ohne Ausgabeschema |
| test_tool_surface.py `test_every_tool_carries_honest_annotations` | seven, `== 7`, "a folder is not an eighth" | eight, `== 8`, "not a ninth"; Docstring nennt Phase 36 | CREATE_TOOLS wächst um eins |
| test_tool_surface.py Meldung | "all 27 schemas" | "all 28 schemas" | Zahl folgt der Registry |
| test_tool_surface.py neuer Test | fehlte | `test_contacts_create_is_annotated_as_create_only`: vier Hinweise, kein Ausgabeschema, Pflicht nur full_name, genau fünf Parameter | T-36-06-02 |
| tests/contract/test_tool_classes.py | TOTAL 27, TOTAL_SWITCHED_ON 32, Split 13/4/10 (Meldung und Assertion), "twenty-eighth" | 28, 33, 13/4/11, "twenty-ninth" | contacts_create nennt keine Datei (UNAFFECTED) |
| tests/contract/tool_classes.py `UNAFFECTED` | ohne contacts_create | "Answers the fields of the one card it created plus their read-back and takes no file argument (tools/contacts.py:175-228, nextcloud/clients/carddav.py:768-794)." | GATE-01 verlangt Klasse mit Anker |
| tests/contract/test_tool_bundles.py | contacts: {contacts_search} | {contacts_search, contacts_create}; 12 Bundles | Bundle-Zuordnung |
| tests/unit/test_exapp_profile_fields_read_switch.py | `DEFAULT_TOOL_COUNT = 27`, `test_the_shipped_state_serves_the_27_default_tools` | 28, `..._28_default_tools` | nachgemeldet, ENTSCHEID gate-27; Prüflogik gleich |
| tests/unit/test_profile_fields_tools.py | `(28 if enabled else 27)`, `..._27_tool_registry` | `(29 if enabled else 28)`, `..._28_tool_registry` | nachgemeldet, ENTSCHEID gate-27; Prüflogik gleich |
| scripts/check_tool_budget.py | letzte Messzeile 22938 | neue Messzeile, BUDGET_BYTES gleich | 36-RULES.md Abschnitt 3 |

Unverändert und grün: test_write_promise_truth.py, test_disabled_tools.py, test_tool_text_style.py, test_tool_text_assurances.py, test_module_boundaries.py, test_store_texts_frozen.py, test_no_destructive_calls.py.

## README-Zeilen (wörtlich)

- EN Z. 25/26: "28 tools across ten app families ...; 32 when the admin enables the optional write tools"; Z. 138: "28 tools by default, 29 with the switch on."
- EN Rechtetabelle: `| `contacts_create` | create-only | A new contact; existing contacts are never changed |`
- DE Z. 28/29: "28 Tools über zehn App-Familien ...; 32, wenn"; Z. 153: "28 Tools im Standard, 29 mit eingeschaltetem Schalter."
- DE Rechtetabelle: `| `contacts_create` | create-only | Ein neuer Kontakt; bestehende Kontakte werden nie geändert |`
- FR Z. 28/29: "28 outils répartis ... ; 32 lorsque"; Z. 158: "28 outils par défaut, 29 avec le commutateur activé."
- FR Rechtetabelle: `| `contacts_create` | create-only | Un nouveau contact ; les contacts existants ne sont jamais modifiés |`
- Bundle-Listen: `contacts`: `contacts_search`, `contacts_create` (FR mit `contacts :`)

## CHANGELOG-Zeilen (wörtlich, unter `## [Unreleased]`)

EN, `### Added`:
"- `contacts_create` (bundle `contacts`): create one new contact with full name, mail addresses, phone numbers and organisation. It writes a new card with a new UID and refuses to replace an existing one. Without `addressbook` it writes into the account's own address book `contacts`, else into its only own address book if nobody else sees it; into a shared address book only when it is named, into a generated one never. 28 tools by default. Requested in #62."

DE, `### Hinzugefügt`:
"- `contacts_create` (Bundle `contacts`): legt einen neuen Kontakt mit vollem Namen, Mail-Adressen, Telefonnummern und Organisation an. Es schreibt eine neue Karte mit neuer UID und lehnt es ab, eine bestehende zu ersetzen. Ohne `addressbook` schreibt es in das eigene Adressbuch `contacts` des Kontos, sonst in dessen einziges eigenes Adressbuch, wenn es niemand sonst sieht; in ein geteiltes Adressbuch nur, wenn es genannt wird, in ein generiertes nie. 28 Tools im Standard. Gewünscht in #62."

FR, `### Ajouté`:
"- `contacts_create` (bundle `contacts`) : crée un nouveau contact avec nom complet, adresses e-mail, numéros de téléphone et organisation. Il écrit une nouvelle carte avec un nouvel UID et refuse de remplacer une carte existante. Sans `addressbook`, il écrit dans le carnet d'adresses `contacts` du compte, sinon dans le seul carnet d'adresses propre du compte si personne d'autre ne le voit ; dans un carnet partagé seulement s'il est nommé, jamais dans un carnet généré. 28 outils par défaut. Demandé dans #62."

Zielregel aus 36-05-SUMMARY (q-36-01 b, selbst_geteilt nur-nennung). Schließwort-Prüfung leer. test_changelog_translations: 6 passed (je ein Listenpunkt).

## Sprachprüfung

- Strich-Prüfung: Positivkontrolle Exit 0, dann 0 Treffer in README*.md, CHANGELOG*.md und allen geänderten Dateien
- UMLAUT README.de.md geprueft=1 fehler=0 (neuer)
- UMLAUT CHANGELOG.de.md geprueft=9 fehler=0 (neuen, Mail-Adressen, neue, neuer, addressbook als Code, dreimal Adressbuch, dessen)
- FRANZ README.fr.md geprueft=5 fehler=0 (Leerzeichen vor `;` und `:`, Akzente modifiés, répartis, défaut, activé, échelle)
- FRANZ CHANGELOG.fr.md geprueft=6 fehler=0 (Leerzeichen vor `:` und `;`, gerade Apostrophe wie in der Datei, Akzente crée, écrit, numéros, téléphone, généré, défaut, Demandé)

## Gates (36-RULES.md Abschnitt 3)

Vor 0911f2a5 und vor dem CHANGELOG-Commit:
- pytest unit und contract (`-p no:xdist`, wie seit 36-04 mit `-W ignore::DeprecationWarning`): 8830 passed, 35 skipped, Exit 0 (vor 0911f2a5, 283 s); vor 762317ce erneut 8830 passed, 35 skipped, Exit 0 (259 s)
- check_tool_budget.py: Exit 0, 23876 Bytes / 33 Werkzeuge, Standard 19549 / 28, Budget 26000
- ruff check: All checks passed; ruff format: 426 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture: Exit 0

Diff-Beweis gegen B 133ef319: Filter leer (unter `src/` nur die vier erlaubten Dateien). Kein Docker, kein Push.

## Deviations from Plan

**1. [Owner-Frage, ENTSCHEID gate-27] Zwei Zähl-Tests außerhalb der Inventur**
- Gefunden im vollen Lauf von Task 2: 10 Fälle rot in tests/unit/test_exapp_profile_fields_read_switch.py und tests/unit/test_profile_fields_tools.py (feste 27). Nicht in raw/36-01-gates.txt und nicht in 36-RULES.md Abschnitt 7, daher angehalten. Owner: "Ja" (Commit 459c50da). Nachgezogen 27 auf 28, 28 auf 29, Testnamen auf 28, Prüflogik gleich; zwei GATE-ZUSATZ-Zeilen in raw/36-01-gates.txt. Commit 0911f2a5.

**2. [Rule 3] contacts_create in vulture_whitelist.py**
- vulture meldete die neue Tool-Funktion (registriert per Dekorator, wie alle anderen in der Liste). Eingetragen nach contacts_search; `create` aus 36-05 entfernt.

**3. Zeilenenden der READMEs und CHANGELOGs**
- Das Edit-Werkzeug hat README*.md und CHANGELOG*.md im Arbeitsbaum als LF geschrieben (`git ls-files --eol` w/lf), die Dateien waren CRLF. Im Index liegt bei `text=auto` ohnehin LF, der Commit war also inhaltlich gleich. Die Arbeitskopien wurden mit einem Hilfsprogramm im Scratchpad zurück auf CRLF gebracht (w/crlf, keine einzelnen CR); `git diff --numstat` zeigt nur die geänderten Zeilen.

**4. Zusatz in Docstrings**
- Modul-Docstring von reg_contacts.py ("One tool" war falsch) und Kommentar zu TOTAL_SWITCHED_ON ergänzt; reine Kommentare.

## Für 36-07

- tests/integration/test_profile_fields_live.py trägt ebenfalls `DEFAULT_TOOL_COUNT = 27` (Z. 87), Testname `test_without_the_switch_the_registry_is_the_27_default_tools` (Z. 450) und Docstring Z. 8. Integrationstest, nicht in den Gates von Abschnitt 3, nicht in der Inventur und nicht von ENTSCHEID gate-27 gedeckt (der nennt die zwei Unit-Tests). Vor dem nächsten Livelauf Owner fragen oder in 36-07 mitnehmen.
- Sonst nichts blockiert: Werkzeug registriert, Canary und Abnahmeskript (36-07) können es aufrufen.

## Threat-Abdeckung

| Threat | Umsetzung |
|--------|-----------|
| T-36-06-01 | Allowlist nur addressbook, vier Kontaktfelder in FORBIDDEN_PARAMS; test_audit_surface.py grün |
| T-36-06-02 | Contract-Test prüft alle vier Hinweise von CREATE_ONLY |
| T-36-06-03 | Bewegungen nur nach Abschnitt 7 oder Owner-Entscheid, je mit Begründung oben |
| T-36-06-04 | Messung vor allem anderen, 937 Bytes, Budget unverändert |
| T-36-06-05 | Zahlen aus der laufenden Registry, Zielregel aus 36-05-SUMMARY |

Keine neue Angriffsfläche außerhalb des Registers.

## Self-Check: PASSED

- Commits 0911f2a5 und 762317ce vorhanden; Autor und Committer street1983nk <k.cherif@outlook.de>, ohne Trailer, ohne Schließwort vor einer Nummer, keine `.env*` im Index, keine Löschung
- Kein Docker, kein Push; STATE.md, ROADMAP.md, REQUIREMENTS.md und appinfo/info.xml nicht berührt

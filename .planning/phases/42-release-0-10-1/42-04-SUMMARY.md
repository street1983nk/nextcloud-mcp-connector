---
phase: 42-release-0-10-1
plan: 04
subsystem: Doku (README EN/DE/FR, CHANGELOG EN/DE/FR)
tags: [rel-01, rel-04, readme, changelog, attachment-hosts, issue-84, issue-88, issue-89, faktencheck]
requires:
  - phase: 42-01 (BUDGET- und TOOLS-Referenz, Parser-Regeln FIXL-02 bis FIXL-04)
  - phase: 42-02 (Hinweise an den Nutzer, FIXL-01)
  - phase: 42-03 (Doku mit Hostliste, Admin-Liste, Issue-84-Satz; Übergaben an 42-04)
provides:
  - README EN/DE/FR mit Anhang-Modus von files_upload, eingebauten Hosts und Admin-Liste attachment_hosts/NC_MCP_ATTACHMENT_HOSTS (D-42-08)
  - CHANGELOG Unreleased EN/DE/FR mit sieben Nachträgen (INST-01/02, FIX-02, FIX-03, ATTH-01 bis 03, FIXL-01 bis 04), Parität belegt (D-42-07)
  - raw/42-04-faktencheck.txt mit README-CHECK je Aussageart und Sprache, ABGLEICH je Requirement
affects: [42-05 (Store-Text), 42-06 (Versionsblock 0.10.1 aus Unreleased), 42-07/42-08 (Befund Admin-Screenshot)]
tech-stack:
  added: []
  patterns:
    - "README- und CHANGELOG-Änderungen per Skript auf Bytes, CRLF erhalten, numstat nur echte Zeilen"
    - "Parität EN/DE/FR über Eintragszahl je Abschnitt plus Issue-Nummern, Positivkontrolle mit entferntem Eintrag"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-04-faktencheck.txt
    - .planning/phases/42-release-0-10-1/raw/42-04-readme_facts.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-04-readme_edit.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-04-changelog_edit.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-04-changelog_parity.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-04-count_run.py.txt
  modified:
    - README.md
    - README.de.md
    - README.fr.md
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "\"ten app families\" bleibt: genannt sind zehn App-Bereiche; die Registry hat 12 Bündel, davon sind chatgpt (search, fetch) und context (prepare_context) App-übergreifende Einstiege, keine App-Familien; Forms und Profile Fields sind im Standard aus"
  - "FIXL-02 bis FIXL-04 stehen als Regeln im Added-Eintrag der Admin-Liste, nicht unter Fixed: die Liste war nie veröffentlicht"
  - "ATTH-02 (eastus2/eastus3) unter Fixed, weil Anhänge aus diesen Konten bisher abgelehnt wurden"
  - "FIX-01 und TESTH-01 nicht im CHANGELOG (Kommentar bzw. Integrationstest, nicht nutzersichtbar)"
  - "Admin-Screenshot veraltet: nicht hier behoben (nur an laufender Nextcloud), Übergabe an 42-07/42-08"
requirements-completed: []
duration: ca. 95 min (davon ca. 25 min Gates)
completed: 2026-12-16
---

# Phase 42 Plan 04: README-Faktencheck und CHANGELOG-Nachträge für 0.10.1

READMEs EN/DE/FR nennen jetzt den Anhang-Modus von files_upload, die eingebauten Anhang-Hosts (oaiusercontent.com plus drei exakt benannte Azure-Konten) und die Admin-Liste attachment_hosts/NC_MCP_ATTACHMENT_HOSTS; der Unreleased-Teil der drei CHANGELOGs trägt jede nutzersichtbare Änderung der Phasen 41 und 42, inhaltsgleich (13/13/13 Einträge).

REL-04 ist mit diesem Plan inhaltlich erledigt (Doku-Teil 42-03, README/CHANGELOG-Teil 42-04) und kann von der Hauptsitzung abgehakt werden; REL-01 bleibt offen (Volltest, Version 0.10.1). requirements mark-complete nicht ausgeführt (42-RULES B).

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=4a2ebac5, 32 ungepusht.
- Selbst gemessen (Draht, eigenes Skript): 28 Werkzeuge Standard, 35 mit allen Schaltern, je Schalter 29/28/31/29/30; 12 Bündel; Tabellen aller drei READMEs = 35 Namen gleich Draht; Bündellisten = 12 gleich Registry. Budget 19571/26394 Bytes, tools/list-SHA gleich 42-01.
- README-CHECK je Aussageart (Werkzeuge, Familien, Schalter, Rechte, Anhänge, Hosts, Instructions, Antwortschlüssel, Admin-Formular, Versionen, Limits) in allen drei Sprachen.

## Faktencheck-Befunde

| Befund | Urteil | Folge |
|---|---|---|
| Anhang-Aussage (EN :45-57, DE :52-65, FR :53-67) ohne Hostliste und Admin-Liste | fehlt | ergänzt |
| Tabellenzeile files_upload nennt den ChatGPT-Anhang nicht (EN :102, DE :119, FR :121) | fehlt | ergänzt |
| "ten app families" gegen 12 Bündel | stimmt | unverändert (Begründung oben) |
| Werkzeugzahlen 28/32, 28/29, 28/30 | stimmt | unverändert, keine Zahl angefasst |
| docs/screenshots/admin-settings.png (vom 19.11.) zeigt "ten fields", ohne Forms-Schalter, Anhang-Schalter und attachment_hosts; Formular hat 13 Felder | veraltet | BEFUND 42-04-01, Übergabe |

## Geänderte Stellen

| Datei | Stelle | Änderung |
|---|---|---|
| README.md | :57-64, :109 | Anhang-Modus files_upload, Hosts, Admin-Liste mit Ort, Link docs/client-setup.md#host-allow-list; Tabellenzeile |
| README.de.md | :65-73, :127 | dasselbe, Ort "Administrationseinstellungen, Sicherheit, MCP Connector" |
| README.fr.md | :66-74, :129 | dasselbe, Ort "Paramètres d'administration, Sécurité, MCP Connector" |
| CHANGELOG.md/.de/.fr | Unreleased Added +1 | Admin-Liste mit allen Regeln (ATTH-01, FIXL-02..04), issues 88 und 89 |
| CHANGELOG.md/.de/.fr | Unreleased Changed +3 | Instructions-Satz issue 84 (INST-01); Hinweise an den Nutzer (FIXL-01, INST-02); Beschreibungen files_upload/files_update (ATTH-03) |
| CHANGELOG.md/.de/.fr | Unreleased Fixed +3 | eastus2 (issue 88)/eastus3 (issue 89) (ATTH-02); Adressfeld unter 480 px (FIX-02); keine MCPDeprecationWarning mit NC_MCP_STATIC_BEARER (FIX-03) |

## Task-Commits

1. Task 1 (Faktencheck, Abgleich): kein Commit laut Plan, Inhalt in raw/42-04-faktencheck.txt
2. Task 2: `aa8ba753` docs(42-04): readme facts for 0.10.1 in three languages
3. Task 2: `ebc260ac` docs(42-04): changelog entries for issue 84, the address field, the deprecation warning, attachment hosts and the phase 41 findings
4. Task 2: `4d0e567c` docs(42-04): fact check protocol
5. Abschluss: docs(42-04) complete readme and changelog plan (SUMMARY, Ablauf-Zeilen)

## Prüfungen

- CHANGELOG-PARITAET en=13 de=13 fr=13, je Abschnitt [5,4,4], Issue-Nummern gleich, gleich=ja; Kontrolle ohne einen DE-Eintrag gleich=nein
- README-Gegenprobe nachher gleich=ja; Kontrolle (Zeile und Bündel entfernt) gleich=nein
- Schließwort-Grep 0 Treffer; Dash: Kontrolle erkannt, 0 in allen sechs Dateien; keine Emojis
- UMLAUT README.de.md geprüft=3 fehler=0, CHANGELOG.de.md geprüft=15 fehler=0; FRANZ README.fr.md geprüft=3, CHANGELOG.fr.md geprüft=9, fehler=0
- Zeilenenden: alle sechs Dateien CRLF wie vorher; numstat README 9/2, 10/2, 10/2, CHANGELOG 39/0, 42/0, 46/0
- Gates: unit/contract 10232 passed, 35 skipped; Budget 28/35, 19571/26394 Bytes, größtes files_upload 1398; ruff, format (467), pyright 0/0, vulture grün; Gesamtlauf 10232 passed, 35 skipped = 10267 gesammelt; Warnungen nur anyio CallSpec2
- tools/list-SHA Standard und alle Schalter gleich 42-01
- DIFFBEWEIS 42-04 fremd=0 (außer den Pflicht-Textkopien der Messprogramme, wie in 42-03)
- Commits: Autor und Committer nur street1983nk <k.cherif@outlook.de>, keine Trailer

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Sprache] DE-Wortlaut vor dem Commit berichtigt**
- "sodass keinem zusätzlichen Host vertraut wird" (Dativ) und "ist jetzt ausdrücklich ausgeschaltet, was dem bisherigen Verhalten entspricht"; EN/DE/FR: "before any label is checked" statt "before any entry is checked" (Docstring config.py: Lesen endet vor der Label-Prüfung, die ASCII-Prüfung läuft vorher), "in every combination of switches" statt "with every switch on".

**2. [Rule 1 - Messung] Zählskripte**
- Parität meldete zuerst gleich=nein, weil "Issues 88 und / 89" über einen Zeilenumbruch läuft; Skript faltet jetzt den Abschnittstext. Fortschrittszählung des Gesamtlaufs nahm zuerst die Pfadzeile ".venv..." als Punkt mit (10233); Rückfallmuster entfernt, 10232 = gesammelt minus skipped.

**3. Zusätzliche Dateien außerhalb von files_modified**
- Fünf Textkopien der Messprogramme (Pflicht nach 42-RULES B) und diese SUMMARY (Plan-Output).

## Offene Punkte

- 42-05 (Store-Text, Owner-Checkpoint): Anhang-Hosts und Admin-Liste sind in README und CHANGELOG jetzt belegt formuliert; Store-Text kurz mit Link auf die GitHub-Doku.
- 42-06: Unreleased hat 13 Einträge (Added 5, Changed 4, Fixed 4) für den Block 0.10.1.
- BEFUND 42-04-01: docs/screenshots/admin-settings.png ist seit 0.10.0 veraltet (zeigt zehn Felder; heute 13). Neu aufnehmen nur an laufender Nextcloud, Vorschlag im Volltest 42-07/42-08 mit Owner-Entscheid (Store-Bilder: versionierter Bildname, siehe Store-Regel).
- REL-04 abhakbar (Hauptsitzung).

## Threat-Register

- T-42-04-01 mitigate: README-CHECK je Aussage mit Beleg, Werkzeugzahlen am Draht gemessen; test_write_promise_truth, test_tool_surface und test_docs_admin_form_truth grün ohne Lockern.
- T-42-04-02 mitigate: ABGLEICH je Requirement, Parität EN/DE/FR mit Positivkontrolle.
- T-42-04-03 mitigate: Schließwort-Grep leer, Issues als "issue 84"/"Issue 84" ohne #.
- Keine neue Angriffsfläche (nur Doku).

## Known Stubs

Keine.

## Self-Check: PASSED

Commits aa8ba753, ebc260ac, 4d0e567c vorhanden; sechs raw-Dateien vorhanden.

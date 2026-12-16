---
phase: 42-release-0-10-1
plan: 03
subsystem: Doku (n8n-setup, exchange-evidence, client-setup, exapp-install, hardening EN/DE/FR, threat-model)
tags: [rel-04, doku, attachment-hosts, ar-41-03, issue-84, issue-88, issue-89, werkzeugzahl]
requires:
  - phase: 42-01 (Referenzzeilen BUDGET und TOOLS, Parser-Regeln nach FIXL-02 bis FIXL-04)
  - phase: 42 Planung (D-42-05, D-42-06, D-42-08)
provides:
  - n8n-Guide mit gemessener Werkzeugzahl (28 Standard, 35 mit allen Schaltern) und Verweis auf Zähltest und Budget-Skript
  - datierter Hinweis über den unveränderten exchange-evidence-Mitschnitten (text statt content seit 0.10.1)
  - Hostliste mit eastus2/eastus3 und Admin-Liste attachment_hosts/NC_MCP_ATTACHMENT_HOSTS in client-setup, exapp-install, hardening EN/DE/FR, threat-model
  - Restgrenze AR-41-03/T-41-24 (T-42-01-05 accept) in hardening EN/DE/FR und als Restrisiko 7 in threat-model
  - Instructions-Satz aus Issue 84 in exapp-install
affects: [42-04 (README und CHANGELOG: Hostliste, Admin-Liste, Issue-84-Satz), 42-09 (42-SECURITY.md: T-42-01-05 und T-42-03-01 Beleg in der Doku)]
tech-stack:
  added: []
  patterns:
    - "Zahl in Doku nur mit Messweg und Datum; Zähltest statt Behauptung"
    - "Mitschnitt bleibt byte-gleich, datierter Hinweis darüber"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-03-doku.txt
    - .planning/phases/42-release-0-10-1/raw/42-03-tools_count.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-03-zahlen.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-03-fr_fix.py.txt
  modified:
    - docs/n8n-setup.md
    - docs/exchange-evidence.md
    - docs/client-setup.md
    - docs/exapp-install.md
    - docs/hardening.md
    - docs/hardening.de.md
    - docs/hardening.fr.md
    - docs/threat-model.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "n8n Fallgrube 7 nennt keine Zahl mehr als Eigenschaft der Seite, sondern verweist auf tests/contract/test_tool_surface.py und scripts/check_tool_budget.py; die 28 und 35 oben tragen das Messdatum 2026-12-16"
  - "Restgrenze in threat-model als eigener Restrisiko-Punkt 7 (alter Punkt 7 wird 8; keine Verweise auf die Nummer gefunden)"
  - "Das Admin-Formular ist nur englisch (strings.py, info.xml); DE/FR-Doku zitiert den englischen Feldnamen in Anführungszeichen"
  - "FR: DNS-Label als étiquette, Prozentzeichen als signe de pourcentage"
requirements-completed: []
duration: ca. 75 min (davon ca. 35 min Gates und Wiederholungslauf)
completed: 2026-12-16
---

# Phase 42 Plan 03: Doku-Nachträge aus Phase 41 mit gemessenen Fakten

Die Doku sagt jetzt die Fakten von 0.10.1: gemessene Werkzeugzahl im n8n-Guide, drei eingebaute Azure-Konten plus Admin-Liste exakter Hosts mit allen Ablehnungsregeln, die ehrlich benannte Restgrenze AR-41-03 in EN/DE/FR und im threat-model, der Issue-84-Satz in exapp-install; die exchange-evidence-Mitschnitte bleiben byte-gleich.

REL-04 ist damit nicht komplett: README und CHANGELOG folgen in 42-04 (requirements mark-complete nicht ausgeführt, 42-RULES B).

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=73074738, 27 ungepusht.
- Fakten aus Registry und Code (raw/42-03-doku.txt, Zeilen FAKT): Werkzeuge 28 Standard, 35 mit allen Schaltern (check_tool_budget.py), je Schalter am Draht gegengeprüft (In-Memory-Client, eigenes Skript, Positivkontrolle 99 erkannt); tools/list-SHA gleich 42-01. Hosts aus files.py:135/138-140, Parser-Regeln aus config.py:778-867, Formularfeld aus strings.py:865-879, Instructions-Satz aus server/__init__.py:68-71, text-Schlüssel aus files.py:464/556 und notes.py:208.
- Fundstellen neu gegreppt und alle eingeordnet (31 FUND-Zeilen), zusätzlich jede Werkzeugzahl in docs und README (ZAHLSTELLE): exapp-install 28/32, 29, 30 und README 28/29/30 stimmen; alte Zahlen in Belegdateien sind datiert.

## Geänderte Stellen je Datei

| Datei | Stelle | Änderung |
|---|---|---|
| docs/n8n-setup.md | :36 | Coverage: 28 Werkzeuge im Standard, heutige Familien, Schalter (35 mit allen) |
| docs/n8n-setup.md | :203 | "28 tool descriptions by default" |
| docs/n8n-setup.md | :258-262 | Fallgrube 7 verweist auf Zähltest und Budget-Skript, Messdatum |
| docs/exchange-evidence.md | :107-111 | datierter Hinweis unter Measurement 1, Mitschnitte unverändert |
| docs/client-setup.md | :197-208 | https/443, drei Azure-Konten, Regel auch für files_update, Admin-Liste mit Regeln und Formularort |
| docs/exapp-install.md | :55 | Tabellenzeile NC_MCP_ATTACHMENT_HOSTS / attachment_hosts |
| docs/exapp-install.md | :343-347 | Issue-84-Satz der Server-Instructions (seit 0.10.1) |
| docs/hardening.md, .de.md, .fr.md | :107-125, :117-138, :117-139 | Anhang-Download, Admin-Liste mit allen Ablehnungsregeln, Restgrenze AR-41-03 |
| docs/threat-model.md | :285-295 | Anhang-Download und Regeln der Admin-Liste |
| docs/threat-model.md | :380-388 | Restrisiko 7: Admin kann auf einen internen Host lenken (alter Punkt 7 wird 8) |

## Task-Commits

1. Task 1 (Fakten, Fundstellen): kein Commit laut Plan, Inhalt in raw/42-03-doku.txt
2. Task 2: `fba626f5` docs(42-03): n8n guide and exchange evidence match 0.10.1
3. Task 2: `7b382a04` docs(42-03): attachment hosts, admin list and residual limit in setup, hardening and threat model
4. Task 2: `2d3cb78e` docs(42-03): doc follow-ups protocol
5. Abschluss: docs(42-03) complete doc follow-ups plan (SUMMARY, Ablauf-Zeile)

## Prüfungen

- MITSCHNITT unveraendert=ja (5 hinzugefügte, 0 entfernte Zeilen; md5 aller Codeblöcke gleich)
- ZAHLEN gesamt=32 gefunden=32; Kontrolle mit gepflanzter 99 meldet gefunden<gesamt
- UMLAUT hardening.de.md geprüft=9 fehler=0; FRANZ hardening.fr.md geprüft=4 fehler=0; DASH Kontrolle erkannt, 0 Treffer; keine Emojis
- Zeilenenden: alle Dateien CRLF wie vorher
- Gates: unit/contract 10232 passed, 35 skipped; Budget 28/35, 19571/26394 Bytes, größtes 1398; ruff, format (467), pyright 0/0, vulture grün; Gesamtlauf 10232 passed, 35 skipped, gesammelt 10267; Warnungen nur anyio CallSpec2
- DIFFBEWEIS 42-03 fremd=0

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Edit-Werkzeug schrieb LF statt CRLF**
- **Found during:** Task 2
- **Issue:** Nach den Ersetzungen standen die acht Doku-Dateien auf LF (42-RULES F verlangt das Zeilenende des Bestands).
- **Fix:** Rückwandlung auf Bytes per Skript (LF zu CRLF), `file` zeigt wieder CRLF, `git diff --numstat` nur die geänderten Zeilen.
- **Commit:** fba626f5, 7b382a04

**2. [Rule 1 - Sprache] FR-Begriffe**
- "labels" zu "étiquettes", "signe pour cent" zu "signe de pourcentage" (raw/42-03-fr_fix.py.txt).

**3. Zusätzliche Dateien außerhalb von files_modified**
- raw/42-03-tools_count.py.txt, raw/42-03-zahlen.py.txt, raw/42-03-fr_fix.py.txt (Textkopien der Messprogramme, Pflicht nach 42-RULES B) und diese SUMMARY (Plan-Output).

### Gate-Nachläufe (keine Lockerung)

- Erster Gesamtlauf: 1 failed, test_documents_docx.py::test_twenty_thousand_paragraphs_convert_quickly mit 2,07 s gegen 2 s (Zeitmessung unter Last, wie in 42-02). Datei einzeln grün, voller Wiederholungslauf grün, Test unverändert.

## Offene Punkte für 42-04

- CHANGELOG Unreleased (EN/DE/FR) nennt den Issue-84-Satz der Instructions noch nicht (in v0.10.0 nicht enthalten, also neu mit 0.10.1); dazu Hostliste eastus2/eastus3 und Admin-Liste (D-42-07).
- README EN/DE/FR: Anhang-Aussagen mit Hostliste und Admin-Liste (D-42-08); Werkzeugzahlen 28/29/30 stimmen, die Familienzahl ("ten app families") gegen die zwölf Bundles der Registry prüfen.

## Threat-Register

- T-42-03-01 mitigate: Restgrenze AR-41-03 in hardening EN/DE/FR und threat-model (Restrisiko 7), alle Regeln der Liste genannt; T-42-01-05 accept damit dokumentiert.
- T-42-03-02 mitigate: Mitschnitte byte-gleich (MITSCHNITT unveraendert=ja).
- T-42-03-03 mitigate: FAKT aus Registry/Code, Draht-Gegenprobe, ZAHLEN-Abgleich mit Positivkontrolle.
- Keine neue Angriffsfläche (nur Doku).

## Known Stubs

Keine.

## Self-Check: PASSED

Commits fba626f5, 7b382a04, 2d3cb78e vorhanden; vier raw-Dateien vorhanden.

# Phase 42: Release 0.10.1 - Context

**Gathered:** 2026-12-12
**Status:** Ready for planning
**Source:** Erprobter Ablauf der Phase 39 (Release 0.10.0), Owner-Auftrag "erledige alles im connector".

<domain>
## Phase Boundary

0.10.1 in den Store, mit derselben Beleg-Disziplin wie 0.10.0, danach die Antworten an die Melder. Inhalt des Releases ist das Ergebnis der Phasen 40 und 41; hier kommt nichts Neues dazu.

</domain>

<decisions>
## Implementation Decisions

### Ablauf (Muster Phase 39, dort 12 Plaene; hier schlanker, Patch-Release)
- REL-01 Doku und Faktencheck: READMEs (EN/DE/FR), CHANGELOGs (EN/DE/FR), appinfo/info.xml, docs/ (inkl. der in Phase 41 geaenderten threat-model/privacy/hardening-Stellen), Tool-Zahlen und Instructions-Laengen GEMESSEN; Umlaut-Audit der deutschen Texte; Budget-Gate und alle Python-Gates gruen; Store-Texte: kurz, Doku-Links statt Doku (Regel feedback_store_texte_kurz_mit_doku_link), Pin-Test test_store_texts_frozen beachten (Pin-Erneuerung nur mit Owner-Freigabe des Textes).
- Volltest DE/EN/FR vor dem Tag auf NC34 UND NC35 (Regel feedback_gameworld_volltest_vor_store sinngemaess; Muster raw/39-06-volltest-nc34.txt und raw/39-08-volltest-nc35.txt), diesmal MIT den neuen Schaltern: files_update-Anhang-Rundlauf, Instructions-Satz sichtbar, text-Schluessel, Adressfeld unter 480 px (Playwright, drei Breiten, hell/dunkel, gemeinsame Abnahme mit dem Owner am Checkpoint).
- Version: pyproject.toml, src/mcp_connector/__init__.py, appinfo/info.xml auf 0.10.1; CHANGELOG-Vergleichslink v0.10.0...v0.10.1; CHANGELOG-Kopfdatum = Tag-Datum (Lehre 39-10).
- REL-02 Release: Tag v0.10.1 (lightweight, wie v0.9.1/v0.10.0), release-Workflow (Image amd64+arm64, Signatur Verified OK, .sig), Store-Submit via store-submit.yml direct mode (HTTP 201), Katalog- und Detailseiten-Nachweis; Nachweise mit ZAHLEN-Gegenprobe wie raw/39-12-nachweise.txt; letztes Release ist v0.10.0.
- REL-03 Antworten NACH dem Store-Release (Dauerregel feedback_issue_antworten_erst_nach_store): PR #54 (Dank + Hinweis auf Release), Issue #84 (Dank, angenommen, Satz-Wortlaut im Release, Bitte um Nachmessung im Workspace), Issue #59 (Fix im Release, Frage ob damit erledigt). Entwuerfe kurz und menschlich (feedback_github_antworten_kurz_menschlich), VOR dem Posten dem Owner zeigen; wer postet (Owner oder Claude nach Freigabe wie bei 0.10.0, D-39-06 aufgehoben), entscheidet der Owner am Checkpoint. Issue #53 ggf. nachfassen (steht beim Melder), kein Muss.
- GitHub-Release-Beschreibung: englische Faktenliste (feedback_release_beschreibung_englisch), Entwurf vorher zeigen (feedback_kurze_produkttexte).

### Freigaben (jede Aussenwirkung einzeln, woertlich in raw/42-freigaben.txt)
- Push der Release-Vorbereitung, Tag+Release-Workflow, Store-Submit, jede Antwort an Melder, Pin-Erneuerung Store-Text: je eigene FREIGABE-Zeile des Owners (Muster raw/39-freigaben.txt).

### Rahmenbedingungen
- Kein Release unter Zeitdruck (feedback_sorgfalt_vor_tempo); READMEs aller Sprachen Faktencheck (feedback_readme_faktencheck_vor_release); Tool-Aenderungen an ALLEN Stellen der drei READMEs nachziehen, Zahl vorher messen (feedback_tool_aenderung_readme_alle_stellen).
- secure-phase: Phasen 40 und 41 brauchen ihre Sicherheitsvertraege (threats_open 0) VOR dem Tag (Regel feedback_security_hoechste_prio; Muster 39: Vertrag vor Release, Nachtrag nach Release).
- ExApp vor jedem Volltest neu registrieren; Schalter greifen erst nach App-Neustart; HaRP-Fallen aus feedback_connector_testaufbau_fallen.md; Docker streng seriell.
- Nach dem Release: STATE/ROADMAP/REQUIREMENTS-Buchfuehrung, Milestone-Abschluss v1.10 gehoert NICHT hierher (eigener Schritt auf Owner-Zuruf, wie bei v1.9).

### Claude's Discretion
- Schnitt in Plaene (sinnvoll: Doku+Faktencheck, Volltest, Tag+Store+Nachweise, Antworten), Reihenfolge im Rahmen oben, Umfang der Release-Notes.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt` (Form der Freigabezeilen)
- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-04-store-entwurf.md` (Store-Text-Muster, Variante N, Pin)
- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-05-release-notes.md` (Release-Notes-Muster)
- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-06-volltest-nc34.txt`, `raw/39-08-volltest-nc35.txt` (Volltest-Muster)
- `.planning/phases/39-doku-budget-store-release-0-10-0/raw/39-10-release.txt` bis `raw/39-12-nachweise.txt` (Tag/Store/Nachweis-Muster mit Gegenproben)
- `docs/store-submission.md` (Runbook)
- `tests/unit/test_store_texts_frozen.py` (Pin)
- `.github/workflows/release.yml`, Store-Submit-Workflow store-submit.yml

</canonical_refs>

<specifics>
## Specific Ideas

- 0.10.0-Zahlen als Referenz: Budget 25900/19550 vor PR #54; nach PR #54 misst der Beitragende 26372 mit allen Schaltern; Phase 41 aendert Instructions und ggf. Beschreibungen, also alles neu messen.
- Issue #53 und #59 warten auf Melder-Antworten; wenn bis zum Release nichts kommt, aendern die Antworten aus REL-03 nichts an deren Status (nicht schliessen ohne Melder-Antwort oder Owner-Entscheid, Regel feedback_contributor_prs_nur_nach_antwort).

</specifics>

<deferred>
## Deferred Ideas

- Forum-Post: gebuendelt spaeter, der Owner postet.
- Milestone-Abschluss v1.10 und /gsd:cleanup: auf Owner-Zuruf nach dem Release.

</deferred>

---

*Phase: 42-release-0-10-1*
*Context gathered: 2026-12-12*

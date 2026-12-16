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

### Owner-Entscheide vom 16.12.2026 ("volle Liste", verbindlicher Umfang, ergänzt bei der Planung)

Der Satz oben "hier kommt nichts Neues dazu" gilt nicht mehr für die vier LOW-Befunde aus 41-SECURITY.md: der Owner hat am 16.12.2026 entschieden, sie in 0.10.1 zu beheben. Sonst bleibt der Umfang wie oben. Gemeinsame Regeln aller Pläne: 42-RULES.md.

- **D-42-01 (FIXL-01, L-41-01):** Alle Fehler- und Folgehinweise unter `src/`, die das Modell im Imperativ auffordern, die Nextcloud-Weboberfläche, eine App oder einen Browser zu öffnen, werden an den Nutzer gerichtet ("Ask the user to ..." bzw. "The user ..."), mit erhaltener Diagnose. **Gemessen bei der Planung (main cb6d0099, zwei unabhängige Muster): 15 Hinweise in 7 Dateien.** Das sind die 11 aus 41-01 (caldav.py:63, carddav.py:78, dav.py:226/315/773, clients/forms.py:413, clients/mail.py:254, tools/chatgpt.py:288/926, tools/forms.py:119/214; darin die 7 aus L-41-01) und 4, die das Grep-Muster von 41-01 nicht traf (caldav.py:550 "Open that event in the Nextcloud Calendar app", carddav.py:839 "Open that contact in the Nextcloud Contacts app", tools/chatgpt.py:686 "Open that message in the Mail app of Nextcloud", tools/chatgpt.py:701 "Open it in the Mail app"). Muster A: grep auf String-Literale (12 Treffer, davon 1 der Instructions-Satz selbst); Muster B: AST-Skript über alle String-Konstanten ohne Docstrings, Satzanfang "Open"/"Check" mit Bezug Nextcloud/App/Browser (50 Treffer, davon 15 Öffnen-Imperative, der Rest Admin-Prüfungen wie "Check the Nextcloud log" oder "Check that the X app is enabled", die nichts öffnen lassen). Ein Vertragstest hält den Zustand danach fest.
- **Q-42-01 (offen, Default steht):** Drei Grenzfälle "Check the share permissions of the file/target folder in Nextcloud." (dav.py:994, :1283, :1339) fordern kein Öffnen, setzen aber eine Handlung in Nextcloud voraus. Default ohne Owner-Antwort: unverändert, als `BEFUND` mit Vorschlag protokolliert (Hausregel: Umfang nicht ausweiten). Antwortet der Owner vor 42-02 mit "mitnehmen", werden sie im selben Plan an den Nutzer gerichtet (`FREIGABE q42-01`).
- **D-42-02 (FIXL-02, L-41-02):** Der Hostlisten-Parser verwirft jeden Eintrag, dessen letztes Label nicht mit einem Buchstaben beginnt (TLD-Regel). Das deckt jede Schreibweise ab, die `inet_aton` als IPv4 liest (dezimal, oktal `0...`, hex `0x...`, Kurzformen wie `127.0x1` oder `1.2.3.0x4`).
- **D-42-03 (FIXL-03, L-41-03):** Die ASCII-Prüfung läuft auf dem getrimmten Rohwert VOR `.lower()`; das Kelvinzeichen U+212A verwirft den ganzen Wert.
- **D-42-04 (FIXL-04, L-41-04):** Die Deduplizierung läuft linear über ein Set und bricht beim 21. eindeutigen Eintrag ab, bevor die Label-Prüfung beginnt; Semantik sonst gleich (Wiederholungen zählen nicht zur Grenze). Belegt mit der Messung des Auditors (2000/8000/20000 Einträge) vorher und nachher.
- **D-42-05 (REL-04, n8n):** docs/n8n-setup.md:36, :203, :258 sagen "23 tools" im Präsens; sie bekommen die gemessene Zahl, und die Coverage-Zeile nennt die heutigen Familien.
- **D-42-06 (REL-04, exchange-evidence):** Die aufgezeichneten Antworten in docs/exchange-evidence.md (:109, :111, :188, :197) bleiben als datierte Mitschnitte wörtlich stehen (ein Beleg wird nie nachträglich umgeschrieben); darüber kommt ein datierter Hinweis, dass die drei Lesetools seit 0.10.1 `text` statt `content` liefern.
- **D-42-07 (REL-04, CHANGELOG):** Der Unreleased-Teil wird gegen alle nutzersichtbaren Änderungen der Phasen 41 und 42 abgeglichen; Nachträge mindestens: INST-01/INST-02 (Instructions-Satz aus Issue 84, Hinweise in documents/), FIX-02 (Adressfeld unter 480 px), FIX-03 (Deprecation-Warnung an der Ursache behoben), ATTH-01 bis ATTH-03 (eastus2/eastus3, Admin-Liste `attachment_hosts`/`NC_MCP_ATTACHMENT_HOSTS`, Beschreibungen files_upload/files_update), FIXL-01 bis FIXL-04. DE/EN/FR.
- **D-42-08 (REL-04, Doku aus 41-05):** docs/client-setup.md:198-199 (Hostliste mit eastus2/eastus3 und der Admin-Liste), docs/exapp-install.md:54 (Zeile für `NC_MCP_ATTACHMENT_HOSTS`/`attachment_hosts`) und :341 (Instructions-Satz aus Issue 84, Befund inst01 aus 41-01), docs/hardening.md/.de.md/.fr.md und docs/threat-model.md (Admin-Liste exakter Hosts und Restgrenze T-41-24/AR-41-03: ein Admin kann bewusst einen internen DNS-Namen eintragen), README DE/EN/FR (Anhang-Aussagen nennen die Hostliste samt Admin-Liste und den Anhang-Modus von files_upload).
- **D-42-09 (REL-03 erweitert):** Antworten nach dem Store-Release zusätzlich an #88 und #89 (eastus2/eastus3 eingebaut, Admin-Liste für weitere Regionen). Wer postet, entscheidet der Owner je Ziel am Checkpoint; kein Issue wird ohne Melder-Antwort oder Owner-Entscheid geschlossen; im Abschlusskommentar erledigter Issues die Bitte um eine Store-Bewertung (Entscheid 27.11.).
- **D-42-10 (Push-Weg):** Die Release-Vorbereitung liegt auf dem lokalen `main` (am Planungstag 12 ungepushte Commits aus 41-05 und secure-phase 41). Push wie bei 0.10.0: erst `main` als Branch `plan/release-0101` mit Draft-PR und grüner CI (inklusive canary-nc35), dann Fast-Forward von `main`, je mit eigener Owner-Freigabe.
- **D-42-11 (Aufräumen):** `C:/Users/Student/AppData/Local/Temp/p41-shots` und `C:/Users/Student/AppData/Local/Temp/p4105-shots` werden nach der Owner-Abnahme des Volltests gelöscht (42-13, eigene Freigabezeile); das Rückweg-Image `127.0.0.1:5000/mcp_connector:0.10.0-vor4105` bleibt bis zum Store-Release stehen.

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

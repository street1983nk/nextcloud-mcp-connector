# Phase 37: Forms aus PR #61, Kontext

**Erstellt:** 2026-11-27 in der Planung von v1.9 (statt discuss-phase; Entscheide aus Issue #61 und der Owner-Antwort vom 26.11.2026).

## Stand des PR (27.11.2026, `gh pr list --state all`, `gh issue view 61 --comments`, nur gelesen)
- Kein PR zu Forms eröffnet. Excauboi in #61: "I'll build it like #54 on top of 0.9.1 once it is out, and open the PR against 0.10.0." 0.9.1 ist seit 26.11.2026 im Store, der PR kann also jederzeit kommen.
- Deshalb zwei Teile: Teil A (sofort planbar und ausführbar) ist unsere eigene, vom PR unabhängige Referenzmessung der Rechte von Forms (FORM-01) plus eine Review-Checkliste. Teil B (Review, Gegenproben, Aufnahme, Live-Validierung) beginnt erst, wenn der PR offen ist; seine Pläne sind gegen den dann vorliegenden PR zu prüfen und bei Abweichung neu zu planen (`/gsd:plan-phase 37 --research`).

## Phase Boundary
Bundle `forms` mit `forms_browse` und `forms_create` aus dem PR von Excauboi. Release und Store-Text in Phase 39. Budget: wird `scripts/check_tool_budget.py` mit dem PR rot, verankert Plan 37-10 das Budget nach Hausregel E1 VOR dem Merge, nur nach Owner-Freigabe `budget-e1` (Grenzänderung gegenüber dem ersten Stand dieses Kontexts, Planung 27.11.2026, Anlass: die CI des PR läuft über den Merge-Ref); Phase 39 (BUDG-01) prüft und verankert dann am Endstand.

## Implementation Decisions

### Gesperrt (Owner, 26.11.2026, in #61 gepostet, von Excauboi bestätigt)
- D-37-01: keine Freigabe, kein öffentlicher Link, auch nicht hinter einem Schalter; die Person veröffentlicht in Forms (README "No share changes").
- D-37-02: Antworten nur mit genau den Rechten der Ergebnisseite von Forms.
- D-37-03: `forms_create` legt nur neu an; kein Werkzeug ändert oder löscht ein Formular, Fragen oder Antworten.
- D-37-04: PR nach dem Muster von #54 (Unit-, Contract-, Integrationstests gegen Nextcloud mit Forms).
- D-37-05: Claude kommentiert und reviewt NICHT auf GitHub; Review-Befunde nur als Entwurf in `raw/` für den Owner. Fremden PR nie ohne Antwort des Beitragenden oder Owner-Freigabe umbauen, fertigstellen oder mergen.

### Offen, Owner-Frage
- Q-37-01 (E-v1.9-04): Forms ohne eigenen Admin-Schalter, nur über Bundle `forms` abschaltbar? Vorschlag ja (beide Werkzeuge sind lesend oder nur anlegend, wie Kalender).
- Q-37-02: Stichtag, bis zu dem der PR reviewbar sein muss, damit Forms in 0.10.0 reist (sonst 0.10.0 ohne Forms).

## Review-Muss-Punkte (aus dem Auftrag des Owners)
1. Keine Share-API-Aufrufe: keine Route `/api/v3/forms/{formId}/shares` in irgendeiner Methode; keine Felder für öffentlichen Zugang, Veröffentlichung oder Link-Hash.
2. Antworten an die Forms-Rechte gebunden: nur die Routen, die Forms selbst gegen das Ergebnisrecht prüft; kein eigener Rechte-Nachbau im Connector, kein Admin- oder Systemkontext, kein Umweg über die verknüpfte Tabellendatei.
3. Keine ändernden oder löschenden Routen auf bestehende Formulare; Abbruch beim Anlegen nennt das Angelegte.
4. Budget: jedes Werkzeug unter 1400 Bytes; Gesamtmessung vor und nach dem PR.
5. Fremdtext (Antworten, Fragen fremder Formulare) als Injektionsfläche in `docs/threat-model.md`.

## Live-Validierung
- Nextcloud 34 und 35 mit Forms aus dem Store (Version notieren), Konten: Eigentümer, Konto mit Freigabe und Ergebnisrecht, Konto mit Freigabe ohne Ergebnisrecht, Fremdkonto, Admin ohne Freigabe; jeweils Ergebnisseite in der Forms-Oberfläche (Playwright) gegen die API-Antwort. Docker-Regeln aus 35-RULES.md Abschnitt 5 (seriell, parallel läuft eine Findling-Sitzung).

## Canonical References
- Issue #61; PR #54 als Muster (Struktur, Tests); Forms API v3 Doku im Repo nextcloud/forms (`docs/API_v3.md`), Forms-Quelltext der Rechteprüfung (`lib/Service/FormsService.php`, `canSeeResults` o. ä., in der Recherche zu belegen)
- `.planning/phases/35-release-0-9-0-profile-fields/35-RULES.md`, `.planning/REQUIREMENTS.md`

## Owner-Entscheide 27.11.2026 (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04)
- Q-37-01 (E-v1.9-04): Forms ohne eigenen Admin-Schalter, abschaltbar nur über das Bundle `forms`.
- Q-37-02: Stichtag für den Forms-PR 2026-12-11. Kommt er nicht, geht 0.10.0 nur mit `contacts_create`, Forms in 0.11.0.
- Q-37-03: Datei-Antworten von Forms gegen `kein-ki` prüfen (wie Tables-Linkzellen, D-28-14).
- Q-37-04: `PATCH` nur mit Positivliste `title`, `description`, `isRequired` und Zähl-Pin `EXPECTED_PATCH_CALLS`.
- E-v1.9-03: Budget-Neuverankerung nach E1 ja (die Freigabe `budget-e1` in 37-10 fragt nur noch nach der gemessenen Zahl).
- Teil A (37-01 bis 37-05) startet erst nach Phase 36 und nach erneuter Rückmeldung des Koordinators (Auftrag vom 27.11.2026).

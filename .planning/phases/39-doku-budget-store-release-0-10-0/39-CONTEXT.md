# Phase 39: Doku, Budget, Store, Release 0.10.0, Kontext

**Erstellt:** 2026-11-27 in der Planung von v1.9. Vorlage ist Phase 35 (`35-RULES.md`, Pläne 35-01 bis 35-10, `raw/35-freigaben.txt`); alle Regeln von dort gelten, angepasst auf 0.10.0.

## Phase Boundary
Faktencheck, Doku, Budget-Neuverankerung, Store-Text, Version, CHANGELOG, Volltest, Sicherheitsabschluss, Release und Store-Einreichung von 0.10.0. Kein neuer Produktcode außer Version und vom Owner freigegebenen Texten.

## Implementation Decisions

### Gesperrt (Owner-Hausregeln und Auftrag vom 27.11.2026)
- D-39-01: Owner-Freigabe je Schritt, je eine Zeile `FREIGABE <schritt> antwort=<...> datum=<YYYY-MM-DD>` in `raw/39-freigaben.txt`: `store-text`, `volltest-nc34`, `volltest-nc35`, `volltest` (Abnahme), `push-branch` (mit PR-Anlage), `merge-main`, `tag-v0.10.0`, `signatur`, `submit`, `push-runbook`, jeder `kommentar-<ziel>`. Kein Schritt ohne seine Zeile.
- D-39-02: Runbook `docs/store-submission.md` Abschnitt "Release runbook for a follow up release"; die Store-Einreichung läuft über den Workflow `store-submit.yml` im Findling-Repo im direct mode (wie bei 0.9.1); der genaue Aufruf wird in der Recherche aus dem Runbook und dem 0.9.1-Protokoll (`.planning/quick/261126-i60*`, Commit 42e6a6cd "docs(store): release record of 0.9.1") gelesen, nicht erinnert.
- D-39-03: CHANGELOG EN/DE/FR im Gleichschritt, README-Faktencheck aller Sprachen (EN/DE/FR, Werkzeugzahlen aus der Registry, nicht aus Texten), Umlaut-Audit, Dash-Prüfung mit Positivkontrolle.
- D-39-04: Volltest DE/EN/FR auf Nextcloud 34 und 35, mit Forms und Contacts installiert; Sprachfehler sind ein No-Go.
- D-39-05: `/gsd:secure-phase` (39-SECURITY.md, `threats_open: 0`) vor dem Tag; offene Threats aus 36 bis 38 blockieren. Zusätzlich müssen die secure-phase-Läufe von 36, **36.1**, 37 und 38 vorliegen (Hausregel: secure-phase zu jedem Phasenabschluss).
- D-39-06: Antwortentwürfe für #61, #62 und PR #54 nur als Entwurf; gepostet vom Owner nach dem Store-Release. Kein Kommentar durch Claude.
- D-39-07: Release-Notiz als englische Faktenliste; Store-Text kurze Faktenliste mit Zeile "New in 0.10.0", Entwurf vor dem Release beim Owner, SHA-256-Pin danach.

### Offen, Owner-Frage
- Q-39-01 (E-v1.9-03): Budget am Endstand nach Hausregel E1 verankern? Messung 27.11.2026: 22938 mit allen Schaltern, 32 Werkzeuge; Schätzung Endstand 26300 bis 27200 (mit PR #54), Budget dann 30500 bis 31500.
- Q-39-02: Umfang von 0.10.0, falls der Forms-PR zum Stichtag nicht fertig ist.

## Canonical References
- `docs/store-submission.md`; `.planning/phases/35-release-0-9-0-profile-fields/` (RULES, Pläne, raw/); `scripts/check_tool_budget.py`; `tests/unit/test_store_texts_frozen.py`; `tests/contract/test_tool_surface.py`; `tests/contract/test_write_promise_truth.py`

## Owner-Entscheide 27.11.2026 (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04)
- Q-39-01 (E-v1.9-03): Budget nach E1 am Endstand neu verankern, Decke 1400 bleibt.
- Q-39-02: Umfang. Forms-PR bis 2026-12-11, sonst 0.10.0 nur mit `contacts_create` (Forms in 0.11.0). PR #54 nur rebased und mit geklärten vier Lesebefunden, sonst 0.10.1.

## Merkpunkt aus Phase 36 (36-08-SUMMARY, 2026-11-27)
- Vor dem Volltest auf NC34 die zusätzliche eigene Aufgabenliste des Testkontos aufräumen (Rest früherer Kanarienläufe) oder das Abnahmeskript mit einer genannten Liste fahren; sonst scheitert `scripts/acceptance_all_tools.py` bei `tasks_create` mit "the test account should hold one own task list and holds more" (Umgebungsbefund, kein Produktbefund).
- Weiter aus Phase 36: `main` trägt die Phase lokal (ef89aef2), gepusht wird mit dem Release; der ExApp-Container `nc_app_mcp_connector` gehört immer der zuletzt gebootstrappten Instanz, vor jedem Volltest also neu registrieren und bei 401 beim Image-Pull den Daemon `harp_proxy_docker` neu registrieren (36-08-SUMMARY).

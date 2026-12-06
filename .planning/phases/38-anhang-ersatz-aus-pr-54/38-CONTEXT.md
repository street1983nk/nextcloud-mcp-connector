# Phase 38: Anhang-Ersatz aus PR #54, Kontext

**Erstellt:** 2026-11-27 in der Planung von v1.9.

## Stand (27.11.2026, nur gelesen)
- PR #54 (Excauboi, Branch `feat/files-update-attachment`) offen, zuletzt am 26.11.2026 aktualisiert; ein Commit `f1acaca` auf 0.9.0 rebased (nicht auf 0.9.1). Der Beitragende meldet: eigener Schalter `NC_MCP_FILES_UPDATE_ATTACHMENT` (ab Werk aus, nur zusammen mit `NC_MCP_FILES_UPDATE`), Typ aus den Bytes, ZIP-Grenzen, ZIP64 abgelehnt, XML über expat ohne DTD; Gates lokal grün, Budget 23410 von 26000 mit allen Schaltern.
- Owner am PR: "I'm finishing a Findling release right now and will review this properly right after, still aiming for 0.10.0." Kombinierter Aufruf mit Schalter aus (Text ändern, `file` ignorieren) ist vom Owner akzeptiert.

## Implementation Decisions
- D-38-01: Review gehört dem Owner; Claude bereitet Befunde als Entwurf in `raw/` vor, kommentiert und reviewt nicht auf GitHub.
- D-38-02: Kein Umbau des fremden PR ohne Antwort des Beitragenden oder Owner-Freigabe; ein Rebase auf 0.9.1 wird beim Beitragenden erbeten (Entwurf), nicht selbst erzwungen.
- Offen Q-38-01 (E-v1.9-05): reist PR #54 in 0.10.0? Bis zur Antwort ist die Phase nicht ausführbar über Teil A (lokales, unabhängiges Gegenprüfen) hinaus.

## Gegenprüfung (unabhängig vom PR, R9)
- Eigene bösartige Dateien außerhalb von `src/`: ZIP-Bombe (hohe Kompressionsrate), ZIP64, verschachtelte ZIPs, XML mit DTD/Entity, Polyglot (PDF-Kopf hinter DOCX-Endung), `application/octet-stream` mit passender Endung, sehr große Anhänge; Erwartung: Ablehnung mit klarer Meldung, kein Schreiben.
- Byte-Gleichheit des Schemas von `files_update` mit Schalter aus gegen 0.9.1 (nicht nur gegen 0.9.0).
- `SWITCHES` in `scripts/check_tool_budget.py` und `tests/contract/optional_surface.py` umfassen den neuen Schalter.
- Admin-Formular (dann elf Felder, sechs Schalter?) gegen `tests/unit/test_docs_admin_form_truth.py`.

## Live-Validierung
- Rundlauf gegen Nextcloud 34 und 35: echte Office-, PDF- und Bilddatei ersetzen, ETag-Pflicht, Schalter aus und an. Docker-Regeln aus 35-RULES.md Abschnitt 5.

## Canonical References
- PR #54 (Beschreibung, Dateien, Kommentare); `src/mcp_connector/tools/files.py`, `src/mcp_connector/tools/attachment_type.py` (im PR neu), `src/mcp_connector/server/reg_files.py`

## Owner-Entscheid 27.11.2026 (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04)
- Q-38-01 (E-v1.9-05): PR #54 reist in 0.10.0 nur mit, wenn er bis zum Release rebased ist und die vier Lesebefunde geklärt sind: (1) Schalter aus nicht wie 0.9.x (`etag` in `files_download`, geänderter Hinweistext), (2) Claude-Trailer im Commit, (3) doppelte ZIP-Mitgliedsnamen, (4) unbegrenzte Entpackgröße des Hauptteils. Sonst reist er in 0.10.1. In 38-01 entspricht das der Option b (erst prüfen), mit diesen vier Punkten als Bedingung für `aufnahme-2`.

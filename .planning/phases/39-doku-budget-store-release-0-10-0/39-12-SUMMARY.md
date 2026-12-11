---
phase: 39-doku-budget-store-release-0-10-0
plan: 12
subsystem: release
tags: [proofs, runbook, security-contract, handover, EXAPP-17, EXAPP-18]
requires:
  - 39-11-SUMMARY.md (Store-Annahme HTTP 201)
provides:
  - Fuenf Nachweise aus Runbook Schritt 8 fuer 0.10.0, Katalog-Nachmessung in der Sitzung geschlossen
  - Zwei Nachweiszeilen in docs/store-submission.md, jede Zahl belegt (ZAHLEN 40/40)
  - 39-SECURITY.md vollstaendig (Register 39-10 bis 39-12, 14 neue Eintraege, threats_open 0)
  - Nachtrag auf main und plan/release-0100 gepusht (2c0c5fb6), CI danach 8 von 8 gruen
affects: [hauptsitzung, 0.10.1]
tech-stack:
  added: []
  patterns: [ZAHLEN-Gegenprobe mit gepflanzter Zahl als Positivkontrolle]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-12-nachweise.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-12-SUMMARY.md
  modified:
    - docs/store-submission.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-SECURITY.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
decisions:
  - "Owner 2026-12-11 ('Go' auf die Empfehlung push): FREIGABE push-runbook antwort=push"
  - "Owner 2026-12-11 (Auftrag im Chat): D-39-06 fuer diese Runde aufgehoben, Claude postete die Antworten direkt; #61, #62, #66 geschlossen, PR #54 und Nachfassen auf #59/#53 kommentiert (Details in raw/39-freigaben.txt)"
metrics:
  duration: ca. 1 h 15 min (inkl. CI-Wartezeiten)
  completed: 2026-12-11
---

# Phase 39 Plan 12: Nachweise, Runbook, Vertrags-Nachtrag und Uebergaben Summary

Die Release-Spur von 0.10.0 ist geschlossen: alle fuenf Nachweise aus Runbook Schritt 8 sind gemessen (Katalog nach der Regeneration mit 0.10.0 an der Spitze von 34 Releases, Spanne >=32.0.0 <36.0.0; Asset 302 dann 200 mit 72251 Bytes; OCI-Index amd64+arm64 neben zwei Attestation-Eintraegen; Tag-Liste 36 mit 0.10.0 genau einmal; authors[0].mail gleich info.xml am Tag), die zwei Nachweiszeilen stehen im Runbook (jede Zahl per Gegenprobe mit Positivkontrolle belegt, ZAHLEN 40/40), der Sicherheitsvertrag traegt die Register von 39-10 bis 39-12 mit weiterhin threats_open 0, und der Nachtrag ist nach Owner-Antwort per Fast-Forward auf main (2c0c5fb6, 12 Commits, PRUEFUNG sauber).

CI-MAIN-NACHTRAG (Lauf nach dem Push auf 2c0c5fb6): unit=success image=success exapp=success canary-nc35=success integration=success (CI 48729089418); codeql=success reuse=success pip-audit=success (Security 48729089345). Alle acht Jobs gruen im ersten Lauf.

## Uebergabe an den Owner

- Die Antworten zu #61, #62 und PR #54 sind GEPOSTET (Owner-Auftrag vom 11.12. im Chat, D-39-06 fuer die Runde aufgehoben): #61 und #62 mit den freigegebenen Entwuerfen aus 39-05 unveraendert und geschlossen, #66 mit Abschlusskommentar und Bewertungsbitte geschlossen, PR #54 mit dem 38er-Entwurf (eine Faktenanpassung: Release ist inzwischen draussen) kommentiert und offen gelassen. Nachgefasst auf #59 (Codebefund content-Schluessel bestaetigt, Testbuild zugesagt) und #53 (Rueckfrage, ob die Warnung seit 0.9.0 weg ist).
- Offen beim Melder: #59 Testbuild (0.10.1-Kandidat), #53 Bestaetigung, #52 files_move (zugesagt, opt-in), #58 notes_update.
- Vorgemerkt bleibt: Tag-Alias no-ai, Audit-Grund unspecified bei veraltetem ETag, Forum-Post zurueckgestellt bis PII und Audio & Video Search fertig sind.
- Kandidaten 0.10.1: PR #54 nach Rebase, ETag-Mitigation files_update, Kommentarfix frozen 27-tool, Adressfeld-Ueberlauf unter 480 px, #59 content-zu-text, MCPDeprecationWarning validate_token_resource (deps.py:247).

## Uebergabe an die Hauptsitzung

- Offene Erfolgskriterien: keine (der Katalog zeigt 0.10.0, in der Sitzung nachgemessen).
- /gsd:secure-phase 39 erneut laufen lassen (State A), VOR dem Abhaken in ROADMAP und STATE.
- Eintraege fuer Release 0.10.0 in STATE.md, ROADMAP.md und REQUIREMENTS.md (EXAPP-17, EXAPP-18) pflegt die Hauptsitzung.
- Der Worktree release-0100 bleibt bis zur Entscheidung der Hauptsitzung stehen; diese SUMMARY ist der einzige lokale Commit nach dem gepushten Stand 2c0c5fb6.

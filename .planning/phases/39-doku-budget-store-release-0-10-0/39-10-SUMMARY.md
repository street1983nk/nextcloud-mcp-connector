---
phase: 39-doku-budget-store-release-0-10-0
plan: 10
subsystem: release
tags: [fast-forward, tag, release-workflow, ghcr, EXAPP-17]
requires:
  - 39-09-SUMMARY.md (PR #83, CI 8 von 8 gruen auf c6b0ade9)
  - raw/39-09-push.txt (CI-Zeilen final=ja, CI_SHA)
  - 39-SECURITY.md (threats_open 0, secure-phase 2026-12-11)
provides:
  - main = Release-Stand fd75afa2 (Fast-Forward), PR #83 MERGED
  - CI auf main 8 von 8 Jobs gruen (ci.yml 48714191563, security.yml 48714191587 Attempt 2)
  - Tag v0.10.0 auf fd75afa2, release-Workflow 48721315841 gruen
  - Image ghcr.io/street1983nk/mcp_connector:0.10.0 (amd64+arm64, Manifest a951f1b1)
  - Asset mcp_connector-0.10.0.tar.gz (72251 Bytes) und Release-Notiz am GitHub-Release
affects: [39-11, 39-12]
tech-stack:
  added: []
  patterns: [Datums-Commit als einzige erlaubte Nicht-Planungs-Ausnahme nach dem CI-Stand]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-10-release.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-10-SUMMARY.md
  modified:
    - CHANGELOG.md
    - CHANGELOG.de.md
    - CHANGELOG.fr.md
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
decisions:
  - "Owner 2026-12-11 ('Ok'): FREIGABE merge-main antwort=merge, Fast-Forward von main auf den PR-Stand"
  - "Owner 2026-12-11 ('Ja'): FREIGABE rerun-security, Attempt 2 des von GitHub-Concurrency abgebrochenen Laufs 48714191587"
  - "Owner 2026-12-11 ('Ja go'): FREIGABE tag-v0.10.0 antwort=tag, Tag auf fd75afa2"
  - "Tag-Art gemessen statt erinnert: v0.9.1 ist lightweight (git cat-file -t = commit), v0.10.0 genauso; die Handover-Notiz 'annotierter Tag' war falsch"
metrics:
  duration: ca. 1 h 45 min (inkl. CI- und Workflow-Wartezeiten)
  completed: 2026-12-11
---

# Phase 39 Plan 10: Fast-Forward, Tag v0.10.0 und release-Workflow Summary

0.10.0 ist oeffentlich: main traegt den Release-Stand, der Tag v0.10.0 zeigt exakt darauf, der release-Workflow hat das Multi-Arch-Image nach ghcr.io gepusht und das Store-Archiv ans GitHub-Release gehaengt, die freigegebene Release-Notiz steht am Release.

## Datum und Voraussetzungen (Task 1)

Die drei CHANGELOG-Kopfzeilen trugen den 10.12., der Tag-Tag ist der 11.12.: byte-genau (CRLF erhalten) auf 2026-12-11 gesetzt, Commit ed3d9bb6 nach gruenen Gates (pytest unit+contract 9694/35, Budget 25900 und 19550 unter Decke 30000, ruff check und format, pyright 0, vulture leer, Gesamtlauf 9694 passed / 35 skipped / 0 failed). Lehre am Rande: `sed -i` zerstoert unter MSYS die CRLF-Enden der ganzen Datei; Ersetzung per Python-Skript auf Bytes. Beim Zaehlen des Gesamtlaufs eine zweite Falle: einstellige Prozentwerte (`[  0%]`) fielen aus dem ersten Zaehlmuster, und eine Fortschrittszeile war durch die Testausgabe MESSWERT unterbrochen; mit korrigiertem Muster stimmt die Summe exakt mit der Sammelmenge 9729 ueberein. Zwei bekannte Deprecation-Warnungen (anyio CallSpec2, MCP-SDK validate_token_resource) als Kandidaten notiert, kein 0.10.0-Delta.

Voraussetzungen belegt: CI_SHA c6b0ade9... mit 8 von 8 final=ja, threats_open 0 (secure-phase 11.12.), Status sauber, HEAD 0 hinter origin/main, ueber dem Branch nur Planung plus Datums-Commit.

## Fast-Forward und CI auf main (Task 2)

Nach FREIGABE merge-main: PR #83 ready, PRUEFUNG (36 Commits, fremd=0, trailer=0, closes=0 mit Positivkontrolle), Push auf plan/release-0100 und main (beides Fast-Forward). PR MERGED um 04:33:58Z mit mergeCommit fd75afa2. ci.yml auf main 5 von 5 gruen. Der security.yml-Lauf auf main wurde von GitHubs Concurrency-Logik nach 1 bis 2 Sekunden abgebrochen ("higher priority waiting request", gleiches Muster wie am 09.12.), kein Testergebnis; derselbe Commit war im PR-Event-Lauf 48714193884 komplett gruen. Nach FREIGABE rerun-security lief Attempt 2 gruen: alle 8 CI-MAIN-Zeilen success.

## Tag und Release (Tasks 3 und 4)

Nach FREIGABE tag-v0.10.0: Datum auf main erneut gegen den Tag-Tag geprueft (gleich=ja), lightweight Tag auf fd75afa2 (gleiche Art wie v0.9.1, gemessen), PRUEFUNG vor dem Tag-Push (Bereich origin/main..v0.10.0 leer, tag_auf_main=ja), Push. release-Workflow 48721315841 gruen: buildx linux/amd64,linux/arm64, Manifest-Liste sha256:a951f1b1..., Image ghcr.io/street1983nk/mcp_connector:0.10.0, Asset mcp_connector-0.10.0.tar.gz (72251 Bytes). Release-Notiz per gh release edit gesetzt; Body enthaelt Excauboi und contacts_create.

## Offen fuer 39-11 und 39-12

Signatur ueber das HERUNTERGELADENE Asset und Store-Einreichung (je eigene Owner-Frage), danach Runbook-Nachweise und die Antwortentwuerfe (#61, #62, PR #54), die der Owner postet. Die lokalen Protokoll-Commits nach dem Push (fd75afa2..HEAD) reisen mit dem naechsten freigegebenen Push.

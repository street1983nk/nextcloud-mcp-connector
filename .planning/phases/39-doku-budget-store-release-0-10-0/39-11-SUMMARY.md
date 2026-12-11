---
phase: 39-doku-budget-store-release-0-10-0
plan: 11
subsystem: release
tags: [signature, store-submit, direct-mode, EXAPP-17]
requires:
  - 39-10-SUMMARY.md (Tag v0.10.0, Asset mcp_connector-0.10.0.tar.gz 72251 B)
provides:
  - Signatur ueber das heruntergeladene Asset, Verified OK, .sig (512 B) am GitHub-Release
  - Store-Submit via store-submit.yml (street1983nk/nextcloud-search, direct mode), HTTP 201
  - Store listet 0.10.0 (Seite und appapi_apps.json)
affects: [39-12]
tech-stack:
  added: []
  patterns: [Signatur immer ueber die heruntergeladenen Release-Bytes, nie ueber ein lokal gebautes Archiv]
key-files:
  created:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-11-store.txt
    - .planning/phases/39-doku-budget-store-release-0-10-0/39-11-SUMMARY.md
  modified:
    - .planning/phases/39-doku-budget-store-release-0-10-0/raw/39-freigaben.txt
decisions:
  - "Owner 2026-12-11 ('Ja go'): FREIGABE signatur antwort=signieren"
  - "Owner 2026-12-11 ('Go mit deiner Empfehlung'): FREIGABE submit antwort=workflow (Empfehlung war der Workflow-Weg wie 0.9.x)"
metrics:
  duration: ca. 30 min
  completed: 2026-12-11
---

# Phase 39 Plan 11: Signatur und Store-Submit Summary

0.10.0 ist im Nextcloud App Store: Signatur ueber die heruntergeladenen Release-Bytes (sha256 ef834647..., 72251 B gleich der ASSET-Zeile aus 39-10), openssl-Verify gegen das Zertifikat Verified OK, .sig am Release. Workflow-Eingaben von store-submit.yml vor dem Start aus der YAML gelesen (identisch zu 0.9.x, Token bleibt Secret APPSTORE_TOKEN), Lauf 48723113975 gruen, Store-Antwort HTTP 201. Nachpruefung: Store-Seite nennt 0.10.0, appapi_apps.json listet 0.10.0 (Katalog-Cache brauchte wie dokumentiert einige Minuten). Scratchpad-Geheimnisse (Asset, .sig, pub.pem, Base64) geloescht; kein Schluessel, keine Signatur, kein Token in Repo oder Protokoll.

## Offen fuer 39-12

Runbook-Nachweiszeilen, Nachtrag im Sicherheitsvertrag, Push der Protokoll-Commits nach FREIGABE push-runbook, Antworten zu #61, #62 und PR #54.

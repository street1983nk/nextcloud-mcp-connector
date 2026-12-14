---
phase: 40-pr-54-anhang-ersatz-review-und-merge
plan: 04
subsystem: files_update (Anhang-Ersatz aus PR #54)
tags: [live, exapp, nc34, nc35, security, T-40-22]
requires: [40-03b, 40-05 Task 1]
provides: [Live-Beleg T-40-22 auf NC 34 und NC 35 mit installierter ExApp-Kette, threats_open 0]
affects: [40-05 Task 2 (Merge-Checkpoint)]
key-files:
  created:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-04-live-nc34.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-04-live-nc35.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-04-live_roundtrip.py.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-04-mock_server.py.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-04-p40fn.sh.txt
  modified:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/40-SECURITY.md
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-freigaben.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-ablauf.txt
decisions:
  - "Kopf ist 14ab895d (refs/review/pr54/v3), nicht e774fae wie im Plantext; seit 40-03b gilt v3 nach 40-RULES B"
  - "ChatGPT-Host in der Kette als eigener Container mit Netzalias p40.oaiusercontent.com und Wegwerf-CA im ExApp-Container gemockt; der Rückbau ersetzt den Container"
  - "Bei Schalter aus kommt das ETag für Binärdateien per WebDAV, weil files_download dann wie v0.10.0 kein etag liefert (gegen den Code geprüft)"
metrics:
  completed: 2026-12-14
---

# Phase 40 Plan 04: Live-Rundlauf PR #54 auf NC 34 und NC 35 Summary

Live-Rundlauf von PR #54 am Kopf 14ab895d gegen Nextcloud 34.0.3 und danach 35.0.0, je über die installierte ExApp-Kette (OAuth, Caddy, HaRP, Container aus dem PR-Code) und im eigenen Prozess. Alle Fälle des Mindestumfangs von T-40-22 sind auf beiden Instanzen grün. T-40-22 ist geschlossen, `threats_open: 0`.

## Ergebnis

- 12 zugelassene Typen ersetzt (docx, xlsx, pptx, odt, ods, odp, odg, pdf, png, jpeg, gif, webp): SHA-256 gleich dem Anhang, Inhaltstyp bleibt, Version +1. Das gilt je Instanz für die Kette und für den In-Process-Weg.
- doc, xls und ppt werden vor dem Download abgelehnt. In diesen Fällen blieb die Datei unverändert: SHA-256, Versionszahl und ETag sind vorher und nachher gleich.
- Bei kein-ki an der Datei und am Ordner gibt es den Konflikt vor dem Download (0 Anfragen an den Mock). Wird der Tag während des Downloads gesetzt, gibt es den Konflikt vor dem PUT, und die Datei bleibt unverändert. Den Alias no-ai gibt es im Code nicht (exclusion.py kennt nur kein-ki).
- Mit Schalter aus (Schlüssel ungesetzt und auf off gesetzt) ist das Schema von files_update über die Kette byte-gleich zu v0.10.0 (914 Bytes, sha256 d1f6488332e2). Ein file wird nicht verarbeitet (0 Downloads), der Textweg funktioniert. Der Hinweis bei Nicht-Text lautet wörtlich wie in v0.10.0. files_download liefert dann wie in v0.10.0 kein etag.
- content und file zusammen: bei Schalter aus läuft der Textedit, file wird ignoriert. Bei Schalter an kommt die Ablehnung "Send content or file, not both" und die Datei bleibt unverändert.
- Ein veraltetes ETag (gemessener Abstand 2328 bis 2343 ms) und ein ETag-Wechsel während des Downloads führen je zu einem Konflikt. Im zweiten Fall trägt die Datei den Zwischenstand, nicht den Anhang.
- Falscher Typ (PDF-Bytes auf einer docx): abgelehnt, die Datei bleibt unverändert.
- Werkzeuge: 29 mit files_update, 28 mit files_update aus bzw. mit allen Schaltern aus. Mit Schalter an hat files_update den Parameter file und `_meta openai/fileParams`.
- PR-Integrationstest: je Instanz 10 von 10 grün.
- Rückbau: die ExApp steht auf beiden Instanzen auf 0.10.0, neu gebaut aus fd75afa2. Alle Schalter sind aus, der neue Schlüssel ist wieder entfernt. Rückweg-Image `0.10.0-vor40` liegt in der Registry. Worktree steht auf 14ab895d und ist sauber. Am Ende lief kein Container, Geheimnis-Scan 0 Treffer.

## Deviations from Plan

- **[Rule 3] Kopf 14ab895d statt e774fae:** Der Plantext nennt e774fae. Seit 40-03b gilt aber refs/review/pr54/v3, das steht so in der Ablaufzeile.
- **[Rule 2] Mindestumfang größer als der Plan:** Zusätzlich gemessen wurden
  - odp, odg, gif und webp
  - die Ablehnung von doc, xls und ppt
  - kein-ki am Ordner und kein-ki während des Downloads
  - der ETag-Wechsel zwischen Prüfung und PUT
  - alle Fälle auch über die installierte Kette, nicht nur In-Process
  - der Stand "ungesetzt" mit dem vollen Satz der Fälle für Schalter aus
- **[Rule 3] Mock-Host in der Kette:** Der Container der ExApp kann respx nicht nutzen. Deshalb gibt es einen eigenen Mock-Container und eine Wegwerf-CA im ExApp-Container, geführt als T-40-31.
- **[Rule 3] Bootstrap auf NC 34 über die Scratch-Kopie mit Daemon harp_docker_3708a:** Grund ist Falle 1, wie in 39-06. Der erste Versuch ohne exportiertes HP_SHARED_KEY lief wirkungslos und wurde beendet.
- **Harness-Korrekturen ohne Produktbefund:** Ursache jeweils gemessen, Details in raw/40-04-live-nc34.txt unter `HARNESS 1-4`.
  - ETag bei Schalter aus kommt per WebDAV.
  - Meldungen werden erst nach dem Vergleich gekürzt.
  - Im In-Process-Weg gibt es ein NcClients je Aufruf, wie in der Produktion.
  - Die Programmfassungen r1 bis r3 sind dokumentiert.
- **Plan-Verify-Muster:** Die Freigabe-Zeilen tragen nach `datum=` noch `quelle=Owner-Dialog`, wie im Auftrag verlangt. Das strenge `$`-Muster aus Task 1 trifft sie deshalb nicht.

## Befund für den Owner

- **test-hygiene (niedrig, kein Sicherheitsbefund):** In `tests/integration/test_files_roundtrip.py:324` legt der PR-Test eine docx an, die nicht in `_MADE` steht. Die Datei bleibt im Konto liegen, trotzdem meldet die Zeile `RUECKBAU ... rest=0`.
  - Gemessen auf NC 34 und NC 35; beide Reste habe ich als alice entfernt.
  - Vermutlich liegt derselbe Rest noch aus 40-05 auf der Instanz von compose.test.yml (nicht angefasst).
  - Ob das an den Beitragenden geht, entscheidet der Owner.

## Threat Flags

| Flag | File | Description |
|------|------|-------------|
| threat_flag: trust-change | Container nc_app_mcp_connector (Testinstanzen) | Wegwerf-CA im certifi-Bündel, nur während des Laufs; als T-40-31 geführt und geschlossen |

## Self-Check: PASSED

raw/40-04-live-nc34.txt, raw/40-04-live-nc35.txt und die drei Textkopien sind vorhanden. In beiden Protokollen stehen 12 `LIVE nc3x typ=`-Zeilen mit sha_gleich=ja, 5 Negativfälle mit unveraendert=ja und `DOCKER ende eigene=0`. ls-remote am Ende: Kopf 14ab895d, origin/main e00e56b0.

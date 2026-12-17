---
phase: 42-release-0-10-1
plan: 12
subsystem: Runbook-Schritt 8 für 0.10.1: fünf Nachweise mit Gegenprobe, zwei Runbook-Zeilen, Nachtrag des Sicherheitsvertrags und Push des Nachtrags
tags: [rel-02, release, nachweise, runbook, sicherheitsvertrag, push, owner-freigabe]
requires:
  - phase: 42-10 (Release v0.10.1 auf 37d32e6d, Asset 82774 Bytes, release-Workflow 50046679984 grün)
  - phase: 42-11 (Signatur Verified OK, Store-Einreichung HTTP 201 über Lauf 50053072160)
provides:
  - fünf gemessene Nachweise des Live-Stands von 0.10.1 (Katalog, Asset, Image-Index, Tagliste, Autor-Adresse) plus Detailseite und beide Store-Bilder
  - zwei neue Zeilen in der Tabelle "Proof of the live state" von docs/store-submission.md, jede Zahl gegen ein Rohprotokoll der Phase geprüft
  - 42-SECURITY.md mit den Registern 42-10 bis 42-13 (threats_total 46, threats_open 0)
  - öffentlicher Stand: origin/main und origin/plan/release-0101 auf 32f1b3c0, acht von acht CI-Jobs grün
affects: [42-13 (Antworten an die Melder und Aufräumen), Hauptsitzung (erneuter Lauf von /gsd:secure-phase 42, dann ROADMAP und STATE)]
tech-stack:
  added: []
  patterns:
    - "Der Katalog sortiert seine Releaseliste nach der Versionszeichenkette: releases[0] ist deshalb 0.9.2 und nicht die neueste Fassung. 'top' wird als jüngster Release nach dem Feld created gemessen, die Sortierung ausdrücklich als Sortierung und nicht als Messwert benannt"
    - "Eine Positivkontrolle, deren Kontrollwert ins eigene Protokoll geschrieben wird, ist beim nächsten Lauf stumm; das Prüfprogramm weist eine Kontrollzahl, die schon im Suchbestand steht, jetzt mit eigenem Abbruchcode zurück"
    - "Ein Suchmuster für Geheimnisse wird nicht enger gefasst, nur weil es die eigene Beschreibung der Positivkontrolle trifft: Selbsttreffer werden als solche benannt und die Gegenmessung mit dem engeren Muster daneben gestellt"
    - "Zahlen aus einer früheren Messung werden nicht weitergetragen, wenn eine spätere denselben Stand genauer misst (10238 statt 10232 für den ausgelieferten Baum)"
    - "Jede im Sicherheitsvertrag zitierte Belegzeile wird per grep -F gegen Datei und Zeilennummer geprüft, mit Positivkontrolle auf ein erfundenes Zitat"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-12-nachweise.txt
  modified:
    - docs/store-submission.md
    - .planning/phases/42-release-0-10-1/42-SECURITY.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
key-decisions:
  - "Der Owner hat den Push des Nachtrags einzeln freigegeben, wörtlich mit Ja; der Unterschied zum Optionswort steht unverändert im Freigabeprotokoll, wie bei merge-main, tag, signatur und submit"
  - "Der allgemeine Owner-Satz, die offenen Connector-Punkte abzuschließen, wurde ausdrücklich nicht als Freigabe gewertet; die Vorlage ging mit gemessenen Voraussetzungen an den Owner"
  - "Das Erfolgskriterium 'Katalog zeigt 0.10.1' ist erfüllt und braucht keine OFFEN-Zeile: 0.10.1 ist der jüngste Release im Katalog, die Position 18 von 35 ist die Zeichenkettensortierung des Stores"
  - "Der erneute Lauf von /gsd:secure-phase 42 bleibt bei der Hauptsitzung; der Ausführer hat ihn nicht gestartet und das im Vertrag festgehalten"
requirements-completed: [REL-02]
duration: ca. 2 h, davon rund 25 Minuten Gates und 10 Minuten CI, über einen blockierenden Owner-Checkpoint
completed: 2026-12-17
---

# Phase 42 Plan 12: Fünf Nachweise für 0.10.1, Runbook-Zeilen und der gepushte Nachtrag

**0.10.1 ist im Store belegt wie 0.10.0: alle fünf Nachweise aus Runbook-Schritt 8 sind in dieser Sitzung neu gemessen, jede Zahl der zwei neuen Runbook-Zeilen steht in einem Rohprotokoll der Phase, der Sicherheitsvertrag trägt jetzt auch die Register 42-10 bis 42-13, und der Nachtrag liegt nach eigener Owner-Freigabe öffentlich auf main mit acht von acht grünen CI-Jobs.**

## Ablauf

1. Eingangs-Gate nach 42-RULES A: Branch main, nichts hinter origin/main, Arbeitsbaum sauber, die Verträge 40, 41 und 42 je mit der Frontmatter-Zeile `threats_open: 0`; Positivkontrolle gegen eine Scratch-Kopie mit `threats_open: 1` meldet Exit 1.
2. Die fünf Nachweise gemessen (vier curl-Abrufe, Store-Seite, `git show` auf den Tag), je mit eigener Positivkontrolle gegen eine erfundene Id, ein erfundenes Asset, einen erfundenen Tag, eine erfundene Adresse oder eine erfundene Fassung.
3. Zwei Zeilen in die Tabelle "Proof of the live state" eingefügt, englisch und reines ASCII, und per Programm gegengeprüft, dass jedes Zahl-Token in `raw/42-*.txt` steht.
4. 42-SECURITY.md um vierzehn Registereinträge, eine Audit-Trail-Zeile und den Abschnitt "Nachtrag 42-12" ergänzt.
5. Gates nach 42-RULES C, alle sieben grün, dann Commit 39b372ee.
6. Owner-Checkpoint `push-nachtrag` mit gemessenen Voraussetzungen vorgelegt, Antwort "Ja" eingetragen, verbindliche `PRUEFUNG`-Zeile gemessen, Commit 32f1b3c0, Fast-Forward-Push beider Refs, CI nacheinander beobachtet.

## Ergebnisse in Zahlen

| Nachweis | Messwert |
|----------|----------|
| Katalog | `appapi_apps.json`, Last-Modified Thu, 17 Dec 2026 12:45:02 GMT; 0.10.1 jüngster von 35 Releases, created 2026-12-17T12:29:52.350232Z, Spanne `>=32.0.0 <36.0.0`, Download unser GitHub-Asset |
| Asset | 302 dann 200, 82774 Bytes; `.sig` 302 dann 200, 512 Bytes |
| Image | OCI-Index `sha256:253b0643...`, linux/amd64 `sha256:575ed923b943a645`, linux/arm64 `sha256:44618090bd63715e`, zwei Attestation-Einträge |
| Tags | 37 Tags, 0.10.1 genau einmal |
| Autor | Katalog und `appinfo/info.xml` am Tag je `admin@infranode.dev`, gleich |
| Detailseite | 200, nennt 0.10.1 zwölfmal, 0.10.0 keinmal |
| Store-Bilder | `connections-0101.png` 853509 Bytes und `connections-page-v2.png` 41825 Bytes, beide 200 |
| Zahlen-Gegenprobe | `ZAHLEN gesamt=86 gefunden=86`, streng gegen 16 Protokolldateien ebenfalls 86 von 86 |
| Zitate des Vertrags | 31 geprüft, 0 Fehler, davon 27 auch gegen die Zeilennummer |
| Gates | sieben von sieben Exit 0: 10238 passed, 35 skipped; Budget 28/19571 und 35/26394 bei Decke 30000; pyright 0/0/0; Gesamtlauf 10238/35 gegen 10273 gesammelt |
| Push und CI | main und plan/release-0101 je 37d32e6d..32f1b3c0 Fast-Forward; acht von acht Jobs success, 0 cancelled, 0 Wiederholungen |

## Abweichungen vom Plan

- **Keine OFFEN-Zeile zum Katalog.** Der Plan sah sie für den Fall vor, dass der Katalog noch auf 0.10.0 steht. Er stand bereits auf 0.10.1, deshalb entfällt sie. Stattdessen ist die Sortierung des Katalogs erklärt, weil `releases[0]` auf 0.9.2 zeigt.
- **Eine Zahl gegen 42-06 korrigiert.** Die Runbook-Zeile nennt für den ausgelieferten Baum 10238 bestandene Tests statt der 10232 aus 42-06; 10238 ist die Zahl des Tag-Stands aus 42-10 und zugleich die eigene Messung dieses Plans auf demselben Code.
- **BEFUND 42-12-01, eigene Messmethode, selbst gefunden und behoben.** Die erste Positivkontrolle der Zahlenprüfung lief mit einer Zahl, die danach im Protokoll stand; beim Wiederholungslauf war sie Teil des eigenen Suchbestands und die Kontrolle meldete nichts mehr. Das Programm prüft jetzt zuerst die Tauglichkeit der Kontrollzahl und bricht mit Exit 3 ab, wenn sie schon im Bestand steht.

## Geheimnisse

Das anonyme ghcr-Pull-Token lag nur in einer Shell-Variablen und steht in keiner Datei. Der Scan über den Phasenordner mit unverändert breitem Muster meldet acht Zeilen: sechs Talk-Gesprächskennungen der Wegwerf-Instanz NC34 aus 42-07, die Beschreibung der Positivkontrolle von 42-11 in raw/42-ablauf.txt:86 und die eigene SCAN-Zeile dieses Plans. Beide Selbsttreffer sind als solche benannt, das Muster wurde nicht enger gefasst; die Gegenmessung mit dem engeren Muster, mit der echten Schlüsselkopfzeile und mit Base64-Blöcken ab 120 Zeichen findet je 0 Zeilen, drei Positivkontrollen in Scratch-Kopien melden je einen Treffer. Der Scratchpad ist von 155 auf 140 Dateien aufgeräumt, keine Tokendatei angelegt.

## Threat Model

| Threat ID | Status | Beleg |
|-----------|--------|-------|
| T-42-12-01 (Runbook behauptet ungemessene Zahl) | CLOSED | `ZAHLEN gesamt=86 gefunden=86`, streng und mit tauglicher Positivkontrolle |
| T-42-12-02 (ghcr-Token im Protokoll) | CLOSED | `SCAN 42-12` und `SCAN-NACHLAUF 42-12` mit benannten Selbsttreffern und Gegenmessung |
| T-42-12-03 (fremder Autor im Nachtrag) | CLOSED | `PRUEFUNG vor=push-nachtrag` zweimal gemessen, 10 Commits, eine Identität, 0 Trailer, 0 Schließwörter; Push nur nach `FREIGABE push-nachtrag` |

## Offen für die Hauptsitzung

- Erneuter Lauf von `/gsd:secure-phase 42` (State A) auf dem Nachtrag, bevor ROADMAP und STATE die Phase abhaken. Der Ausführer hat ihn nicht gestartet.
- `42-12-SUMMARY.md` und die Protokollzeilen zu Push und CI liegen in einem lokalen Abschluss-Commit über origin/main, wie in 42-10 und 42-11.
- Die vier Einträge des Registers 42-13 bleiben offen (`threats_offen_bis_42_13: 4`) und schließen mit den Antworten an die Melder.
- Weiter offen und bewusst so: der LOW-Befund B-42-09-02, Behebung in 0.10.2.

## Self-Check: PASSED

- Dateien geprüft: docs/store-submission.md, 42-SECURITY.md, raw/42-12-nachweise.txt, raw/42-ablauf.txt, raw/42-freigaben.txt, 42-12-SUMMARY.md; alle sechs vorhanden. Positivkontrolle auf eine erfundene Datei meldet "fehlend".
- Commits geprüft: 39b372ee und 32f1b3c0 im Verlauf gefunden. Positivkontrolle auf einen erfundenen Hash meldet "fehlend".
- Refs geprüft: `git ls-remote --heads origin` gibt für main und plan/release-0101 je 32f1b3c0. Positivkontrolle auf einen erfundenen Zweig gibt 0 Zeilen.
- Zitate geprüft: 31 Belegzeilen des Sicherheitsnachtrags per `grep -nF` in der genannten Datei, 27 davon auch auf der genannten Zeile; 0 Fehler.

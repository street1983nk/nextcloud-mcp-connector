---
phase: 40
slug: pr-54-anhang-ersatz-review-und-merge
status: verified
threats_open: 0
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-12-14
audited_head: 14ab895d6cc169a706ceaaeaca45a341c1bbba8b
merged_as: d8fc506dddb8f4fae767dc8ce4521f67e7a8c348
---

# Phase 40: Security

Phase 40 prüft PR #54 von Excauboi (`files_update` ersetzt eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang) vor dem Merge nach main. Geprüft ist der Kopf 14ab895d, ein Commit auf e774faec: 40-01 bis 40-03 liefen auf e774fae, die Gegenprüfung 40-03b lief auf 14ab895d und schloss die beiden Befunde aus 40-03. Der Delta-Commit ändert unter `src/` nur `tools/attachment_type.py`, das allein `tools/files.py:48` importiert (raw/40-05-kandidat.txt, Zeile `UEBERTRAG`); die Belege aus 40-01 und 40-02 zu Schema, Schaltern, Audit und Registrierung gelten deshalb am neuen Kopf weiter.

Offen ist kein Threat. T-40-22 war bis zum 14.12.2026 offen, weil Plan 40-04 nie gelaufen war. 40-04 lief am 14.12.2026 auf 14ab895d mit Owner-Freigabe (raw/40-freigaben.txt `FREIGABE live-nc34` und `FREIGABE live-nc35`) gegen NC 34.0.3 und NC 35.0.0, je über die installierte ExApp-Kette und im eigenen Prozess (raw/40-04-live-nc34.txt, raw/40-04-live-nc35.txt). Damit ist T-40-22 geschlossen. T-40-18 und T-40-19 sind mit diesem Lauf angefallen und mit Belegen geschlossen.

## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| Fremder Code zu lokalem Rechner | Tests und Gates des PR laufen lokal (40-01, 40-03b) |
| ChatGPT-Dateihost zu Connector | Anhang-Bytes aus dem Netz erreichen die Typprüfung und den PUT |
| Connector zu Nextcloud | Schreiben mit If-Match nur nach Typ-, ETag- und Ausschlussprüfung |
| Claude zu GitHub (Merge) | einzige erlaubte Schreibaktion der Phase, nur mit Owner-Zeile |

## Threat Register

### Register aus 40-01 bis 40-03 (zur Planzeit verfasst)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-01 | Elevation of Privilege | Ausführung der Tests des PR | mitigate | CLOSED | raw/40-01-review.txt `PRUEFPUNKT tests-netz ergebnis=ok`; raw/40-01-eingang.txt `UVSYNC lock_unveraendert=ja` |
| T-40-02 | Tampering | Branch des Beitragenden | mitigate | CLOSED | raw/40-01-eingang.txt `branch=keiner`; raw/40-03b-gegenpruefung-14ab895.txt `nichts gepusht, kein Kommentar, kein Merge` |
| T-40-03 | Spoofing | Kopf ändert sich während der Phase | mitigate | CLOSED | raw/40-ablauf.txt `PLAN 40-03b start kopf=14ab895d6cc169a706ceaaeaca45a341c1bbba8b eltern=e774faec`; raw/40-ablauf.txt `PLAN 40-05 start kopf=14ab895d6cc169a706ceaaeaca45a341c1bbba8b`; Ref v3 mit Positivkontrolle in raw/40-05-kandidat.txt `Positivkontrolle rev-parse=14ab895d6cc169a706ceaaeaca45a341c1bbba8b` |
| T-40-04 | Repudiation | Commit-Text mit Claude-Trailern oder Schließwörtern | mitigate | CLOSED | raw/40-01-eingang.txt `HERKUNFT trailer=0 closes_woerter=0 claude_zeilen=0`; beide Commits am neuen Kopf: raw/40-05-kandidat.txt `commits=2` und `trailer=0 closes_woerter=0` |
| T-40-05 | Tampering | Klassifikation, Audit-Allowlist, Compose, Lock | mitigate | CLOSED | raw/40-01-eingang.txt `UNVERAENDERT pflichtdateien=ja`; Delta auf 14ab895d: raw/40-03b-gegenpruefung-14ab895.txt `ausserhalb_umfang=0` und raw/40-05-kandidat.txt `anzahl_src=1` |
| T-40-06 | Tampering | Werkzeugoberfläche mit Schalter aus | mitigate | CLOSED | raw/40-02-schema.txt `SCHEMA gesamt stand=S0 referenz=S0 bytes=20286 werkzeuge=28 gleich=ja`; Übertrag raw/40-05-kandidat.txt `Schema-, Schalter-, Audit- und Registrierungsdateien im Delta=0` |
| T-40-07 | Tampering | Laufzeitverhalten mit Schalter aus | mitigate | CLOSED | raw/40-02-verhalten.txt `AUS-WIRKUNG anzahl=8 ungemessen=0`; am neuen Kopf raw/40-03b-gegenpruefung-14ab895.txt `EXTRA 4 ergebnis=ablehnung anfragen_nc=0` |
| T-40-08 | Information Disclosure | Parameter `file` im Audit-Log | mitigate | CLOSED | raw/40-02-schema.txt `AUDIT files_update parameter=keine file_im_log=nein`; Gesamtsuite am neuen Kopf raw/40-ablauf.txt `pytest=0 (9899 passed, 35 skipped)` |
| T-40-09 | Denial of Service | Budget und Decke | mitigate | CLOSED | raw/40-02-schema.txt `DECKE stand=S6 werkzeuge=35 max=files_update:1386 ueber_1400=0`; am neuen Kopf raw/40-03b-gegenpruefung-14ab895.txt `tool_budget=0 (26372 von 30000 Bytes, 35 Tools` |
| T-40-10 | Denial of Service | ZIP-Grenzen vor `zipfile` | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `SPEICHER kopf=14ab895d mess_bombe_2gib_dekl_64mib_minus_4096 peak_kib=6238` und `befund_2=geschlossen` |
| T-40-11 | Denial of Service | Hauptteil-Inflation | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `GRENZWERT MAX_MAIN_PART=64MiB` und `SPEICHER kopf=14ab895d pos_docx_64mib_minus_4096 peak_kib=3313` |
| T-40-12 | Information Disclosure | XML (DTD, Entities) | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `EVIL i_billion_laughs_utf8 erwartet=ablehnung ergebnis=ablehnung put=0`, `EVIL j_billion_laughs_utf16 erwartet=ablehnung ergebnis=ablehnung put=0`, `EVIL k_externe_entity erwartet=ablehnung ergebnis=ablehnung put=0`, `EVIL l_odt_manifest_doctype erwartet=ablehnung ergebnis=ablehnung put=0` |
| T-40-13 | Tampering | Typverwechslung | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `EVIL m_polyglot_pdf_docx erwartet=ablehnung ergebnis=ablehnung put=0`, `EVIL p_docm_als_docx erwartet=ablehnung ergebnis=ablehnung put=0`, `EVIL s_ct_doppelt_erst_richtig erwartet=ablehnung ergebnis=ablehnung put=0`; Kontrollen `kontrollen=30/30 angenommen` |
| T-40-14 | Tampering | Schreiben trotz Ablehnung | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `abgelehnt=85 put=0 nc_schreibend=0` |
| T-40-15 | Spoofing | Download-URL auf fremdem Host (SSRF) | mitigate | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `EXTRA 3 ergebnis=ablehnung anfragen_nc=0 nc_schreibend=0 download=nein` |
| T-40-16 | Tampering | PDF und Bilder nur am Dateianfang geprüft | accept | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `grenze=pdf-nur-dateianfang` und `grenze=png-nur-dateianfang`; Bytes werden nur gespeichert, nicht interpretiert; im PR offen benannt |
| T-40-17 | Denial of Service | Prüflauf auf dem eigenen Rechner | mitigate | CLOSED | raw/40-ablauf.txt `PLATTE frei_gib=65 ergebnis=ok` |
| T-40-28 | Tampering | Merge trotz Review-Befund | mitigate | CLOSED | raw/40-01-review.txt `REVIEW ergebnis blockierend=0 befunde=9 lesebefunde_behoben=4/4`; keine Zeile `antwort=blockiert-merge` (grep 0), daher kein T-40-28-R<nn> |

### Register aus 40-04 (Live-Rundlauf, ausgeführt am 14.12.2026 auf 14ab895d)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-18 | Elevation of Privilege | ExApp aus fremdem Code auf der Testinstanz | mitigate | CLOSED | Angefallen in 40-04 (ExApp aus 14ab895d auf beiden Testinstanzen installiert). Nur Testinstanzen ohne echte Daten, Konto alice ohne Admin (Programm prüft `user != "admin"`, raw/40-04-live_roundtrip.py.txt). Rückbau aus dem Tag-Code: raw/40-04-live-nc34.txt `EXAPP ende version=0.10.0 code=fd75afa2 image_id=sha256:018ba395...` und raw/40-04-live-nc35.txt `EXAPP ende version=0.10.0 code=fd75afa2 image_id=sha256:5ffdc7a3...`, je mit `config.py ohne files_update_attachment (grep 0), tools/attachment_type.py fehlt` |
| T-40-19 | Tampering | Release-Tag `:0.10.0` in der lokalen Registry | mitigate | CLOSED | Angefallen in 40-04 (Bootstrap überschreibt `:0.10.0`). Vor dem ersten Bau gesichert: raw/40-04-live-nc34.txt `RUECKWEG image=127.0.0.1:5000/mcp_connector:0.10.0-vor40 image_id=sha256:07fc7fae... gepusht=ja`; danach `:0.10.0` je Instanz aus fd75afa2 neu gebaut (`WORKTREE rueckbau code=fd75afa2...`, `EXAPP ende ...`). Bau nicht bit-reproduzierbar (neue image_id), Code-Stand gleich Tag v0.10.0 |
| T-40-20 | Denial of Service | Parallelsitzung und RAM | mitigate | CLOSED | raw/40-05-live-nc34.txt `GATE docker vor_start laufende_container=0 ram_frei_gib=5.3` und `DOCKER ende`; 40-04: raw/40-04-live-nc34.txt `DOCKER fremd=0 laufend=0`, `RAM frei_kib=5418208 ... ergebnis=ok`, `DOCKER ende eigene=0`; raw/40-04-live-nc35.txt `RAM frei_kib=3150988 ... ergebnis=rot`, nach drop_caches `RAM frei_kib=5346076 ... ergebnis=ok`, `DOCKER ende eigene=0`; Instanzen nie gleichzeitig (`VORHER NC34 vollstaendig beendet`) |
| T-40-21 | Information Disclosure | Protokolle | mitigate | CLOSED | raw/40-05-live-nc34.txt `Env-Datei nur im Scratch, nie im Repo, nie im Protokoll`; Geheimnisprüfung über die drei neuen raw-Dateien gegen beide Werte der Env-Datei: 0 Treffer, Positivkontrolle gemeldet; 40-04: raw/40-04-live-nc34.txt und raw/40-04-live-nc35.txt `SCAN gesamt treffer=0` (67 Muster, Positivkontrolle treffer=1), `TOKENDATEIEN geloescht=ja` |
| T-40-22 | Tampering | Ersetzen ohne gültiges ETag, falscher Typ, kein-ki, Schalter aus, kombiniert | mitigate | CLOSED | Live auf NC 34.0.3 und NC 35.0.0, installierte Kette und In-Process, je SHA-256, Versionszahl und ETag direkt per WebDAV geprüft; ChatGPT-Host nur gemockt (Container mit Alias p40.oaiusercontent.com bzw. respx), Abschnitt "Beleg T-40-22" unten. Je Instanz `ABWEICHUNGEN ... anzahl=0` in allen Ständen |
| T-40-23 | Tampering | Aufräumen löscht fremde Daten | mitigate | CLOSED | raw/40-05-live-nc34.txt `RUECKBAU modul=files_roundtrip pfade=10 geloescht=8 papierkorb=8 rest=0` (der Test löscht nur seine eigenen Pfade aus `_MADE`). Berichtigung aus 40-04: die Zeile `rest=0` des PR-Tests stimmt nicht, die docx aus test_files_roundtrip.py:324 bleibt liegen (raw/40-04-live-nc34.txt `BEFUND test-hygiene`); das ist ein Rest, kein Löschen fremder Daten. 40-04: DELETE nur auf eigene `/p40-`-Ordner (`CLEANUP ordner=/p40-... geloescht=ja papierkorb=1 rest=0`), kein-ki nur entfernt, wo selbst angelegt (nc35 `CLEANUP tag=angelegt entfernt=ja`, nc34 `CLEANUP tag=vorhanden entfernt=nicht-noetig zuordnungen_entfernt=3`); Ausnahme mit Beleg: die vom PR-Test dieses Laufs liegen gelassene docx je Instanz als alice entfernt (`rest=0`) |

### Register aus 40-05 (Merge, zählt erst nach dem Merge)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-24 | Elevation of Privilege | Merge ohne Owner-Freigabe | mitigate | closed | `FREIGABE merge antwort=option-b` vom 14.12. in raw/40-freigaben.txt; Merge erst danach (raw/40-05-merge.txt) |
| T-40-25 | Spoofing | Kopf ändert sich kurz vor dem Merge | mitigate | closed | Merge lief mit `--match-head-commit 14ab895d...` und wurde angenommen (raw/40-05-merge.txt, squash d8fc506d) |
| T-40-26 | Repudiation | Urheberschaft auf main | mitigate | closed | Squash d8fc506d: Autor Excauboi, Committer GitHub, Trailer- und Schließwort-grep je 0 (raw/40-05-merge.txt NACHKONTROLLE) |
| T-40-27 | Tampering | main weicht vom geprüften Stand ab | mitigate | closed | origin/main-Baum nach dem Merge = e89c7ffd (identisch zum Kandidaten); main-CI, Security scans und Scorecard grün am 14.12. (raw/40-05-merge.txt) |

### Neue Einträge der Phase (ab T-40-29)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-29 | Tampering | Befund 1 aus 40-03: lokaler ZIP-Kopf ungeprüft (`t_lokale_groesse` angenommen mit PUT) | mitigate (Nachbesserung beim Beitragenden) | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `befund_1=geschlossen (4/4 abgelehnt mit erwartetem Grund)`; Freigabe raw/40-freigaben.txt `FREIGABE befund-1-zip-kopf antwort=nachbessern-beim-beitragenden` |
| T-40-30 | Denial of Service | Befund 2 aus 40-03: Speicherspitze rund 2 x 64 MiB beim Entpacken des Hauptteils | mitigate (Nachbesserung beim Beitragenden) | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `befund_2=geschlossen (max_peak_kib=11525 a_ct_bombe_1gib, kein BEFUND speicher)` und `SPEICHER kopf=e774fae mess_bombe_2gib_dekl_64mib_minus_4096 peak_kib=133153` als Vorher-Wert; Freigabe raw/40-freigaben.txt `FREIGABE befund-2-speicher antwort=mit-nachbessern` |

| T-40-31 | Tampering | Prüfmittel 40-04: Wegwerf-CA im Vertrauensbündel des ExApp-Containers und Mock-Container mit dem Alias p40.oaiusercontent.com im Testnetz | mitigate | CLOSED | Nur im Container der PR-Registrierung angehängt (raw/40-04-live-nc34.txt und raw/40-04-live-nc35.txt `MOCK ca_im_exapp_container ... p40_ca_im_buendel=1`), private Schlüssel nur im Scratch und danach gelöscht (`TOKENDATEIEN geloescht=ja`), Mock-Container je `docker rm -f` entfernt (`MOCK entfernt`), Rückbau-Container ohne die CA (`EXAPP ende ... p40_ca_im_buendel=0`). Der Alias ist eine erfundene Unterdomain, ein Fehlgriff hätte keinen echten Host erreicht (`TLSCHECK fremdhost=ConnectError`) |

`threats_open` zählt alle Einträge T-40-01 bis T-40-31: offen ist keiner. T-40-22 ist mit 40-04 geschlossen; T-40-18 und T-40-19 sind mit dem ExApp-Bau aus PR-Code in 40-04 angefallen und mit Rückweg und Rückbau geschlossen. T-40-24 bis T-40-27 sind nach dem Merge vom 14.12. mit den Belegen aus raw/40-05-merge.txt geschlossen.

## Beleg T-40-22 (40-04, Kopf 14ab895d)

Je Fall Erwartung vor dem Lauf (`ERWARTUNG`-Zeilen), Ergebnis aus `KETTE`- (installierte ExApp) und `LIVE`-Zeilen (In-Process). "unverändert" heißt SHA-256, Versionszahl und ETag vorher gleich nachher, per WebDAV als alice gelesen.

| Fall | Erwartung | NC 34.0.3 Kette / In-Process | NC 35.0.0 Kette / In-Process |
|------|-----------|------------------------------|------------------------------|
| docx-Ersatz über die volle Kette | ersetzt, SHA gleich Anhang, Inhaltstyp bleibt, Version +1 | `typ=docx ersetzt=ja sha_gleich=ja typ_gleich=ja versionen=1->2` / gleich | gleich / gleich |
| übrige Typen xlsx, pptx, odt, ods, odp, odg, pdf, png, jpg, gif, webp | je ersetzt | 11 von 11 / 11 von 11 | 11 von 11 / 11 von 11 |
| doc, xls, ppt | Ablehnung vor dem Download | `typ-doc/xls/ppt-abgelehnt ... unveraendert=ja download_anfragen=0` / gleich | gleich / gleich |
| kein-ki an der Datei | Konflikt vor dem Download | `fall=kein-ki ergebnis=konflikt unveraendert=ja vor=download download_anfragen=0` / gleich | gleich / gleich |
| kein-ki am Ordner | Konflikt vor dem Download | `fall=kein-ki-ordner ... download_anfragen=0` / gleich | gleich / gleich |
| kein-ki während des Downloads (vor dem PUT) | Konflikt, unverändert | `fall=kein-ki-vor-put ergebnis=konflikt unveraendert=ja etag_gleich=ja download_anfragen=1` / gleich | gleich / gleich |
| Alias no-ai | nicht aktiv | `src/mcp_connector/nextcloud/exclusion.py` kennt nur `kein-ki` ("no configurable tag name"); nicht messbar, kein Fall | wie NC 34 |
| Schalter aus (Schlüssel ungesetzt und off) | Schema byte-gleich v0.10.0, file nicht verarbeitet, Textweg geht | `SCHEMA ... bytes=914 sha256=d1f6488332e2 gleich_v0100_S1=ja` (ungesetzt und aus), `fall=schalter-aus ergebnis=ablehnung unveraendert=ja download_anfragen=0`, `fall=text-weg-aus ergebnis=ersetzt sha_gleich=ja`, `fall=nichttext-schalter-aus ... hinweis_wie_v0100=ja`, `download-etag-aus offset0_etag=nein` / In-Process `schalter-aus ... download_anfragen=0` | gleich / gleich |
| kombiniert content + file, Schalter aus | Textedit, file ignoriert | `fall=kombiniert-schalter-aus ergebnis=ersetzt text_sha_gleich=ja file_ignoriert=ja download_anfragen=0` | gleich |
| kombiniert content + file, Schalter an | Ablehnung, unverändert | `fall=kombiniert ergebnis=ablehnung unveraendert=ja download_anfragen=0` (registriertes Werkzeug) / gleich | gleich / gleich |
| veraltetes ETag (Abstand ≥ 2 s) | Konflikt, unverändert | `fall=etag-alt ergebnis=konflikt unveraendert=ja abstand_ms=2332` / `abstand_ms=2331` | `abstand_ms=2328` / `abstand_ms=2343` |
| ETag-Wechsel zwischen Prüfung und PUT | Konflikt, Datei trägt den Zwischenstand | `fall=etag-wechsel ergebnis=konflikt unveraendert=ja zwischen_put=204 download_anfragen=1` / gleich | gleich / gleich |
| falscher Typ (PDF-Bytes auf docx) | Ablehnung, unverändert | `fall=falscher-typ ergebnis=ablehnung unveraendert=ja download_anfragen=1` / gleich | gleich / gleich |
| Schalterfolge der Kette | 29 mit files_update, 28 ohne | `attachment=an werkzeuge=29 file=ja`, `attachment=an-ohne-files-update files_update=nein werkzeuge=28`, `alle=aus werkzeuge=28` | gleich |
| ChatGPT-Host gemockt | kein Abruf bei OpenAI | Mock-Container `GET=31` (30 Anhänge + 1 TLS-Prüfung), respx im Prozess | Mock `GET=16` |
| PR-Integrationstest | grün | `PR-INTEGRATION nc34 passed=10 failed=0` | `PR-INTEGRATION nc35 passed=10 failed=0` |

Nach jedem Umschalten App aus und ein, Container-Neustart belegt (`NEUSTART ... container_neu_gestartet=ja`), danach Schema über die Kette abgefragt (Fallgrube 8).

## Prüfung des Codes (ASVS L1, Eingabegrenze ChatGPT-Anhang)

Statische Belege aus raw/40-01-review.txt am Kopf e774fae; die Zeilennummern in `attachment_type.py` haben sich mit 14ab895d verschoben, das Verhalten ist dort durch 40-03b gemessen.

| Punkt | Ergebnis | Beleg |
|-------|----------|-------|
| Hostprüfung vor jeder Anfrage | ok | raw/40-01-review.txt `PRUEFPUNKT host-vor-anfrage ergebnis=ok`; 40-03b `EXTRA 3 ergebnis=ablehnung anfragen_nc=0` |
| Größenbegrenzung 512 MiB | ok | raw/40-01-review.txt `PRUEFPUNKT groesse ergebnis=ok`; 40-03b `GRENZE max_attachment_bytes=536870912`, `EXTRA 1 ergebnis=ablehnung`, `EXTRA 2 ergebnis=ablehnung` |
| ZIP-Grenzen vor `zipfile`, Lage aller Einträge | ok | raw/40-01-review.txt `PRUEFPUNKT zip-grenzen-vor-zipfile ergebnis=ok`; 40-03b `befund_1=geschlossen` |
| XML-Grenzen (expat ohne DTD und Entities) | ok | raw/40-01-review.txt `PRUEFPUNKT xml-expat-ohne-dtd ergebnis=ok`; T-40-12 |
| Hauptteil-Inflation mit Deckel 64 MiB, Blöcke 1 MiB | ok | raw/40-01-review.txt `LESEBEFUND 4 status=behoben`; 40-03b `GRENZWERT MAX_MAIN_PART=64MiB`, T-40-30 |
| Doppelte Namen | ok | raw/40-01-review.txt `LESEBEFUND 3 status=behoben`; 40-03b `EVIL s_document_gross_klein erwartet=ablehnung ergebnis=ablehnung put=0` |
| Schreibbedingung If-Match und zweite Prüfung mit frischem Guard | ok | raw/40-01-review.txt `PRUEFPUNKT schreibbedingung ergebnis=ok`; 40-03b `EXTRA 6 ergebnis=ablehnung`, `EXTRA 7 ergebnis=ablehnung` |
| Audit ohne Parameter | ok | raw/40-01-review.txt `PRUEFPUNKT audit ergebnis=ok`; T-40-08 |
| Schalterlogik aus gleich v0.10.0 | ok | raw/40-01-review.txt `PRUEFPUNKT schalterkette ergebnis=ok`; T-40-06, T-40-07 |
| Fehlermeldungen ohne interne Pfade außer dem Zielpfad | ok | 40-03b Meldungen der EXTRA-Zeilen nennen nur den Zielpfad (`The file '/Docs/a.docx' changed`) oder keinen Pfad |

Geerbte Grenze: der Anhang-Pfad erbt die Sekunden-ETag-Grenze des Textpfads (raw/40-01-review.txt `BEFUND R-02 schwere=niedrig`). Sie ist kein offener Threat dieser Phase, sondern ETAG-01 in Phase 41.

## Audit Trail

| Datum | Ereignis | Ergebnis |
|-------|----------|----------|
| 2026-12-12 | 40-01 bis 40-03 auf e774fae | Review blockierend=0; zwei Befunde aus der Gegenprüfung an den Beitragenden |
| 2026-12-14 | 40-03b auf 14ab895d | 85 von 85 feindlich abgelehnt, 30 von 30 Kontrollen, beide Befunde geschlossen |
| 2026-12-14 | 40-05 Task 1 | Kandidat e89c7ffd konfliktfrei; Rundlauf-Test 10/10 auf NC 34; Vertrag mit threats_open: 1 (T-40-22) |
| 2026-12-14 | 40-04 auf 14ab895d, NC 34.0.3 und NC 35.0.0, installierte Kette und In-Process | alle Fälle des Mindestumfangs belegt, ABWEICHUNGEN 0 je Stand; T-40-22, T-40-18, T-40-19 geschlossen, T-40-31 neu und geschlossen; threats_open: 0; Befund test-hygiene (PR-Test lässt eine docx liegen) an den Owner |

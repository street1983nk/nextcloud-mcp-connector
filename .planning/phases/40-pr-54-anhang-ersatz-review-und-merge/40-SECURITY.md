---
phase: 40
slug: pr-54-anhang-ersatz-review-und-merge
status: open
threats_open: 1
asvs_level: 1
block_on: high
register_authored_at_plan_time: true
created: 2026-12-14
audited_head: 14ab895d6cc169a706ceaaeaca45a341c1bbba8b
---

# Phase 40: Security

Phase 40 prüft PR #54 von Excauboi (`files_update` ersetzt eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang) vor dem Merge nach main. Geprüft ist der Kopf 14ab895d, ein Commit auf e774faec: 40-01 bis 40-03 liefen auf e774fae, die Gegenprüfung 40-03b lief auf 14ab895d und schloss die beiden Befunde aus 40-03. Der Delta-Commit ändert unter `src/` nur `tools/attachment_type.py`, das allein `tools/files.py:48` importiert (raw/40-05-kandidat.txt, Zeile `UEBERTRAG`); die Belege aus 40-01 und 40-02 zu Schema, Schaltern, Audit und Registrierung gelten deshalb am neuen Kopf weiter.

Offen ist ein Threat: T-40-22. Plan 40-04 (Live-Rundlauf auf NC 34 und NC 35 mit installierter ExApp) ist nie gelaufen. Ersatzweise lief in 40-05 der Rundlauf-Test des PR auf 14ab895d gegen NC 34 (10 von 10 grün), der nur einen Teil von T-40-22 live belegt. Der Merge ist nach 38-RULES Abschnitt 11 erst nach Schließen oder nach `FREIGABE risiko-T-40-22` durch den Owner zulässig.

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

### Register aus 40-04 (Live-Rundlauf, Plan nie ausgeführt)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-18 | Elevation of Privilege | ExApp aus fremdem Code auf der Testinstanz | mitigate | NICHT ANGEFALLEN | in Phase 40 wurde keine ExApp aus PR-Code gebaut oder installiert; raw/40-05-live-nc34.txt `kein ExApp, kein HaRP, keine Registry`. Wird 40-04 nachgeholt, lebt der Threat dort wieder auf |
| T-40-19 | Tampering | Release-Tag `:0.10.0` in der lokalen Registry | mitigate | NICHT ANGEFALLEN | kein `bootstrap_exapp.sh`-Lauf in Phase 40, Registry nicht gestartet; raw/40-05-live-nc34.txt `kein ExApp, kein HaRP, keine Registry` |
| T-40-20 | Denial of Service | Parallelsitzung und RAM | mitigate | CLOSED | raw/40-05-live-nc34.txt `GATE docker vor_start laufende_container=0 ram_frei_gib=5.3` und `DOCKER ende` |
| T-40-21 | Information Disclosure | Protokolle | mitigate | CLOSED | raw/40-05-live-nc34.txt `Env-Datei nur im Scratch, nie im Repo, nie im Protokoll`; Geheimnisprüfung über die drei neuen raw-Dateien gegen beide Werte der Env-Datei: 0 Treffer, Positivkontrolle gemeldet |
| T-40-22 | Tampering | Ersetzen ohne gültiges ETag, falscher Typ, kein-ki, Schalter aus, kombiniert | mitigate | OPEN | Teilbeleg live: raw/40-05-live-nc34.txt `test_update_attachment_replaces_a_binary_and_guards_with_the_download_etag=passed` (docx-Ersatz, veraltetes ETag, falscher Typ auf NC 34.0.2, ohne ExApp). Gegen Mock am neuen Kopf: raw/40-03b-gegenpruefung-14ab895.txt `EXTRA 4 ergebnis=ablehnung` (Schalter aus), `EXTRA 5 ergebnis=ablehnung` und `EXTRA 6 ergebnis=ablehnung` (ETag, Wechsel vor dem PUT), `EXTRA 8 ergebnis=ablehnung` (kombiniert). Live fehlt: kein-ki, Schalter aus, kombinierter Aufruf, die übrigen sieben Typen, installierte ExApp-Kette, NC 35; raw/40-05-live-nc34.txt `NICHT gemessen=` |
| T-40-23 | Tampering | Aufräumen löscht fremde Daten | mitigate | CLOSED | raw/40-05-live-nc34.txt `RUECKBAU modul=files_roundtrip pfade=10 geloescht=8 papierkorb=8 rest=0` (der Test löscht nur seine eigenen Pfade aus `_MADE`) |

### Register aus 40-05 (Merge, zählt erst nach dem Merge)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-24 | Elevation of Privilege | Merge ohne Owner-Freigabe | mitigate | open-bis-merge | Zeile `FREIGABE merge` steht noch nicht in raw/40-freigaben.txt; kein Merge erfolgt |
| T-40-25 | Spoofing | Kopf ändert sich kurz vor dem Merge | mitigate | open-bis-merge | Merge nur mit `--match-head-commit 14ab895d6cc169a706ceaaeaca45a341c1bbba8b` |
| T-40-26 | Repudiation | Urheberschaft auf main | mitigate | open-bis-merge | Vorschlag raw/40-05-squash-nachricht.txt ohne Trailer und Schließwort (grep je 0) |
| T-40-27 | Tampering | main weicht vom geprüften Stand ab | mitigate | open-bis-merge | Kandidat raw/40-05-kandidat.txt `KANDIDAT baum=e89c7ffd57c146554071e3c088ad8aa2bd0d84b6 konfliktfrei=ja` |

### Neue Einträge der Phase (ab T-40-29)

| Threat ID | Category | Component | Disposition | Status | Beleg |
|-----------|----------|-----------|-------------|--------|-------|
| T-40-29 | Tampering | Befund 1 aus 40-03: lokaler ZIP-Kopf ungeprüft (`t_lokale_groesse` angenommen mit PUT) | mitigate (Nachbesserung beim Beitragenden) | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `befund_1=geschlossen (4/4 abgelehnt mit erwartetem Grund)`; Freigabe raw/40-freigaben.txt `FREIGABE befund-1-zip-kopf antwort=nachbessern-beim-beitragenden` |
| T-40-30 | Denial of Service | Befund 2 aus 40-03: Speicherspitze rund 2 x 64 MiB beim Entpacken des Hauptteils | mitigate (Nachbesserung beim Beitragenden) | CLOSED | raw/40-03b-gegenpruefung-14ab895.txt `befund_2=geschlossen (max_peak_kib=11525 a_ct_bombe_1gib, kein BEFUND speicher)` und `SPEICHER kopf=e774fae mess_bombe_2gib_dekl_64mib_minus_4096 peak_kib=133153` als Vorher-Wert; Freigabe raw/40-freigaben.txt `FREIGABE befund-2-speicher antwort=mit-nachbessern` |

`threats_open` zählt T-40-01 bis T-40-23, T-40-28, T-40-29 und T-40-30: offen ist allein T-40-22. T-40-18 und T-40-19 sind nicht angefallen, weil kein Schritt der Phase eine ExApp aus PR-Code gebaut hat; T-40-24 bis T-40-27 zählen erst nach dem Merge.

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

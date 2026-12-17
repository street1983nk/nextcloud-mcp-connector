---
phase: 42-release-0-10-1
plan: 08
subsystem: Volltest 0.10.1 auf Nextcloud 35 (installierte Kette, Live-Fälle, stdio, Bilder für die gemeinsame Sichtprüfung)
tags: [rel-01, volltest, nc35, live, attachment-hosts, sichtpruefung]
status: complete
requires:
  - phase: 42-07 (Volltest NC34 abgenommen, Fix BEFUND 42-07-01, TOOLS-Referenz f372b656/c012f0af)
provides:
  - raw/42-08-volltest-nc35.txt (Kette, Schalterfolge, Live-Fälle, stdio, Rückbau, SICHT-Messwerte, Gates)
  - Abschnitt "Tested" der Release-Notiz raw/42-06-release-notes.md (aus 42-07 und 42-08)
  - Galerie für die gemeinsame Sichtprüfung im Scratchpad (p42/shots08/abnahme-42-08.html, 54 Bilder)
  - Textkopien aller eigenen Programme (raw/42-08-*.py.txt, raw/42-08-sw.sh.txt)
affects: [42-09, 42-13]
tech-stack:
  added: []
  patterns:
    - "Fall Anhangquelle nicht erreichbar nur über den nicht auflösbaren Admin-Host, Sperre fest im Probe-Programm"
    - "Vorbedingungen messen statt übernehmen: Aufgabenlisten von alice vor dem stdio-Lauf per CalDAV gezählt"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-08-volltest-nc35.txt
    - .planning/phases/42-release-0-10-1/raw/42-08-shots.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-08-volltest_probe.py.txt
  modified:
    - .planning/phases/42-release-0-10-1/raw/42-06-release-notes.md
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
key-decisions:
  - "Owner-Checkpoints volltest-nc35 und volltest liegen am Planende (Auftrag der Hauptsitzung, wie 42-07); Claude hat keine FREIGABE-Zeile geschrieben"
  - "NC35 bleibt mit registrierter ExApp lauffähig, damit die gemeinsame Sichtprüfung ohne zweiten Aufbau laufen kann"
requirements-completed: []
duration: ca. 2 h (19:45 bis 21:45), darin ein Gate-Lauf von 35 min
completed: 2026-12-16
---

# Phase 42 Plan 08: Volltest 0.10.1 auf Nextcloud 35

0.10.1 aus sauberem HEAD 36bebc33 (git archive) mit `bootstrap_exapp.sh --nc35` auf Nextcloud 35.0.0 neu registriert (vorher nicht registriert), 138 von 138 Modulen im Container gleich HEAD, alle zehn Schalterstände gleich der Registry und gleich NC34, alle Live-Fälle von 0.10.1 grün mit Gegenprobe (inklusive des neuen Falls "Anhangquelle nicht erreichbar", ausschließlich über den Admin-Host), stdio ohne Schalter 40/40 und mit Schaltern 49 OK plus die bekannte Lücke Profile Fields, Admin-Formular in DE/FR/EN auf drei Breiten hell und dunkel ohne Überlauf (54 Bilder, Galerie im Scratchpad). Der Owner hat nach der gemeinsamen Sichtprüfung beide Volltests abgenommen; NC35 ist zurückgebaut und gestoppt.

## Ablauf

- Eingangs-Gate branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; main=36bebc33, 56 ungepusht.
- Übergabe aus 42-07: auf NC34 `occ app_api:app:unregister mcp_connector --force` (Containername frei, Falle 6), NC34-Stapel gestoppt, `nc-mcp-exapp-registry` wieder gestartet (NC35 baut über sie, Falle 6).
- RAM-Gate zweimal (4405256 und 4376668 KiB, Schwelle 4194304); NC35 per `docker start`, nc35-test-issuer bewusst aus.
- BOOTSTRAP nr=1 aus `git archive HEAD` in p42/build08, Repo-Skript unverändert, Image 0.10.1 sha256:beb24be5ab6d, "registered and deployed", POST /mcp ohne Token 401.
- Schalterfolge (10 Zustände), Live-Fälle, stdio, Rückbau, Bilder, Gates; Commit 9f1823fa.

## Volltest-Matrix NC35

| Fall | Ergebnis | Gegenprobe |
|------|----------|------------|
| Schalterfolge: standard 28, files_update 29, attachment allein 28, beide 29, tasks_update 31, profile_fields_read 29, forms 30, ungültig 28 (Warnung im Log), alle 35, nach_aus 28 | Anzahl und Namen gleich Registry, gleich NC34 | frischer Interpreter je Zustand (p42/erwartung.py) |
| Instructions-Satz Issue 84 | Zeichen 53 bis 360 (unter 512), standard 457 und alle 803 | In-Memory-Client, SHA gleich Kette und gleich NC34 |
| Code im Container | 138 Module bytegleich HEAD (LF-normiert) | gepflanztes Byte wird gemeldet |
| files_update Anhang docx (eastus2) | ersetzt, Mock-GET 1 | WebDAV-SHA gleich Quelle, document.xml neu |
| files_update veralteter ETag (eastus3) | abgelehnt vor dem Abruf (Mock-GET 0) | WebDAV-SHA unverändert |
| text-Schlüssel files_read, files_read_as_markdown, notes_read | text ja, content nein | Inhalt gleich der per DAV bzw. Notes-API angelegten Quelle |
| attachment_hosts exakt | angelegt, Mock-GET 1 | WebDAV-SHA gleich |
| attachment_hosts mit 1.2.3.0x4 | ganzer Wert verworfen, Mock-GET 0 | Log-Grund "looks like an IP address", Wert nicht im Log |
| attachment_hosts mit U+212A | ganzer Wert verworfen, Mock-GET 0 | Log-Grund "outside ASCII", Wert nicht im Log |
| attachment_hosts leer | abgelehnt, Mock-GET 0, keine Warnung | Datei fehlt |
| Anhangquelle TLS-unbekannte-CA (Admin-Host) | neuer Text, an den Nutzer, ohne Host und Link | Datei unverändert, Mock-GET 0 |
| Anhangquelle nicht auflösbar (Admin-Host, getent exit 2) | neuer Text, an den Nutzer, ohne Host und Link | Log ohne Host, ohne sig, ohne alten Text; keine Außenwirkung |
| Hinweis Schreibrecht fehlt (bob, nur lesend geteilter Ordner) | "Ask the user to check the share permissions ..." | keine Datei bei alice und bob |
| Hinweis Pfad fehlt (files_read) | "List the parent folder first ..." (an das Modell, Owner-Entscheid aus 42-07) | wie NC34 |
| stdio alle Schalter | exit=3, 49 OK, 1 PREREQ profile_fields_browse | tools_list 35 gleich Registry; Lücke wie 39-08 |
| stdio ohne Schalter | exit=0, 40 OK | tools_list 28 gleich Registry |

## Bilder für die gemeinsame Sichtprüfung

- 54 Bilder in `C:/Users/Student/AppData/Local/Temp/claude/s/691985736293/scratchpad/p42/shots08`, Galerie `abnahme-42-08.html`: je Sprache (de, fr, en), Modus (hell, dunkel) und Breite (360, 768, 1280) ein Abschnittsbild und je ein Bild des Adressfelds und des Felds attachment_hosts.
- 13 Felder je Lauf, kein Überlauf (Feldbox, breitestes Element darin, rechte Kante gegen den Abschnitt); Positivkontrollen: gepflanzter nowrap-Block 600/300 gemeldet, gepflanztes 14. Feld gezählt.
- Die Formulartexte sind in allen drei Sprachen englisch (das Formular hat keine Übersetzung); übersetzt ist die Nextcloud-Oberfläche drumherum. Admin-Sprache am Ende wieder `en`.

## Gates

- unit/contract 10238 passed, 35 skipped; Gesamtlauf 10238/35, 10273 gesammelt (206 Dateien).
- Budget 28/35 Werkzeuge, 19571/26394 Bytes, größtes files_upload 1398; TOOLS standard f372b656..., alle c012f0af... gleich der Referenz (Kontrolle erkannt).
- ruff, format (467), pyright 0/0, vulture grün; Warnungen nur anyio CallSpec2.
- SCAN je Env-Datei treffer=2 (nur der Suchbegriff AUTHORIZATION-APP-API im Scan-Programm selbst), Kontrolle 20; Dash 0; Umlaut-Audit 294 Fundstellen, 0 Fehler.

## Deviations from Plan

1. **[Auftrag] Reihenfolge der Owner-Checkpoints:** Task 1 (`checkpoint:decision` vor jeder Zustandsänderung) und Task 3 (`checkpoint:human-verify`) liegen laut Auftrag der Hauptsitzung am Planende; Docker war für diese Sitzung reserviert. Claude hat keine `FREIGABE`-Zeile geschrieben; die Task-1- und Task-3-Verifies sind offen.
2. **[Rule 1 - Bug im eigenen Rückbau] Markerliste aus der stdio-Ausgabe gegriffen:** die Marker kamen per grep aus der ganzen Ausgabe; `files_list` zeigt dort die Wurzel von alice, in der Altlasten eines Abnahmelaufs vom 2026-11-20 lagen (Marker abnahme00b4fffc98, von 39-08 bewusst stehen gelassen). Gelöscht und aus dem Papierkorb entfernt wurden drei Wurzeleinträge und eine Notiz dieses alten Laufs; nur Testobjekte im Testkonto alice, keine Produktdaten, nicht wiederherstellbar. Folge: `BASELINE-DATEN alice nachher` 68 statt 71 Dateien und 55 statt 56 Notizen (`gleich=nein`, Differenz genau diese vier Objekte); alle übrigen Grundlinien gleich. Lehre im Protokoll: Marker nur aus der Kopfzeile des eigenen Laufs nehmen.
3. **[Rule 2] Sperre im Probe-Programm statt nur im Vorgehen:** der Modus `quelle` nimmt jetzt ausschließlich den Admin-Host und bricht bei jedem anderen Host ab (Lehre aus dem VORFALL in 42-07, wo zwei Anfragen an den echten Azure-Host gingen). Zusätzlich vor dem Lauf `getent` im Container geprüft (exit 2).
4. **stdio-Lauf A endet mit exit 3 statt 0:** auf NC35 fehlt die App Profile Fields (Store hat für 35 nur eine Nightly), also meldet `profile_fields_browse` PREREQ. Das ist die seit 35-05 benannte Lücke und das gleiche Ergebnis wie in 39-08, kein Produktbefund.
5. **Aufgabenliste:** der NC34-Sicherungsschritt wurde nicht blind gefahren, sondern gemessen: alice hat auf NC35 eine eigene beschreibbare Aufgabenliste (`personal`), die zwölf app-generated Deck-Listen zählen nicht. Keine Sicherung nötig, wie 39-08.
6. **DIFFBEWEIS:** zusätzlich zu `files_modified` des Plans 16 Pflicht-Textkopien der eigenen Programme (42-RULES B), die Release-Notiz (Abschnitt Tested, Auftrag der Hauptsitzung) und diese SUMMARY.
7. **NC35 läuft am Ende** (Stapel, ExApp-Container und die Registry des 34er-Stapels) für die gemeinsame Sichtprüfung, abweichend von 42-RULES D.

## Befunde

- Keine neuen Produktbefunde. Alle Meldungen und Zahlen gleich NC34, Unterschiede nur dort, wo die Instanz sich unterscheidet (Profile Fields fehlt, firstrunwizard aktiv).

## Docker-Endzustand

- Laufend: nc35-nc, nc35-harp, nc35-caddy, nc35-greenmail, nc_app_mcp_connector (0.10.1, beb24be5ab6d) und nc-mcp-exapp-registry; nc35-test-issuer aus; Mock entfernt (`docker run --rm`).
- NC34-Stapel gestoppt und ohne ExApp-Registrierung (vor dem nächsten Einsatz Bootstrap ohne Flag); kein `down`, kein `rm`, fremde Container nicht angefasst.
- NC35: Schalter alle aus, `files_update_attachment` und `attachment_hosts` gelöscht, Admin-Sprache `en`, CA-Bündel im Container wieder im Original (50f79f98dac1), Tokendateien und Wegwerf-Schlüssel gelöscht.

## Offene Punkte

- `FREIGABE volltest-nc35` (Zustandsänderungen auf NC35, rückwirkend) und `FREIGABE volltest` (Abnahme beider Volltests nach der gemeinsamen Sichtprüfung) stehen aus. Danach: Rückbau-Zeilen ergänzen, NC35 stoppen, `VOLLTEST nc35 ergebnis=` bestätigen und der Abschluss-Commit `docs(42-08): full test on nextcloud 35 and owner acceptance`.
- Die Galerie liegt im Scratchpad und wird mit den übrigen Bildordnern in 42-13 gelöscht (D-42-11).

## Nachtrag nach der gemeinsamen Sichtpruefung (2026-12-16)

- Owner-Antwort woertlich "abgenommen" zu beiden Fragen: `FREIGABE volltest-nc35 antwort=abgenommen` und `FREIGABE volltest antwort=abgenommen sichtpruefung=gemeinsam`.
- Gemeinsame Sichtpruefung der Galerie `abnahme-42-08.html`: Adressfeld, Feld attachment_hosts und der ganze Abschnitt in de hell und de dunkel, stichprobenartig in 360, 768 und 1280 px; kein Ueberlauf, kein Abschneiden, Dunkelmodus in Ordnung, 0 Befunde. Dass die Formulartexte in allen drei Sprachen englisch sind, war dem Owner vorher genannt und ist kein Befund.
- Rueckbau abgeschlossen: `docker stop` der sechs eigenen Container (kein `down`, kein `rm`, kein `volume rm`), `DOCKER ende eigene=0`, RAM danach 4503020 KiB frei. NC35 bleibt mit registrierter ExApp 0.10.1 stehen, der Container ist gestoppt; NC34 ist weiter ohne Registrierung.
- Damit ist Erfolgskriterium 1 der Phase erfuellt (Volltest auf beiden Hauptversionen, vom Owner abgenommen); offen bleibt nur, was 42-09 uebernimmt.

## Threat-Register

- T-42-08-01 mitigate: HP_SHARED_KEY und Admin-Zugang nur über die Umgebung, nie ausgegeben; Secret-Scan aller Protokolldateien gegen drei Env-Dateien mit Positivkontrolle.
- T-42-08-02 mitigate: Bilder nur im Scratchpad, keine Konto- oder Instanzdaten im Bildausschnitt (nur der Formularabschnitt), Löschung in 42-13 vorgemerkt.
- T-42-08-03 mitigate: keine Abnahme ohne Owner; Claude hat keine FREIGABE-Zeile geschrieben, der Checkpoint ist offen.

## Known Stubs

Keine.
## Self-Check: PASSED

Dateien 42-08-SUMMARY.md, raw/42-08-volltest-nc35.txt, raw/42-08-shots.py.txt und raw/42-08-volltest_probe.py.txt vorhanden; Commits 9f1823fa und 3515759c vorhanden; NC35 laeuft und antwortet (HTTP 200 auf der Anmeldeseite), ExApp mcp_connector 0.10.1 [enabled].

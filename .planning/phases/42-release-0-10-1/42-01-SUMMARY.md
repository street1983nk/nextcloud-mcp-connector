---
phase: 42-release-0-10-1
plan: 01
subsystem: config (Hostlisten-Parser parse_attachment_hosts, beide Wege Admin-Feld und NC_MCP_ATTACHMENT_HOSTS), Referenzmessung der Phase
tags: [fixl-02, fixl-03, fixl-04, l-41-02, l-41-03, l-41-04, attachment-hosts, tdd, referenzmessung]
requires:
  - phase: 41 (41-SECURITY.md threats_open 0, LOW-Befunde L-41-02 bis L-41-04 mit Fundstellen)
  - phase: 42 Planung (Owner-Entscheid 16.12.2026, D-42-02 bis D-42-04)
provides:
  - Parser verwirft jede IPv4-Schreibweise (letztes Label muss mit Buchstabe beginnen), prüft ASCII vor .lower() und arbeitet linear mit Abbruch beim 21. eindeutigen Eintrag
  - Referenzzeilen BUDGET und TOOLS (tools/list-SHA Standard und alle Schalter) für jeden späteren Plan der Phase
  - Protokollordner raw/ mit 42-ablauf.txt und Messprogrammen als Textkopie
affects: [42-03 (Restgrenze AR-41-03 in der Doku), 42-04 (CHANGELOG FIXL-02 bis FIXL-04), 42-09 (42-SECURITY.md, L-41-02 bis L-41-04 CLOSED mit Beleg aus raw/42-01-parser.txt)]
tech-stack:
  added: []
  patterns:
    - "TLD-Regel statt IP-Erkennung: ein erstes Zeichen außerhalb a bis z im letzten Label deckt dezimal, oktal, hex und Kurzformen ab"
    - "Leserzähler über eine str-Unterklasse mit zählender split-Liste: belegt den Abbruch ohne Zeitmessung"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-01-parser.txt
    - .planning/phases/42-release-0-10-1/raw/42-01-parser_probe.py.txt
    - .planning/phases/42-release-0-10-1/raw/42-01-tools_sha.py.txt
  modified:
    - src/mcp_connector/config.py
    - tests/unit/test_attachment_hosts.py
key-decisions:
  - "ASCII-Prüfung im Leseschritt auf dem getrimmten Rohwert vor .lower(); _host_entry_reason behält seine eigene ASCII-Prüfung als zweite Linie, beide nutzen denselben Grundtext"
  - "Ein nicht-ASCII-Eintrag vor dem 21. eindeutigen Eintrag liefert jetzt den ASCII-Grund statt 'more than 20 entries'; beides verwirft den ganzen Wert"
  - "Grundtexte unverändert, kein Regex, Aufrufer exapp/config_values.py unverändert"
requirements-completed: [FIXL-02, FIXL-03, FIXL-04]
duration: ca. 75 min (davon ca. 12 min RED-Lauf und ca. 27 min Gates)
completed: 2026-12-16
---

# Phase 42 Plan 01: Hostlisten-Parser ohne IPv4-Schlupfloch, ASCII zuerst, linear

**parse_attachment_hosts verwirft jetzt 127.0x1 und 1.2.3.0x4 (TLD-Regel), lässt das Kelvinzeichen nicht mehr zu k werden und bricht beim 21. eindeutigen Eintrag ab: 20000 Einträge 0,000425 s statt 2,739 s (Faktor 6448).**

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=ae60f624, origin/main=2d3f5564, 15 ungepusht.
- Referenz (gemessen, zwei Zugänge): BUDGET standard=28 / 19571 Bytes, alle=35 / 26394 Bytes, größtes files_upload 1398, budget_bytes 30000. TOOLS standard_sha=e6044d1a…53f0, alle_sha=bf6a4be6…e931. ABGLEICH budget_vs_draht gleich=ja; Positivkontrolle des SHA-Programms erkennt eine gepflanzte Änderung.
- Vorher: alle drei Befunde reproduziert (Hex-Werte und Kelvin angenommen; 2000/8000/20000 Einträge 0,0167/0,2764/2,7391 s).
- RED: 23 failed, 300 passed (exit=1) über test_attachment_hosts.py und test_exapp_config_values.py (die Admin-Feld-Tests nutzen dieselbe Liste INVALID_HOST_VALUES).
- GREEN: 323 passed (exit=0).
- Nachher: alle Hex- und Kurzformen abgelehnt mit IP-Grund, Kelvin abgelehnt mit ASCII-Grund, Azure in Großschreibung, Punycode und .co angenommen. 2000/8000/20000 Einträge 0,000053/0,000173/0,000425 s, 200000 Einträge 0,0084 s; Faktor 313/1602/6448.
- Gegenprobe über config.attachment_hosts mit eigenem logging.Handler: hex, hex-kurz, kelvin leer=ja wert_im_log=nein; Positivkontrolle files.example.co nicht leer.
- Gates: unit/contract 10227 passed 35 skipped, budget exit 0 (28/35, 19571/26394), ruff, format (466 Dateien), pyright 0/0/0, vulture, Gesamtlauf 10227 passed 35 skipped = 10262 gesammelt. Warnungen neu=0. REFERENZ ende gleich=ja, DIFFBEWEIS fremd=0.

## Task-Commits

1. Task 1 Eingang und Referenzmessung: `fa1e8c3d` docs(42-01)
2. Task 2 RED: `9b59d736` test(42-01)
3. Task 3 GREEN: `3a78cf2f` fix(42-01), Protokoll `536ef67c` docs(42-01)
4. Abschluss (SUMMARY, Ablauf-Ende, Gate-Zeile getrennt): docs(42-01)

## Neue Tests (tests/unit/test_attachment_hosts.py)

- INVALID_HOST_VALUES um 9 Einträge erweitert (7 IPv4-Schreibweisen, 2 Kelvin-Fälle); greift auch im Admin-Feld-Test.
- test_every_ipv4_spelling_is_refused_as_an_address (7), test_non_ascii_is_refused_before_lower_casing (3), test_host_names_with_a_letter_tld_stay_accepted (4), test_repeats_do_not_count_towards_the_limit, test_entry_limit_comes_before_any_label_check (Zähler auf _host_entry_reason, 200000 Einträge), test_parser_stops_reading_at_the_twenty_first_unique_entry (liest genau 41 Teile, vorher 2020), test_entry_limit_check_is_linear (200000 Einträge unter 1,0 s, vorher 344 s).

## Deviations from Plan

1. **[Rule 1, Protokoll] Versehentlicher Anhang an bestehende 42-freigaben.txt zurückgenommen.** Die Datei lag schon (Hauptsitzung, Kopf "# Freigaben Phase 42" plus FREIGABE 42-02-umfang). Mein Anhang der RULES-F-Kopfzeile wurde per `git checkout --` auf genau diese Datei verworfen; die Datei ist in 42-01 unverändert. Der bestehende Kopf weicht im Wortlaut von RULES F ab; nicht angefasst.
2. **[Rule 3] Kelvinzeichen im Test als Escape.** Das Bearbeitungswerkzeug schrieb das Zeichen als Literal, ruff meldete RUF001/RUF003. Per Byte-Skript auf `K` umgestellt, Datei wieder reines ASCII; Kelvin-Fälle danach erneut rot belegt (8 failed).
3. **Erwartung des Plans "Grenze vor Label-Prüfung rot" nur teilweise.** Der Zählertest auf _host_entry_reason war vorher schon grün (nach ca. 340 s): die Grenze lag bereits vor der Label-Prüfung, der Befund steckt in der Deduplizierung. Rot belegt wird der Befund durch zwei zusätzliche Tests (Leserzähler 2020 statt 41, Laufzeit 344 s). Kein falsch messender Test, daher kein Halt; protokolliert als `RED 42-01 schon-gruen`.
4. **Gegenprobe als Modus im Probeprogramm.** Damit keine zusätzliche raw-Datei außerhalb von files_modified entsteht, liegt die Env-Weg-Gegenprobe als `parser_probe.py gegenprobe` in derselben Textkopie.
5. **Erster Unit-Gate-Lauf rot durch Zeitüberschreitung.** test_exapp_files_update_switch[off-on-True] lief in subprocess.TimeoutExpired (120 s) unter Last; Datei einzeln 6 passed, voller Wiederholungslauf exit 0, Gesamtlauf ebenfalls grün. Test nicht verändert. Als NACHLAUF-Zeile protokolliert.
6. **Auditor-Bytezahl.** Der Auditor nannte 128889 Bytes für 20000 Einträge, das Probeprogramm erzeugt mit `h{i}.example` 288889 Bytes; die Laufzeitkurve ist trotzdem gleichartig (quadratisch).
7. **RED-Commit vor grünen Gates.** RULES B verlangt grüne Gates vor jedem Commit unter tests/; der Plan schreibt den RED-Commit ausdrücklich vor (TDD). ruff, format und pyright waren für die Testdatei grün, nur die neuen Fälle rot.

## Threat-Register

T-42-01-01 bis T-42-01-04 (mitigate) umgesetzt und belegt in raw/42-01-parser.txt; T-42-01-05 accept (AR-41-03, Doku in 42-03). Keine neue Angriffsfläche.

## Offene Punkte

- STATE.md, ROADMAP.md, REQUIREMENTS.md nicht angefasst (Hauptsitzung).
- Nichts gepusht; main jetzt 20 Commits vor origin/main.

## Self-Check: PASSED

Dateien vorhanden (config.py, test_attachment_hosts.py, raw/42-ablauf.txt, raw/42-01-parser.txt, raw/42-01-parser_probe.py.txt, raw/42-01-tools_sha.py.txt); Commits fa1e8c3d, 9b59d736, 3a78cf2f, 536ef67c in git log.

---
phase: 42-release-0-10-1
plan: 13
subsystem: Antworten an die fünf Melder nach dem Store-Release, Aufräumen der Bildordner und Abschluss des Sicherheitsregisters der Phase
tags: [rel-03, melder, kommentare, owner-freigabe, aufraeumen, sicherheitsvertrag]
requires:
  - phase: 42-11 (Store-Einreichung HTTP 201 über Lauf 50053072160, Voraussetzung jeder Antwort)
  - phase: 42-12 (Nachweise des Live-Stands, Push des Nachtrags auf 32f1b3c0, zweiter Lauf der secure-phase)
provides:
  - fünf gepostete Antworten (PR 54, Issue 84, 59, 88, 89), je zeichengleich zum freigegebenen Wortlaut belegt
  - kein geschlossenes Ziel, nach ausdrücklichem Owner-Entscheid
  - fünf gelöschte Bildordner der Volltests (211 Dateien, 207 PNG, 25970186 Bytes), je mit Zählung vorher und test ! -e nachher
  - 42-SECURITY.md mit threats_offen_bis_42_13 auf 0, T-42-13-01 bis T-42-13-04 CLOSED, Befund C-42-12-04 geschlossen
  - erweiterter Umfang für 0.10.2 zu B-42-09-02 nach Befund C-42-12-05 (Tabelle der ungepinnten Store-Felder)
  - abgelegte Prüfung, wer schon einmal um eine Store-Bewertung gebeten wurde, mit Fundstelle je Issue
affects: [Hauptsitzung (dritter Lauf /gsd:secure-phase 42, Push der lokalen Commits, STATE, ROADMAP, REQUIREMENTS, Milestone v1.10), 0.10.2 (Umfang des Store-Pins)]
tech-stack:
  added: []
  patterns:
    - "Eine einzelne Owner-Antwort, die mehrere einzeln vorgelegte Texte deckt, wird als eine Antwort protokolliert und nicht zu mehreren geglättet; die fünf FREIGABE-Zeilen stehen trotzdem je Ziel"
    - "Der Wortlaut des Owners steht unverändert im Protokoll, auch wenn er nicht der Name der gewählten Option ist (Go statt claude-postet, Ok deine Empfehlung statt loeschen)"
    - "Ein geposteter Kommentar wird nach dem Posten aus der API zurückgelesen und Zeichen für Zeichen gegen die übergebene Body-Datei verglichen, dazu SHA-256 beider Seiten"
    - "Vor dem Löschen in fremden Scratchpads: Pfade wörtlich im Programm, Prüfung auf Lage unterhalb von Temp und auf Tiefe, Abgleich der Datei- und PNG-Zahlen mit der Owner-Frage, Abbruch vor dem ersten Löschen bei jeder Abweichung"
    - "Ein Schließwort als Positivkontrolle wird im Prüfprogramm aus Teilen zusammengesetzt, damit es nirgends zusammenhängend in einer Repo-Datei steht"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-13-antworten.txt
  modified:
    - .planning/phases/42-release-0-10-1/42-SECURITY.md
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-pr54.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-88.md
    - .planning/phases/42-release-0-10-1/raw/42-06-antwort-89.md
key-decisions:
  - "Bitte um eine Store-Bewertung nur in 88 und 89: eine eigene Messung über alle 143 Kommentare zeigt, dass Excauboi am 06.12. und am 11.12.2026 bereits zweimal gefragt wurde und zusätzlich Beitragender mit gemergter PR ist, tylers-username und jlipworth dagegen nie gefragt wurden"
  - "Kein Ziel geschlossen, auch nicht die vier offenen Issues: vier Melder haben noch nicht bestätigt, dass es bei ihnen läuft"
  - "Der Owner hat auf Empfehlung alle fünf Bildordner freigegeben, einschließlich des erst in diesem Plan gefundenen Ordners aus Phase 39"
  - "T-42-13-04 wird nicht wie die drei anderen Einträge von 42-13 geführt: er minderte einen bestehenden Zustand, nicht eine künftige Handlung (Befund C-42-12-04 des Auditors angenommen)"
requirements-completed: [REL-03]
duration: ca. 2 h über zwei blockierende Owner-Checkpoints
completed: 2026-12-17
---

# Phase 42 Plan 13: Antworten an die Melder und Aufräumen, Zusammenfassung

Die fünf Antworten zum Release 0.10.1 sind nach je eigener Freigabe gepostet und zeichengleich belegt, kein Ziel ist geschlossen, die fünf Bildordner der Volltests sind gelöscht, und das Sicherheitsregister der Phase 42 trägt keinen offenen Eintrag mehr.

## Was dieser Plan geliefert hat

### 1. Die Entwürfe gegen den ausgelieferten Stand geprüft (Task 1)

Eingangs-Gate grün (`GATE-EINGANG 42-13 branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1`). Voraussetzung belegt vor der ersten Zeile Arbeit: `raw/42-11-store.txt:26` trägt `SUBMIT weg=workflow run=50053072160 http=201 datum=2026-12-17`.

Jeder Verlauf wurde erneut gelesen, nur lesend. Neue Melder-Kommentare seit 42-06: keine, bei keinem der fünf Ziele. Jede Tatsachenbehauptung der Texte ist gegen den ausgelieferten Stand geprüft, nicht gegen eine SUMMARY: 14 BELEG-Zeilen mit Datei und Zeilennummer, je aus der Datei selbst gelesen statt per grep (`BELEGE geprueft=14 fehler=0`), Positivkontrolle mit falscher Zeilennummer meldet FEHLER. `git diff --name-only v0.10.1 HEAD -- src tests appinfo` ist leer, die Zeilennummern gelten daher für 0.10.1 (37d32e6d).

Zwei Fakten, die dabei genauer geworden sind:

- Der Satz im Text an Issue 84, "in every switch combination", ist keine Verallgemeinerung aus zwei Live-Messungen: `tests/contract/test_tool_surface.py:1693` ist über `itertools.product` aller fünf Schalter parametrisiert und prüft die Grenze am Draht (`assert end <= 512` in :1724).
- Die Beschreibung von `files_upload` sagt den Satz, den der Text an Issue 89 zitiert, wörtlich: `src/mcp_connector/server/reg_files.py:186`.

### 2. Prüfung der Bitte um eine Store-Bewertung

Die Hauptsitzung hatte 98 Kommentare gelesen und einen Fund für Excauboi. Die Gegenprobe über die GitHub-API (`issues/comments --paginate`, 143 Kommentare inklusive der PR-Konversationen, Volltexte, Fehltreffer einzeln gelesen und verworfen, Positivkontrolle greift) hat den Befund verschärft: Excauboi wurde **zweimal** gefragt, am 06.12. und am 11.12.2026, je in Issue 66. Gefragt wurden außerdem piAreSquare (8), slobinger (18), samuel-pharma (21), Saket7002 und DaniW42 (26) und electroivan (60). tylers-username (88) und jlipworth (89): kein Treffer.

Daraus der Owner-Entscheid: Bitte nur in 88 und 89, in PR 54, 84 und 59 nur Dank und Sachinformation, kein Hinweis darauf, dass schon gefragt wurde. Die Fundstellen liegen als `BEWERTUNGS-FUND`-Zeilen im Protokoll, damit die Prüfung beim nächsten Release nicht neu gemacht werden muss.

### 3. Owner-Entscheid und Posten (Task 2 und 3)

Dem Owner lagen alle fünf Texte einzeln im Wortlaut vor, je mit Ziel, Zweck, englischem Text und deutscher Übersetzung. Seine Antwort war "Go" auf die Frage, ob die fünf so gepostet werden sollen, ohne ein Issue zu schließen. Es gab **eine** Antwort, und sie steht als eine Antwort im Protokoll, mit fünf eigenen `FREIGABE kommentar-<ziel> antwort=claude-postet`-Zeilen darüber.

| Ziel | Melder | Kommentar-Id | Zeichen | sha256 (12) Freigabe = gepostet | Status danach |
|------|--------|--------------|---------|---------------------------------|---------------|
| PR 54 | Excauboi | 7810207279 | 333 | c227a298efab = c227a298efab | MERGED seit 14.12., nicht durch diesen Plan |
| 84 | Excauboi | 7810211725 | 909 | fbd7f6b21933 = fbd7f6b21933 | OPEN |
| 59 | Excauboi | 7810216449 | 317 | 1f52ccb658e5 = 1f52ccb658e5 | OPEN |
| 88 | tylers-username | 7810220783 | 604 | 85c36fb40002 = 85c36fb40002 | OPEN |
| 89 | jlipworth | 7810224492 | 713 | 232c75465eee = 232c75465eee | OPEN |

Gegenproben: jeder Kommentar wurde nach dem Posten aus der API zurückgelesen und Zeichen für Zeichen gegen die übergebene Body-Datei verglichen, dazu die SHA-256 beider Seiten (`POSTINGS geprueft=5 fehler=0`, Positivkontrolle mit einem um ein Zeichen veränderten Body meldet UNGLEICH). Je Ziel steht genau ein neuer Kommentar seit 2026-12-17T00:00:00Z, nichts wurde wiederholt. Vor dem Posten lief über jeden Body die Prüfung auf Em-Dash, En-Dash, Schließwort vor einer Nummer, Trailer-Zeile und Erwähnung mit @.

### 4. Aufräumen der Bildordner

Nach `FREIGABE aufraeumen-shots antwort=loeschen` (Owner-Wortlaut "Ok deine Empfehlung") sind fünf Ordner gelöscht, nicht die drei aus dem Plan: `p41-shots` (40 Dateien, 39 PNG), `p4105-shots` (37/36), `p42/shots` der Volltest-Sitzung (6/6), `p42/shots08` (56/54) und `p39sicht/shots` aus Phase 39 (72/72), den erst dieser Plan gefunden hat. Zusammen 211 Dateien, 207 PNG, 25970186 Bytes. `test ! -e` je Ordner Exit 0, Elternverzeichnisse unberührt, Suche nach shots-Ordnern findet jetzt 0.

Verloren geht nichts: `docs/screenshots/admin-settings-0.10.1.png` ist byte-identisch zu `shots/admin-hell-1280.png` (sha256 je `59d5af8668099c8d`), die beiden Abnahme-Galerien sind durch die Freigaben und die SUMMARYs ersetzt. Die lokalen Rückweg-Images `0.10.0-vor4105` und `0.10.0-vor42` bleiben unberührt.

### 5. Sicherheitsregister geschlossen

`42-SECURITY.md`: T-42-13-01 bis T-42-13-04 stehen auf `CLOSED (17.12.2026)`, je mit Beleg; `threats_open: 0` bleibt, `threats_offen_bis_42_13` geht von 4 auf 0, `abschluss_42_13: 2026-12-17` kommt dazu. Der neue Abschnitt "Abschluss von 42-13" hält die Belege zusammen, dazu eine Zeile im Audit-Trail.

Die zwei Befunde des zweiten Auditlaufs, die diesen Plan betrafen, sind beide angenommen:

- **C-42-12-04** (T-42-13-04 mindert einen bestehenden Zustand, keine künftige Handlung) ist mit der Löschung geschlossen. `findings_open.low` geht von 4 auf 3.
- **C-42-12-05** (B-42-09-02 war enger beschrieben als die Lücke) ist in den Umfang für 0.10.2 eingearbeitet: zu pinnen sind nicht nur die `screenshot`-Einträge, sondern auch `name`, `documentation`, die drei `category`, `website`, `bugs`, `repository` und `donation` (`appinfo/info.xml:116-160`), dazu die Frage nach `FROZEN_AT`. Der Vertrag trägt die Felder jetzt als Tabelle.

## Abweichungen vom Plan

### Auto-behobene Punkte

**1. [Regel 2] Fünf Ordner statt drei beim Aufräumen**
- **Gefunden bei:** Task 3, Bestandsaufnahme vor der Owner-Frage
- **Sache:** Der Plan nennt `p41-shots`, `p4105-shots` und `$S42/shots`. Tatsächlich lagen die Bilder der Volltests in zwei Ordnern der Volltest-Sitzung (`shots` und `shots08`), und eine Suche über das ganze Scratchpad fand zusätzlich `p39sicht/shots` aus Phase 39 mit 72 PNG.
- **Behandlung:** Alle fünf Ordner dem Owner in der Frage vorgelegt, der Fund aus Phase 39 ausdrücklich als nicht im Plan vorgesehen gekennzeichnet. Gelöscht erst nach seinem Wort.
- **Commit:** 7ab21171

**2. [Regel 1] Schließwort in der eigenen Protokollzeile**
- **Gefunden bei:** Task 3, Schließwort-Grep nach dem Schreiben des Protokolls
- **Sache:** Die Beschreibung der Positivkontrolle enthielt den gepflanzten Satz wörtlich, also ein Schließwort vor einer Nummer in einer Repo-Datei.
- **Behandlung:** Zeile umgeschrieben, und das Prüfprogramm setzt den Kontrollsatz jetzt aus Teilen zusammen, damit er nirgends zusammenhängend steht. Grep danach wieder leer.
- **Commit:** 7ab21171

### Selbst gemeldeter Regelverstoß

**3. `python -` in einem Shell-Aufruf**
- **Gefunden bei:** Task 3, zwischen Löschen und Vertragsabschluss
- **Sache:** In einem Aufruf stand versehentlich ein nacktes `python -` vor dem eigentlichen Befehl. 42-RULES B verbietet das ausdrücklich. Der Aufruf hing am offenen Eingabekanal und lief in die Hintergrundausführung.
- **Behandlung:** Genau die beiden hängenden Interpreter per Id beendet (12384 beendet, 24676 war schon weg); die pytest-Prozesse der Gates und die vom Test selbst gestarteten `-c`-Unterprozesse blieben unangetastet. Es wurde kein Code ausgeführt und keine Datei geändert.
- **Protokoll:** `ABWEICHUNG 42-13-01` in raw/42-13-antworten.txt

### Nicht behoben, bewusst

**BEFUND 42-13-01:** Außerhalb des Auftrags liegen weitere Bilder im Temp: sieben `abnahme-*.png` vom 10.12.2026 in `Temp/.playwright-mcp`, die zu Findling gehören, und die Bildordner anderer Projekte in den Scratchpads. Sie gehören nicht zu D-42-11 und sind nicht gelöscht; der Owner entscheidet darüber getrennt.

## Gates und Messungen

Alle acht Gates aus 42-RULES C sind am Planende gelaufen, je mit echtem Exit-Code in eine eigene Datei:

| Gate | Exit | Zahlen |
|------|------|--------|
| pytest unit+contract | 0 | 10238 passed, 35 skipped, 1 warning in 435.97s |
| check_tool_budget.py | 0 | Standard 28 Werkzeuge, 19571 Bytes; alle Schalter 35, 26394 Bytes bei Decke 30000; größtes `files_upload` 1398 |
| ruff check | 0 | All checks passed |
| ruff format --check | 0 | 467 files already formatted |
| pyright | 0 | 0 errors, 0 warnings, 0 informations |
| vulture | 0 | keine Ausgabe |
| Gesamtlauf pytest | 0 | keine F- oder E-Marke in der Fortschrittsausgabe, 35 s-Marken |
| --collect-only -q | 0 | 10273 Tests in 206 Dateien |

`WARNUNGEN 42-13 neu=0`, bekannt ist nur anyio CallSpec2.

Eine Ehrlichkeit zum Gesamtlauf: seine Abschlusszeile ("N passed, M skipped") steht nicht in der Ausgabe dieses Laufs, auch nicht hinter einem Wagenrücklauf. Deshalb wird aus ihm keine Zahl zitiert. Belegt ist der Lauf über den Exit-Code 0 und das Fehlen jeder F- oder E-Marke; die Menge trägt die Gegenprobe `--collect-only -q` mit 10273 Tests, was genau der Summe 10238 passed plus 35 skipped des Laufs unit+contract entspricht.

`TOOLS 42-13 standard_sha=f372b656012b843fa728452916879fdbc4710d04c40f309c769a10e6fea95342 alle_sha=c012f0af5305ec08757c7121986f77a9e619d12675fddb3d8f5d348c4d32b511 anzahl_standard=28 anzahl_alle=35` ist gleich der Referenz seit 42-06, erneut am Draht gemessen (In-Memory-Client, frischer Interpreter je Zustand, Schalterliste per AST), Positivkontrolle mit gepflanzter Beschreibungsänderung erkannt. `DRAHT bytes_standard=19571 bytes_alle=26394 groesstes=files_upload:1398`.

`DIFFBEWEIS 42-13 fremd=0`: `git diff --name-only ff188d67 HEAD` ergibt nur die sechs Pfade aus `files_modified` und die zehn Pflicht-Textkopien nach 42-RULES B; `42-13-SUMMARY.md` kommt mit dem Abschluss-Commit dazu. Die Entwürfe zu 84 und 59 sind unverändert (`geaendert=nein`).

## Übergabe an die Hauptsitzung

1. **Erneuter Lauf `/gsd:secure-phase 42` (State A)** vor dem Abhaken der Phase, wie 42-RULES J verlangt. Der Ausführer startet ihn nicht. Stand für den Lauf: dieser Plan hat `42-SECURITY.md` geändert (vier Einträge geschlossen, ein Befund geschlossen, ein Abschnitt ergänzt).
2. **Push der lokalen Commits:** vier Commits dieses Plans liegen nur lokal über `origin/main`, dazu der Vorphasen-Commit ff188d67. Der Push bleibt beim Owner und der Hauptsitzung; dieser Plan hat nichts gepusht und keine `PRUEFUNG vor=push`-Zeile geschrieben, weil kein Push stattfand.
3. **Buchführung:** `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` sind nach 42-RULES B übersprungen. STATE, ROADMAP und REQUIREMENTS (REL-03) pflegt die Hauptsitzung.
4. **OFFEN-Zeilen aus 42-12, wörtlich übernommen:** erneuter Lauf von `/gsd:secure-phase 42` (State A) durch die Hauptsitzung, dann ROADMAP und STATE.
5. **Milestone v1.10** wird nicht hier abgeschlossen, sondern auf Owner-Zuruf.
6. **Forum-Post** bleibt beim Owner (Hausregel: in nextcloud/*-Repos postet Claude nie selbst; hier im eigenen Repo hat der Owner das Posten je Ziel freigegeben).
7. **Offen bei den Meldern:** 84, 59, 88 und 89 warten auf die Nachmessung oder Bestätigung des Melders. Erst danach ist das Schließen eine eigene Owner-Frage, und erst in den Abschlusskommentar von 84 und 59 gehört dann keine Bewertungsbitte mehr (Excauboi wurde zweimal gefragt).
8. **Für 0.10.2 vorgemerkt:** der erweiterte Pin-Umfang aus B-42-09-02 und C-42-12-05, dazu die Notiz aus 42-06 ("causes the whole value to be ignored").

## Selbstprüfung: BESTANDEN

18 von 18 genannten Dateien gefunden, 3 von 3 Commits im Log, 5 von 5 Kommentaren über die API bestätigt. Positivkontrollen: eine erfundene Datei, ein erfundener Hash und ein um ein Zeichen veränderter Body werden je als fehlend oder ungleich gemeldet.

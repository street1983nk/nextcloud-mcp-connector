---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 14
subsystem: Notizänderung in der Werkzeugschicht
tags: [nupd-01, nupd-02, d-43-11, notes, etag, kein-ki, audit]
status: complete
requires:
  - phase: 43-13
    provides: update_note und change_refused im Notes-Client
provides:
  - "update(clients, note_id, content, etag) in tools/notes.py, Antwort id, etag, modified, url"
  - "notes_read liefert zusätzlich etag, leer wenn der Server keinen brauchbaren schickt"
  - "Ein Satz für veraltet, gesperrt, markiert und unbekannt"
affects: [43-15 (Registrierung, Audit-Eintrag), 43-16 (Modulkopf), 43-20 (Live-Beweis), 43-24 (Texte)]
tech-stack:
  added: []
  patterns:
    - "Erst die Sicht prüfen, dann die erste Anfrage zur Notiz"
    - "Änderungszeit gegen den Date-Kopf derselben Antwort, nicht gegen die eigene Uhr"
    - "Log-Prüfung mit eigenem Handler und Positivkontrolle, caplog ist im Gesamtlauf blind"
key-files:
  created:
    - tests/unit/test_notes_update_tool.py
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-14-tool.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-14-mutationen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-14-patch-1.diff.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-14-patch-2.diff.txt
  modified:
    - src/mcp_connector/tools/notes.py
    - tests/unit/test_notes_tools.py
    - tests/unit/test_notes_exclusion.py
    - vulture_whitelist.py
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-14-PLAN.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-15-PLAN.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/deferred-items.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Owner: eine Zeile in tests/unit/test_notes_exclusion.py (FREIGABE 43-14-lesetest)"
  - "Owner: Audit-Eintrag notes_update wandert nach 43-15 (FREIGABE 43-14-audit-eintrag)"
  - "Date-Kopf wird in tools/notes.py gelesen, weil der Client nur den Rumpf zurückgibt"
metrics:
  duration: "30. und 31.12.2026, mit Halt an Task 1"
  completed: 2026-12-31
actuals:
  tokens: 25292    # Zeichen/4 über den ganzen Diff seit Planstart, davon 11820 Quellcode und Tests
  tasks: 3
  commits: 10
plan_head_before: f6810c29731afd584b151f9ef6ae02856bdb0f28
plan_head_after: 8f0f229f627e599d0bf7e3ba42b879d695be7e4e
---

# Phase 43 Plan 14: Notizänderung in der Werkzeugschicht Summary

`tools/notes.py` kann jetzt eine Notiz ändern: Sicht prüfen, Notiz einmal lesen, ETag und Änderungszeit vergleichen, dann genau einmal schreiben. `notes_read` gibt den nötigen `etag` mit aus. Es ist noch kein Werkzeug registriert, die Werkzeugliste ist unverändert.

## Ergebnisse

- **Task 1, Leseantwort** (a117d41b, 1cbae850):
  - Die Antwort hat jetzt sieben Felder, neu ist `etag`. Fehlt er oder ist er unbrauchbar, steht dort ein leerer Text, nie ein erfundener Wert.
  - Der Audit-Eintrag ist auf Owner-Entscheid nach 43-15 gewandert.
- **Task 2, `update`** (e466959c, f96bb41a):
  - Veraltet, gesperrt, markiert und unbekannt bekommen denselben Satz aus `change_refused`.
  - Ist die Sicht nicht prüfbar, geht keine Anfrage zur Notiz hinaus.
  - Wurde die Notiz in derselben Sekunde geändert, schreibt `update` nicht. Bezug ist der `Date`-Kopf der Leseantwort.
  - Notiztext steht weder in Audit noch in Meldung oder Log.
- **Vorarbeit an der Notizkennung** (d948966d, ad271b28), durch Tests gehalten.
- **Task 3, Gates und Nachweis** (d0930439, 8f0f229f), siehe unten.

## Nachweise

Stand der Gates: 1cbae850, danach nur Planungsdateien.

| Gate auf main | Ergebnis |
|---|---|
| CI-Befehl, ungeteilt in einem Prozess | Exit 0 im dritten Versuch, 10615 bestanden, 35 übersprungen, Abdeckung 95 Prozent |
| pytest unit und contract | Exit 0, 10615 bestanden, 35 übersprungen |
| pytest gesamt | Exit 0 im zweiten Versuch, 10615 bestanden, 35 übersprungen, 10650 gesammelt |
| Werkzeugbudget | Exit 0, 28 Werkzeuge mit 19571 Bytes, mit allen Schaltern 36 mit 26975 Bytes |
| ruff check, ruff format, pyright, vulture | je Exit 0 |

- **Drei rote Läufe:** Drei der sechs vollen Läufe auf 1cbae850 waren rot, immer nur `test_twenty_thousand_paragraphs_convert_quickly` mit 2,12 bis 2,93 s bei einer Grenze von 2 s. Der Test und die Umwandlung sind seit Planstart unverändert und dort gleich schnell. Eine halbe Stunde später brauchte er einzeln 0,80 bis 1,13 s. Naheliegend sind die Testläufe anderer Agenten, bewiesen ist das nicht. Nichts daran geändert, siehe DI-43-06.
- **Werkzeugliste:** beide Prüfsummen gleich dem Planstart.
- **Rot vor Grün:** 5 von 32, 78 von 78 und 11 von 82, danach je alles grün.
- **Gegenproben:** 53 Mutationen, alle erkannt. Die sechs zur Leseantwort liefen in einer Kopie, deren `src` und `tests` Byte für Byte dem Stand auf main gleichen.
- **verify:** alle drei Ketten Exit 0, die erste ohne den nach 43-15 verschobenen Teil.
- **Diff-Beweis:** fremd=0, `tests/unit/test_notes_exclusion.py` ist durch die Freigabe gedeckt.

## Deviations from Plan

1. **Halt an Task 1:** Ein Audit-Eintrag ohne registriertes Werkzeug macht `tests/contract/test_audit_surface.py` rot, und das neue Feld macht einen Antwortvergleich in `test_notes_exclusion.py` rot. Beides hat der Owner entschieden, kein Tor ist geändert.
2. **Reihenfolge:** Task 2 lief vor Task 1, weil nur Task 1 auf die Antwort wartete.
3. **Zwei Pläne geändert:** Der Audit-Eintrag samt Prüfung steht jetzt in 43-15 Task 2. In 43-14 ist genau dieser eine Prüfschritt entfernt.
4. **Eine Zeile in einem vorhandenen Test von `test_notes_tools.py`:** Der Vergleich der ganzen Leseantwort braucht das neue Feld, wie vom Plan verlangt.
5. **`Date`-Kopf in der Werkzeugschicht gelesen:** `get_note` gibt nur den Rumpf zurück, und der Client steht nicht in `files_modified`.
6. **Eigene Prüfung des `etag` vor dem Senden:** Nicht-ASCII und Steuerzeichen geben eine gewöhnliche Ablehnung. DI-43-03 bleibt für Dateien und Aufgaben offen.
7. **Zusätzliche Dateien unter `raw/`:** zwei Patches und eine Textkopie des Mutationsprogramms.
8. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer.

## Was 43-15 braucht

**Vor dem Start ein Entscheid:** Sechs Dateien fehlen in den `files_modified` von 43-15, ohne sie bleiben Tests rot. Gemessen in einer Kopie mit einer groben Fassung, 17 Tests rot:

| Datei | Grund |
|---|---|
| `tests/unit/test_docs_admin_form_truth.py` | Wortlaut für den neuen Schalter und das Zahlwort 16 |
| `docs/oauth-setup.md` | Tabelle und Zahl der Formularfelder |
| `tests/unit/test_exapp_admin_settings.py` | Reihenfolge und Zahl der Felder, 14 wird 15 |
| `README.md`, `README.de.md`, `README.fr.md` | je eine Zeile in der Rechtetabelle |

- Dazu ein Hinweis: `tests/contract/test_write_promise_truth.py` hat eine eigene Schalterliste und bleibt grün, ohne `notes_update` zu sehen. Ohne Ergänzung prüft niemand, ob die README-Abschnitte das Werkzeug nennen.
- Der Audit-Eintrag gehört in denselben Commit wie die Registrierung.
- In `vulture_whitelist.py` ist nichts zu entfernen, `update_note` ist schon weg.

## Offen

- **DI-43-02 bis DI-43-05** unverändert. Zu DI-43-05: Zwischen Vergleich und Schreiben bleibt im Server ein kleines Restfenster.
- **DI-43-06** neu: der Zeittest oben.

## Nicht gemessen

- `update` lief nicht gegen eine Nextcloud, der Live-Beweis ist 43-20.
- Der Geheimnis-Scan lief nicht, weil er Env-Dateien liest. Es gibt keine Live-Ausgabe.

## Auth Gates

Keine.

## Known Stubs

Keine. `update` hat bis 43-15 keinen Aufrufer, das ist so geplant.

## Threat Flags

Keine Fläche außerhalb des Bedrohungsmodells. T-43-33 ist für `notes_read` erfüllt, der Teil für `notes_update` liegt in 43-15. Kein Paket installiert, pyproject.toml und uv.lock unverändert.

## Self-Check: PASSED

- Alle genannten Dateien stehen in HEAD, alle genannten Commits sind Vorfahren von HEAD.
- `commits: 10` ist mit `git rev-list --count` vom Planstart bis 8f0f229f gemessen, der Commit dieser Datei zählt nicht mit. Einer davon ist die Freigabe der Hauptsitzung (340fca5e).

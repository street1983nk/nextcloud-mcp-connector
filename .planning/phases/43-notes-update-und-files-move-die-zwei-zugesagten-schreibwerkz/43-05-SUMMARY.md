---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 05
subsystem: Messung Notes, M-N6 (Nebenwirkung von category und title) und M-N7 (readonly, Sperre, Kontingent)
tags: [meas-01, notes, m-n6, m-n7, a4, a9, d-43-03, superseded]
status: superseded
superseded_by: "43-25"
requires:
  - phase: 43-04
    provides: Notes-ETag in derselben Sekunde gemessen, Messrahmen e3e7d4bd und de03c728
provides:
  - BEFUND A4 43-05 (PUT mit nur content lässt Pfad, Titel, Kategorie und Dateibaum unberührt, 32 und 35, beide Anmeldewege)
  - BEFUND 43-05-01 (PUT mit category verschiebt und löscht leer gewordene Ordner, der gemessene Grund für D-43-03)
  - readonly auf nc32 (403, Positivkontrolle 200)
  - TIMEOUT heute=30.0 mit Quelle
  - Befunde 43-05-02 bis 43-05-05, die zur Erweiterung des Rahmens in 43-07 führten
  - der Rest von M-N7 und BEFUND A9-NOTES über 43-25
affects: [43-06 (Teil A der Spike-Doku), 43-13 (Notes-Produktcode, Vorbedingungen aus 43-25), 43-07 (Rahmen), Hauptsitzung]
tech-stack:
  added: []
  patterns:
    - "Halt nach 43-RULES I mit Teil-Commit, Rest in einem eigenen Plan mit denselben Zeilen und Prüfmustern"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-05-notes-nebenwirkung.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-05-notes-fehlerfaelle.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-05-nebenwirkung.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-05-nebenwirkung-fassung1.py.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "D-43-03 trägt: notes_update schreibt nur content (BEFUND A4 43-05)"
  - "Halt nach 43-RULES I wegen fehlender Wege für Freigabe, Sperre und Kontingent; Owner-Entscheid FREIGABE 43-05-luecken-umplanung: Rahmen in 43-07 erweitern, Rest in 43-25"
requirements-completed: []
commits: [8a62b13f, b3566eb2]
---

# Phase 43 Plan 05: Notes-Nebenwirkung und Notes-Fehlerfälle, Zusammenfassung

Ein PUT mit nur `content` lässt auf Notes 5.0.2 und 6.1.0 den Dateibaum unberührt, ein PUT mit `category` verschiebt die Datei und löscht leer gewordene Ordner. Damit trägt D-43-03. Die Fehlerfälle von M-N7 sind teils hier, vollständig erst in Plan 43-25 gemessen. Dieser Plan trägt `status: superseded` mit `superseded_by: "43-25"`: Task 1 ist hier erledigt, Task 2 und Task 3 hat 43-25 mit denselben Zeilen und Prüfmustern nachgemessen und an dasselbe Rohprotokoll angehängt, so dass 43-06 mit dieser Datei das ganze Bild des Notes-Fehlerteils hat.

## Teil 1 (dieser Plan)

| Task | Ergebnis | Beleg |
|---|---|---|
| Task 1, M-N6 | auf nc32 und nc35 unter AppAPI und App-Passwort erfüllt, `NOTES-NEBENWIRKUNG GLEICH appapi_basic=ja` | Commit `8a62b13f`, raw/43-05-notes-nebenwirkung.txt |
| BEFUND A4 43-05 | `nur_content_pfad_gleich=ja titel_gleich=ja kategorie_gleich=ja baum_gleich=ja`, vier Läufe, 32 und 35 | raw/43-ablauf.txt |
| BEFUND 43-05-01 | `category` verschiebt, zieht den Anhangsordner mit, löscht den leer gewordenen alten Ordner samt leer gewordenem Elternordner; ein vorhandener `title` bekommt den Zusatz `(2)` | raw/43-ablauf.txt |
| Task 2, readonly nc32 | 403 mit unverändertem Inhalt beim Eigentümer, Positivkontrolle mit Schreibrecht 200, beide Anmeldewege gleich | Commit `b3566eb2`, raw/43-05-notes-fehlerfaelle.txt |
| Task 3 | nur `TIMEOUT heute=30.0 quelle=src/mcp_connector/nextcloud/http.py:shared_client`, dazu `HALT A9-NOTES sperre_dauer_s=ungemessen` | Commit `b3566eb2` |

## Halt und Owner-Entscheid

43-05 hielt nach 43-RULES I an (`PLAN 43-05 halt` in raw/43-ablauf.txt). Die Befunde:

- **BEFUND 43-05-02:** auf nc35 keine Freigabe zwischen den zwei Messkonten, und der Rahmen ließ die Kennung des zweiten Kontos nirgends zu.
- **BEFUND 43-05-03:** keine Sperre durch einen zweiten Beteiligten im Rahmen (nc35 hat files_lock ohne Freigabe, nc32 Freigabe ohne files_lock).
- **BEFUND 43-05-04:** kein Weg zu einem vollen Kontingent ohne Kontokennung in argv.
- **BEFUND 43-05-05:** `SCHALTER` im Rahmen ohne `files_move`.

Der Owner entschied mit `FREIGABE 43-05-luecken-umplanung antwort=ja datum=2026-12-24`: den Rahmen in 43-07 um drei enge Wege erweitern (Freigabe, Sperre, Kontingent) und den Rest von 43-05 danach in 43-25 nachmessen. Der Notes-Produktcode beginnt erst mit gemessener Sperrdauer.

## Rest aus 43-25

Alle Zeilen stehen in raw/43-05-notes-fehlerfaelle.txt hinter den Zeilen von 43-05; Einzelheiten in 43-25-SUMMARY.md.

- **nc35:** Freigaben von Konto 1 an Konto 2; readonly 403 mit unverändertem Inhalt, Positivkontrolle 200; Sperre über files_lock 423 nach 4.4 s (AppAPI) und 4.5 s (App-Passwort), Nachbarnotiz 200 in 0.3 s; Kontingent 507 mit 1-KiB-Kontrolle 507, zurückgesetzt und gelesen; Gleichheitszeile `appapi_basic=ja`.
- **nc32:** Sperre über die transaktionale Sperre in 18 von 18 gültigen Runden 412 statt 423, erst nach dem Ende der Sperre, der PUT allein bis 18.5 s bei 25 s Sperre, ohne zu schreiben; Kontingent 507 mit 1-KiB-Kontrolle 507 im ersten nc32-Lauf, Nachkontrolle belegt das Zurücksetzen.
- **BEFUND A9-NOTES:** `sperre_dauer_s=18.5 timeout_heute=30.0 reicht=ja-nur-bis-25-s-gemessen folge=pruefen-in-43-13`, mit den Spannen je Instanz, Anmeldeweg und Sperrdauer. Für 43-13 stehen drei Vorbedingungen als Owner-Vorlage in raw/43-ablauf.txt (Zeilen `VORBEDINGUNG 43-13 a` bis `c`).

## Deviations from Plan

Siehe raw/43-ablauf.txt, Zeilen `ABWEICHUNG 43-05-01` bis `ABWEICHUNG 43-05-04`: Namen der Env-Dateien einmal per Glob gelistet (kein Inhalt), notesPath des Empfängers zeitweise geändert und wiederhergestellt, Rechte als OCS-Zahl, Fassung 2 des Messprogramms nach einem Abbruch an den ersten zwölf Zeichen eines Inhalts.

## Self-Check: PASSED

Die Commits `8a62b13f` und `b3566eb2` sind Vorfahren von HEAD; die vier Rohdateien des Plans liegen vor.

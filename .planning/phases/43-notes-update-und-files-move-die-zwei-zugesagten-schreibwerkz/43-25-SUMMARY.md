---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 25
subsystem: Messung Notes, Rest von M-N7 (readonly nc35, Sperre, Kontingent) und BEFUND A9-NOTES
tags: [meas-01, notes, m-n7, a9, files_lock, transaktionale-sperre, kontingent, messrahmen-8dee649a]
status: complete
requires:
  - phase: 43-05
    provides: Task 1 (M-N6, BEFUND A4 43-05), readonly nc32, TIMEOUT heute=30.0, Befunde 43-05-02 bis 43-05-05
  - phase: 43-07
    provides: Messrahmen mit Freigabe, Sperre und Kontingent; 2671e51e, berichtigt zu 8dee649a nach BEFUND 43-25-01
provides:
  - M-N7 auf nc35 vollständig (readonly 403/200, files_lock 423 nach 4.4 und 4.5 s, Kontingent 507 mit 1-KiB-Kontrolle)
  - Sperrdauer-Reihe auf nc32 (8, 15, 25 s, je drei Runden je Anmeldeweg, 412 statt 423, Wartezeit folgt der Sperre)
  - BEFUND A9-NOTES mit gemessenen Spannen je Instanz, Anmeldeweg und Sperrdauer
  - drei Vorbedingungen für 43-13 als Owner-Vorlage
  - Befunde 43-25-01 bis 43-25-05
affects: [43-06 (Teil A der Spike-Doku), 43-13 (Notes-Produktcode), 43-22 (Sperre auf nc32 für Files, Upload-Kontrolle), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Positivkontrolle des Sperrwegs vor jeder Sperrzeile: ein langsamer Upload allein muss mit 2xx ankommen"
    - "Runde einordnen statt verwerfen: PUT während der Sperre oder wartet bis zum Ende der Sperre"
    - "Prüfsumme beim Eigentümer nach jedem abgelehnten PUT, Positivkontrolle danach mit 200 und neuer Prüfsumme"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle-fassung1.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle-fassung2.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle-fassung3.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle-fassung4.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-25-fehlerfaelle-fassung5.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-05-SUMMARY.md
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-25-SUMMARY.md
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-05-notes-fehlerfaelle.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Eigentümer der Freigaben ist Konto 1, Empfänger Konto 2: der Rahmen lässt eine Freigabe nur vom ersten Konto mit dem Platzhalter des zweiten zu"
  - "BEFUND A9-NOTES nach Owner-Entscheid: reicht=ja-nur-bis-25-s-gemessen, folge=pruefen-in-43-13, der Timeout von 30.0 s wird nicht einfach angehoben"
  - "Vorbedingungen 43-13 a bis c sind Owner-Vorlage, kein Entscheid dieses Plans"
requirements-completed: []
actuals:
  tokens: 114868  # chars/4 über die hinzugefügten Zeilen der Rohdateien, Ablauf, Textkopien und SUMMARYs
  tasks: 3
  commits: 7  # Commits dieses Plans, mit dem Commit dieser SUMMARY
commits_rev_list_vor_summary: 13  # git rev-list --count 1d890d2e..a483efaa, davon sechs dieses Plans und sieben der Hauptsitzung
plan_head_before: 1d890d2ecd8d82c7cae60746d79b099f6ccf5a45
plan_head_after: a483efaacbad2ad548a7e261af6f625c0a6fa160
duration: 25.12.2026, 02:30 bis 06:35, mit sechs Owner-Entscheiden und einer Berichtigung des Rahmens durch die Hauptsitzung dazwischen
---

# Phase 43 Plan 25: Rest von M-N7 und BEFUND A9-NOTES, Zusammenfassung

Die Notes-API antwortet unter einer Sperre auf den zwei Kanten verschieden: Notes 6.1.0 auf nc35 unter files_lock mit 423 nach rund 4.5 s, wie RESEARCH 1.5 erwartet; Notes 5.0.2 auf nc32 unter einer transaktionalen Sperre mit 412, und erst wenn die Sperre endet, gemessen bis 18.5 s für den PUT allein bei 25 s Sperre. Ein abgelehnter PUT hat in keiner Runde geschrieben. Der Timeout von 30.0 s reicht für alle gemessenen Sperren bis 25 s; längere Sperren sind nicht gemessen. Dazu readonly und Kontingent auf beiden Kanten, mit Positivkontrollen und belegtem Zurücksetzen.

## Messergebnisse

| Messung | nc35 | nc32 |
|---|---|---|
| readonly | 403, beim Eigentümer unverändert; mit Schreibrecht 200 (beide Anmeldewege) | aus 43-05: 403 und 200 |
| Sperre | files_lock, 423, PUT 4.4 s (AppAPI) und 4.5 s (App-Passwort), Nachbarnotiz 200 in 0.3 s, danach gelöst und schreibbar | transaktional, 18 von 18 Runden 412, Typ wartet-bis-ende-der-sperre, PUT 8 s: 0.2 bis 3.7, 15 s: 8.3 bis 8.5, 25 s: 17.6 bis 18.5; nie geschrieben, danach 200 mit neuer Prüfsumme |
| Kontingent | 507, 1-KiB-Kontrolle 507, Standardkontingent zurück und gelesen | 507, 1-KiB-Kontrolle 507 (erster Lauf), Nachkontrolle nach BEFUND 43-25-05: occ nicht gesetzt, 1 KiB schreibt mit 201 |
| Gleichheit | `appapi_basic=ja`, 16 Felder | Sperre in jeder Runde gleich; im letzten vollen Lauf Gleichheitszeile nein nur an den vier Kontingentfeldern (BEFUND 43-25-05) |
| Auflage 1 | files_lock-Sperre unter AppAPI und App-Passwort gesetzt, durch raeume_auf mit App-Passwort gelöst (200), danach schreibbar | entfällt, kein files_lock |
| Kontingent-Lesart N33 | ohne Schlüssel Exit 1 ohne Ausgabe, gesetzt Exit 0 mit einer Zeile | ebenso |

**BEFUND A9-NOTES** (raw/43-05-notes-fehlerfaelle.txt): `sperre_dauer_s=18.5 timeout_heute=30.0 reicht=ja-nur-bis-25-s-gemessen folge=pruefen-in-43-13`, mit den Spannen je Instanz, Anmeldeweg und Sperrdauer. Der GET für den ETag vor dem PUT wartet auf nc32 rechnerisch mindestens weitere 3.5 bis 5.6 s; das ist abgeleitet, nicht gemessen.

## Vorbedingungen für 43-13 (Owner-Vorlage vor dem Notes-Produktcode, kein Entscheid)

- **a)** Bei einer Zeitüberschreitung meldet notes_update ehrlich "Ergebnis unklar, Notiz neu laden" und wiederholt den Write nie blind.
- **b)** Ein 412 auf nc32 wird dem Nutzer als "gesperrt oder inzwischen geändert" erklärt.
- **c)** Vorher messen, ob ein vom Client abgebrochener PUT unter einer Sperre nach dem Ende der Sperre doch noch schreibt, besonders wenn die Sperre den Inhalt nicht ändert. In 43-25 nicht gemessen.

## Befunde

| Befund | Inhalt | Stand |
|---|---|---|
| 43-25-01 | der langsame Upload der Fassung 2671e51e sendete ohne Kopf Host und brach vor dem ersten Byte ab | behoben in 8dee649a (546883af), review-4 freigabe=ja |
| 43-25-02 | die Dauerbedingung aus review-4 Punkt 5 war mit 19 Pausen bei 20 Stücken nie erfüllbar | Owner: 19/20 der eingestellten Dauer |
| 43-25-03 | 412 statt 423 auf nc32 | in der Reihe 18 von 18 bestätigt |
| 43-25-04 | der PUT wartet bis zum Ende einer 28-s-Sperre | Reihe 8, 15, 25 s; Typ wartet-bis-ende-der-sperre |
| 43-25-05 | Standardkontingent wirkte auf nc32 in einem Lauf verzögert, nach dem Setzen und nach dem Zurücksetzen | Ursache ungemessen; Nachkontrolle belegt das Zurücksetzen |

## Deviations from Plan

1. **Rollen der Freigabe getauscht:** Konto 1 besitzt und gibt frei, Konto 2 schreibt; der Rahmen lässt eine Freigabe nur vom ersten Konto zu. Auf nc32 eine eigene Freigabe mit Präfix `p43-` statt der aus 43-02, weil die transaktionale Sperre Pfade mit `p43-` verlangt.
2. **Mehrere Halte und Owner-Entscheide:** Halt nach BEFUND 43-25-01 (Rahmenberichtigung durch die Hauptsitzung, review-4, `FREIGABE lauf-mit-fassung-8dee649a`), nach 43-25-02 (`FREIGABE dauerbedingung-19-zwanzigstel`), nach 43-25-03 (`FREIGABE nachmessung-nc32-sperre-28s`), nach 43-25-04 (`FREIGABE nachmessung-nc32-sperrdauer-reihe`), nach 43-25-05 und vor A9 (`FREIGABE a9-notes-folge-und-kontingent-nachkontrolle`). Je Halt ein Commit mit Befund und Halt-Zeile.
3. **Sechs Fassungen des Messprogramms**, alle als Textkopie abgelegt (fassung1 bis fassung5 und die letzte unter dem Namen aus files_modified); files_modified nennt nur die letzte, die strengere Regel aus 43-RULES B gilt.
4. **Verify von Task 2 an zwei Stellen rot, nicht gelockert:** das Muster `NOTES-SPERRE nc=32 status=423 ... weg=transaktional|status=nicht-herstellbar` trifft die gemessene Antwort 412 nicht, und das Muster für `BEFUND A9-NOTES` verlangt `reicht=(ja|nein) folge=(keine|wert-anheben)`, während der Owner `reicht=ja-nur-bis-25-s-gemessen folge=pruefen-in-43-13` entschieden hat. Die zwei Zeilen tragen den gemessenen Stand und den Owner-Wortlaut.
5. **Die Gleichheitszeile `NOTES-FEHLERFAELLE GLEICH appapi_basic=ja nc=32`**, die das Verify findet, stammt aus dem ersten nc32-Lauf und deckt dort Kontingent und Einstellung; die Sperre ist in der Reihe je Runde gleich, die letzte Gleichheitszeile steht nur wegen BEFUND 43-25-05 auf nein.
6. STATE, ROADMAP und REQUIREMENTS nach 43-RULES B nicht angefasst; raw/43-freigaben.txt nur von der Hauptsitzung geschrieben.

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-11 | in 43-05 Teil 1 erledigt | 43-05-SUMMARY.md |
| T-43-12 | Wegwerfnotizen zweier Messkonten, Hashvergleich, kein Inhalt im Protokoll, eigene Freigaben mit Präfix `p43-` am Ende entfernt | CLEANUP-Zeilen, Geheimnisprüfung blockiert=0 |
| T-43-13 | in 43-05 Teil 1 erledigt | BEFUND A4 43-05 |
| T-43-62 | Sperre und Kontingent nur über die Wege des Rahmens, Zurücksetzen in jedem Ausgang, belegt durch Lesen | SPERRE geloest, KONTINGENT zurueckgesetzt, NACHKONTROLLE 43-25, keine Zustandsdatei |
| T-43-SC | kein Paket installiert | git diff --quiet 1d890d2e HEAD -- pyproject.toml uv.lock |

## Commits

Dieser Plan: `a78af13e` (nc35 und Kontingent nc32, Halt 43-25-01), `2a278dc2` (Upload mit 8dee649a, Halt 43-25-02), `8804f223` (412 nach 8.2 s, Halt 43-25-03), `e7c54579` (28-s-Sperre, Halt 43-25-04), `993292ff` (Reihe 8, 15, 25 s, Halt 43-25-05), `a483efaa` (Task 2: Nachkontrolle, BEFUND A9-NOTES, Gates), dazu der Commit dieser SUMMARY. Dazwischen die Hauptsitzung: `6ecbc21f`, `546883af`, `2bffc1c4` (Berichtigung und review-4 von 43-07), `b7cfcf0b`, `88ce21f4`, `e4d37510`, `a5b97b2c` (Owner-Freigaben).

## Gates

Zweiter voller Lauf vor dem Abschluss, alle Exit 0: unit 10398 bestanden, Budget 28/36 Werkzeuge und 19571/26975 Byte unverändert, ruff, format, pyright, vulture, Gesamtlauf 10433 Tests in 210 Dateien. Scan der Dateien von 43-07 (erster Lauf) und aller Dateien dieses Plans grün.

## Self-Check: PASSED

Die Commits des Plans sind Vorfahren von HEAD, die Rohdateien und Textkopien liegen vor, keine eigene Instanz läuft.

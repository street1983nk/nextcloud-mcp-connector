---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 04
subsystem: Messung des Notes-ETags in derselben Sekunde (M-N5, Annahme A3)
tags: [meas-01, notes, etag, gleiche-sekunde, a3, positivkontrolle, aba, nc32, nc35, appapi]
status: complete
requires:
  - phase: 43-03
    provides: Messrahmen e3e7d4bd und de03c728, Vorbild notes_ifmatch.py, ABBRUCH notes_if_match=nein
provides:
  - M-N5 gemessen auf nc35 (Notes 6.1.0) und nc32 (Notes 5.0.2), appapi und basic, je 20 Durchgänge
  - BEFUND A3 folge=vorsicht mit 53 Paaren in derselben Serversekunde und 0 gleichen ETags
  - SATZ A3 für docs/hardening*.md (43-20 nimmt die zweite SATZ-A3-Zeile nach der BERICHTIGUNG)
  - Positivkontrolle gleicher Inhalt, 12 von 12 Paaren in einer Sekunde mit gleichem ETag
  - ABA-Beobachtung, belegt auf nc32 mit gleichem modified (4 von 4 Folgen kehren zum Start-ETag zurück)
affects: [43-13 (Zweitprüfung auf die gleiche Sekunde als zusätzliche Vorsicht), 43-20 (Doku-Satz), Hauptsitzung (ABWEICHUNG Date-Kopf im Messprogramm, BEFUND 43-04-01)]
tech-stack:
  added: []
  patterns:
    - "Antwortkopf, den der Rahmen nicht behält, im eigenen Prozess ergänzen, nur nach Prüfung der Liste gegen die geprüfte Fassung"
    - "Gleiche Sekunde zweifach werten: Date-Regel des Plans und Regel des Hashs (gleiches modified)"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-04-notes-sekunde.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-04-sekunde.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-04-sekunde-fassung1.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-04-auswertung.py.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "A3 ist folge=vorsicht: die Zweitprüfung auf die gleiche Sekunde bei notes_update ist zusätzliche Vorsicht, keine Notwendigkeit"
  - "Der Date-Kopf wird im Messprogramm zur Behaltensliste des Rahmens ergänzt, die Rahmendateien bleiben byte-gleich (ABWEICHUNG, Einordnung durch die Hauptsitzung erbeten)"
  - "Am Planende laufen keine eigenen Container (43-RULES E ist strenger als die Erlaubnis, sie für 43-05 laufen zu lassen)"
requirements-completed: []
actuals:
  tokens: 39500
  tasks: 2
  commits: 2
commits_rev_list_seit_start: 6
plan_head_before: 4284eab2de944a190f9be6f0e043980391e23c1c
plan_head_after: de380d9746499d599d411a22c5d7175be2cecec2
duration: 24.12.2026, rund 12:20 bis 14:15 (davon gut 50 Minuten Warten auf das RAM-Tor und 8 Minuten Gesamtlauf-Gate)
completed: 2026-12-24
---

# Phase 43 Plan 04: Notes-ETag in derselben Sekunde gemessen, Zusammenfassung

Der Notes-ETag wechselt bei zwei Inhaltsänderungen in derselben Serversekunde immer: auf Nextcloud 35.0.0 mit Notes 6.1.0 und auf Nextcloud 32.0.15 mit Notes 5.0.2, unter AppAPI-Impersonation und App-Passwort, fielen 53 von 80 Paaren nach dem Date-Kopf in eine Sekunde, und in keinem blieb der ETag gleich. Schreibt man zweimal denselben Inhalt, bleibt er gleich. A3 ist damit `folge=vorsicht`: die Falle von `files_update` greift bei Notes nicht, die Zweitprüfung in 43-13 wird gebaut, aber als zusätzliche Vorsicht dokumentiert.

## Messergebnisse je Kante (Weg direkt)

| Kante | Paare | gleiche Sekunde (Date) | davon ETag gleich | gleiches modified | davon ETag gleich | Kontrolle gleicher Inhalt | ABA |
|---|---|---|---|---|---|---|---|
| nc35 appapi | 20 | 13 | 0 | (zusammen 26) | 0 | 3 von 3 gleich | Date-Wertung, siehe unten |
| nc35 basic | 20 | 11 | 0 | | 0 | 3 von 3 gleich | Date-Wertung, siehe unten |
| nc32 appapi | 20 | 14 | 0 | 15 | 0 | 3 von 3 gleich | 2 von 2 zurück |
| nc32 basic | 20 | 15 | 0 | 16 | 0 | 3 von 3 gleich | 2 von 2 zurück |

- `NOTES-SEKUNDE GLEICH appapi_basic=ja` auf beiden Instanzen (A2 für diese Messung).
- `BEFUND A3 etag_wechselt_in_gleicher_sekunde=ja gleiche_sekunde=53 davon_etag_gleich=0 folge=vorsicht instanzen=32,35 modified_gleich=57 davon_etag_gleich_modified=0`
- Satz für die Doku (zweite SATZ-A3-Zeile, nach einer BERICHTIGUNG der ersten): "Measured on 24 December 2026 against Nextcloud 32.0.15 with Notes 5.0.2 and Nextcloud 35.0.0 with Notes 6.1.0, under AppAPI and an app password: in 53 of 80 pairs two writes with different content fell into the same server second, and the Notes ETag changed in all 53, because Notes hashes the note content itself; writing the same content twice within one second kept the ETag equal in 12 of 12 pairs. The same-second check of notes_update is therefore an additional precaution, not a necessity as it is for files_update."
- Positivkontrollen: gleicher Inhalt zweimal (ETag gleich, 12 von 12 nach Date, 17 von 17 nach modified), Date-Kopf erreicht die Messung und ein unlesbarer Wert ergibt keine Sekunde (je Instanz `kontrolle=erkannt`), Auswertungsfunktion unterscheidet auf drei gepflanzten Zeilenmengen alle drei Lagen (`AUSWERTUNG A3 kontrolle=erkannt`), Geheimnis- und Ausgängekontrolle je Lauf.
- Beobachtung: der Date-Kopf kann eine Sekunde neben `modified` liegen (Dateizeit). Deshalb wertet die Auswertung zusätzlich nach gleichem `modified`, der Regel des Hashs; das Ergebnis ist dasselbe, 57 Paare, 0 gleiche ETags.
- ABA: A, B, A mit gleichem `modified` ergibt wieder den ETag von A (nc32, 4 von 4). Das ist der Preis jedes Inhaltshashs und lässt keinen fremden Inhalt durch. Auf nc35 werten die ABA-Zeilen nach Fassung 1 nur nach dem Date-Kopf (`etag_gleich_wie_start=nein`, weil in einer Date-Sekunde je eine Folge über die Dateisekunde fiel); der Lauf mit Fassung 2 auf nc35 endete am RAM-Tor. Ungemessen bleibt der unlesbare Inhalt, bei dem `generateContentEtag` einen leeren Wert hasht.
- CLEANUP 117 von 117 mit `geloescht=ja praefix_geprueft=ja`.

## Gates und Belege

| Gate | Exit | Zahlen |
|---|---|---|
| unit | 0 | 10398 bestanden, 35 übersprungen, 1 Warnung, 476 s |
| budget | 0 | 28 und 19571 im Standard, 36 und 26975 mit allen Schaltern (PR 95, BEFUND 43-04-01) |
| ruff | 0 | All checks passed |
| format | 0 | 1406 Dateien |
| pyright | 0 | 0 Fehler, 0 Warnungen |
| vulture | 0 | keine Ausgabe |
| gesamt | 0 | Zählkontrolle per --collect-only: 10433 Marken in 210 Dateien |

- `VERIFY 43-04 task1=0 task2=0`, `DIFFBEWEIS 43-04 fremd=0 produktcode=0`, `git diff --quiet 4284eab2 HEAD -- pyproject.toml uv.lock` Exit 0 (T-43-SC).
- SCAN mit Rahmen e3e7d4bd über alle fünf Dateien des Plans, nc35 und nc32: rot=0, Positivkontrolle erkannt.
- Docker: zwei Blöcke, je eine Instanz, `DOCKER zwischen eigene=0` nach jedem, `SCHALTER ende alle=aus`, `ADMIN-SPRACHE ende=en`, `DOCKER ende eigene=0`. nc32 lief nie neben `nc_app_mcp_connector`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Regel 3 - Blocker] Der Rahmen behält den Date-Kopf nicht**
- Gefunden in Task 1: `Antwort.kopf` trägt nur etag, content-encoding, content-type, content-length, vary, via, server.
- Fix: `notes_sekunde.py` ergänzt `date` in `_BEHALTEN` des geladenen Moduls, nur wenn die Liste genau die der geprüften Fassungen ist, sonst Abbruch. Rahmendateien byte-gleich, Positivkontrolle `KONTROLLE NOTES-SEKUNDE date-kopf`. Zeile `ABWEICHUNG 43-04 date-kopf-im-messprogramm` in raw/43-ablauf.txt; die Hauptsitzung möge einordnen, ob das so bleiben darf oder in den Rahmen gehört.

**2. [Regel 1 - Messgenauigkeit] Fassung 2 des Messprogramms**
- Im gültigen nc35-Lauf zeigte sich, dass Date und modified um eine Sekunde auseinanderliegen können. Fassung 2 zählt zusätzlich nach gleichem modified und schreibt beim ABA-Lauf die drei modified-Werte; Anfragen und Schwellen sind gleich. nc35 lief mit Fassung 1 (57563c6b), nc32 mit Fassung 2 (7e6f5cc0); beide Textkopien liegen vor.

### Abweichungen vom Wortlaut des Plans

1. Drei zusätzliche Textkopien nach 43-RULES B (Fassung 1, Fassung 2 als die geforderte Datei, Auswertung).
2. Zwei Messläufe endeten am RAM-Tor des Programms vor der ersten Anfrage (frei 3611676 und 4193288 KiB); gewartet wurde im Hintergrund, nichts gelockert.
3. Die erste SATZ-A3-Zeile mischte zwei Zählregeln (17 von 17 nach modified neben 53 nach Date); BERICHTIGUNG und eine zweite SATZ-A3-Zeile mit 12 von 12 folgen im append-only Rohprotokoll.
4. Der Auftrag erlaubte, die Container für 43-05 laufen zu lassen; 43-RULES E verlangt `DOCKER ende eigene=0`, die strengere Regel gilt, alles ist gestoppt.
5. `state.advance-plan`, `roadmap.update-plan-progress`, `requirements.mark-complete` nach 43-RULES B nicht ausgeführt.
6. `commits: 2` sind die Commits dieses Plans; `git rev-list --count 4284eab2..HEAD` ergibt 6, weil die Hauptsitzung während des Plans vier Planungs-Commits auf main gesetzt hat (a9c84fd6, e5b9bc81, 1826a15f, e797dbf6).

## Befunde

- **BEFUND 43-04-01:** Budget mit allen Schaltern 36 Werkzeuge und 26975 Bytes statt 35 und 26394 aus Abschnitt D, allein durch PR 95; der Standard ist byte-gleich. Die Hauptsitzung hat die Tabelle inzwischen nach D-43-10 ergänzt.
- **Lage im Arbeitsbaum:** Während des Plans lagen ungestagte Änderungen der Hauptsitzung an 43-07-PLAN.md, 43-RULES.md und raw/43-freigaben.txt im Arbeitsbaum; dieser Plan hat sie weder gestagt noch angefasst.
- **RAM:** der Rechner stand mehrfach knapp unter 4 GiB frei, ohne eigenen Verursacher; für 43-05 ist mit Wartezeit zu rechnen.

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-09 | nur drei zugelassene Lagen, mit Zahlen, Positivkontrolle gleicher Inhalt, Auswertung als Funktion mit gepflanzten Zeilenmengen | `BEFUND A3 ... folge=vorsicht`, `NOTES-SEKUNDE kontrolle=gleicher-inhalt etag_gleich=ja` je Kante, `AUSWERTUNG A3 kontrolle=erkannt` |
| T-43-10 | frische Wegwerfnotiz je Durchgang mit Präfix p43-, CLEANUP nach Präfixprüfung | 117 von 117 `CLEANUP ... geloescht=ja praefix_geprueft=ja` |
| T-43-SC | kein Paket installiert | `git diff --quiet 4284eab2 HEAD -- pyproject.toml uv.lock` Exit 0 |

Keine neue Angriffsfläche: kein Produktcode entstanden. Notizinhalte erscheinen in keiner Zeile, sie sind als Inhalt in der Geheimnisprüfung gemerkt (`blockiert=0` je Lauf).

## Known Stubs

Keine.

## Self-Check: PASSED

Die vier Rohdateien des Plans und diese SUMMARY liegen vor; die Commits 3a1fe892 und de380d97 sind Vorfahren von HEAD; `plan_head_after` ist vor dem Commit dieser SUMMARY gemessen, der SUMMARY-Commit kommt dazu.

---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 03
subsystem: Messung des Notes-Konfliktschutzes (M-N2, M-N3, M-N4, 412-Rumpf, A5)
tags: [meas-01, notes, if-match, etag, 412, kanarie, abort-kriterium, nc32, nc35, appapi]
status: complete
requires:
  - phase: 43-01
    provides: Messrahmen e3e7d4bd mit Lader, aufruf, Geheimnisprüfung und m-n1-Vorbild
  - phase: 43-02
    provides: Messinstanz nc32 mit AppAPI-Daemon manual_install (D-43-09), Rahmenfassung de03c728, Freigaben für den ersten appapi-Messlauf
provides:
  - M-N2 belegt auf nc32 und nc35, appapi und basic, der gequotete Validator wird mit 200 angenommen, der neue etag kommt aus dem Rumpf, der PUT trägt keinen ETag-Kopf
  - M-N3 belegt, der veraltete Validator gibt exakt 412 und die Notiz bleibt unverändert, gegengeprüft über den jeweils anderen Anmeldeweg
  - Falle 1 belegt, das blanke Token ohne Anführungszeichen gibt 412 auf allen vier Kanten
  - M-N4 belegt, If-Match Stern gibt 412 ohne Schreiben, der fehlende Kopf gibt 200 und überschreibt bedingungslos
  - 412-Rumpf trägt content und die Kanarie, aber kein message-Feld, auf beiden Instanzen (T-43-06-Messung)
  - A5 belegt, der künstliche 412 durch notes_client.get_note und ocs.parse_app_json bringt die Kanarie weder in message noch in hint, Länge 63
  - abort_notes_if_match() als Funktion mit Positivkontrolle, ausgewertet gegen die echten Rohzeilen, löst nicht aus (raw/43-03-abbruch.py.txt)
  - erste Impersonations-Messung auf nc32 über den Daemon manual_install, Rohform von daemon-liste und app-liste vorher gegen die Programmlesung geprüft
affects: [43-04 bis 43-05 (Notes-Messungen auf derselben Basis), 43-11 (412-Zweig und Negativtest nach NOTES-412-MELDUNG), 43-07 (abort_files_move nach dem Vorbild von abbruch.py), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS, Push, BEFUND 43-03-01)]
tech-stack:
  added: []
  patterns:
    - "Messprogramm als eigene Datei auf dem Lader des Rahmens: binde_lauf, lade_env, Protokoll, aufruf, gesichert; Kindprozesse nur über die Tabelle des Rahmens"
    - "Jeder Lauf über einen Wrapper, der die Prüfsumme des Rahmens vor dem Start misst (lauf.sh-Muster)"
    - "412-Rumpf nur im Programm auf Ja-Nein-Fragen untersucht, Kanariensuche mit Positivkontrolle auf gepflanztem und leerem Rumpf"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-03-notes-ifmatch.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-03-abbruch.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-03-notes-ifmatch.py.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "nc35 lief mit der Fassung e3e7d4bd, nc32 mit de03c728, wie die Freigaben und raw/43-02-review-1.txt es verlangen; beide Prüfsummen vor jedem Lauf gemessen"
  - "Die Textkopie des Messprogramms ist abgelegt, obwohl files_modified sie nicht nennt: 43-RULES B ist die strengere Regel"
  - "Der rote erste Gesamtlauf (eine Lastflocke des Konvertier-Arbeitsprozesses) steht als BEFUND 43-03-02 im Protokoll, die vollständige Wiederholung ohne jede Änderung ist grün"
requirements-completed: []
actuals:
  tokens: 21500
  tasks: 3
  commits: 2
plan_head_before: c99731b5b9d16266388a225bf885402440097286
plan_head_after: 94b1446783e656969a48926062268219efdca7d1
duration: 23.12.2026, 15:26 bis 17:05 (davon zweimal rund 7 Minuten Gesamtlauf-Gate)
completed: 2026-12-23
---

# Phase 43 Plan 03: Notes If-Match gemessen, Zusammenfassung

Der Konfliktschutz der Notes-API ist auf beiden Kanten (Nextcloud 32.0.15 mit Notes 5.0.2, Nextcloud 35.0.0 mit Notes 6.1.0) und beiden Anmeldewegen belegt: der gequotete Validator wird angenommen, der veraltete mit exakt 412 abgewiesen, der Stern matcht nie, der fehlende Kopf überschreibt bedingungslos, und der 412-Rumpf trägt den vollen Inhalt samt Kanarie, erreicht aber heute weder Fehlermeldung noch Hinweis unseres Clients (A5). `abort_notes_if_match()` ist Code mit Positivkontrolle und löst nicht aus: die Zusage an Harlekink (issue 58) ist technisch baubar wie geplant.

## Messergebnisse je Kante (Instanz x Anmeldeweg, Weg direkt)

| Messung | nc32 appapi | nc32 basic | nc35 appapi | nc35 basic |
|---|---|---|---|---|
| M-N2 gequoteter Validator | 200, etag neu, Inhalt byte-gleich | gleich | gleich | gleich |
| ETag-Kopf auf dem PUT | nein (etag nur im Rumpf) | nein | nein | nein |
| Falle 1, blankes Token | 412, nichts geschrieben | gleich | gleich | gleich |
| M-N3 veralteter Validator | 412, unverändert (über den anderen Weg gelesen) | gleich | gleich | gleich |
| M-N4 If-Match Stern | 412, nicht überschrieben | gleich | gleich | gleich |
| M-N4 ohne Kopf | 200, bedingungslos überschrieben, danach wiederhergestellt | gleich | gleich | gleich |
| 412-Rumpf | hat_content=ja, kanarie_im_rumpf=ja, hat_message=nein | gleich | gleich | gleich |

- `NOTES-IF-MATCH GLEICH appapi_basic=ja` und `NOTES-PUT GLEICH appapi_basic=ja` je Instanz (A2 für diese Messungen).
- `NOTES-412-MELDUNG kanarie_in_message=nein kanarie_in_hint=nein laenge=63`: der künstliche 412 mit voller Notiz durch `notes_client.get_note` und `ocs.parse_app_json` (httpx.MockTransport, in-process). Positivkontrolle: ein gepflanztes `message`-Feld mit der Kanarie erscheint in der Fehlermeldung. Das ist die Messung von A5 und die Vorlage für den Negativtest in 43-11.
- Positivkontrollen je Messung: verfälschter ETag-Kopf (fünf Varianten erkannt), Kanariensuche auf gepflanztem und leerem Rumpf, gepflanzte Zeilenmenge für das Abbruchkriterium, Geheimnis- und Ausgänge-Kontrolle je Lauf.
- Erster appapi-Messlauf auf nc32: vorher die Rohform von `occ app_api:daemon:list` und `app_api:app:list` gelesen und gegen die Programmlesung gehalten, deckungsgleich (Zeile `APPAPI32 43-03 rohform-vor-erstem-messlauf` in raw/43-ablauf.txt, Bedingung aus raw/43-02-review-1.txt). Die Zeile `EXAPP-IMAGE instanz=nc32 container=keiner aa_version=32.0.0 quelle=occ-app-list` stammt aus der Fassung de03c728.

## Abbruchkriterium

`abort_notes_if_match()` (raw/43-03-abbruch.py.txt) liest die Rohzeilen und löst nur dann nicht aus, wenn auf jeder Kante M-N2 200 liefert, der etag wechselt, der Inhalt der gesendete ist und M-N3 exakt 412 liefert; jede andere Lage, auch eine fehlende Zeile, löst aus. Positivkontrolle `ABBRUCH kontrolle=erkannt` (alle veraltet-Zeilen auf 200 gepflanzt). Echte Auswertung: `ABBRUCH notes_if_match=nein grund=m-n2-200-etag-gewechselt-inhalt-gesendet-m-n3-412-auf-allen-kanten`. Kein Produktcode entstanden (MEAS-01, F.8).

## Gates und Belege

| Gate | Exit | Zahlen |
|---|---|---|
| unit | 0 | 10238 bestanden, 35 übersprungen, 1 Warnung, 397 s |
| budget | 0 | 28 Werkzeuge und 19571 Bytes im Standard, 35 und 26394 mit allen Schaltern, unverändert |
| ruff | 0 | All checks passed |
| format | 0 | 467 Dateien |
| pyright | 0 | 0 Fehler, 0 Warnungen |
| vulture | 0 | keine Ausgabe |
| gesamt | 0 | Lauf 2 grün; Zählkontrolle per --collect-only: 10273 Marken in 206 Dateien; zum roten Lauf 1 siehe BEFUND 43-03-02 |

- `VERIFY 43-03 task1=0 task2=0 task3=0`, die drei automatischen Befehle des Plans wörtlich ausgeführt.
- `DIFFBEWEIS 43-03 fremd=0 produktcode=0`; `git diff --quiet c99731b5 HEAD -- pyproject.toml uv.lock` Exit 0 (T-43-SC, kein Paket installiert).
- Docker: je Block eine Instanz, RAM-Tor vor jedem Start grün (7,3 und 6,8 GiB frei), nach jedem Block `DOCKER zwischen eigene=0`, am Ende `DOCKER ende eigene=0`, `SCHALTER ende alle=aus`, `ADMIN-SPRACHE ende=en`. nc32 lief nie neben `nc_app_mcp_connector`.

## Deviations from Plan

### Auto-fixed Issues

**1. [Regel 3 - Blocker] Letzte Zeile von raw/43-ablauf.txt trug LF statt CRLF**
- Gefunden beim Eingangs-Gate: der Anhänge-Helfer verweigert ein Ziel, das nicht auf CRLF endet; die Zeile stammte aus dem D-43-09-Auftrag (committet in 940a06ef).
- Fix: ein Byte auf Bytes ergänzt (CR vor dem letzten LF), Inhalt unverändert; Skript fix_crlf_tail.py im Scratch.

### Abweichungen vom Wortlaut des Plans

1. **Textkopie des Messprogramms zusätzlich abgelegt** (raw/43-03-notes-ifmatch.py.txt): files_modified nennt sie nicht, 43-RULES B verlangt sie; die strengere Regel gilt.
2. **Zwei von Hand angehängte Protokollzeilen trugen zunächst geschätzte Uhrzeiten** (nc32-Start in Task 1). Als BERICHTIGUNG-Zeile im Rohprotokoll offengelegt und eingegrenzt; ab dann wurden alle Zeiten gemessen. Messwerte und Exit-Codes der Zeilen waren echt.
3. **`state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete`** nach 43-RULES B nicht ausgeführt; die Hauptsitzung pflegt diese Dateien. MEAS-01 bleibt bis 43-10 offen.
4. **nc32-Start per docker start von Hand**: der Rahmen verweigert `start` für compose-gesteuerte Instanzen; gestartet wurde nur mit `docker start` je Container, gestoppt über den Rahmen (wie in 43-02).

## Befunde

- **BEFUND 43-03-01 (Regelverstoß, offen für die Hauptsitzung):** Das Messprogramm und abbruch.py schreiben ihre deutschen Klammererläuterungen mit ASCII-Ersatz (ue, ss) statt echter Umlaute, gegen 43-RULES H; 18 Zeilen in raw/43-03-notes-ifmatch.txt, dazu die Textkopien. Aufgefallen nach dem Task-1-Commit. Das Rohprotokoll ist append-only und wurde nicht umgeschrieben; die Textkopien müssen der gelaufenen Fassung gleichen. Schlüsselwörter, Marker und Messwerte sind nicht betroffen. Künftige Messprogramme der Phase schreiben echte Umlaute; ob der Wortlaut nachgezogen wird, entscheidet die Hauptsitzung.
- **BEFUND 43-03-02 (Umfeld, kein Produktbefund):** Der erste Gesamtlauf war rot mit genau einem Fehlschlag: `test_convert_answers_from_the_worker_what_convert_sync_answers_in_process`, Zeitgrenze 30 s des Konvertier-Arbeitsprozesses überschritten. Derselbe Test war im unit-Gate dieses Plans 35 Minuten vorher grün; die vollständige Wiederholung ohne jede Änderung ist grün. Nichts gelockert.
- **Messbefund für 43-11:** Der 412-Rumpf trägt den vollen Notizinhalt (Kanarie nachgewiesen), und unser heutiger Fehlerpfad gibt davon nichts weiter, weil `parse_app_json` nur `payload.message` liest und eine Notiz kein solches Feld hat. Das ist Glück, kein Design; 43-11 nagelt es mit einem Negativtest fest und verwirft den 412-Rumpf ausdrücklich.

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-06 | 412-Rumpf nur im Programm auf drei Ja-Nein-Fragen untersucht, nie protokolliert; Kanarie im Programm erzeugt | `NOTES-412-RUMPF ... kanarie_im_rumpf=ja`, kein Rumpf in keiner Zeile, `GEHEIMNISPRUEFUNG ... blockiert=0` je Lauf |
| T-43-07 | nur Wegwerfnotizen mit Präfix p43-, Wiederherstellung nach dem Lauf ohne Kopf, CLEANUP nach Präfixprüfung | vier `CLEANUP ... geloescht=ja praefix_geprueft=ja`, `NOTES-PUT wiederhergestellt ... alter_inhalt=ja` |
| T-43-08 | Abbruchkriterium als Funktion mit Positivkontrolle statt Prosa | `ABBRUCH kontrolle=erkannt`, `ABBRUCH notes_if_match=nein grund=...`, raw/43-03-abbruch.py.txt |
| T-43-SC | kein Paket installiert | `git diff --quiet c99731b5 HEAD -- pyproject.toml uv.lock` Exit 0 |

Keine neue Angriffsfläche außerhalb des Bedrohungsmodells: es entstand kein Produktcode.

## Known Stubs

Keine.

## Self-Check: PASSED

Die vier Dateien des Plans liegen vor (raw/43-03-notes-ifmatch.txt, raw/43-03-abbruch.py.txt, raw/43-03-notes-ifmatch.py.txt, diese Datei). Die zwei Commits 4a8b12e3 und 94b14467 sind Vorfahren von HEAD; `commits: 2` und `plan_head_after` sind vor dem Commit dieser SUMMARY gemessen, der SUMMARY-Commit kommt dazu.

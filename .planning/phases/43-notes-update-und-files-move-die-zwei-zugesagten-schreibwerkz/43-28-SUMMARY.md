---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 28
subsystem: Messung Teil A auf der Untergrenze Nextcloud 33, Gegenprobe auf Nextcloud 35
tags: [meas-01, nupd-01, d-43-11, d-43-12, nc33, nc35, messrahmen-d6d54002, notes_nc33-3b, a9-notes-33, vorbedingung-c]
status: complete
requires:
  - phase: 43-27
    provides: NC33-Messinstanz, Rahmen 8e4ea63d, nc33.sh f6cbe6a4 für files-lock-an
provides:
  - "M-N1 direkt, M-N2, M-N3, M-N4, readonly und Kontingent auf NC33 unter AppAPI und App-Passwort"
  - "Transaktionale Reihe 18/18 auf NC33 und NC35, files_lock auf NC33, Brücke, Vorbedingung 43-13 c auf beiden"
  - "BEFUND A9-NOTES-33, BEFUND VORBEDINGUNG-C, BEFUND 43-28-01 bis 43-28-04"
  - "Rahmenfassung d6d54002 mit Upload.inhalt_sha256, Testdatei eeae9421, Mutationen 8d3f30af, Messprogramm 3b b650502e"
affects: [43-29 (Doku Teil A, Owner-Entscheid über die Meldungen von notes_update), 43-13 (Vorbedingungen a bis d), 43-22 (Rahmen d6d54002), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Prüfung des Eigentümerstands über den Hash, den der Rahmen vom eigenen Upload-Inhalt hält, statt über die Geheimnis-Sammlung"
    - "Positivkontrolle B8 vor jedem abgebrochenen PUT und Gegenprobe ohne Abbruch, die zeigt, dass der Aufbau ein spätes Schreiben sieht"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-28-notes-nc33.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-28-notes-nc33.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-28-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-28-test-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-28-mutationen.py.txt
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Kontingentblock nach FREIGABE kontingent-nachmessung-nc33 allein wiederholt, mit Warten bis zur Wirkung"
  - "Neue Rahmenfassung d6d54002 nach FREIGABE rahmen-umfang-43-28: genau das Feld Upload.inhalt_sha256, unabhängig geprüft und mit eigener Laufreigabe"
  - "Fassung 3 des Messprogramms verworfen zugunsten 3b: kein Zugriff auf die Geheimnis-Sammlung"
  - "Notes antwortet unter transaktionaler Sperre auf 33 und 35 mit 412 nach rund 6 s: Owner-Entscheid in 43-29"
  - "Ein abgebrochener PUT schreibt unter files_lock später: Vorbedingung 43-13 a ist notwendig"
metrics:
  duration: "25.12.2026 19:20 bis 26.12.2026 04:30 mit Halts und Wartezeiten auf Owner-Antworten und RAM"
  completed: 2026-12-26
actuals:
  tokens: 130000
  tasks: 3
  commits: 10
plan_head_before: be7cc090a388897ea0d54496dabe540479875071
plan_head_after: b4c7943ce43de1417142d5baa194058bebad8597
---

# Phase 43 Plan 28: Teil A auf Nextcloud 33 mit Gegenprobe auf Nextcloud 35 Summary

Auf der neuen Untergrenze Nextcloud 33 antwortet Notes unter einer transaktionalen Sperre mit 412 nach rund 6 s, unter files_lock mit 423 nach 4,4 s. Ein vom Client abgebrochener PUT schreibt unter files_lock doch noch, wenn die Sperre im Wiederholfenster gelöst wird. Nextcloud 35 verhält sich in beiden Punkten gleich. Die Konflikterkennung über If-Match trägt auf 33 unverändert.

## Ergebnisse

- **Task 1** (a7152b2c, 759a940f):
  - M-N1 direkt, M-N2, M-N3, M-N4 und readonly unter beiden Anmeldewegen erfüllt und gleich.
  - Der veraltete Validator wird nie angenommen, `ABBRUCH notes_if_match=nein umfang=nc33`.
  - Kontingent: im ersten Lauf ging die 1-KiB-Kontrolle unter AppAPI mit 201 durch (BEFUND 43-28-01, verzögerte Wirkung). Der freigegebene zweite Lauf wirkte nach 0,2 und 0,4 s, danach 507 und 507.
  - Zurückgesetzt und nachkontrolliert. Das Zurücksetzen wirkte diesmal verzögert.
- **Task 2** (a3352b40, 28b1f277, d7a52c78):
  - Die erste Reihe hielt an einer Prüfung des Messprogramms an (BEFUND 43-28-02: das Lesen des Eigentümers während der Sperre antwortet 423).
  - Neue Rahmenfassung d6d54002 mit `Upload.inhalt_sha256`: Tests 995/995, Mutationen 575/575, unabhängige Prüfung mit `freigabe=ja`.
  - Danach mit Fassung 3b:
    - Reihe 18/18 gültig, 412/18, PUT 6,2 bis 7,9 s, nie geschrieben.
    - `files-lock-an` genau einmal mit f6cbe6a4, Auflage 1 erfüllt.
    - files_lock 423 nach 4,4 s unter beiden Wegen, Brücke 412/2.
    - Vorbedingung c in vier Varianten.
- **Task 3** (b4c7943c):
  - NC35: Auflage 1 erfüllt, Reihe 18/18 gültig, 412/18, Vorbedingung c gleich wie auf 33.
  - A3: sha256 nach dem Upload gleich dem erwarteten in 38 von 38 Zeilen.
  - Befunde aus den Rohzeilen gezählt. Alle sieben Gates Exit 0, scan grün, DIFFBEWEIS fremd=0 produktcode=0.

## Befunde

| Kennung | Inhalt |
|---|---|
| BEFUND A9-NOTES-33 | 412 unter transaktionaler Sperre auf 33 und 35, 423 unter files_lock, größte PUT-Dauer 7,9 s, Timeout 30 s reicht, wie_nc32=nein, folge=owner-entscheid-in-43-29 |
| BEFUND VORBEDINGUNG-C | abgebrochener Write schreibt später: ja auf 33 und 35 (6/6 im Fenster, 0/6 nach dem Fenster, Gegenprobe 6/6), folge_fuer_a=notwendig |
| BEFUND 43-28-01 | Standardkontingent wirkt verzögert, beim Setzen und beim Zurücksetzen |
| BEFUND 43-28-02 | Lesen des Eigentümers während der transaktionalen Sperre antwortet 423 |
| BEFUND 43-28-03 | art=server: 412 statt 423 unter transaktionaler Sperre, an der Sperrart, nicht an der Version |
| BEFUND 43-28-04 | art=server: abgebrochener PUT schreibt nach dem Lösen im Fenster |

## Deviations from Plan

Alle als ABWEICHUNG, BEFUND oder PLAN-halt in `raw/43-ablauf.txt`:

1. **43-28-01:** Die Vorbedingung nennt die Zeile `FASSUNG messrahmen-43-26`. Die freigegebene Fassung steht in der Nachfolgezeile `-nacharbeit`.
2. **43-28-02:** Der Rahmen schreibt `KONTROLLE wege-43-07` statt `wege-43-26`. Alle verlangten Felder sind da; verify lief mit dieser Marke.
3. **43-28-03 (eigener Fehler):** Ein Messlauf startete ohne Instanz (Semikolon statt &&). Er brach vor jeder Anfrage ab und ist keine Messung.
4. **Halts nach 43-RULES I, jeweils mit Owner-Freigabe fortgesetzt:**
   - Kontingent (FREIGABE kontingent-nachmessung-nc33).
   - Prüfung des Eigentümerstands (FREIGABE reihe-fassung-3-nc33). Fassung 3 wurde vom Auto-Modus abgelehnt und verworfen.
   - Neue Rahmenfassung (FREIGABE rahmen-umfang-43-28, unabhängige Prüfung, FREIGABE lauf-mit-fassung-d6d54002, scan-ausnahmen-43-28).
5. **Messprogramm:** Es entstand in vier Fassungen (1, 2, 3 verworfen, 3b). Die Textkopie trägt 3b; 1 und 2 stehen in a7152b2c und 759a940f.
6. **Vorbedingung c, transaktional:** Der Eigentümer liest frühestens 4 s nach dem Ende des Uploads statt starr nach 12 s, weil die Sperre erst nach 15 s endet. Das steht in der ENTSCHEIDUNGSREGEL.
7. **43-RULES B geht vor execute-plan:** STATE.md, ROADMAP.md und REQUIREMENTS.md sind nicht geschrieben. Commits ohne Trailer; die verlangte Zeile Claude-Session ist nach 43-RULES B weggelassen.

## Auth Gates

Keine.

## Known Stubs

Keine.

## Threat Flags

Keine neue Fläche außerhalb des Bedrohungsmodells. T-43-68: Sperren gelöst, Kontingent zurück, Freigaben und Ordner entfernt, keine Zustandsdatei. files_lock bleibt auf nc33 an, als Zustand der Instanz benannt. T-43-69: kein Notizinhalt in einer Zeile, nur Prüfsummen. T-43-SC: kein Paket installiert.

## Self-Check: PASSED

- Die Dateien unter key-files liegen vor.
- Die Commits a7152b2c, 759a940f, a3352b40, 28b1f277, d7a52c78 und b4c7943c liegen in HEAD.
- verify von Task 2 und Task 3 Exit 0, mit der Marke aus Abweichung 2.
- `docker ps` ist am Ende leer.

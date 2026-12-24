---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 01
subsystem: Messrahmen der Phase 43 und erste Messung M-N1 (ETag von Notes auf Nextcloud 35)
tags: [meas-01, messrahmen, m-n1, notes, etag, harp, appapi, geheimnispruefung, nc35]
status: complete
requires:
  - phase: 42-release-0-10-1 (Stand 0.10.1, Tag v0.10.1, Eingangs-Gate dieser Phase)
    provides: der ausgelieferte Stand, gegen den die Phase misst
provides:
  - gemessene Ausgangszahlen der Phase (28 und 35 Werkzeuge, 19571 und 26394 Bytes, Kanarie 31)
  - Messrahmen der Phase als Textkopie raw/43-01-messrahmen.py.txt (3111 Zeilen, sha256 9734b120), dazu Testdatei und Mutationslauf als Textkopien
  - M-N1 auf Nextcloud 35.0.0.10 mit Notes 6.1.0 belegt, beide Anmeldewege, direkter Weg und Produktionsweg, Negativkontrolle 401
  - A1 belegt, der ETag-Kopf kommt über HaRP und den Reverse Proxy unverändert an
  - vier unabhängige Nachprüfungen des Rahmens als raw/43-01-review-1.txt bis raw/43-01-review-4.txt
affects: [43-02 bis 43-10 (alle Mess-Pläne benutzen diesen Rahmen), 43-03 (N16, N17, N19, N21, N22 vor dem ersten Messprogramm schließen, das den Lader importiert), 43-11 (POST von Notes trägt keinen ETag-Kopf), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS, Push)]
actuals:
  tokens: 159358
  tasks: 3
  commits: 1
plan_head_before: 50c874b6cee119d336263c3a16bc280676518275
plan_head_after: 0ea2959387db614dea8b39ec61da8247c2096d6b
tech-stack:
  added: []
  patterns:
    - "Das Messprogramm liest die Env-Datei seiner Instanz selbst über eine feste Tabelle; kein Shell-Befehl nennt eine Env-Datei (D-43-07)"
    - "Jede Zeile läuft vor dem Schreiben durch die Geheimnisprüfung, das Rohprotokoll bekommt die Zeilen eines Laufs ganz oder gar nicht"
    - "Kindprozesse starten nur aus einer festen Tabelle von Befehlsformen"
    - "Vor jedem Start des Rahmens misst ein Hüllskript Prüfsumme und Zeilenzahl und startet nur bei Gleichheit"
    - "Das RAM-Tor wird abgewartet, nie umgangen: eigene Proben vor dem Start, das Tor des Rahmens misst danach selbst"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-freigaben.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-notes-etag.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-test-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-mutationen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-review-1.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-review-2.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-review-3.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-01-review-4.txt
  modified: []
key-decisions:
  - "Der Rahmen startet für M-N1 nur vier der sieben eigenen Container (Nextcloud, HaRP, Caddy, ExApp); Test-Issuer, Greenmail und Registry bleiben beendet, weil die Messung sie nicht braucht"
  - "Kein scan der Commit-Dateien gegen die echte Env-Datei: weder der Plan noch 43-RULES schreiben ihn vor, und scan lädt eine Env-Datei"
  - "Keine eigene FREIGABE-Zeile für den ersten Lauf mit Env-Datei geschrieben, weil die Antwort des Owners nur aus dem Auftrag der Hauptsitzung bekannt ist"
  - "Der Commit von Task 3 trägt neun Dateien statt der drei des Plans: die zwei weiteren Textkopien und die vier Nachprüfungen kommen nach dem Auftrag der Hauptsitzung dazu"
requirements-completed: []
duration: Fortsetzung vom 22.12.2026, 17:02 bis 17:35; der Plan lief über mehrere Sitzungen desselben Tages
completed: 2026-12-22
---

# Phase 43 Plan 01: Messrahmen und M-N1, Zusammenfassung

Der Messrahmen der Phase ist auf einer Messung über die ganze Strecke bewiesen: auf Nextcloud 35.0.0.10 mit Notes 6.1.0 liefert `GET /notes/{id}` einen ETag-Kopf in Anführungszeichen, das Rumpffeld `etag` trägt denselben Wert ohne Anführungszeichen, und das gilt unter AppAPI-Impersonation wie unter App-Passwort, direkt wie über HaRP.

## Was dieser Plan geliefert hat

### Task 1: Eingangs-Gate und Startzahlen (Commit 640db1cf, frühere Sitzung)

Eingangs-Gate grün, Startzahlen gemessen: 28 Werkzeuge im Standard, 35 mit allen Schaltern, 19571 und 26394 Bytes, größtes Werkzeug `files_upload` mit 1398 Bytes, Kanarie 31. Die Divergenz von `main` war vor dem Planstart von der Hauptsitzung per Rebase aufgelöst; die Verify-Klausel dazu ist als Abweichung protokolliert (`ABWEICHUNG 43-01 verify-klausel=main-ff-oder-freigabe`).

### Task 2: Messrahmen und M-N1 (kein eigener Commit, wie im Plan)

Der Rahmen `messrahmen.py` wurde in früheren Sitzungen geschrieben und nach vier unabhängigen Nachprüfungen dreimal gehärtet (Positivliste fester Befehlsformen, Siegel über die gehaltenen Werte, 340 Kontrollen, 204 Mutationen). Gefahren wurde genau die freigegebene Fassung, sha256 `9734b120c9b5a6975a18f051be8d5a3ccce192367def551053a10ea1439da617`, 3111 Zeilen; die Summe wurde vor jedem der fünf Starts gemessen und war nach jedem Lauf dieselbe.

| Lauf | Zeit | Exit | Ergebnis |
|---|---|---|---|
| `start --instanz nc35` | 17:03:29 bis 17:03:41 | 0 | viermal `docker start` mit Exit 0, drei Container healthy, Caddy ohne Gesundheitsprüfung, Endpunkt ohne Anmeldung 401 beim ersten Versuch |
| `m-n1 --instanz nc35` | 17:05:25 bis 17:05:35 | 0 | 24 Zeilen, keine blockiert, `MESSUNG M-N1 ... erwartung=erfuellt` |
| `endzustand --instanz nc35` | 17:06:07 bis 17:06:10 | 0 | `SCHALTER ende alle=aus`, `ADMIN-SPRACHE ende=en` |
| `stop --marke zwischen` | 17:06:18 bis 17:06:22 | 0 | viermal `docker stop` mit Exit 0, `DOCKER zwischen eigene=0 laufend=0` |
| `lage --marke ende` | 17:24:29 bis 17:24:30 | 0 | `DOCKER ende eigene=0 laufend=0` |

Die Zeilen von M-N1, wörtlich aus `raw/43-01-notes-etag.txt` (vom Rahmen nach seiner Geheimnisprüfung geschrieben):

```
NOTES-ETAG auth=appapi weg=direkt status=200 kopf=dce9ccca rumpf=dce9ccca gleich=ja kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja content_encoding=gzip kanarie_im_rumpf=ja ziel=NC_MCP_URL client=httpx-0.29.0 zeit=2026-12-22T17:05:29
NOTES-ETAG auth=basic weg=direkt status=200 kopf=dce9ccca rumpf=dce9ccca gleich=ja kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja content_encoding=gzip kanarie_im_rumpf=ja ziel=NC_MCP_URL client=httpx-0.29.0 zeit=2026-12-22T17:05:29
NOTES-ETAG auth=appapi weg=produktion status=200 kopf=dce9ccca rumpf=dce9ccca gleich=ja kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja content_encoding=gzip kanarie_im_rumpf=ja ziel=http://caddy client=httpx-0.29.0 zeit=2026-12-22T17:05:30
NOTES-ETAG auth=basic weg=produktion status=200 kopf=dce9ccca rumpf=dce9ccca gleich=ja kopf_form=gequotet kopf_anzahl=1 rumpf_gequotet=nein rumpf_hex32=ja content_encoding=gzip kanarie_im_rumpf=ja ziel=http://caddy client=httpx-0.29.0 zeit=2026-12-22T17:05:31
NOTES-ETAG GLEICH appapi_basic=ja direkt=(200,gequotet,ja)/(200,gequotet,ja) produktion=(200,gequotet,ja)/(200,gequotet,ja) etag_aller_laeufe_gleich=ja laeufe=4
NOTES-ETAG negativkontrolle status=401 kopf=keiner weg=direkt auth=appapi secret=falsch rumpf_hat_etag=nein kanarie_im_rumpf=nein zeit=2026-12-22T17:05:33
NOTES-ETAG negativkontrolle status=401 kopf=keiner weg=produktion auth=appapi secret=falsch rumpf_hat_etag=nein kanarie_im_rumpf=nein zeit=2026-12-22T17:05:34
NOTES-ETAG nach-negativkontrolle auth=appapi weg=direkt status=200 etag_unveraendert=ja
```

Die Zeile `NOTES-ETAG GLEICH` trägt in der Datei zusätzlich eine erklärende Klammer; sie ist hier weggelassen, sonst sind die Zeilen unverändert.

Urteil gegen die Abnahme von Task 2: erfüllt, alle neun Klauseln des automatischen Verify einzeln mit Exit 0.

- M-N1 auf beiden Anmeldewegen mit `gleich=ja`, Gleichheitszeile `appapi_basic=ja`.
- Produktionsweg belegt, A1 belegt: der Kopf kommt aus dem ExApp-Container gegen `http://caddy` in Anführungszeichen an. Eine Zeile `BEFUND A1` gibt es nicht.
- Negativkontrolle 401 ohne ETag auf beiden Wegen; danach derselbe ETag wie zuvor.
- Positivkontrolle des Rahmens: fünf verfälschte Köpfe am gemessenen Wert, fünf erkannt (`kontrolle=erkannt`); `exapp_impersonation.log` nennt das Messkonto in 2 von 2 erwarteten Zeilen.
- `NC-VERSION nc35 ist=35.0.0.10 notes=6.1.0`, `CLEANUP ... geloescht=ja praefix_geprueft=ja`, `RAM frei_kib=4617652 ergebnis=ok`.

Die zwei Abbruchkriterien der Phase greifen an dieser Messung nicht: `abort_notes_if_match()` wertet erst M-N2 mit M-N3 aus, `abort_files_move()` erst M-F1 mit M-F2. M-N1 liefert dafür die Voraussetzung, einen ETag in der erwarteten Form.

### Task 3: Rahmen sichern und Gates (Commit 0ea29593)

Die drei Textkopien sind bytegleich zu ihren Quellen im Scratch (ohne CR dieselbe sha256). Die sieben Gates am Planende, alle Exit 0:

| Gate | Exit | Zahlen |
|---|---|---|
| unit | 0 | 10238 passed, 35 skipped, 1 warning, 520.21 s |
| budget | 0 | 26394 Bytes und 35 Werkzeuge mit allen Schaltern, 19571 Bytes und 28 Werkzeuge im Standard |
| ruff | 0 | All checks passed |
| format | 0 | 467 Dateien |
| pyright | 0 | 0 errors, 0 warnings, 0 informations |
| vulture | 0 | keine Ausgabe |
| gesamt | 0 | 10273 Marken, davon 10238 bestanden und 35 übersprungen, kein F, kein E; `--collect-only` zählt 10273 Tests in 206 Dateien |

`DIFFBEWEIS 43-01 fremd=0 produktcode=0`: `git diff --quiet 2117461311d6 HEAD -- src tests scripts docs` mit Exit 0, ebenso für `pyproject.toml` und `uv.lock`. Dash-Prüfung mit Positivkontrolle auf allen neun Dateien des Commits ohne Treffer, Umlaut-Audit auf `raw/43-01-notes-etag.txt` (49 Zeilen) und auf den 40 angehängten Zeilen von `raw/43-ablauf.txt` ohne Fehler.

## Docker und Endzustand

- Vorher (17:02:36): die sieben eigenen Container beendet vorhanden, die zwei fremden Findling-Container beendet, nichts läuft.
- Gestartet nur mit `docker start` über den Rahmen: `nc35-nc`, `nc35-harp`, `nc35-caddy` und der ExApp-Container. Gestoppt nur mit `docker stop` über den Rahmen. Kein `up`, kein `down`, kein `rm`, kein `volume rm`, nichts an fremden Containern.
- Nachher (17:06:22 und 17:24:30): dieselben sieben eigenen und zwei fremden Container, alle beendet. `DOCKER ende eigene=0`, `SCHALTER ende alle=aus`, `ADMIN-SPRACHE ende=en`.
- Der Rahmen war bis zu diesem Lauf nur gegen Attrappen der Docker-Ausgaben geprüft. Jede echte Antwort hatte die Form, die er erwartet; es gab keinen Abbruch.

## Deviations from Plan

### Auto-fixed Issues

Keine. Es wurde kein Code geändert, weder im Repo noch am Rahmen.

### Abweichungen vom Wortlaut des Plans

**1. Umfang des Commits von Task 3**
- **Gefunden in:** Task 3
- **Sachverhalt:** Der Plan nennt drei Dateien, der Commit trägt neun: zusätzlich die Textkopien der Testdatei und des Mutationslaufs und die vier Nachprüfungen.
- **Grund:** Auftrag der Hauptsitzung; die Dateien sind die Belege der Härtung nach D-43-07 (e).
- **Commit:** 0ea29593

**2. RAM-Tor nach dem Start**
- **Gefunden in:** Task 2
- **Sachverhalt:** Nach dem Start der vier Container lag der freie Speicher rund eine Minute unter der Schwelle (kleinster Wert 4027864 KiB). `m-n1` wurde erst nach zwei Proben in Folge über 4350000 KiB gestartet; das Tor des Rahmens hat danach selbst 4617652 KiB gemessen. Es wurde nicht umgangen.

**3. Kein scan vor dem Commit**
- **Sachverhalt:** Das Kommando `scan` des Rahmens ist nicht gelaufen. Weder Task 3 noch 43-RULES verlangen es, und es lädt eine Env-Datei.

**4. Schritte aus execute-plan.md übersprungen**
- **Sachverhalt:** `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` wurden nach 43-RULES B nicht ausgeführt. MEAS-01 ist mit diesem Plan allein nicht erfüllt und bleibt bis 43-10 offen, deshalb steht `requirements-completed` leer.

**5. Messung der Commits**
- **Sachverhalt:** Eine Ledger-Datei des Plans gab es nicht, der Plan lief über mehrere Sitzungen. `plan_head_before` ist der HEAD am Beginn dieser Fortsetzung, `commits: 1` ist `git rev-list --count` von dort bis zum Schreiben dieser Datei. Über den ganzen Plan tragen sechs Commits die Kennung `(43-01)`: 640db1cf, a551c16f, cd4676c0, 8e42e080, a4f6ae37 und 0ea29593; der Commit mit dieser Datei kommt dazu.

## Befunde, nur gemeldet

- **BEFUND 43-01-07:** Das Löschen der einzigen Notiz einer Kategorie nimmt den Kategorieordner mit (PROPFIND davor 207, danach 404), ohne dass der Rahmen ihn löscht.
- **BEFUND 43-01-08:** `nc35-nc` endet nach `docker stop` mit Zustand Exited (137), der Befehl selbst meldet Exit 0. Ob das dem Datenbestand schadet, ist unbelegt.
- **BEFUND 43-01-09:** Der Kopfkommentar des Rahmens sagt noch, keine Fassung sei gegen eine Instanz gelaufen. Die Datei ist auf ihre Prüfsumme festgelegt und wurde nicht angefasst.
- **BEFUND 43-01-10:** Die Antwort auf das Anlegen einer Notiz trägt keinen ETag-Kopf.
- Der Produktionsweg lief in dem ExApp-Image, das der Bootstrap am Vormittag aus dem damaligen HEAD gebaut hat (Kennung beginnt mit 341ca8862f3f), nicht in dem vom 16.12.2026.

## Unbelegt

- Eine Prüfung der neun Commit-Dateien gegen die echten Env-Werte (kein scan gelaufen).
- M-N1 auf Nextcloud 32; das ist Sache von 43-02 und der folgenden Pläne.
- Die Befehlsform des Rahmens für `scan` (`git ls-files`) ist nie gelaufen.
- Die offenen Hinweise N16 bis N22 der vierten Nachprüfung; N16, N17, N19, N21 und N22 sind nach D-43-07 vor 43-03 zu schließen.
- In `raw/43-freigaben.txt` steht keine Zeile für die Freigabe des ersten Laufs mit Env-Datei.

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-01 | Geheimnisprüfung vor jedem Schreiben, ETags auf acht Zeichen | `GEHEIMNISPRUEFUNG lauf=m-n1 zeilen=23 blockiert=0 werte=34 formen=176`, Kontrolle im Lauf `kontrolle=erkannt` |
| T-43-02 | Aufräumen nur nach Prüfung des Präfixes | `CLEANUP ... geloescht=ja praefix_geprueft=ja status_loeschen=200 notiz_danach=404` |
| T-43-03 | Protokoll nur in die Datei, Positivkontrolle | fünf von fünf verfälschten Köpfen erkannt |
| T-43-SC | kein Paket installiert | `git diff --quiet` für `pyproject.toml` und `uv.lock` mit Exit 0 |

Keine neue Angriffsfläche außerhalb des Bedrohungsmodells: es entstand kein Produktcode.

## Known Stubs

Keine.

## Self-Check: PASSED

Elf Dateien vorhanden, sechs Commits mit der Kennung (43-01) sind Vorfahren von HEAD.

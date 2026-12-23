---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 02
subsystem: Messinstanz Nextcloud 32 und Versionslage beider Kanten (M-N8, sabre-Teil von M-F10)
tags: [meas-01, nc32, nc35, m-n8, notes, api_version, sabre, compose, appapi]
status: complete
requires:
  - phase: 43-01
    provides: Messrahmen in der freigegebenen Fassung e3e7d4bd mit m-n8, dem Soll für nc32 und dem scan
provides:
  - eigene Messinstanz Nextcloud 32.0.15 mit Notes 5.0.2 (compose.nc32.yml), nach dem Soll des Messrahmens, gestoppt
  - zwei Messkonten auf nc32 mit einer Freigabe ohne und einer mit Schreibrecht
  - M-N8 auf beiden Kanten, beide Notes-Linien nennen api_version 0.2,1.3,1.4, check_api_version lässt sie durch
  - sabre/dav 4.7.0 auf beiden Kanten, gelesen aus composer.lock (A13)
  - A12 belegt, die 32 ist herstellbar
affects: [43-03 bis 43-09 (Messungen auf der unteren Kante, bisher nur unter App-Passwort), 43-09 (Rechte der Lesefreigabe unterscheiden sich), Hauptsitzung (Entscheid AppAPI auf nc32 vor 43-03, Bremse gegen Rateversuche auf nc32, STATE, ROADMAP, REQUIREMENTS, Push)]
actuals:
  tokens: 8687
  tasks: 3
  commits: 7
plan_head_before: 232d6bcffb49ad2783af3df1d0e0af1e46053e43
plan_head_after: 42864243622ae9aba56ce47216118d17e594da51
tech-stack:
  added: []
  patterns:
    - "Aufbauskript mit Zeitgrenze je Schritt und einer Zeile je Schritt, vor dem einen echten Lauf gegen Attrappen geprobt"
    - "Zugangsdaten gehen nur über die Standard-Eingabe an occ und curl, die Verbindungsdatei schreibt allein das Skript"
    - "Je Instanz einzeln: start, m-n8, stop; das Speichertor vor jedem Start und jeder Messung"
key-files:
  created:
    - compose.nc32.yml
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-02-instanzen.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-02-nc32.sh.txt
  modified:
    - .gitignore
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-freigaben.txt
key-decisions:
  - "Die Freigaben heißen wie in Phase 30 (/spike30-share-ro, /spike30-share-rw), Besitzer spike30b, Empfänger spike30a"
  - "Der Healthcheck der Nextcloud trägt zusätzlich start_period 300s, von der Hauptsitzung angenommen"
  - "Die Bremse gegen Rateversuche auf nc32 blieb an: der Plan nennt sie nicht, also Meldung statt Eingriff"
requirements-completed: []
duration: 23.12.2026, 05:29 bis 06:02 (Halt am Speichertor) und 06:24 bis 06:45
completed: 2026-12-23
---

# Phase 43 Plan 02: Die untere Kante als Messinstanz, Zusammenfassung

Nextcloud 32.0.15 mit Notes 5.0.2 steht als eigene Messinstanz nach dem Soll des Messrahmens. M-N8 ist auf beiden Kanten erfüllt: Notes 5.0.2 und Notes 6.1.0 nennen dieselbe `api_version` 0.2, 1.3 und 1.4, und beide Kanten tragen sabre/dav 4.7.0.

## Ergebnis M-N8

| Kante | Nextcloud | Notes | api_version | check_api_version | sabre/dav | Anmeldung | Exit |
|---|---|---|---|---|---|---|---|
| nc32 | 32.0.15 (32.0.15.1) | 5.0.2 | 0.2, 1.3, 1.4 | lässt durch | 4.7.0, composer.lock | App-Passwort | 0 |
| nc35 | 35.0.0 (35.0.0.10) | 6.1.0 | 0.2, 1.3, 1.4 | lässt durch | 4.7.0, composer.lock | AppAPI und App-Passwort, gleich | 0 |

- `VERSION-KONTROLLE` auf beiden Kanten `gleich=ja` (32.0.15 und 35.0.0).
- `check_api_version` wurde mit den gemessenen Listen selbst aufgerufen. Die Gegenprobe mit 0.2 und 2.0 lehnt sie ab.
- Messschritt S1: die Lock-Datei liegt im Container und führt sabre/dav. Der Kopf `X-Sabre-Version` lieferte auf keiner Kante eine verwertbare Version.
- Messschritt S2: das Feld ist auf der 32 eine Liste von Versionsnummern mit einer Generation 1.

## Was dieser Plan geliefert hat

### Task 1: die Instanz

- `compose.nc32.yml`: Container `nc32-mcp-nc`, `nc32-mcp-harp`, `nc32-mcp-caddy`, Port `127.0.0.1:8083`, Netz `nc-mcp-nc32-net` (172.31.42.0/24), zwei eigene Volumes, Image `nextcloud:32.0.15-apache`.
- Erster Anlauf 05:29 bis 06:02: Halt am Speichertor, sieben Proben unter der Schwelle, nichts angelegt.
- Zweiter Anlauf: Speichertor mit 8815184 KiB grün, `docker pull` Exit 0, Vorprüfung wiederholt und frei, Aufbauskript einmal gestartet, Exit 0 in 49 Sekunden, sieben Schritte ok.
- `SOLL nc32 ... gleich=ja`, `VOLUMES ... gleich=ja` (60 fremde), `TOPOLOGIEN ... gleich=ja` (9 andere Container), nach dem Aufbau und am Planende.
- Danach nur `docker start` und `docker stop`. `docker compose up` ist für nc32 genau einmal gelaufen.

### Task 2: beide Kanten gemessen

Nacheinander, nie zwei Instanzen zugleich, jeder Lauf mit der Fassung `e3e7d4bd` und Prüfsumme vor und nach dem Start. `endzustand` auf nc35: alle Schalter aus, Admin-Sprache `en`.

### Task 3: A12

Entfällt, die Instanz steht: `FREIGABE a12 antwort=entfaellt-nc32-steht datum=2026-12-23`.

## Gates und Belege

| Gate | Exit | Zahlen |
|---|---|---|
| unit | 0 | 10238 passed, 35 skipped, 1 warning, 457.21 s |
| budget | 0 | 28 Werkzeuge und 19571 Bytes im Standard, 35 und 26394 mit allen Schaltern, unverändert |
| ruff | 0 | All checks passed |
| format | 0 | 467 Dateien |
| pyright | 0 | 0 errors, 0 warnings |
| vulture | 0 | keine Ausgabe |
| gesamt | 0 | 10273 Marken, 10238 bestanden, 35 übersprungen; `--collect-only` zählt 10273 in 206 Dateien |

- Die drei Verify-Befehle des Plans, wörtlich ausgeführt: je Exit 0.
- `DIFFBEWEIS 43-02 fremd=0`: `src`, `tests`, `scripts`, `docs`, `compose.exapp.yml`, `compose.nc35.yml`, `pyproject.toml` und `uv.lock` sind unverändert. Im Bereich liegt außerdem 33b581b4 der Hauptsitzung (43-RULES.md), das ist kein Commit dieses Plans.

## Offener Punkt für die Hauptsitzung: AppAPI auf nc32

43-RULES F.2 und F.3 verlangen jede Messung unter Impersonation auf 32 und 35. Auf nc32 gibt es heute nur das App-Passwort. In diesem Plan wurde nichts registriert.

**Auf der laufenden Instanz nur gelesen:** AppAPI 32.0.0 ist mitgeliefert und aktiv. Es gibt keinen Daemon und keine ExApp.

**Was `bootstrap_exapp.sh --manual` tut** (gelesen, nicht ausgeführt):

- Es läuft nur gegen `compose.exapp.yml`. Der Name der Datei ist nicht überschreibbar, und zusammen mit `--nc35` bricht das Skript ab. Für nc32 ist es so nicht benutzbar.
- Vor der Registrierung macht es alles andere auch: Notes, Deck, Tables, Mail und Talk installieren, alice und bob anlegen, Freigaben und Räume, Bremse gegen Rateversuche und Ratengrenze abschalten, den HaRP-Daemon registrieren.
- Dann registriert es den Daemon `manual_install` (`manual-install`, `http`, `host.docker.internal` ohne Port, `http://caddy`) und die App auf Port 23001 mit festem Secret, statt ein Image zu bauen. Es entsteht kein Container, `nc_app_mcp_connector` bliebe also bei nc35.
- Am Ende schreibt es die Verbindungsdatei der 34er Topologie neu.

**Was AppAPI 32 dafür verlangt** (Quelltext im Container gelesen):

- Beim Registrieren muss ein Prozess antworten: erst der Heartbeat, dann `/init`. Läuft auf Port 23001 nichts, endet `app:register` mit einem Fehler. Beim Abmelden braucht es den Prozess wieder (in Phase 32 gemessen, `raw/32-01-bootstrap.txt` dort).
- Eine Anfrage unter Impersonation prüft die Kennung der App, ob sie aktiv ist, das Secret und eine nicht leere Version. Den Prozess fragt diese Prüfung nicht, und die Kopfzeile `AA-VERSION` sieht sie nicht an.
- Dass Impersonation auf einer 32.0.15 mit `manual_install` antwortet, ist in Phase 31 gemessen (`docs/folder-evidence.md`, Status 200), auf einer anderen Topologie.

**Was der Messrahmen für den direkten Weg bräuchte** (gelesen):

- In der Env-Datei von nc32 die drei Namen `APP_ID`, `APP_SECRET` und `APP_VERSION`. Der Lader kennt sie schon, `aufruf` benutzt auf dem direkten Weg nur sie und die Konten. Schreiben muss sie ein Skript, kein Mensch.
- `m-n1` und `m-n8` rufen unter AppAPI vorher `exapp_image` auf. Das liest den Container `nc_app_mcp_connector`, der zu nc35 gehört und dann gestoppt ist. Nach dem Text bricht der Lauf daran nicht ab, die Zeile `EXAPP-IMAGE instanz=nc32` beschriebe aber den falschen Container, und `AA-VERSION` ginge leer hinaus.
- Der direkte Weg ginge nach dem Text also ohne neue Fassung, mit dieser irreführenden Zeile. Sauber wäre eine Fassung, die `exapp_image` für eine Instanz ohne ExApp-Container auslässt; sie bräuchte eine neue Nachprüfung.
- Der Produktionsweg bleibt auf nc32 in jedem Fall zu: `exapp_ziel` ist dort `None`, und ohne Container gibt es ihn nicht.

**Drei Wege, Entscheid der Hauptsitzung vor 43-03:**

1. **Nur direkter Weg über `manual-install`:** eigenes Skript für nc32, das Secret erzeugt, den lokalen Prozess für die Registrierung startet und die drei Namen in die Env-Datei schreibt. Erfüllt F.2 und F.3 auf dem direkten Weg und lässt nc35 unberührt. Empfehlung dieses Ausführers.
2. **Echte ExApp auf nc32:** nähme nc35 den Container weg und bräuchte eine neue Fassung des Rahmens.
3. **Auf nc32 nur App-Passwort:** F.2 bekäme dort eine benannte Ausnahme.

## Deviations from Plan

### Auto-fixed Issues

Keine.

### Abweichungen vom Wortlaut des Plans

1. **Healthcheck mit `start_period: 300s`.** Der Aufbau durfte nur einmal laufen. Gebraucht wurde die Anlaufzeit nicht. Von der Hauptsitzung angenommen.
2. **Acht Commits statt drei.** Früh und klein nach Auftrag, dazu der Halt am Speichertor.
3. **Ein Hook-Treffer (BEFUND 43-02-02).** Ein Befehl nannte eine Env-Datei als Suchmuster und wurde abgelehnt, er lief nicht. Die Regel dazu ist mit 33b581b4 angepasst.
4. **`state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete`** nach 43-RULES B nicht ausgeführt. MEAS-01 bleibt bis 43-10 offen.

## Befunde

- **BEFUND 43-02-01:** Speichertor im ersten Anlauf rot, sieben Proben.
- **BEFUND 43-02-02:** Hook-Ablehnung, siehe oben.
- **BEFUND 43-02-03:** Die Freigabe ohne Schreibrecht nennt auf der 32 die Rechte `SGD`, auf der 35.0.0 nannte sie in Phase 30 `SGDN`. Ob das am Verschieben etwas ändert, ist Sache von 43-09.
- **BEFUND 43-02-04:** Die `api_version` unterscheidet Notes 5.0.2 nicht von 6.1.0.
- **BEFUND 43-02-05:** sabre/dav ist auf beiden Kanten 4.7.0.
- **BEFUND 43-02-06:** AppAPI auf nc32 ist aktiv, aber ohne Daemon und ohne ExApp.
- **BEFUND 43-02-07:** Die Bremse gegen Rateversuche ist auf nc32 an, auf nc34 und nc35 schaltet das Bootstrap-Skript sie ab. Gegenproben mit falschem Secret oder Passwort können dort spätere Anfragen bremsen.

## Unbelegt

- Impersonation und Produktionsweg auf nc32.
- Ob das Wegfallen von `N` in den Rechten auf der 32 ein Verhalten ändert.
- Ob die Bremse auf nc32 die späteren Gegenproben stört.

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-04 | eigene Compose-Datei, Vorprüfung, Vergleich vorher und nachher | `VOLUMES ... gleich=ja`, `TOPOLOGIEN ... gleich=ja`, zweimal gemessen |
| T-43-05 | Passwörter zufällig und nur über die Standard-Eingabe, Verbindungsdatei vorher in `.gitignore`, nur Loopback | `GEHEIMNISPRUEFUNG ... blockiert=0`, scan lauf=5 |
| T-43-SC | kein Paket installiert | `git diff --quiet` für `pyproject.toml` und `uv.lock` mit Exit 0 |

Keine neue Angriffsfläche außerhalb des Bedrohungsmodells: es entstand kein Produktcode.

## Known Stubs

Keine.

## Self-Check: PASSED

Vier Dateien des Plans vorhanden (`compose.nc32.yml`, `raw/43-02-instanzen.txt`, `raw/43-02-nc32.sh.txt`, diese Datei). Die sechs Commits f70291b0, b4020a32, cdbccdf6, 73fe8591, 386134b6 und 42864243 sind Vorfahren von HEAD. Der Zähler `commits` im Kopf nennt sieben, weil 33b581b4 der Hauptsitzung im selben Bereich liegt; der Commit mit dieser Datei und der mit der Zeile zum scan kommen dazu.

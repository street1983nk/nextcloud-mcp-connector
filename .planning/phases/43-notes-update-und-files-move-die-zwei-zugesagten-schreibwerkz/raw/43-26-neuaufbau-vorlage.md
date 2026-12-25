# Vorlage D-43-12: Messinstanz Nextcloud 33

Stand: 2026-12-25, Plan 43-26 Task 1. Grundlage ist die lesende Vorprüfung in `raw/43-26-vorpruefung.txt`. Nichts in dieser Vorlage ist ausgeführt; bis die Zeilen `FREIGABE d-43-12` und `FREIGABE messumfang-nc33` in `raw/43-freigaben.txt` stehen und D-43-12 in 43-RULES auf "gesetzt" steht, legt kein Befehl etwas für NC33 an.

## Lage

Der Owner hat am 25.12.2026 Nextcloud 33 zur Untergrenze gemacht und verlangt, dass Teil A auf 33 nachgemessen wird. Eine NC33-Instanz gibt es nicht, und der freigegebene Rahmen `8dee649a` kennt nur `nc35`, `nc34`, `nc32` und `test`; ohne Neuaufbau und neue Rahmenfassung ist die Auflage nicht erfüllbar.

Die drei Owner-Zeilen vom 25.12.2026, auf die sich diese Vorlage stützt:

- `FREIGABE untergrenze-nextcloud-33 antwort=ja-weg-1 datum=2026-12-25` (min-version 33 mit dem nächsten Store-Release, NC32-Verhalten unter Sperre wird nicht eingebaut, Sperre vor 43-13 auf 33 messen)
- `FREIGABE teil-a antwort=nacharbeit:sperrmessung-nc33 datum=2026-12-25` (Testinstanz NC33, Sperre mit Positivkontrolle, Vorbedingung 43-13 c, M-N2, M-N3, M-N4 auf 33, danach Teil A erneut zur Abnahme)
- `FREIGABE lauf-mit-fassung-8dee649a antwort=ja datum=2026-12-25` (die Basis, von der die neue Rahmenfassung abweichen darf, mit allen Auflagen aus review-3 und review-4 Abschnitt 7)

Der Neuaufbau ändert drei Regeln, die nur der Owner ändern kann: 43-RULES E (eigene Namen um `nc33-mcp-*`), D-43-07 (b) (eine fünfte Env-Datei) und die Liste der erlaubten Docker-Befehle.

## Sollnamen

Nach dem Muster von nc32, je eine Stelle weiter. Jeder Wert ist in der Vorprüfung vom 2026-12-25 um 11:02 gemessen; keiner ist belegt.

| Sollwert | Vorprüfung | Fundstelle |
|---|---|---|
| Container `nc33-mcp-nc`, `nc33-mcp-harp`, `nc33-mcp-caddy` | frei, kein Container mit `nc33-mcp-` (12 Container, alle beendet) | `docker ps -a` mit Formatangabe, Zeile `VORPRUEFUNG 43-26 container_nc33=0` |
| Compose-Projekt `nc-mcp-nc33` | frei | wie oben, dazu Volumes und Netz |
| Netz `nc-mcp-nc33-net` | frei (13 Netze, keines dieses Namens) | `docker network ls`, Zeile `netz_nc33=0` |
| Subnetz `172.31.43.0/24`, Bereich `172.31.43.128/25`, Caddy `172.31.43.10` | frei; belegt sind 172.17, 172.19 bis 172.25 je /16 sowie 172.29.42.0/24, 172.30.42.0/24 und 172.31.42.0/24 | `docker network inspect` mit Formatangabe, Zeile `subnetz_172.31.43.0/24=frei` |
| Port `127.0.0.1:8084` (kein Port 80, review-4 Abschnitt 5) | frei: curl Exit 7, netstat ohne `:8084`, Positivkontrolle Port 135 gefunden | Zeile `port_8084=frei` |
| Volumes `nc-mcp-nc33_nextcloud-nc33-data`, `nc-mcp-nc33_nc33-harp-certs` | frei (62 Volumes, keines mit `nc-mcp-nc33_`) | `docker volume ls`, Zeile `volumes_nc33=0` |
| Image `nextcloud:33.0.12-apache` | höchster Tag der Form `33.x.y-apache` bei Docker Hub (13 von 56 gelesenen 33er Tags), lokal **nicht** vorhanden; lokal liegt nur `33-apache` mit 33.0.11 und `33.0.8-apache` | Docker Hub am 2026-12-25 um 11:03, Gegenprobe `git ls-remote` auf nextcloud/server: v33.0.12 ist der höchste Release |
| Caddy `caddy:2`, HaRP `ghcr.io/nextcloud/nextcloud-appapi-harp:release` | lokal vorhanden, wie bei nc32 | `docker image ls` |
| Konten `spike30a`, `spike30b` | wie nc32, die Namen liegen nur in der Instanz und in der fünften Env-Datei | `raw/43-02-nc32.sh.txt` |

Kein Wert musste ausweichen; einen nächsten freien Wert braucht es nicht.

## Befehle des Neuaufbaus

Jeder neue schreibende Befehl, nummeriert, mit Ort, Zahl der Ausführungen und Zeitgrenze. Lesende Befehle (`docker ps`, `occ status`, `occ app:list`, `app_api:daemon:list`, `app_api:app:list`, `config:system:get`) laufen daneben wie bei nc32.

1. `docker pull nextcloud:33.0.12-apache`: im Aufbauskript als erster Schritt `image`, genau einmal, Zeitgrenze 1200 s; nur dieses eine Image, Caddy und HaRP liegen schon. Davor prüft das Skript lesend, dass das Image fehlt.
2. `docker compose -f compose.nc33.yml up -d --wait`: genau einmal, nur aus dem Aufbauskript, Zeitgrenze 1500 s. Der Schlüssel `HP_SHARED_KEY` und das Admin-Passwort entstehen im Prozess des Skripts und gehen nur in die Umgebung dieses einen Aufrufs. Das Skript verweigert, wenn ein Container mit `nc33-mcp-` existiert oder die Verbindungsdatei schon da ist.
3. `docker exec -u www-data nc33-mcp-nc php occ app:install notes`: im Aufbauskript, einmal, Zeitgrenze 300 s; scheitert es, einmal `occ app:enable notes` wie bei nc32. Nach der Store-Abfrage holt das Notes 6.1.2.
4. `occ app:install files_lock`, je nach Weg: `--keep-disabled` (Weg "wie vorgeschlagen"), ohne die Option (Weg "sofort an"), oder entfällt (Weg "ohne"). Im Aufbauskript, einmal, Zeitgrenze 300 s. Nach der Store-Abfrage holt das files_lock 33.0.7 (die Version kann `app:install` nicht festlegen).
5. Zweimal `occ user:add --password-from-env <konto>`: im Aufbauskript, je einmal für `spike30a` und `spike30b`, Passwort über Standard-Eingabe, Zeitgrenze je 120 s.
6. Zweimal `occ user:auth-tokens:add <konto> --password-from-env --name p43-messung`: im Aufbauskript, je einmal, Zeitgrenze je 120 s; `--name` gibt es auf 33 (Quellenzeile `user-auth-tokens-add-name`).
7. Schreiben der Verbindungsdatei mit fünf Namen: im Aufbauskript, einmal, `umask 077`, nur wenn sie fehlt. Kein Docker-Befehl, aber ein Schreibschritt.
8. `occ app_api:daemon:register manual_install "Manual install" manual-install http host.docker.internal http://caddy`: im AppAPI-Programm, einmal, Zeitgrenze 120 s.
9. `occ app_api:app:register mcp_connector manual_install --json-info <stdin> --force-scopes --wait-finish`: im AppAPI-Programm, einmal, Auftrag über Standard-Eingabe, Zeitgrenze 300 s; dasselbe Programm beantwortet die Rückfragen auf `127.0.0.1:23001`.
10. Zweimal `occ config:system:set <bremse> --value=false --type=boolean` für `auth.bruteforce.protection.enabled` und `ratelimit.protection.enabled`: im AppAPI-Programm, je einmal, Zeitgrenze je 120 s.
11. Ergänzen der Verbindungsdatei um drei Namen der App: im AppAPI-Programm, einmal.
12. Nur bei Weg "wie vorgeschlagen": `occ app:enable files_lock`, genau einmal, über den Unterbefehl `files-lock-an` des Aufbauskripts, der danach nur `occ app:list` liest; Zeitgrenze 120 s. Ausgeführt erst in 43-28, nach der transaktionalen Reihe.
13. Danach nur noch `docker start` und `docker stop` der drei Container `nc33-mcp-nc`, `nc33-mcp-harp`, `nc33-mcp-caddy`.

## Nie

- `docker compose ... down`, `down -v`
- `docker rm`, `docker volume rm`, `docker network rm`, `docker image rm`
- `prune` in jeder Form (`system`, `volume`, `image`, `network`, `container`, `builder`)
- kein Umbiegen eines Images auf fremde Volumes, nie die Volumes von nc32, nc34 oder nc35
- kein zweites `up`, kein zweites `pull`, kein Wiederholen eines gescheiterten Schritts
- kein Anfassen fremder Container (`findling-*`, `avs-*`, PII)
- `nc_app_mcp_connector` läuft nie, während NC33 läuft

Bei einem Fehlschlag wird nichts zurückgenommen, sondern angehalten und gefragt.

## Fünfte Env-Datei

- Name: `.env.nc33`, fest der Instanz `nc33` zugeordnet, im Lader nur über diese Zuordnung, nie als frei wählbarer Pfad.
- Geschrieben einmal vom Aufbauskript mit fünf Namen (`NC_MCP_URL`, `NC_MCP_TEST_USER`, `NC_MCP_TEST_APP_PASSWORD`, `NC_MCP_TEST_USER2`, `NC_MCP_TEST_APP_PASSWORD2`, wie bei nc32) und einmal ergänzt vom AppAPI-Programm mit drei Namen (`APP_ID`, `APP_SECRET`, `APP_VERSION`).
- `.gitignore` deckt sie heute **nicht** (es gibt kein Muster `.env.*`, nur Einzelzeilen); die Zeile kommt direkt unter die von nc32, bevor irgendein Programm sie schreiben kann (43-26 Task 3, erster Commit).
- Wortlaut von D-43-07 (b) wird von "nur die vier Dateien" auf "nur die fünf Dateien `.env.nc35`, `.env.exapp`, `.env.nc32`, `.env.nc33`, `.env.test`" geändert; alles Übrige aus D-43-07 und 43-RULES G gilt wörtlich: nie lesen, zitieren, ausgeben, kopieren, kein Shell-Befehl nennt sie.

## files_lock

Befund vorweg: NC35 hat files_lock, weil der Server die App ab 35 mitliefert und einschaltet (`core/shipped.json` v35.0.3); auf 32.0.15 und 33.0.12 ist sie nicht dabei. Auf 33 kommt sie nur aus dem App Store (8 Releases, höchstes 33.0.7 vom 2026-12-21). Eine Sperre, die den Inhalt **nicht** ändert, gibt es im Rahmen nur über files_lock; genau diesen Fall nennt die Vorbedingung 43-13 c.

| Weg | Vorteil | Nachteil |
|---|---|---|
| **wie vorgeschlagen**: installiert, erst aus, nach der transaktionalen Reihe einmal `occ app:enable files_lock` | transaktionale Reihe auf dem Zustand einer Standardinstallation von 33 (ohne files_lock), direkt vergleichbar mit NC32; danach derselbe Stapel mit 423-Weg wie auf 35 und mit der inhaltsgleichen Sperre für Vorbedingung c; eine kurze transaktionale Brückenreihe mit files_lock an zeigt, ob die App den Befund verschiebt | ein Befehl mehr (Nummer 12) und ein Zwischenschritt in der Messung |
| sofort an | ein Schritt weniger, gleicher Zustand wie 35 | kein Messpunkt für 33 ohne files_lock, also kein sauberer Vergleich mit dem Standardfall auf 33 |
| ohne | keine weitere App aus dem Store in der Instanz | auf 33 nur die transaktionale Sperre; 423-Weg und inhaltsgleiche Sperre der Vorbedingung c bleiben auf 33 eine Lücke |

**Empfehlung: wie vorgeschlagen.** Grund: auf 33 ist "ohne files_lock" der Standard, den die meisten Nutzer haben, und nur dieser Weg misst beide Zustände auf derselben Instanz; ohne files_lock wäre Vorbedingung c auf 33 gar nicht messbar.

## Rahmenänderung

Genau drei Punkte, jeder mit Negativtest, Positivkontrolle auf eigenem Loopback-Server und Mutation (43-26 Task 2), danach unabhängige Prüfung und eigene Laufreigabe (43-27):

1. Instanz `nc33`: Eintrag in der Instanztabelle mit genau den Sollwerten oben, kein ExApp-Ziel (Produktionsweg gesperrt), feste Zuordnung zur fünften Env-Datei, Pflichtnamen wie nc32, Präfix `nc33-mcp-`, `nc33` in `--instanz` und `--scan-instanz`.
2. Zeitgrenze für genau eine Anfrage: nur auf dem direkten Weg, feste Grenzen 0.5 bis 30.0 s, vom Rahmen am Client gesetzt, nie über Erweiterungen des Aufrufers; ein Zeitablauf ist das Ergebnis `abgebrochen` mit gemessener Dauer und wird nie wiederholt.
3. Eine Hintergrundanfrage für genau einen Notes-PUT: nur PUT auf `/index.php/apps/notes/api/v1/notes/<ziffern>` mit Wörterbuch-Rumpf, höchstens eine zugleich, nie neben einem langsamen Upload, beendet in `raeume_auf`; Sperren bleiben im Hauptfaden (Auflage 2).

N42, N43, N45, N46 und N47 werden **nicht** mitgenommen.

## Messumfang

- Auf 33: M-N1 auf dem direkten Weg, M-N2, M-N3, M-N4, M-N7 a, b und c, M-N8, Vorbedingung 43-13 c; unter App-Passwort und AppAPI (direkter Weg), jede Messung mit Positivkontrolle.
- Auf 35 als Gegenprobe: transaktionale Sperre und Vorbedingung 43-13 c.
- Nicht auf 33: M-N5 und M-N6. Grund: nicht im Owner-Auftrag, Notes-Linie 6.x wie auf 35 (Store: Notes 6.1.2 für 33 bis unter 37), RESEARCH 1.6 byte-gleich. Der Owner kann sie dazunehmen.

## Abweichungen von der Vorlage nc32

1. Admin-Passwort nicht als Literal in der Compose-Datei, sondern als Pflichtvariable `${...:?...}`, im Prozess des Aufbauskripts erzeugt wie `HP_SHARED_KEY` und nie gespeichert.
2. Kein Schritt für Freigaben (`spike30-share-*`): der Rahmen legt seit 43-07 eigene Freigaben mit Präfix `p43-` an.
3. `--name p43-messung` beim App-Passwort, weil 33 die Option trägt.
4. Ein vorgeschalteter Schritt `image` mit `docker pull`, weil das 33er Image lokal fehlt (bei nc32 lag es schon).
5. Installation von files_lock nach dem gewählten Weg und, beim Weg "wie vorgeschlagen", der Unterbefehl `files-lock-an`.
6. Namen, Compose-Datei, Adresse `http://127.0.0.1:8084` und Verbindungsdatei von nc33; Image `nextcloud:33.0.12-apache`.
7. AppAPI-Programm: nur die Instanzkonstanten. Laut Quellen verhält sich AppAPI v33.0.12 an allen Stellen, auf die sich das Programm stützt, wie v32.0.0 (`POST /init` mit 404 heißt kein Initialisierungsschritt; `--force` beim Abmelden weiter nötig; Host ohne Port unverändert).

## Prüfung und Freigaben danach

43-27 legt vor dem ersten schreibenden Befehl vor: die unabhängige Prüfung von Rahmenfassung 43-26, Aufbauskript und AppAPI-Programm; die Laufreigabe der Rahmenfassung mit Prüfsumme (`FREIGABE lauf-mit-fassung-<sha8>`); die Scan-Ausnahmen für neue Nennungen des AppAPI-Kopfes; die Freigabe des ersten Laufs des Aufbauskripts (mit erneuter lesender Vorprüfung unmittelbar davor); die Freigabe des ersten AppAPI-Laufs; die Freigabe der ersten Messung unter AppAPI auf nc33.

## Rückweg

Keiner wird ausgeführt. Nur nach neuer Freigabe: `docker stop` der drei Container; Container, Volumes, Netz und Image bleiben stehen. Der AppAPI-Rückweg nach D-43-09 e gilt sinngemäß und ist ebenfalls nicht ausgeführt.

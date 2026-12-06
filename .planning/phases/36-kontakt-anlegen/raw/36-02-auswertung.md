# 36-02 Auswertung der Livemessung (NC 34.0.3 und NC 35)

Quelle: `raw/36-02-messung-nc34.txt` und `raw/36-02-messung-nc35.txt` (Commit 035eef13, ausgeführt von der Hauptsitzung auf Owner-Anweisung "Mach du es", Freigabe `FREIGABE zustand antwort=option-b`). Abbrüche vor dem erfolgreichen NC35-Lauf: `raw/36-02-messung-nc35-abbrueche.txt` (zweimal RAM-Gate rot, einmal `docker exec` auf einen nicht laufenden Container; nichts wurde gestartet, danach `wsl --shutdown` mit Owner-Ok). Beide Läufe: `AUFRAEUMEN rest=0 grundlinie_gleich=ja`, `DOCKER ende eigene=0`; Geheimnis-Scan der Hauptsitzung 0 Treffer. Die Stapel liefen nie gleichzeitig (NC34 06:51 bis 06:52:37 UTC, NC35 07:06:44 bis 07:07:03 UTC).

## Abweichungen im Protokoll

1. `36-02-messung-nc34.txt` enthält eine frühe Zeile `DOCKER ende eigene=5` (06:52:30): der erste `stop` lief ohne geladene Env-Datei und griff nicht; der zweite `stop` (06:52:37) ergab `eigene=0`. Kein Datenverlust, kein `down`.
2. `36-02-messung-nc35.txt` hat 33 statt 40 MESSUNG-Zeilen. Grund: jeder Aufruf mit Zugangsart `appapi` (AppAPI-Impersonation) bekam auf NC35 **401**, also schon die Bücherliste (`buecher-vor-login`, `buecher-nach-login` mit `status=401 anzahl=0`) und das Anlegen (`anlegen status=401`). Die Eigenschaftsfälle stehen deshalb als `nicht-messbar grund=nicht-sichtbar`, die Lesefälle als `nicht-messbar grund=keine-karte`; die Schreibfälle nach dem Anlegen (`zweites-put`, `uid-belegt`, `geteilt-*`, `system`, `interaktion`, `zwei-konten`) fehlen für `appapi` ganz, weil das Programm sie ohne angelegte Karte überspringt (sieben Zeilen weniger). Die Zugangsart `apppw` ist auf NC35 vollständig.
   - Ursache: nicht gemessen (Annahme). Plausibel ist, dass die Kopfzeilen der Env-Datei `.env.nc35` (APP_ID, APP_VERSION, APP_SECRET) nicht zur auf NC35 registrierten ExApp passen oder die ExApp dort nicht aktiv ist; AppAPI antwortet dann mit 401. Auf NC34 lief `appapi` mit identischen Ergebnissen wie `apppw`. Phase 32 hat Impersonation auf NC35 schon einmal erfolgreich gemessen, ein grundsätzliches Verbot von DAV unter Impersonation auf 35 ist daher unwahrscheinlich.
   - Folge: Impersonation auf NC35 ist für `contacts_create` offen. Plan 36-08 registriert die ExApp ohnehin neu und misst dort beide Zugangsarten; bleibt es dort bei 401, ist das ein Befund vor dem Release.

## Messwerte je Fall

| Fall | NC34 appapi | NC34 apppw | NC35 appapi | NC35 apppw |
|------|-------------|------------|-------------|------------|
| Bücher vor dem ersten Login | 2 (System, Interaktion) | 2 | 401 | 2 |
| Bücher nach dem ersten Login | 2 (kein `contacts`) | 2 | 401 | 2 |
| `contacts` vorhanden nach Login | nein, per `occ dav:create-addressbook` für Konto a angelegt | nein | nicht messbar | nein, ebenso angelegt |
| Eigenes Buch: Eigentümer, read-only, invite | fehlt, fehlt, 0 | gleich | nicht messbar | gleich |
| Selbst geteiltes eigenes Buch | fehlt, fehlt, invite=1 | gleich | nicht messbar | gleich |
| Geteilt nur lesend | fremd, 1, 0, Rechte ohne write | gleich | nicht messbar | gleich |
| Geteilt schreibend | fremd, leer, 0, Rechte mit write | gleich | nicht messbar | gleich |
| System-Buch | fremd, 1 | gleich | nicht messbar | gleich |
| Interaktions-Buch | fehlt, 1, Rechte ohne write | gleich | nicht messbar | gleich |
| Anlegen im eigenen Buch | 201, ETag, nicht repariert | 201 | 401 | 201 |
| Zweites PUT auf dieselbe Adresse | 412, erste unverändert | 412 | fehlt | 412 |
| Belegte UID, neue Adresse | 409, keine Karte, erste unverändert | 409 | fehlt | 409 |
| Geteilt nur lesend | 404, keine Karte | 404 | fehlt | 404 |
| Geteilt schreibend (genannt) | 201 | 201 | fehlt | 201 |
| System-Buch | 404 | 404 | fehlt | 404 |
| Interaktions-Buch | 403 | 403 | fehlt | 403 |
| Pfad eines anderen Kontos | 404 | 404 | fehlt | 404 |
| Rücklesen ohne Accept | 3.0 | 3.0 | nicht messbar | 3.0 |
| Rücklesen mit Accept vCard 4.0 | 4.0 | 4.0 | nicht messbar | 4.0 |
| `addressbook-query` findet die Karte | ja | ja | nicht messbar | ja |
| FN, EMAIL, TEL, ORG, UID gleich | ja | ja | nicht messbar | ja |

Kein Sicherheitsbefund: kein `PUT` in ein nur lesend geteiltes Buch, ins System-Buch oder auf den Pfad eines anderen Kontos war erfolgreich (überall 404, Interaktions-Buch 403).

## Annahmen der Recherche

| # | Annahme | Ergebnis |
|---|---------|----------|
| A1 | `PUT` in nur lesend geteiltes Buch und System-Buch antwortet 404 | bestätigt (NC34 beide Zugangsarten, NC35 apppw) |
| A2 | `oc:read-only` false serialisiert als leerer Text | bestätigt (`read_only=leer` bei Schreibfreigabe); bei eigenen Büchern fehlt die Eigenschaft ganz |
| A3 | ab welcher 34.0.x 409 statt 400 kommt | teilweise: 34.0.3 und 35 liefern 409; 34.0.0 bis 34.0.2 nicht gemessen (nicht messbar, kein Stapel) |
| A4 | sabre repariert eine Karte mit VERSION, UID, FN nicht | bestätigt (`repariert=nein`, ETag kommt) |
| A5 | Adressbücher haben keinen öffentlichen Link | nicht messbar (die Messung legte nur Freigaben zwischen Konten an); bleibt Annahme |
| A6 | Interaktions-Buch ist nur lesend | bestätigt (`read_only=1`, `PUT` 403) |
| A7 | Deckelwerte | nicht messbar (Planungsentscheid, kein Messgegenstand) |
| A8 | Contacts-App zeigt eine Karte ohne `N` sauber | nicht messbar (keine Sichtprüfung in 36-02); offen für 36-08 |

## Folgerungen

a) Zielregel Q-36-01 (Owner: Option B, selbst geteiltes eigenes Buch nur bei Nennung): Ein frisches Konto hat auf beiden Fassungen nach dem ersten Login KEIN eigenes Buch, nur System- und Interaktions-Buch. Mit Option B endet `contacts_create` ohne Angabe dort mit dem Fehler "kein eigenes beschreibbares Adressbuch"; der Hinweistext muss den Ausweg nennen (Adressbuch in der Contacts-App anlegen oder ein Buch nennen). Unterscheidung der Bucharten ist eindeutig: eigen = ohne `oc:owner-principal` und ohne `oc:read-only`; selbst geteilt = eigen mit `oc:invite`-Einträgen; geteilt = `oc:owner-principal` eines anderen Kontos, URI `<uri>_shared_by_<konto>`; nur lesend = `oc:read-only` 1 und kein `write` in den Rechten; generiert = URI-Präfix `z-server-generated--` bzw. `z-app-generated--`. Kein Messwert widerspricht Option B.

b) Statusübersetzung von `put_new_card`: 201 angelegt; 412 Adresse belegt (nur bei Namenskollision der Datei, praktisch nie bei neuer UUID); 409 UID belegt (34.0.3 und 35; der Fehlertext von sabre ist zu prüfen, weil 409 auch "Sammlung fehlt" heißen kann, siehe 36-RESEARCH.md); 404 Buch nicht gefunden oder nicht beschreibbar (nur lesend geteilt, System, fremdes Konto); 403 verboten (Interaktions-Buch); 401 Zugang abgelehnt. Die Meldung für 404 darf nicht zwischen "existiert nicht" und "nur lesend" unterscheiden, weil Nextcloud es nicht tut.

c) Wortlaut CONT-06: gemessen 404 für das nur lesend geteilte Buch (NC34 und NC35), nicht 403. Der Owner-Entscheid E-v1.9-10 (403 auf 404 nach der Messung) ist damit erfüllbar.

d) vCard-Version: Das Rücklesen ohne Accept liefert 3.0, mit `Accept: text/vcard; version=4.0` die gespeicherte 4.0; eine Reparatur fand nicht statt. Der Rückleser fragt mit Accept 4.0 oder parst beide Versionen.

e) Fund: `addressbook-query` findet die neue Karte auf beiden Fassungen; FN, EMAIL, TEL, ORG und UID kommen gleich zurück.

## Offen für den Owner (Task 3)

- Alle fünf Punkte sind bereits vom Owner entschieden (`.planning/OWNER-ENTSCHEIDE-v1.9.md`, b81e9f04); kein Messwert widerspricht einem Entscheid.
- Neu und vorzulegen: Impersonation auf NC35 nicht gemessen (401, Ursache offen); Nachmessung in 36-08.

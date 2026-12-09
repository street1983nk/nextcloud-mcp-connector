# 37-08: Live-Validierung auf Nextcloud 34 und 35

**Ergebnis: 144 von 144 Zellen gleich, kein einziges Mal mehr Sicht als die Referenzmatrix
erlaubt.** `forms_browse` zeigt jeder Rolle auf beiden Instanzen und auf beiden Pfaden genau
das, was FORM-01 gemessen hat. Parität 72 von 72 Zellen, `MEHR_SICHT` 0,
`SICHERHEITSBEFUND` 0.

Rohprotokoll: `raw/37-08-live.txt` (506 Zeilen), Probenquelltexte in `raw/37-07-proben/`.

## Was gemessen wurde

| | NC 34.0.3 | NC 35.0.0 |
|---|---|---|
| Zellen je Instanz | 72 | 72 |
| davon `gleich=ja` | **72** | **72** |
| Parität basic gegen appapi | 36 von 36 | 36 von 36 |
| Hinweis ohne Forms | ja, 166 Zeichen, einzeilig | ja, identisch |
| Positivbeleg nach dem Anlegen | `shares=0 access=aus` | `shares=0 access=aus` |
| Integrationstests | Forms 9 passed, Provider 1 failed | **10 passed** |

Gemessen wurde nach `FREIGABE live-pr antwort=option-b`: In-Prozess-Probe über die
Werkzeugschicht, je Rolle einmal mit dem App-Kennwort des Kontos und einmal unter
AppAPI-Impersonation, ohne Neuregistrierung. Die installierte Kette bleibt damit ungeprüft,
FORM-07 ist nur insoweit belegt; das war der benannte Preis der Option.

## Die drei Belege, die neu sind

**1. Lücke 1 der Referenzmatrix ist geschlossen, Annahme A2 bestätigt.** Mit abgeschaltetem
Forms fehlt `forms` in den Capabilities, die Route antwortet unangemeldet 404, und
`forms_browse` liefert einen einzeiligen Hinweis von 166 Zeichen, der die App nennt und zum
Administrator schickt, statt einer Fehlerkaskade. Auf beiden Instanzen zeichengleich. Damit
hat der Hinweistext von FORM-02 erstmals eine Messgrundlage statt einer Annahme.

**2. D-37-01 ist positiv belegt, nicht nur als Abwesenheit von Code.** Ein live mit
`forms_create` angelegtes Formular trägt roh zurückgelesen `shares` leer und `access` beidseitig
aus. Die Antwort des Werkzeugs führt `created`, `edit_url`, `form`, `next` und `shared`, und
`shared` steht auf `False`; keiner der acht geprüften verbotenen Schlüssel ist dabei, auch
nicht verschachtelt.

**3. Impersonation bleibt kein eigener Rechtepfad, jetzt auch am ausgelieferten Code.** Die
Parität aus 37-03 und 37-04 war am Messprogramm gemessen; hier ist sie am Connector selbst
gemessen, Zelle für Zelle, auf beiden Instanzen.

## Zwei eigene Befunde

**Verwaiste Formulare nach dem Löschen eines Kontos.** Der Rückbau meldete auf beiden
Instanzen `BASELINE gleich=nein`: auf NC 34 blieben 12 Formulare mit 21 Fragen, 204 Optionen,
10 Einreichungen, 13 Antworten und 2 Freigaben stehen, auf NC 35 entsprechend 18 Formulare.
Gemessen und nicht geraten: alle gehörten `f-owner`, und dieses Konto existierte nicht mehr.
Die Formulare stammten aus den Integrationstests, die der `teardown` nicht kennt; er räumt F1
bis F5 und dann die Konten. **Beobachtet: `occ user:delete` hat die Formulare des Kontos nicht
mitgenommen.** Am 09.12. nachgeklärt und damit entschärft, siehe den letzten Abschnitt: Forms
räumt sie über einen Hintergrundjob, der einen Cron-Lauf braucht. Abgeräumt wurde gezielt, nur Zeilen zu Formularen nicht mehr
existierender Konten, zulässig weil die Grundlinie vorher in allen sechs Zählern 0 war.
Danach auf beiden Instanzen wieder `BASELINE gleich=ja`.

**Der Provider-Freeze-Test ist auf NC 34 rot, und nicht wegen Forms.**
`test_provider_classes_live.py` verlangt, dass jeder live gemeldete Suchanbieter beschrieben
ist. Die NC-34-Instanz meldet 18 Anbieter, darunter `profile_fields.directory` der
Profile-Fields-App, und genau dieser fehlt. Die Gegenprobe steht: auf NC 35, wo diese App
nicht installiert ist, läuft derselbe Test grün. Der Befund gehört damit nicht in diese Phase,
muss aber jemandem auffallen, der die Tests auf einer Instanz mit Profile Fields fährt.

## Drei eigene Fehler, gefunden und benannt

1. **Der AppAPI-Pfad schlug zuerst in allen 36 Zellen fehl.** `Credentials` im Modus `appapi`
   braucht zusätzlich `app_id`, `app_version` und `aa_version`; ohne sie antwortet jeder
   Aufruf mit Fehler. Das sah wie ein Rechtebefund aus und war mein Aufbau. Vorbild für den
   Fix war `appapi_creds` im Messprogramm.
2. **"Die Integrationstests sind auf NC 34 verdrahtet"** war zu schnell geschlossen.
   `topology.NC_CONTAINER` liest `NC_MCP_E2E_NEXTCLOUD`; mit `nc35-nc` laufen alle zehn Tests
   grün. Ohne diese Variable brachen einer ab und einer skippte, beide mit dem Containernamen
   in der Meldung, was den falschen Schluss nahelegte.
3. **Mein 37-07-Befund zur Provider-Klassifikation war falsch.** `provider_classes.py`
   existiert, unter `tests/contract/`, und `forms` ist dort klassifiziert. Ich hatte nur `src/`
   durchsucht. Berichtigt in 37-07-SUMMARY und in der Checkliste.

Dazu kamen zwei Anläufe am Positivbeleg, die an meinem Aufbau lagen: OCS braucht
`format=json`, und die Formular-Id steht verschachtelt in `form`. Und die Formular-Ids werden
der Probe jetzt ausdrücklich übergeben, weil das Protokoll nach zwei Instanzen zwei Sätze Ids
führt und die Suche sonst die fremde Instanz gemessen hätte.

Das ist in dieser Nacht die fünfte bis siebte Wiederholung derselben Fehlerform: ein
Ergebnis, das plausibel aussieht und aus der falschen Quelle stammt. Jede davon ist nur
aufgefallen, weil zu jeder Nullaussage eine Gegenprobe gehört.

## Geheimnis-Scan

Der erste Lauf meldete 62 Treffer in 7 Dateien, alle aus zwei Variablen: `APP_ID` ist der
öffentliche App-Name und steckt in jedem Import und Dateipfad, `APP_VERSION` ist eine
Versionsnummer. Zwei vermeidbare Stellen sind entdoppelt (die Versionsnummer in der
Freigabe-Zeile, eine Modulnennung im Kommentar). Die restlichen Treffer bleiben bewusst
stehen: ein Dateipfad im eigenen Repo ist kein Leck, und ihn zu verstümmeln würde den Beleg
zerstören. Der Scan wird nicht umgeschrieben. Gegen die **echten** Geheimnisse geprüft,
Volltext und erste zwölf Zeichen: `APP_SECRET` und `HP_SHARED_KEY` kommen in keiner der fünf
Probendateien vor.

## Zustand der Maschine und Abweichung vom Plan

Beide Instanzen sind zurückgebaut und gestoppt (`DOCKER ende eigene=0`), Forms bleibt auf
beiden installiert wie vorher, der Scratch-Ordner mit den Kennwörtern ist gelöscht
(`TOKENDATEIEN geloescht=ja`). Kein fremder Container wurde angefasst, nie liefen zwei
Instanzen gleichzeitig.

Der Plan bindet jede Zeile an einen PR-Head aus `raw/37-06-pr-gate.txt`. Diese Datei gibt es
nicht, weil #65 gemergt ist und 37-06 nie lief. Geprüft wurde deshalb der gemergte Stand
`01186995`, und das ist der strengere Fall: geprüft ist, was ausgeliefert wird.

## Übergabe

- **FORM-07 ist für den Kontoweg und den Impersonationsweg belegt**, für die installierte
  ExApp-Kette nicht. Wer das noch will, fährt option-a.
- Offen bleibt die Admin-Parität (kein Admin-App-Kennwort in der Env) und die ungemessene
  Forms-API-Seite der Seiten und Kappung (A6).
- Der Neustartschutz war während dieses Laufs nicht gesetzt. Der Lauf ist durchgekommen, aber
  das war Glück, nicht Vorsorge.

## Klärung der zwei Befunde, 09.12.2026

**A, verwaiste Formulare: kein Fehler von Forms.** Forms hat
`lib/Listener/UserDeletedListener.php`, auf `UserDeletedEvent` registriert. Der Listener
löscht nichts selbst, er legt einen Hintergrundjob an; der Quelltext sagt es wörtlich, "Set a
Cron-Job to delete the Users Forms". Auf einer Docker-Testinstanz läuft kein Cron, also bleibt
der Job liegen und mit ihm die Formulare.

Reproduziert und gegengeprobt auf NC 35 mit einem frischen Konto: vor dem Löschen ein
Formular, nach `occ user:delete` weiterhin eines, nach **einem** Lauf von `cron.php` keines.
Damit ist beides belegt, das Verhalten und seine Ursache.

**Lehre für künftige Teardowns:** nach dem Löschen von Testkonten einmal `cron.php` laufen
lassen, statt in die Datenbank zu greifen. Mein Abräumen per DB war wirksam, aber vermeidbar,
und der Weg über die App ist der richtige.

**B, Provider-Freeze-Test: echter Mangel, aber nicht aus dieser Phase.**
`tests/contract/provider_classes.py` verlangt in ihrem eigenen Kopftext, dass jeder Provider,
den das Projekt getroffen hat, genau eine Klasse mit einem Satz Begründung trägt, und der
Live-Test wird rot bei jeder Id, die die Tabelle nicht kennt. `profile_fields.directory` ist
dem Projekt bekannt: `tests/integration/test_profile_fields_live.py` führt ihn als
`SEARCH_PROVIDER` mit dem Kommentar "ProfileFieldSearchProvider::getId of profile_fields
4.0.0" und prüft sein Verhalten. In der Tabelle fehlt er. Das Gate arbeitet also genau wie
vorgesehen, und die Lücke stammt aus Phase 35.

Der Vorschlag steht fertig im Protokoll: eine Zeile in `NO_FILE`, weil ein Profilfeld keine
Datei nennt. **Nicht gesetzt**, weil sie `tests/` einer fremden Phase ändert und die sechs
Gates fällig macht. Das gehört in einen eigenen Vorgang oder in einen Owner-Entscheid.

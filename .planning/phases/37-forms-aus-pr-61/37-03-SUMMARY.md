# 37-03: Referenzmessung FORM-01 auf Nextcloud 34

**Ergebnis: die Ergebnisseite von Forms zeigt genau das, was die API demselben Konto gibt.**
30 von 30 Zellen `urteil=GLEICH`, `OBERFLAECHE zeilen=30 offen=0 befunde=0`, Exit 0. Damit ist
T-37-33 für NC 34 beantwortet (Rechteparität je Rolle gegen die eigene Referenz).
**Korrektur vom 09.12.2026:** hier stand T-37-F-04. Das ist zu weit gegriffen, denn jener
Eintrag ist ein Prozessbefund (Phase nie über GSD ausgeführt, Review und Merge in einer Hand)
und schließt nach eigenem Wortlaut nur per Owner-Entscheid. Keine Rolle sah in irgendeiner Zelle mehr als die Hypothese
erlaubt: `MEHR_SICHT` ist in beiden Forms-Linien 0, `SICHERHEITSBEFUND` 0.

Rohprotokoll: `raw/37-03-messungen-nc34.txt` (856 Zeilen, Geheimnis-Scan Exit 0).

## Was gemessen wurde

Zwei Forms-Linien auf derselben Instanz (NC 34.0.3, Stapel `nc-mcp-exapp`, ExApp
`mcp_connector` 0.9.1 aktiv, also lief der Impersonationszweig wirklich):

| | Forms 5.3.8 | Forms 5.4.5 |
|---|---|---|
| Matrixzeilen | 195 | 195 |
| `GLEICH` | 167 | 167 |
| `WENIGER_SICHT` | 2 | 2 |
| `MEHR_SICHT` | **0** | **0** |
| Paritätszellen | 91 | 91 |
| davon `gleich=ja` | **78 von 78 vergleichbaren** | **78 von 78 vergleichbaren** |
| nicht vergleichbar | 13 (alle `admin`) | 13 (alle `admin`) |
| Oberfläche gegen API | nicht erhoben | **30 Zellen, 30 `GLEICH`** |

Beide Linien sind Zelle für Zelle deckungsgleich, inklusive derselben zwei Abweichungen.

## Die drei Befunde

**1. Impersonation ist kein eigener Rechtepfad.** Das war die offen gelassene Frage aus
37-02 ("ob Forms unter Impersonation dieselben Zellen liefert wie das Konto selbst, ist eine
Messung, keine Annahme"). Antwort: in allen 78 vergleichbaren Zellen liefert AppAPI-
Impersonation denselben Status und dieselbe Menge wie Basic-Auth desselben Kontos,
`PARITAET ... gleich=ja` durchgehend, in beiden Forms-Linien. Der Weg, den der Connector
wirklich nimmt, sieht also nicht mehr und nicht weniger als das Konto.

**2. Die Oberfläche ist keine zweite Rechtelogik.** Der kritische Fall ist `subself` auf F1:
die API gibt dem Einreichenden genau seine eigene Antwort (`api=200/1`), und die
Ergebnisseite zeigt genau eine (`seite=1`), nicht drei. Ebenso zeigt das abgelaufene F4 dem
Konto mit Ergebnisrecht auf beiden Wegen 0, und die 21 verweigerten Zellen haben auf beiden
Wegen keine Sicht (`api=403/0`, `seite=keine`). Fallgrube 2 ist live bestätigt:
`LISTENFELDER rolle=subself rechte=results+submit` trägt das Recht `results`, ohne es je
bekommen zu haben, und genau deshalb stimmt die eingeschränkte Sicht trotzdem.

**3. Eine Annahme aus 37-RESEARCH.md ist widerlegt, in die sichere Richtung.**
`_SUBMISSION_SIGHT["F5"]` gab `subself` die eigene Antwort auf dem anonymen Formular. Gemessen
antworten API und Oberfläche beide mit nichts (`HYPOTHESE form=F5 rolle=subself
seite_erwartet=1 seite=keine gleich=nein`, dazu die zwei `WENIGER_SICHT`-Zeilen). Die Ursache
steht als Messung daneben: `EINREICHUNGEN form=F5 zeilen=1 zugeordnet=0`, die Antwort auf ein
anonymes Formular hängt an keinem Konto, also kann auch der Einreichende sie nicht als eigene
sehen. **Die Hypothese ist direkt im Anschluss korrigiert**: `_SUBMISSION_SIGHT["F5"]` führt
jetzt nur noch `owner`, mit der Messung als Begründung im Kommentar, und ein neuer Test
nagelt den gemessenen Zustand fest. `_FORM_ACCESS` bleibt unangetastet: das Formular selbst
zu öffnen wurde als `200/1 GLEICH` gemessen und ist ein anderes Recht (`hasUserAccess`).
NC 35 meldet die zwei Zeilen damit nicht erneut.

## Lehre: nach `occ app:update` misst man einen Versionsmix

Der erste 5.4.5-Lauf ist abgebrochen (`ABBRUCH the new form F1 came back without an id`).
Ursache, gemessen und nicht vermutet:

- PHP-Opcache mit `validate_timestamps=On` und `revalidate_freq=60`
- Dateien 00:54:51 ersetzt, Lauf traf die Routen 00:55:21, Abstand 30 s, also im Fenster
- Folge: `Undefined constant OCA\Forms\Constants::PUBLIC_SHARE_HASH_REQUIREMENT` in
  `lib/Controller/PageController.php#152`, der neue Controller gegen die alte `Constants.php`
- Außenwirkung: `POST /forms` antwortete **HTTP 200 mit 0 Bytes und ohne JSON**
- Gegenprobe, dass es nicht die Platte war: `appinfo` 5.4.5, die Konstante **ist** in
  `Constants.php`, per CLI sichtbar, beide Dateien mit demselben Zeitstempel

Ein Erfolgsstatus, unter dem nichts entsteht, ist dieselbe Fehlerform wie der Hamburg-Befund
vom 08.12., hier nur selbst verursacht. Für 37-04 gilt deshalb: nach dem Update
`revalidate_freq` abwarten, und die Probe darauf kostet einen Abruf, denn unangemeldet muss
die Route 401 mit Inhalt liefern und nicht 200 mit 0 Bytes.

Der Teilabbruch hatte sechs `f-*`-Konten und die Gruppe `f-grp` stehen gelassen; der Rückbau
hat sie entfernt (`BASELINE gleich=ja`), bevor der gültige Lauf begann.

## Abweichungen vom Plan, benannt und nicht improvisiert

1. **Forms 5.4.5 statt 5.4.4.** Der Store führt 5.4.4 nicht mehr als neueste Fassung. Der
   Plan sagt für diesen Fall "neuere Version notieren, nicht abbrechen"
   (`STORE neueste_version=5.4.5 erwartet_im_plan=5.4.4`).
2. **Die neun Variantenschritte und der Schritt `absent` entfallen.** Das ist kein
   Weglassen dieses Plans, sondern `ENTSCHEID Q-37-05-umfang` vom 07.12., gegen den 37-02 das
   Programm gebaut hat (`STEPS` kennt nur `baseline`, `setup`, `matrix`, `impersonation`,
   `results-ui`). Die automatischen Prüfzeilen von Task 1 und 2 verlangen noch `APPSTATE`,
   `DROSSEL` und `ANLEGEN ... shares=0 access=aus`; diese Marker kann es nach der Kürzung
   nicht geben. Der Owner-Entscheid schlägt die Plandatei. Statt der Variantenmarker belegen
   `ANLEGEN form=F1 fragen=8 anfragen=14 erwartet=14 gleich=ja` und die vier
   `ZUSTAND`-Zeilen den Aufbau.
3. **Protokolldatei heißt `37-03-messungen-nc34.txt`**, wie `files_modified` des Plans es
   nennt, nicht `37-03-messungen.txt` wie die Übergabe von 37-02.
4. **Forms 5.3.8 kam über den Store-Tarball**, weil `occ app:install` keine Version annimmt.
   Signatur gegen das App-Zertifikat aus `apps.json`: `Verified OK` (CN=forms, Aussteller
   Nextcloud Code Signing Intermediate Authority, gültig bis 2029-08-20). **Negativkontrolle
   gefahren**: ein gekipptes Bit im Tarball ergibt `Verification failure`, Exit 1. Ohne diese
   Gegenprobe wäre das `Verified OK` eine Behauptung (T-37-10).
5. **Zwei handgeschriebene Protokollfelder entdoppelt.** `basis=http://127.0.0.1:8081` und
   `version=0.9.1` schlugen im Geheimnis-Scan an, weil dieselben Zeichenfolgen als
   `NC_MCP_PUBLIC_URL` bzw. `APP_VERSION` in `.env.exapp` stehen. Beides ist kein Geheimnis,
   aber das Abnahmekriterium verlangt Exit 0, und ein umgeschriebener Wert zum Umgehen des
   Scans wäre eine Falle für den nächsten Leser. Die Werte stehen deshalb hier:
   **Basis `http://127.0.0.1:8081`, ExApp-Version 0.9.1.**
6. **`admin` ist nur unter Impersonation gemessen**, weil die Env-Datei kein
   Admin-App-Kennwort führt. Das ist Abweichung 5 aus 37-02, hier eingetreten:
   13 `MATRIX ... modus=basic ... rolle=admin status=-1 grund=kein-zugang` und
   13 `PARITAET ... basic=fehlt`. Der Befund "kein Admin-Durchgriff" trägt trotzdem: unter
   Impersonation antwortet `admin` auf jede Zelle außer F2 und F3 mit 403.
7. **Das RAM-Tor hat dreimal zugeschlagen** (3.67, 3.45 GB gegen 4.0 GB Soll) und jedes Mal
   nichts gestoppt. Geöffnet wurde es mit dem Mittel aus 37-RULES Abschnitt 5
   (`drop_caches` plus `compact_memory` in der Docker-WSL) und, beim Rückbau, durch das
   Schließen des Playwright-Browsers. Gelernt: der Browser der Oberflächenmessung zählt zum
   Speicherbudget, er gehört vor dem Rückbau geschlossen.

## Nachweise

- **Geheimnis-Scan**: `scan` über `raw/37-03-messungen-nc34.txt` endet mit **Exit 0**.
  **Positivkontrolle gefahren**: eine Testdatei mit den ersten 12 Zeichen von
  `HP_SHARED_KEY` ergibt `TREFFER ... HP_SHARED_KEY[:12]`, Exit 1. Die Null ist also
  belastbar und keine stille Prüfung.
- **Keine Formular-Hashes, keine URLs im Protokoll**: `grep` über die fünf Hashes und über
  `127.0.0.1` ergibt je 0 Treffer. Die Hashes blieben in der Scratch-Vergleichsdatei, die mit
  dem Scratch-Ordner gelöscht ist.
- **Em-Dash-Probe**: 0 Treffer im Rohprotokoll, **Positivkontrolle** mit gepflanztem Em- und
  En-Dash ergibt 2. 
- **Rückbau**: `BASELINE gleich=ja abweichend=-` nach beiden Linien,
  `AUFGERAEUMT schritt=teardown ja`, `occ user:list` und `occ group:list` ohne `f-*` und ohne
  `f-grp`, `FORMSEINSTELLUNG ... gesetzt=standard` für beide Schalter.
- **Instanz**: `DOCKER ende eigene=0`, gestoppt mit `docker compose -f compose.exapp.yml stop`,
  nie `down`, nie `down -v`. Forms bleibt installiert (5.4.5), wie
  `FREIGABE messung-nc34 ... forms_bleibt=ja` es erlaubt.
- **Bruteforce**: `BRUTEFORCE schutz=false` auf dieser Instanz, Reset deshalb
  `nicht-noetig`; es bleibt keine gedrosselte IP zurück.
- **Tokendateien**: `TOKENDATEIEN geloescht=ja`, Scratch-Ordner `p37` und `p37-store`
  entfernt, 0 Reste.

## Offen für 37-04 (NC 35)

1. **Opcache-Wartezeit** nach `occ app:update` einplanen, mit der 401-Probe als Beleg.
2. **Playwright-Browser vor dem Rückbau schließen**, sonst schlägt das RAM-Tor zu.
3. **Admin-Parität bleibt offen**, solange die Env-Datei kein Admin-App-Kennwort führt. Das
   ist eine Owner-Entscheidung, keine Lücke dieses Plans.

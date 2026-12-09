# 37-04: Referenzmessung FORM-01 auf Nextcloud 35

**Ergebnis: auch auf NC 35 zeigt die Ergebnisseite von Forms genau das, was die API demselben
Konto gibt.** 30 von 30 Zellen `urteil=GLEICH`, `OBERFLAECHE zeilen=30 offen=0 befunde=0`,
`compare` Exit 0. Damit ist T-37-33 für beide unterstützten Linien beantwortet.
**Korrektur vom 09.12.2026:** hier stand T-37-F-04, das ist ein Prozessbefund und schließt
nur per Owner-Entscheid; gemeint war die Sachfrage der Rechteparität. Keine Rolle
sah mehr als die Hypothese erlaubt: `MEHR_SICHT` 0, `SICHERHEITSBEFUND` 0.

**Zweites Ergebnis: NC 34 und NC 35 sind Zelle für Zelle deckungsgleich.** `VERGLEICH
abweichend=0` über 182 vergleichbare Zellen, auf beiden Instanzen Forms 5.4.5, also
versionsgleich verglichen.

Rohprotokoll: `raw/37-04-messungen-nc35.txt` (566 Zeilen, Geheimnis-Scan 0 Treffer in 2
Dateien, Exit 0).

## Was gemessen wurde

Nextcloud 35.0.0 (Stapel `nc35-*`, Basis Port 8082), Forms 5.4.5 aus dem Store.

| | NC 34 (37-03) | NC 35 (37-04) |
|---|---|---|
| MATRIX-Zeilen | 195 | 195 |
| davon mit Urteil | 169 `GLEICH` | 169 `GLEICH` |
| ohne Urteil (admin ohne Basic-Zugang) | 26 | 26 |
| Paritätszellen | 91 | 91 |
| davon `gleich=ja` | 78 von 78 vergleichbaren | 78 von 78 vergleichbaren |
| nicht vergleichbar | 13 (alle `admin`) | 13 (alle `admin`) |
| Oberfläche gegen API | 30 Zellen, 30 `GLEICH` | 30 Zellen, 30 `GLEICH` |

Die neun Zellen mit Zugang stimmen zahlengenau: F1 `owner` 3, F1 `res` 3, F1 `grp` 3, F1
`subself` 1, F2 `owner` 1, F5 `owner` 1, F3 `owner` 0, F4 `owner` 0, F4 `res` 0. Die 21
verweigerten Zellen zeigen auf beiden Wegen nichts (`api=403/0`, `seite=keine`).

## Die drei Befunde

**1. Die Oberfläche ist auch auf NC 35 keine zweite Rechtelogik.** Der kritische Fall
`subself` auf F1 bleibt bei genau einer sichtbaren Antwort, nicht drei: die API gibt dem
Einreichenden seine eigene Antwort, die Ergebnisseite zeigt genau diese.

**2. Die Korrektur aus 37-03 ist bestätigt.** `_SUBMISSION_SIGHT["F5"]` führt seit Commit
`7e9b6f62` nur noch `owner`. Auf NC 35 tragen alle 30 `HYPOTHESE`-Zeilen `gleich=ja`, die
zwei `WENIGER_SICHT`-Zeilen von NC 34 treten nicht erneut auf. Die 37-03-SUMMARY hatte genau
das vorhergesagt, und es ist jetzt gemessen und nicht nur erwartet.

**3. AppAPI-Impersonation bleibt kein eigener Rechtepfad.** 78 von 78 vergleichbaren Zellen
identisch zu Basic-Auth desselben Kontos, `gleich=nein` kein einziges Mal.

## Lehre 1: ein Erfolgsstatus, unter dem nichts steht, kommt auch von außen

Anlauf 1 dieses Plans ist nicht an der Messung gescheitert, sondern an Windows Update. Belegt,
nicht vermutet: Event 1074 von `MoUsoCoreWorker.exe` um 02:59:08 Ortszeit, Kernel-General 13
um 03:00:47, Boot um 03:02:36, kein Kernel-Power 41, kein Event 6008, keine Speicherabbilder.
Der Lauf hatte Forms 5.4.5 installiert und das Konto `f-owner` angelegt, als der Neustart kam.

Dazu gehört eine Eigenschaft des Messprogramms, die man vorher wissen muss: `write_protocol`
hängt das ganze Protokoll **erst am Laufende** an, nach dem Geheimnis-Scan. Ein Abbruch
mitten in der Messung hinterlässt deshalb keine einzige Zeile, wohl aber Konten und
Formulare in der Instanz. Für Anlauf 2 wurde der Rest zuerst entfernt (`RUECKBAU anlauf1
konto=f-owner entfernt=ja`), denn die Grundlinie erwartet `konten=0`; stünde `f-owner` noch,
hätte die vorher-Zeile ihn als Grundlinie geführt und der Rückbau am Ende `BASELINE
gleich=nein` gemeldet.

## Lehre 2: der App-Pfad hängt am Installationsweg, nicht an der Version

Vollständig in `raw/37-04-nebenbefund-app-pfad.md`, Commit `9941b589`. Kurz: auf NC 34 liegt
Forms unter `custom_apps`, weil 5.3.8 als Store-Tarball von Hand dorthin kam, auf NC 35 unter
`apps`, weil dort `occ app:install` installiert hat. Eine Opcache-Probe über das Dateialter an
einem verdrahteten Pfad prüft auf NC 35 eine Datei, die es nicht gibt, und meldet `Alter 0`,
was sich als "frisch ersetzt, alles in Ordnung" liest. Verbindlich ist deshalb die 401-Probe,
die Verhalten misst statt Dateizustand: `PROBE401 route=forms status=401 bytes=170
ergebnis=ok`. Der Pfad wurde erfragt und nicht angenommen (`APPPFAD erfragt=ja pfad=apps
verdrahtet=nein`).

## Lehre 3: die Antwortzahl steht auch in der Seitenleiste, und das ist die falsche Quelle

Der erste Auswertungsversuch der Oberfläche hat für `owner` fünfmal `seite=3` geliefert,
obwohl die API bei F2 bis F5 1, 0, 0 und 1 sagt. Ursache: die Formularliste der Seitenleiste
nennt die Antwortzahl **jedes** Formulars, und ein Regex über den ganzen Seitentext trifft
den Listenwert von F1. Die Zahl sah plausibel aus und war falsch, dieselbe Fehlerform wie
Lehre 2, nur eine Ebene höher.

Der zweite Anlauf wertet ausschließlich den Hauptbereich (`main`) aus, wo
`<Formularname> <Zahl> responses` steht, und nutzt den Formularnamen als Gegenprobe gegen
alten Inhalt: steht dort nicht `p37-F<n>-`, gilt die Zelle nicht als gemessen. Dazu eine
Stabilitätsprobe (zwei Messungen des Hauptbereichs im Abstand von 2,5 s müssen gleich sein)
und die Regel, dass eine unklare Zelle `unklar` bleibt und die Datei dann gar nicht
geschrieben wird. Im gültigen Lauf: 30 Zellen, alle stabil, keine unklar.

Nebenbefund zur Navigation: die URL mit `/index.php/` wird von der Vue-Route doppelt
zusammengesetzt (`/apps/forms/<hash>/apps/forms/<hash>/results`) und landet auf der
Formularliste. Ohne `/index.php/` führt sie korrekt auf `/results/summary`. Eine naive
Auswertung hätte daraus "keine Ergebnisseite" gemacht, also eine Rechteaussage aus einem
eigenen Navigationsfehler.

## Abweichungen vom Plan, benannt und nicht improvisiert

1. **Forms 5.4.5 statt 5.4.4**, wie schon in 37-03: der Store führt 5.4.4 nicht mehr. Der
   Vergleich NC 34 gegen NC 35 ist dadurch sogar versionsgleich.
2. **Kein Basis-Durchlauf ohne Forms.** Der Schritt `absent` existiert im Messprogramm nicht
   mehr (`ENTSCHEID Q-37-05-umfang` vom 07.12., `STEPS` führt nur `baseline`, `setup`,
   `matrix`, `impersonation`, `results-ui`). Protokolliert als begründete Auslassung, die der
   Plan für diesen Fall zulässt: `ABSENT nc35
   entfaellt=owner-entscheid-q-37-05-umfang stand=bereits-installiert-5.4.5`. Der Zustand ohne
   Forms bleibt Lücke, weil Anlauf 1 Forms schon installiert hatte.
3. **Die automatischen Prüfzeilen von Task 1 und 2 können nicht grün werden.** Sie verlangen
   `APPSTATE` und `UI rolle=subself`; `APPSTATE` entstammt den gekürzten Variantenschritten,
   und die Oberflächenzeilen heißen im Programm `OBERFLAECHE`, nicht `UI`. Owner-Entscheid
   schlägt Plandatei, wie in 37-03. Belegt sind die Inhalte: 195 `MATRIX nc35`, 30
   `OBERFLAECHE nc35`, `VERGLEICH abweichend=0`.
4. **admin nur unter Impersonation**, weil `.env.exapp` kein Admin-App-Kennwort führt (13
   Zellen `basic status=-1 grund=kein-zugang`). Die Admin-Parität bleibt damit auf beiden
   Instanzen offen. Owner-Entscheid dazu steht weiter aus.
5. **Die 13 Dubletten sind geprüft, nicht angenommen.** 195 MATRIX-Zeilen je Instanz sind 182
   Zellen plus 13 Wiederholungen, alle `rolle=admin modus=basic`, in beiden Instanzen dieselben
   Schlüssel, keine widersprüchlich (`VERGLEICH dubletten_nc34=13 dubletten_nc35=13
   widerspruch=0`). Ohne diese Prüfung wären 13 Zellen still aus dem Vergleich gefallen.

## Rückbau und Zustand der Maschine

`BASELINE nc35 phase=nachher` ist in allen sechs Forms-Zählern 0, `konten=0`, `gruppe=nein`,
also `BASELINE gleich=ja abweichend=-`. Entfernt wurden 5 Formulare, 6 Konten und die Gruppe
`f-grp`; die zwei Forms-Einstellungen stehen wieder auf Standard (`EINSTELLUNGEN forms
gleich=ja`, Beleg: phase=vorher `standard`, nachher `standard`, dazwischen `yes`). Forms
bleibt installiert, wie die Freigabe es erlaubt. Die drei Container sind in umgekehrter
Startreihenfolge gestoppt, `docker ps` ist leer (`DOCKER ende eigene=0`), kein fremder
Container wurde angefasst. Der Scratch-Ordner `p37` mit der Kontendatei ist gelöscht
(`TOKENDATEIEN geloescht=ja`), ebenso Sicherungskopie und Bildschirmfoto.

Das RAM-Tor schlug einmal zu (2579144 KiB gegen 4194304 Soll) und ging mit dem Mittel aus
37-RULES Abschnitt 5 beim ersten Versuch auf (`drop_caches` plus `compact_memory` in der
Docker-WSL, 75 s warten, danach 4911060 KiB). Vor dem Rückbau waren 6769428 KiB frei, weil
der Browser der Oberflächenmessung vorher geschlossen wurde. Die Lehre aus 37-03 hat
getragen.

## Gates

Dieser Plan hat `src/`, `tests/`, `scripts/`, `README*`, `docs/` und `appinfo/` nicht
angefasst, deshalb entfallen die sechs Gates aus 37-RULES Abschnitt 3. Die Hilfsskripte der
Oberflächenmessung lagen im Scratchpad und nicht im Repo. Teil-A-Beweis gegen die Ersatzbasis
`main` `01186995` (37-01 hat sie begründet): `git diff --stat 01186995 -- src/ docs/ README.md
CHANGELOG.md appinfo/` ist leer.

## Übergabe an 37-05

FORM-01 steht jetzt auf NC 34 und NC 35. Offen bleiben zwei Dinge, die 37-05 nicht selbst
entscheiden kann: das Admin-App-Kennwort in `.env.exapp` (sonst bleibt die Admin-Parität auf
beiden Instanzen eine Lücke) und der Zustand "Forms nicht installiert", der Grundlage des
Hinweistexts von FORM-02 ist und auf keiner der beiden Instanzen gemessen wurde.

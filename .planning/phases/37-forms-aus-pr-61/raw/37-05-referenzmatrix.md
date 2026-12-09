# Referenzmatrix FORM-01

Zusammenfassung der beiden Referenzmessungen, als Gegenprobe für Teil B. Jede Aussage nennt
die Rohzeile, aus der sie stammt. Was nicht gemessen wurde, steht am Ende unter "Ehrliche
Lücken" und wird hier nicht behauptet.

| | |
|---|---|
| Stand | 2026-12-09 |
| Instanzen | Nextcloud 34.0.3 (Stapel `nc-mcp-exapp`), Nextcloud 35.0.0 (Stapel `nc35-*`) |
| Forms-Versionen | 5.3.8 und 5.4.5 auf NC 34, 5.4.5 auf NC 35 |
| Rohprotokolle | `raw/37-03-messungen-nc34.txt` (Commit `a96f7673`), `raw/37-04-messungen-nc35.txt` (Commit `a1bf56cb`) |
| Messprogramm | `scripts/forms_measure.py` (37-02, Commits `43a907f0`, `bc064a6d`, `37351fb3`) |
| Rollen | `owner`, `res` (Ergebnisrecht), `sub` (Freigabe ohne eigene Antwort), `subself` (hat selbst geantwortet), `grp` (Mitglied von `f-grp`), `foreign` (ohne jede Freigabe), `admin` (ohne Freigabe) |
| Formulare | F1 normal freigegeben, F2 `permitAllUsers`, F3 `permitAllUsers` und für alle sichtbar, F4 abgelaufen mit bleibenden Freigaben, F5 anonym |

Belege für den Aufbau: `SETUP formulare=5 freigaben=7 einreichungen=5`, `GRUPPE f-grp
mitglied=f-grp-member`, `ZUSTAND form=F2 schluessel=access`, `ZUSTAND form=F3
schluessel=access`, `ZUSTAND form=F4 schluessel=expires`, `ZUSTAND form=F5
schluessel=isAnonymous` (beide Instanzen).

## Rolle gegen Route

Die Zellen sind `HTTP-Status/Anzahl`. `(I)` heißt: nur unter AppAPI-Impersonation gemessen,
weil `.env.exapp` kein Admin-App-Kennwort führt (`MATRIX ... rolle=admin status=-1
grund=kein-zugang` unter `modus=basic`, 13 Zellen je Instanz).

**Diese eine Tabelle gilt für alle drei gemessenen Kombinationen.** Das ist nicht
angenommen, sondern geprüft: die Zellen von NC 34 mit Forms 5.3.8, NC 34 mit 5.4.5 und
NC 35 mit 5.4.5 sind zeichengleich, und der Zellvergleich NC 34 gegen NC 35 steht als
`VERGLEICH abweichend=0` bei `vergleichbar=182` im nc35-Protokoll.

| Route | owner | res | sub | subself | grp | foreign | admin |
|---|---|---|---|---|---|---|---|
| `GET forms` (owned) | 200/5 | 200/0 | 200/0 | 200/0 | 200/0 | 200/0 | 200/0 (I) |
| `GET forms?type=shared` | 200/0 | 200/3 | 200/2 | 200/3 | 200/2 | 200/1 | 200/1 (I) |
| `GET forms/{F1}` | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 | 403/0 | 403/0 (I) |
| `GET forms/{F2}` | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 (I) |
| `GET forms/{F3}` | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 | 200/1 (I) |
| `GET forms/{F4}` | 200/1 | 200/1 | 200/1 | 403/0 | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F5}` | 200/1 | 403/0 | 403/0 | 200/1 | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F1}/submissions` | 200/3 | 200/3 | 403/0 | **200/1** | 200/3 | 403/0 | 403/0 (I) |
| `GET forms/{F2}/submissions` | 200/1 | 403/0 | 403/0 | 403/0 | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F3}/submissions` | 200/0 | 403/0 | 403/0 | 403/0 | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F4}/submissions` | 200/0 | 200/0 | 403/0 | 403/0 | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F5}/submissions` | 200/1 | 403/0 | 403/0 | **403/0** | 403/0 | 403/0 | 403/0 (I) |
| `GET forms/{F1}/submissions/{fremde Id}` | 200/1 | 200/1 | 403/0 | 403/0 | 200/1 | 403/0 | 403/0 (I) |

Impersonation ist kein eigener Rechtepfad: `PARITAET` steht in beiden Instanzen 91 mal,
78 mal `gleich=ja`, kein einziges Mal `gleich=nein`; die 13 Zellen ohne Urteil sind die
`admin`-Zellen ohne Basic-Zugang (`basic=fehlt`).

### Zwei Zellen weichen von der Hypothese ab, beide zu weniger Sicht

1. **`submissions` F5 für `subself`: 403, nicht 200/1.** Die Hypothese aus
   37-RESEARCH.md gab dem Einreichenden seine eigene Antwort auf dem anonymen Formular. Die
   Ursache steht als Messung daneben: `EINREICHUNGEN form=F5 zeilen=1 zugeordnet=0`. Eine
   Antwort auf ein anonymes Formular hängt an keinem Konto, also ist auch der Einreichende
   nicht von anderen zu unterscheiden. Die Hypothese im Messprogramm ist daraufhin korrigiert
   (Commit `7e9b6f62`, `_SUBMISSION_SIGHT["F5"]` führt nur noch `owner`), und NC 35 hat die
   korrigierte Fassung bestätigt: alle 30 `HYPOTHESE`-Zeilen `gleich=ja`.
2. **`GET forms/{F5}` für `subself`: 200.** Das Formular zu öffnen ist ein anderes Recht
   (`hasUserAccess`) als seine Antworten zu sehen (`canSeeResults`). `_FORM_ACCESS` behält
   `subself` auf F5 deshalb bewusst.

Weitere Abweichungen gegenüber der Tabelle in 37-RESEARCH.md, die keine Rechtefragen sind,
sondern eine zu knappe Hypothese: `?type=shared` liefert `res` 3, `sub` 2 und `subself` 3
Formulare statt 2, 1 und 2, weil `FormsService::getSharedForms` F3 jedem Konto mitgibt,
solange `allowShowToAll` an ist. Die Erwartung im Messprogramm führt diese Vereinigung
(`_SHARED_LISTS`), sonst hätte jeder Lauf einen Fehlalarm erzeugt.

## Was die Ergebnisseite zeigt

Je Zelle `API-Status/Anzahl` gegen die Zahl der auf der Ergebnisseite sichtbaren Antworten.
Gemessen auf NC 34 mit Forms 5.4.5 und auf NC 35 mit 5.4.5, beide Male 30 von 30 Zellen
`urteil=GLEICH`, `OBERFLAECHE zeilen=30 offen=0 befunde=0`.

| Formular | owner | res | sub | subself | grp | foreign |
|---|---|---|---|---|---|---|
| F1 | 200/3 zu 3 | 200/3 zu 3 | 403/0 zu keine | **200/1 zu 1** | 200/3 zu 3 | 403/0 zu keine |
| F2 | 200/1 zu 1 | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine |
| F3 | 200/0 zu 0 | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine |
| F4 | 200/0 zu 0 | 200/0 zu 0 | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine |
| F5 | 200/1 zu 1 | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine | 403/0 zu keine |

Der entscheidende Fall ist `subself` auf F1: die Oberfläche zeigt genau eine Antwort, nicht
drei. Die Oberfläche ist damit keine zweite Rechtelogik, sondern die Referenz von D-37-02.
`admin` fehlt in dieser Tabelle, weil dafür ein Admin-Kennwort für den Browser nötig wäre.

## Listenfelder: die Rechteliste ist geschönt

`permissions` und `submissionCount` je Rolle auf F1, beide Instanzen, jeweils `gleich=ja`:

| Rolle | `permissions` | `submissionCount` |
|---|---|---|
| owner | `edit+embed+results+results_delete+submit` | 3 |
| res | `results+submit` | 3 |
| sub | `submit` | fehlt |
| subself | `results+submit` | 1 |
| grp | `results+submit` | 3 |

`subself` trägt `results`, ohne dieses Recht je bekommen zu haben (Fallgrube 2 aus
37-RESEARCH.md, live bestätigt). Die Sicht ist trotzdem eingeschränkt, weil Forms die Menge
filtert und nicht das Listenfeld. Wer `permissions` als Rechtequelle liest, liegt falsch.

## Fremde Antwort als Gegenprobe

`GET forms/{F1}/submissions/{Id einer Antwort des Eigentümers}`, geprüft über einen
Zufallsmarker: `MARKER ... fremder_marker=ja` steht 4 mal, und zwar nur für `res` und `grp`,
`fremder_marker=nein` 18 mal (nc35; nc34 44 Marker-Zeilen im selben Muster). Nur das Recht
`results` öffnet eine fremde Antwort. `subself` sieht sie nicht, obwohl das Listenfeld
`results` behauptet.

## Anlegekette

`ANLEGEN` je Formular, beide Instanzen, jeweils `gleich=ja`:

| Formular | Fragen | Anfragen |
|---|---|---|
| F1 | 8 | 14 |
| F2 bis F5 | je 1 | je 4 |

Gemessen, nicht hochgerechnet: ein Formular mit acht Fragen verschiedener Typen kostet 14
Anfragen, eines mit einer Frage 4. Die Zahl hängt am Typ, weil nur `multiple`,
`multiple_unique` und `dropdown` zusätzliche `POST options` brauchen.

## Annahmen aus 37-RESEARCH.md

| # | Annahme | Ergebnis |
|---|---|---|
| A1 | Ergebnisseite nutzt `GET .../submissions` und zeigt Einreichenden ohne `results` nur die eigene Antwort | **teilweise bestätigt**: die Sicht ist belegt (30 von 30 Zellen `GLEICH`, `subself` genau 1). Dass die Oberfläche dieselbe Route aufruft, ist **nicht** gemessen, die Netzwerkaufrufe wurden nicht mitgeschnitten |
| A2 | Mit deaktiviertem Forms fehlt `forms` in den Capabilities, Routen antworten 404 | **offen**, nicht gemessen (kein `APPSTATE` in beiden Protokollen) |
| A3 | Forms nur für Gruppen aktiviert: Capability fehlt für Nichtmitglieder | **offen**, nicht gemessen |
| A4 | Drosselung zählt je IP, auch unter Impersonation | **offen**: auf beiden Instanzen stand `BRUTEFORCE schutz=false`, der Schutz war aus, also war keine Drosselung messbar |
| A5 | `linearscale` ohne `extraSettings` ist in der Oberfläche brauchbar | **offen**, nicht gemessen |
| A6 | Limits Standard 20, Höchstwert 100, 30 Fragen, 50 Optionen | **für die Connector-Seite widerlegt und präzisiert** (37-07, 09.12.2026): `forms_browse` führt `limit` mit Standard 50, Mindestwert 1 und Höchstwert 200, `offset` ab 0. Die Forms-API-Seite (`limit=0` wird 1, `limit=5000` wird 1000) und `filteredSubmissionsCount` bleiben **ungemessen** |
| A7 | Endstand Budget 25900 bis 26700 Bytes ohne PR #54 | **bestätigt**: `scripts/check_tool_budget.py` meldet am 2026-12-09 25899 Bytes bei 35 Werkzeugen, Budget 26000 |
| A8 | Formularsperre stört den Eigentümer nicht | **offen**, nicht gemessen (kein `lockedBy` oder `lockedUntil` in den Protokollen) |
| A9 | Der Form-Hash im Weblink ist kein Geheimnis, weil Zugriff Anmeldung und Recht verlangt | **teilweise bestätigt**: `foreign` bekommt auf F1, F4 und F5 durchgehend 403, obwohl der Hash in der aufgerufenen Adresse stand. Dass der Hash selbst unkritisch ist, folgt daraus für die geprüften Formulare, nicht allgemein |

## Ehrliche Lücken

Diese Punkte des Plans sind **nicht** gemessen. Sie stehen hier, damit Teil B sie nicht für
belegt hält:

1. **Forms nicht installiert** (Capabilities ohne `forms`, Status je Route). Der Schritt
   `absent` entfiel mit `ENTSCHEID Q-37-05-umfang` vom 07.12., und auf NC 35 war Forms durch
   den abgerissenen ersten Anlauf schon installiert
   (`ABSENT nc35 entfaellt=owner-entscheid-q-37-05-umfang`). Das ist die Grundlage des
   Hinweistexts von FORM-02 und damit die wichtigste Lücke.
2. **Forms nur für eine Gruppe aktiviert.** Nicht gemessen (A3).
3. **Seiten und Kappung** (`limit=0`, `limit=5000`, `offset`, `filteredSubmissionsCount`,
   Reihenfolge). Nicht gemessen (A6).
4. **Drosselung** (zehn 403 hintereinander, Verzögerung, Verhalten unter Impersonation). Auf
   den Testinstanzen war der Bruteforce-Schutz aus, siehe A4. Fallgrube 5 bleibt damit
   unbelegt.
5. **Unified Search**, Provider-Id `forms` und Trefferform. Nicht gemessen.
6. **Abbruch mitten in der Anlegekette** und `restrictCreation`. Nicht gemessen.
7. **Skalen ohne `extraSettings`** (A5). Nicht gemessen.
8. **Formularsperre** `lockedBy` und `lockedUntil` (A8). Nicht gemessen.
9. **`admin` über Basic-Auth.** 13 Zellen je Instanz sind nur unter Impersonation gemessen,
   weil `.env.exapp` kein Admin-App-Kennwort führt. Die Admin-Parität bleibt auf beiden
   Instanzen offen.
10. **Ob die Oberfläche dieselbe Route nutzt** wie die API (A1, erste Hälfte).

## Was diese Matrix für Teil B trägt

- Die erwarteten Werte je Rolle für den Live-Vergleich in 37-08 stehen in den beiden Tabellen
  oben, für zwei Nextcloud- und zwei Forms-Versionen zeichengleich.
- `forms_browse` darf in keiner Zelle mehr zeigen als die Spalte der jeweiligen Rolle. Mehr
  Sicht ist ein Sicherheitsbefund und hält Teil B an (37-RULES Abschnitt 11).
- Wer `permissions` aus den Listenfeldern als Rechtequelle benutzt, baut auf einem geschönten
  Feld. Die Mengenfilterung von Forms ist die Wahrheit.

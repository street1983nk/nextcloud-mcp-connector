# 37-05: Referenzmatrix, Review-Checkliste und Teil-A-Sicherheitsvertrag

**Teil A ist abgeschlossen.** Die Referenzmessung liegt jetzt nicht nur als Rohprotokoll vor,
sondern auch als lesbare Matrix, und die Review-Checkliste ist als Owner-Entwurf fertig. Der
Sicherheitsvertrag der Phase ist auf den Stand der Ausführung gebracht.

**Die zwei offenen Einträge des Sicherheitsvertrags sind am 09.12.2026 vom Owner entschieden**,
siehe den letzten Abschnitt. `threats_open` steht damit auf 0 und die Phase ist nicht mehr
angehalten.

## Was entstand

| Datei | Umfang | Inhalt |
|---|---|---|
| `raw/37-05-referenzmatrix.md` | 173 Zeilen | Rolle gegen Route, Ergebnisseite, Listenfelder, Anlegekette, Annahmen A1 bis A9, zehn ehrliche Lücken |
| `raw/37-05-review-checkliste.md` | 149 Zeilen | Abschnitte A bis G, je Prüfpunkt mit "Wie wir es prüfen" und "Was ein Fund heißt" |
| `37-SECURITY.md` | bestand schon | 19 Registerzeilen von ENTFALLEN auf CLOSED umgestellt, Kopf und T-37-F-04 nachgetragen |

Dazu zwei Korrekturen an bestehenden SUMMARYs, siehe unten.

## Task 1: die Matrix sagt nur, was gemessen wurde

Der stärkste Befund der Zusammenfassung ist eine Gleichheit: **eine einzige Tabelle gilt für
alle drei gemessenen Kombinationen.** NC 34 mit Forms 5.3.8, NC 34 mit 5.4.5 und NC 35 mit
5.4.5 sind zeichengleich. Das ist nicht behauptet, sondern maschinell geprüft: die Tabellen
wurden aus den Rohprotokollen erzeugt und gegeneinander verglichen, nicht abgeschrieben.

Die Matrix nennt je Aussage die Rohzeile. Zwei Zellen weichen von der Hypothese ab, beide zu
weniger Sicht (F5 `subself` auf `submissions` 403 statt 200/1, und das Öffnen von F5 als
anderes Recht). Die Listenfelder sind als geschönt belegt: `subself` trägt `results`, ohne es
je bekommen zu haben, und sieht trotzdem nur die eigene Antwort.

**Zehn ehrliche Lücken** stehen als eigene Liste, damit Teil B sie nicht für belegt hält.
Die wichtigsten: der Zustand "Forms nicht installiert" (Grundlage des Hinweistexts von
FORM-02) ist auf keiner Instanz gemessen, die Drosselung war auf beiden Instanzen
abgeschaltet (`BRUTEFORCE schutz=false`), und Seiten, Kappung, Suchanbieter, Formularsperre
und Skalen ohne `extraSettings` sind gar nicht erhoben. Von den neun Annahmen sind zwei
bestätigt (A7 am gemessenen Budget, A9 für die geprüften Formulare), zwei teilweise (A1, A9)
und sechs offen.

`UMLAUT raw/37-05-referenzmatrix.md geprueft=50 fehler=0`

## Task 2: die Checkliste sagt, wogegen sie prüft

Abschnitte A bis G, jeder Prüfpunkt mit Prüfweg und Befundschwere. Die drei Owner-Entscheide
sind wörtlich zitiert und umgesetzt: Q-37-01 (kein Schalter, ein Schalter wäre ein
Abweichungsbefund), Q-37-03 (Datei-Antworten gegen `kein-ki`, Muss-Befund) und Q-37-04 samt
Nachtrag vom 30.11. (Positivliste `title`, `description` am Formular, `isRequired`, `name` an
der Frage). Der Prüfpunkt "Fragenbeschreibung" aus Open Question 6 steht in Abschnitt C: als
PATCH-Schlüssel wäre `description` an der Frage ein Muss-Befund, weil der Nachtrag ihn nicht
nennt.

Zwei Dinge sind dabei ehrlich zu benennen:

1. **Die Liste prüft gemergten Code, keinen kommenden PR.** PR #65 ist als `aa163e0e`
   gemergt, der Vertrag dazu liegt auf `main`. Die Liste ist deshalb das Raster für 37-07 und
   37-08; wo das Audit vom 06./07.12. einen Punkt schon belegt hat, steht die Eintrags-Id
   dabei. Das ersetzt die eigene Gegenprobe nicht (R9).
2. **`EXPECTED_PATCH_CALLS` gibt es nicht.** Q-37-04 verlangte diesen Zähl-Pin; geliefert ist
   mit `PATCH_HOME` und `PATCH_CALLER` eine strengere Bindung der einen PATCH-Stelle. Das ist
   kein Muss-Befund (so auch `T-37-F-06`), aber es steht als Abweichung in der Liste statt
   stillschweigend als erfüllt.

Das Budget ist live gemessen, nicht aus der Planung übernommen: **25899 Bytes bei 35
Werkzeugen gegen ein Budget von 26000, also 101 Bytes Rest.** `forms_create` liegt mit 1305
Bytes unter der Decke von 1400. Damit ist A7 bestätigt, und jede weitere
Werkzeugbeschreibung kippt das Gate; die Neuverankerung bleibt der Checkpoint `budget-e1` in
37-10.

`UMLAUT raw/37-05-review-checkliste.md geprueft=87 fehler=0`

## Task 3 und die Abweichung, die entschieden werden muss

**Der Plan verlangt, `37-SECURITY.md` anzulegen, mit `status: partial` und
`threats_open: 0`. Die Datei existiert aber längst** (angelegt am 06.12.2026, 74 Einträge,
54 KB): sie trägt das Audit des gemergten Forms-Codes mit den Registern aus den Plänen
(T-37-01 bis T-37-55), dem geprüften Code (T-37-PR-01 bis 11) und den Audit-Befunden
(T-37-F-01 bis 08). Sie durch einen Teil-A-Vertrag zu ersetzen hätte geprüfte Arbeit
vernichtet. Deshalb wurde sie **ergänzt und nicht überschrieben**:

- **19 Registerzeilen umgestellt** (T-37-01, T-37-02, T-37-04 bis T-37-20): ihre
  ENTFALLEN-Begründung lautete "die Tätigkeit hat nie stattgefunden", und das stimmt seit der
  Ausführung von 37-01 bis 37-05 nicht mehr. Jede Zeile trägt jetzt einen Protokollbeleg, und
  der alte Stand bleibt in der Belegspalte sichtbar.
- **Stand jetzt: 74 Einträge, 59 CLOSED, 13 ENTFALLEN (alle aus Teil B), 2 OPEN.**
- Eine Zeile wurde dabei mit benannter Genauigkeit geschlossen: T-37-06 verlangt keinen
  Import eines Forms- oder OCS-Moduls des Connectors. Der eigene OCS-Parser ist da
  (`parse_envelope`), aber es gibt **einen** Connector-Import, `mcp_connector.nextcloud.credentials`.
  Er fällt nicht unter das Verbot und steht jetzt ausdrücklich im Beleg, statt zu fehlen.

**`status` bleibt `open`, `threats_open` bleibt `2`.** Beide offenen Einträge schließen nach
ihrem eigenen Wortlaut nur durch einen Owner-Entscheid:

- **T-37-F-04 (mittel):** "Phase nie über GSD ausgeführt, Review und Merge in einer Hand".
  Die erste Hälfte ist jetzt erfüllt, und das ist nachgetragen: SUMMARYs, `raw/`,
  Messprogramm, Matrix und Checkliste liegen vor, die Rechteparität ist auf beiden Instanzen
  gemessen. Die zweite Hälfte bleibt und ist nachträglich nicht herstellbar: geprüft,
  gehärtet und gemergt hat derselbe Owner. Der Eintrag verlangt selbst einen Owner-Entscheid,
  entweder "Rest von Teil A gilt als nachgezogen" oder eine Zeile im Accepted Risks Log.
- **T-37-F-08 (niedrig):** eine negative Capabilities-Antwort wird 60 s gehalten. Nicht
  Forms-spezifisch, wartet auf kleine Änderung oder akzeptiertes Risiko.

`threats_open: 0` zu schreiben wäre also keine Erfüllung des Plans, sondern eine falsche
Zahl. Nach 37-RULES Abschnitt 11 hält ein offener Threat die Phase an, und genau das ist
hiermit gemeldet.

## Zwei Zitierfehler in bestehenden SUMMARYs, korrigiert

`37-03-SUMMARY.md` und `37-04-SUMMARY.md` schrieben, die Messung beantworte **T-37-F-04**.
Das ist zu weit gegriffen: jener Eintrag ist ein Prozessbefund und schließt nur per
Owner-Entscheid. Gemeint war die Sachfrage der Rechteparität, **T-37-33**, die bereits CLOSED
ist. Beide Sätze sind korrigiert, mit Datum und Begründung an der Stelle, und der Hinweis
steht auch im Beleg von T-37-F-04. Der Fehler stammt aus der Sitzung vom 09.12. und wurde
beim Lesen des Vertragswortlauts gefunden.

## Gates und Teil-A-Beweis

Dieser Plan hat `src/`, `tests/`, `scripts/`, `README*`, `docs/` und `appinfo/` nicht
angefasst, deshalb entfallen die sechs Gates aus 37-RULES Abschnitt 3. Geändert sind nur
Dateien unter `.planning/phases/37-forms-aus-pr-61/`. Teil-A-Beweis gegen die Ersatzbasis
`main` `01186995`: `git diff --stat 01186995 -- src/ docs/ README.md CHANGELOG.md appinfo/`
ist leer. Geheimnis-Scan über Matrix und Checkliste: `scan: 0 hit(s) in 2 file(s)`.
Dash-Prüfung über beide neuen Dokumente: 0 Treffer.

## Übergabe

- **Der Owner liest Matrix und Checkliste** und entscheidet über T-37-F-04 und T-37-F-08.
  Ohne diese zwei Entscheide bleibt `threats_open: 2`, und die Phase ist nach eigener
  Hausregel nicht abhakbar.
- **Teil B wartet auf nichts mehr außer dem Owner.** Der Forms-Code ist gemergt, das PR-Gate
  37-06 ist damit gegenstandslos in seiner ursprünglichen Form: es sollte prüfen, ob ein PR
  bis zum Stichtag kommt. 37-07 (statische Prüfung) und 37-08 (Live-Vergleich gegen die
  Referenzmatrix) sind weiter sinnvoll und können gegen den gemergten Code laufen.
- **Die größte offene Messlücke** ist der Zustand "Forms nicht installiert". Er ist die
  Grundlage des Hinweistexts von FORM-02 und auf keiner der beiden Instanzen erhoben.

## Owner-Entscheide vom 09.12.2026

Beide offenen Einträge sind entschieden, der Vertrag steht jetzt auf `status: partial` und
`threats_open: 0`, bei 74 Einträgen 61 CLOSED, 13 ENTFALLEN (alle aus Teil B) und 0 OPEN.

- **T-37-F-04: zweiteilig geschlossen.** Die Artefakt-Hälfte gilt als nachgezogen, mit den
  Belegen dieser Nacht. Die nicht herstellbare Hälfte, der nicht unabhängige Review von Pull
  Request #65, ist als ausdrücklich akzeptiertes Risiko **AR-37-02** mit Datum eingetragen.
  Der Eintrag ist damit geteilt und beide Teile sind benannt, statt die Zeile glatt zu
  schließen.
- **T-37-F-08: akzeptiertes Risiko AR-37-03**, fail-closed bleibt bewusst, damit eine wirklich
  fehlende App nicht verschleiert wird.

**Die Folgeaufgabe ist am 09.12.2026 auf Owner-Auftrag erledigt**, in einem eigenen Commit
außerhalb von Teil A: der erklärende Satz zu T-37-F-08 steht jetzt in `docs/hardening.md`
Abschnitt 8, dreisprachig (`hardening.md`, `hardening.de.md`, `hardening.fr.md`). Er nennt,
was gehalten wird (welche Apps und Funktionen die Nextcloud meldet, keine Inhalte), wie lange
(60 Sekunden je Konto, `TTL_SECONDS = 60.0`), was ein Nutzer davon merkt und warum es so
bleibt. Dabei präzisiert er eine bis dahin absolute Zusage im selben Abschnitt: dort stand
"indexiert, puffert und kopiert nichts", und die Haltezeit war die unbenannte Ausnahme.

Zwei Dinge gehören zur Buchführung dieses Commits: er fasst `docs/` an, deshalb sind die sechs
Gates aus 37-RULES Abschnitt 3 dafür gelaufen, und der Teil-A-Diffbeweis gegen `01186995` ist
seitdem nicht mehr leer. Beides ist richtig, denn der Commit gehört nicht zu Teil A, sondern
setzt den Owner-Entscheid zu AR-37-03 um.

Mit diesen Entscheiden sind die Prüfzeilen aller drei Tasks grün.

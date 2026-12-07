# Phase 37, Teil A: was noch offen ist

Stand 07.12.2026, geschrieben in 37-01 Task 1. Zwei Freigaben fehlen, dazu eine Empfehlung
zum Umfang. Alles andere ist bereits entschieden und steht in `raw/37-freigaben.txt`.

## Schon entschieden, nicht erneut gefragt

Q-37-01 bis Q-37-04 hat der Owner am 27.11.2026 beantwortet
(`.planning/OWNER-ENTSCHEIDE-v1.9.md`, Commit b81e9f04), Q-37-04 am 30.11. im Pull Request #65
um `name` an der Frage erweitert. Diese vier Zeilen stehen übernommen in der Freigabendatei,
mit Quelle und Datum. Der Plan 37-01 sah vor, sie zu stellen; sie lagen schon vor, und die
Hausregel "vor Rückfragen den ganzen Verlauf lesen" gilt auch hier.

Q-37-02 (Stichtag 11.12. für den PR) ist gegenstandslos: der PR kam am 30.11., ist gemergt,
und der Sicherheitsvertrag dazu liegt seit heute auf `main`.

## Empfehlung zum Umfang von Teil A

Teil A war geschrieben, als es den PR noch nicht gab. Seitdem ist viel von dem, was die
Referenzmessung belegen sollte, auf anderem Weg belegt: alle fünf Rollen des
Antwortenfensters laufen als Livefälle in der CI, auf Nextcloud 34 und auf 35.0.1, je
`9 passed` im Lauf 47734969763.

Was damit NICHT belegt ist, und genau das ist der Kern von T-37-F-04: die Livefälle
vergleichen unsere API-Antwort gegen unsere eigene Erwartung, nicht gegen das, was die
Ergebnisseite von Forms dem Konto im Browser zeigt. Ein Rechtefehler, der in beiden Richtungen
gleich falsch ist, fällt dabei nicht auf. Der unabhängige Vergleich Oberfläche gegen API ist
der Teil, der fehlt, und er ist auch der Teil, den die Hausregel "Gegenprobe nie mit dem
Muster der Umsetzung" verlangt.

**Empfehlung: Teil A auf diesen Kern kürzen.** Gemessen wird je Rolle, was die
Ergebnisseite in der Forms-Oberfläche zeigt (Playwright), gegen das, was `forms_browse`
antwortet, auf NC 34 und NC 35. Routen, Seiten und Anlegekette werden nicht erneut
durchmessen, die stehen aus der Recherche und aus den Livefällen. Das kürzt den Umfang
deutlich und lässt die Qualität der Aussage unberührt: wenn die Oberfläche und die API je
Rolle dasselbe Fenster zeigen, ist T-37-F-04 sachlich geschlossen, und wenn nicht, haben wir
einen Sicherheitsbefund, den bisher niemand hätte sehen können.

Alternative, falls du es anders willst: Teil A vollständig nach Plan, also zusätzlich Routen,
Seiten, Anlegekette, Drosselung und Suchanbieter neu messen. Kostet geschätzt einen halben
bis einen Tag mehr und wiederholt überwiegend Belegtes.

## Freigabe 1: messung-nc34

Was passiert auf der Instanz `nc-mcp-exapp` (NC 34.0.3, Port 8081):

- Forms aus dem Store installieren, falls nicht vorhanden (Version wird protokolliert)
- Testkonten mit Präfix `f-` und die Gruppe `f-grp` anlegen, Passwörter nur im Speicher des
  Laufs, App-Passwörter über `occ`
- ein Formular je Rolle anlegen, Fragen und Antworten mit Zufallsmarkern `p37...`
- Freigaben setzen (Konto mit Ergebnisrecht, Konto ohne Ergebnisrecht)
- Admin-Einstellungen von Forms kurz umstellen, soweit die Matrix das braucht
- danach alles zurückbauen: Konten und Gruppe löschen, Formulare löschen, Einstellungen
  zurück, Bruteforce-Zähler zurücksetzen

Nicht angefasst: fremde Container, Volumes, `docker down`, bestehende Konten und Daten.

**Offene Teilfrage:** bleibt Forms nach der Messung installiert oder wird es
deinstalliert? Empfehlung: installiert lassen. Es kostet nichts, und die CI installiert es
in ihren Wegwerf-Instanzen ohnehin selbst.

Antwortzeile, die ich dann eintrage:
`FREIGABE messung-nc34 antwort=<deine Antwort> datum=2026-12-07`

## Freigabe 2: messung-nc35

Dasselbe auf der Instanz `nc35-*` (Port 8082), strikt danach und nie gleichzeitig: erst NC34
abbauen, dann NC35 starten. Gleiche Rückbauzusage.

Antwortzeile:
`FREIGABE messung-nc35 antwort=<deine Antwort> datum=2026-12-07`

## Was noch wartet, unabhängig davon

T-37-F-08 (niedrig): die Momentaufnahme der Capabilities wird 60 Sekunden gehalten, auch
ohne den Abschnitt einer optionalen App. Entweder eigener kleiner Plan mit Gegenprobe oder
akzeptiertes Risiko mit Datum. Blockiert Teil A nicht.

# 37-09 bis 37-12: Abschluss von Teil B

**Zwei der vier Pläne sind gegenstandslos, zwei sind erfüllt.** Der Grund ist derselbe für
alle: Pull Request #65 wurde am 02.12.2026 gemergt, lange vor dieser Sitzung, und die Pläne
waren für einen offenen PR geschrieben.

Protokoll: `raw/37-12-nachzug.txt`.

## Was erfüllt ist

**37-10, Budget.** Am ausgelieferten Stand gemessen, nicht an einem alten CI-Lauf: 25899 von
26000 Bytes bei 35 Werkzeugen, Exit 0, also **grün**. `forms_create` liegt mit 1305 Bytes
unter der Decke von 1400, das größte Werkzeug ist `files_upload` mit 1377. Weil das Gate grün
ist, entfallen die Owner-Bestätigung E-v1.9-03, der Neuverankerungs-Commit und der Checkpoint
`budget-e1`. Die Decke bleibt unberührt. Der Rest von 101 Bytes ist knapp: die nächste
Werkzeugbeschreibung kippt das Gate.

**37-11, Nachprüfung.** `git rev-parse origin/main` liefert `01186995`, und genau dieser Stand
ist in 37-07 statisch und in 37-08 live geprüft. Damit liegt der geprüfte Code nachweislich
auf `main`, was die Aufgabe von Task 3 war.

## Was gegenstandslos ist

**37-09** wollte Befunde als Entwurf an den Owner geben, der sie am offenen PR postet, und
danach die Antwort des Beitragenden abwarten. Es gibt keinen offenen PR. Die Befunde dieser
Sitzung stehen in den SUMMARYs von 37-07 und 37-08; keiner ist ein Muss-Befund am Forms-Code,
und keiner braucht eine Antwort des Beitragenden.

**37-11, Tasks 1 und 2** (Vorprüfung und Merge-Freigabe) betreffen einen Merge, der am
02.12. durch den Owner erfolgt ist.

## 37-12, der eigentliche Nachzug

**`docs/threat-model.md` ist unberührt geblieben, weil nichts fehlte.** Der Absatz zu
Fremdtext aus Forms und der Schreibweg von `forms_create` sind vollständig; das Audit hat den
fehlenden vierten Punkt am 06./07.12. nachgezogen (T-37-F-03, Commit `730c3337`). Der einzige
Doku-Nachzug dieser Sitzung betraf die Haltezeit der Capabilities und steht in
`docs/hardening.md` (Commit `1b1e86b8`, zu AR-37-03).

**Der Sicherheitsvertrag ist um fünf Zeilen nachgezogen**, alle zu 37-07 und 37-08:

- **T-37-31** (Proben verändern den PR-Worktree) auf CLOSED: die Proben lagen im Scratchpad
  und kamen erst nach dem Lauf als Quelltext ins Repo; einen PR-Worktree gab es nicht.
- **T-37-32** (Befund einer alten Runde gilt für neuen Stand) auf CLOSED: beide Runden nennen
  ihren Stand in Kopf und Zusammenfassung, und dieser Stand ist nachweislich `origin/main`.
- **T-37-37** (Livebeleg für falschen Stand) auf CLOSED: aus demselben Nachweis.
- **T-37-33** um den direkten Beleg ergänzt: die Zeile war über die Tests der Umsetzung
  geschlossen, jetzt steht die eigene Messung daneben, 144 von 144 Zellen gleich.
- **T-37-35** (ExApp-Registrierung) bleibt ENTFALLEN, aber mit präziser Begründung: der Owner
  wählte `option-b`, also keine Neuregistrierung, und die installierte Kette bleibt ungeprüft.

**Stand des Vertrags: 74 Einträge, 64 CLOSED, 10 ENTFALLEN, 0 OPEN**, `status: partial`.

## Was offen bleibt

- **Die installierte ExApp-Kette** ist nicht belegt (option-b). Wer das will, fährt option-a.
- **Die Admin-Parität** bleibt offen, solange `.env.exapp` kein Admin-App-Kennwort führt.
- **Die Forms-API-Seite der Seiten und Kappung** (A6) ist ungemessen; die Connector-Seite
  steht mit Zahlen.
- **Eine Zeile in `tests/contract/provider_classes.py`** würde den Provider-Freeze-Test auf
  Instanzen mit Profile Fields grün machen. Der Text steht fertig in `raw/37-08-live.txt`,
  gesetzt ist sie nicht: sie ändert `tests/` einer fremden Phase.
- **`/gsd:secure-phase 37`** läuft durch die Hauptsitzung, bevor ROADMAP und STATE die Phase
  abhaken. Das ist die Übergabe, die 37-RULES Abschnitt 12 verlangt.

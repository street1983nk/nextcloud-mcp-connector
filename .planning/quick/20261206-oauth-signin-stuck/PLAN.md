---
quick_id: 20261206
slug: oauth-signin-stuck
type: quick
status: umgesetzt
date: 2026-12-06
issue: 66
files_modified:
  - src/mcp_connector/exapp/ui/consent.py
  - src/mcp_connector/exapp/ui/strings.py
  - src/mcp_connector/oauth/consent.py
  - docs/client-setup.md
  - tests/unit/test_oauth_consent.py
---

# Quick: der OAuth-Anmeldeschritt bleibt auf "Sign in to continue" stehen (Issue #66)

## Gemeldet und nachgestellt

Excauboi hat am 06.12.2026 gemeldet, dass die Anmeldung stehen bleibt: Nextcloud sagt
"You can close this window", die erste Seite des Connectors bewegt sich aber nicht, weil
sie keinen Refresh hat. Weiter geht es nur, wenn der Nutzer "Check now" findet.

Nachgestellt über die echte Kette (Nextcloud 34, ExApp 0.9.1 als manual-install, der
Ablauf gefahren ohne "Check now" zu drücken):

| Lauf | Seite nach der Autorisierungsanfrage | Selbst-Refresh | nach dem Nextcloud-Login, ohne Klick |
|---|---|---|---|
| URL wie aus der Weiterleitung (`flow` + `login`) | "Sign in to continue" | nein | unverändert, Zustimmung nie erreicht |
| dieselbe URL ohne `login` | "Waiting for your sign in" | ja | dreimal selbst geladen, Zustimmung nie erreicht |
| Gegenprobe mit `step=wait` | "Allow … to use your Nextcloud?" | - | sofort da, mit Kontoname |

**Zweiter Befund, eigenständig und schwerer als der gemeldete:** die Warteseite, die ohne
`step=wait` gerendert wird, refresht sich endlos, pollt aber nie, weil der Poll nur im
`step=wait`-Zweig läuft und ein Refresh ohne Ziel dieselbe Adresse neu lädt. Sie sieht aus
wie Fortschritt und kommt nie an.

Dazu verspricht `docs/client-setup.md` unter "What happens after you enter it", Schritt 4,
genau die Seite, die erst nach "Check now" erscheint.

## Entscheidung

Der Vorschlag aus dem Issue wird übernommen und um zwei Punkte ergänzt:

1. **Die Weiterleitung führt `step=wait` mit.** Dann pollt die Route sofort, und der
   Meta-Refresh der Warteseite behält den Parameter, weil er dieselbe Adresse neu lädt.
   Ohne diesen Punkt würde der Vorschlag den zweiten Befund zum Normalfall machen.
2. **Der Anmeldelink wandert auf die Warteseite.** Damit entfällt die separate Seite
   "Sign in to continue"; der Link verschwindet nicht nach drei Sekunden, was der
   ursprüngliche Grund für die Trennung war.
3. **Der Refresh wird nach Flow-Alter gestaffelt**: drei Sekunden in der ersten Minute,
   danach zehn. Heute erzeugt ein abgebrochener Flow keinen Poll; mit der Warteseite von
   Anfang an wären es bei drei Sekunden bis zu 400 Anfragen über die zwanzig Minuten, die
   ein Flow lebt (T-03-34). Gestaffelt sind es etwa 134, also weniger als der heutige
   schlechteste Fall. Das Alter kommt aus `expires_at` der Flow-Zeile und `FLOW_TTL`, es
   braucht kein neues Feld.
4. **Eine Zeile Text**, weil Nextcloud die Leute auffordert, das Fenster zu schließen:
   "When Nextcloud says you can close its window, come back here: the connection is only
   finished after you press Approve access."

**Umfang erweitert am 06.12. auf Owner-Wunsch ("die 2 Befunde unterwegs genau
analysieren und fixen"):** dieselbe Falle steckt in allen drei Abläufen dieser
Anwendung, nicht nur im gemeldeten.

| Ablauf | Start antwortete mit | Folge |
|---|---|---|
| OAuth-Zustimmung (`oauth/consent.py`) | Übergabeseite ohne Refresh, Poll nur bei `step=wait` | gemeldet in #66 |
| Onboarding (`oauth/connect.py`, App-Passwort) | `handoff_page` ohne Refresh, weiter nur per "Check now" | derselbe Stillstand |
| Standalone-Bindung (`oauth/exchange_enroll.py`) | `handoff_page` ohne Refresh, weiter nur per "Check now" | derselbe Stillstand |

Alle drei bekommen dieselbe Lösung: keine eigene Übergabeseite mehr, der Anmeldelink
steht auf der Warteseite, und die Warteseite pollt und lädt sich selbst neu. Onboarding
und Bindung antworten auf den Start jetzt mit `303` auf ihre Warteadresse (Post/Redirect/
Get), was ein wiederholtes Absenden beim Neuladen ohnehin ausschließt.

**Der Anmeldelink kommt aus der Flow-Zeile, nicht aus der Adresse.** Dafür bekommt die
Tabelle `flows` die Spalte `login_url` (Migration per `ALTER TABLE`, leer als Standard,
kein Nachtragen für alte Zeilen). So muss der Wert nicht durch den Browser laufen und
dort geprüft werden (WR-07); im OAuth-Weg bleibt die bestehende Prüfung, weil der Link
dort schon in der Weiterleitung steht.

**Nicht in diesem Umfang, zweiter Befund vom 06.12.:** die Oberfläche ist über
`:root { color-scheme: light }` fest hell, ein Dunkelmodus greift nicht. Das ist kein
Nebeneffekt dieser Änderung, sondern steht seit dem Bau der Oberfläche so (Commit
`147a68eb`) und betrifft 21 fest kodierte Farbwerte in `layout.py`. Ein sauberer Umbau
braucht Farbtokens, eine `prefers-color-scheme`-Variante und eine Abnahme aller Seiten in
beiden Schemata; das ist ein eigener Durchgang und wurde hier bewusst nicht angefangen.

## Tasks

1. RED-Tests: Weiterleitung trägt `step=wait`; Warteseite trägt den Anmeldelink und die
   neue Zeile; eine URL ohne `step` pollt trotzdem; der Refresh ist gestaffelt; nach
   erfolgreichem Poll kommt die Zustimmungsseite ohne Klick.
2. Umsetzung in `exapp/ui/consent.py` (Warteseite mit Link, gestaffelter Refresh,
   `consent_url` mit `step`) und `oauth/consent.py` (die Verzweigung pollt immer).
3. Bestandstest `test_the_first_page_hands_the_user_over_to_nextcloud` anpassen: er
   kodiert genau das gemeldete Verhalten ("the handoff page polls nothing") und wird zum
   neuen Verhalten umgeschrieben, nicht gelöscht.
4. `docs/client-setup.md` Schritt 4 richtigstellen.
5. Gates, dann Nachstellung erneut fahren: beide Fälle müssen zur Zustimmungsseite führen.

## Sicherheit

- Der Meta-Refresh bleibt ohne Ziel, die Seite kann also weiterhin nicht umgeleitet
  werden (T-03-32 bleibt gewahrt).
- `_sign_in_link` prüft den Link weiter wie heute (Schema, Host, Pfadmarke, WR-07); dass
  er jetzt auf der Warteseite steht, ändert die Prüfung nicht.
- Ein Poll je Seitenaufruf bleibt die Drosselung (T-03-34), die Staffelung senkt die
  Obergrenze.

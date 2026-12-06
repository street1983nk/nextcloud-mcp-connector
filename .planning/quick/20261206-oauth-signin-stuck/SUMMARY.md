---
quick_id: 20261206
slug: oauth-signin-stuck
status: complete
date: 2026-12-06
issue: 66
branch: fix/261206-oauth-signin-stuck
---

# Quick-Summary: der Anmeldeschritt bleibt nicht mehr stehen (Issue #66)

**Alle drei Anmeldeabläufe dieser Anwendung hatten dieselbe Falle: eine Übergabeseite ohne Selbst-Refresh, hinter der eine Warteseite lag, die nur nach einem Klick auf "Check now" überhaupt gepollt hat. Nextcloud sagt in seinem eigenen Fenster "you can close this window", also hörten Leute genau dort auf, ohne Verbindung. Jetzt trägt die Warteseite den Anmeldelink, steht vom ersten Moment an und pollt bei jedem Aufruf.**

## Nachgestellt, nicht nur gelesen

Über die echte Kette (Nextcloud 34, ExApp 0.9.1 als manual-install), der Ablauf bewusst ohne "Check now" gefahren:

| Lauf | vorher | nachher |
|---|---|---|
| URL wie aus der Weiterleitung (`flow` + `login`) | "Sign in to continue", kein Refresh, nach dem Login unverändert | Warteseite mit Link und Refresh, nach dem Login **Zustimmungsseite ohne Klick** |
| dieselbe URL ohne `login` | "Waiting for your sign in", refresht endlos, pollt nie | ebenfalls Zustimmungsseite |
| Gegenprobe mit `step=wait` | Zustimmungsseite | unverändert |

Der zweite Fall war ein eigener Befund und schwerer als der gemeldete: die Seite sah aus wie Fortschritt und kam nie an, weil der Poll allein im `step=wait`-Zweig lief und ein Refresh ohne Ziel dieselbe Adresse neu lädt.

**Unser eigener E2E-Check hat das nie gesehen**, weil er direkt mit `step=wait` weitergeht, also den Klick immer mitdrückt. Das ist dasselbe Muster wie bei den Wächtern ohne Positivkontrolle: geprüft wurde, dass der Weg funktioniert, wenn man ihn richtig geht.

## Was geändert wurde

| Ablauf | Änderung |
|---|---|
| OAuth-Zustimmung | Weiterleitung führt `step=wait` mit; die Route pollt bei jedem Aufruf; Warteseite trägt Link, Clientnamen und Hinweiszeile; `handoff_page` entfernt |
| Onboarding (App-Passwort) | Start antwortet mit `303` auf die Warteadresse; Warteseite trägt Link und Hinweis; `handoff_page` entfernt |
| Standalone-Bindung | dasselbe wie Onboarding |
| Speicher | neue Spalte `flows.login_url` (Migration per `ALTER TABLE`, leer als Standard) |
| Oberfläche | Takt und Refresh-Tag zentral in `layout.py`, gestaffelt: 3 Sekunden in der ersten Minute, danach 10 |
| Doku | `docs/client-setup.md` Schritt 4 nennt jetzt die Warteseite und sagt, dass die Verbindung erst nach "Approve access" fertig ist |

**Warum der Link aus der Flow-Zeile kommt:** er muss dann nicht durch den Browser laufen und dort geprüft werden (WR-07). Im OAuth-Weg steht er ohnehin in der Weiterleitung, dort bleibt die bestehende Prüfung `_sign_in_link`.

**Last:** ein Seitenaufruf bleibt genau ein Poll (T-03-34). Neu ist, dass auch ein liegengelassenes Fenster pollt; mit drei Sekunden wären das über die zwanzig Minuten eines Flows etwa 400 Anfragen, gestaffelt sind es etwa 134 und damit weniger als der bisherige schlechteste Fall.

## Kontrollen und angepasste Bestandstests

Neu: Weiterleitung trägt den Warteschritt; Warteseite trägt Link, Clientnamen und Hinweis; eine Adresse ohne `step` pollt trotzdem; nach erfolgreichem Poll kommt die Zustimmung ohne Klick; der Takt staffelt sich.

Angepasst statt gelöscht, weil sie das alte Verhalten festhielten:

- `test_the_first_page_hands_the_user_over_to_nextcloud` (hieß: "the handoff page polls nothing") prüft jetzt Link **und** Poll.
- `test_the_consent_surface_uses_the_injected_target_and_not_the_environment`: drei Aufrufe sind jetzt drei Polls; die Aussage des Tests ist die Zieltreue, nicht die Zahl.
- `test_the_waiting_page_refreshes_itself` prüft jetzt beide Takte.
- Die Starthelfer in `test_oauth_connect.py` und `test_oauth_exchange_enroll.py` folgen dem `303` nicht mehr blind.
- `test_the_handoff_page_carries_the_sign_in_link_in_its_own_window` heißt jetzt `..._waiting_page_...`.

## Ein eigener Fehler unterwegs

Beim Zentralisieren des Takt-Rechners habe ich einen Textblock zwischen zwei Ankern ersetzt und dabei `empty_page` mit gelöscht. Aufgefallen ist es sofort am Importfehler der Testsuite, wiederhergestellt aus `HEAD`. Lehre: Blockersetzungen über Ankerpaare nur, wenn beide Anker unmittelbar benachbart sind.

## Offen

1. **Dunkelmodus** (zweiter Befund vom 06.12.): die Oberfläche ist über `:root { color-scheme: light }` fest hell, seit dem Bau der Oberfläche (`147a68eb`), mit 21 fest kodierten Farbwerten in `layout.py`. Ein Umbau braucht Farbtokens, eine `prefers-color-scheme`-Variante und eine Abnahme aller Seiten in beiden Schemata. Bewusst nicht angefangen, eigener Durchgang.
2. **Live-Nachweis** liegt für den OAuth-Weg vor; Onboarding und Bindung sind nur über die Unit-Suite belegt, nicht über die laufende Instanz.
3. Owner-Abnahme der Seite steht aus; Screenshots in Hell und auf Handybreite liegen vor.

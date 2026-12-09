# 37-07: statische Prüfung als Differenzrunde

**Keine neuen Befunde am Code, zwei Fehler in der eigenen Checkliste.** Das ist das Ergebnis,
und es ist in dieser Richtung nützlicher als es klingt: die Checkliste hätte bei der nächsten
Prüfung einen Fehlalarm erzeugt und eine Datei gesucht, die es nicht gibt.

Rohprotokoll: `raw/37-07-review-statisch.txt` (67 Zeilen, 21 Befund- und Kontrollzeilen).

## Warum eine Differenzrunde und nicht der geplante Lauf

Zwei Gründe, beide im Protokoll als Abweichung benannt:

1. **Das Vortor ist nicht erfüllbar.** 37-07 verlangt `PR-GATE status=offen` aus
   `raw/37-06-pr-gate.txt` und einen PR-Head in einem eigenen PR-Worktree, sonst "nicht
   ausführen". Pull Request #65 ist seit dem 30.11.2026 als `aa163e0e` gemergt, 37-06 wurde
   nie ausgeführt, die Datei existiert nicht.
2. **Der Kern von 37-07 ist schon mit eigenen Proben erledigt.** Das Audit vom 06./07.12. hat
   nach R9 mit eigenem Programm gefahren, was dieser Plan verlangt: P1 pflanzte `ownerId`,
   `shares`, `access`, `hash`, `fileId` und `confirmationEmail` in ein Formular und belegte,
   dass die Projektion alles fallen lässt; P7 fuhr die vollständige Anlegekette mit sechs
   Anfragen und den PATCH-Schlüsseln `{title, description}` und `{isRequired, name}`; G1 war
   ein eigener AST-Lauf mit genau einer `.patch(`-Stelle; G3 eine eigene Verbotsliste mit
   Positivkontrolle je Nadel, 0 Treffer.

Gefahren wurde deshalb die Differenz: die vier Prüfpunkte der Checkliste, die das Audit nicht
abgedeckt hat. Der geprüfte Code ist der Stand von `main` (`01186995`), der neuer ist als der
Auditstand `20a4b356`, was eine gezielte Wiederholung ohnehin rechtfertigt.

## Die vier Punkte

| Punkt | Ergebnis |
|---|---|
| Fragenbeschreibung (Open Question 6) | **erfüllt**, kein Befund |
| Provider-Klassifikation | **konsistent**, kein Befund, aber die Checkliste nannte eine Datei, die es nicht gibt |
| Schalter und Bundle | **bekannte Abweichung in die strenge Richtung**, kein neuer Befund |
| `PARAM_ALLOWLIST` | **erfüllt und strenger als verlangt** |

**Fragenbeschreibung.** `FormQuestion` in `server/opt_forms.py` führt genau fünf Felder:
`type`, `text`, `required`, `options`, `name`. Kein `description`, und auch
`QUESTION_PATCH_KEYS` führt nur `isRequired` und `name`. Open Question 6 wollte das Feld
nicht angeboten sehen, und so ist es.

**Provider-Klassifikation.** Die Checkliste nannte `provider_classes.py`; diese Datei
existiert nicht, die Klassifikation steht in `provider_map.py`. Dort führt `PROVIDER_KINDS`
genau `files`, `notes` und `tasks`. `forms` fehlt, ein Forms-Treffer wird damit zur Kategorie
`url`. Das ist kein Mangel, sondern die dokumentierte Regel der Datei: "Never guess a kind".
Solange Provider-Id und Trefferform nicht gemessen sind (Lücke 5 der Referenzmatrix), wäre
eine Klassifikation geraten.

**Schalter.** Es gibt einen: `ENV_FORMS = "NC_MCP_FORMS"` in `config.py` mit `forms_enabled()`,
Auslieferungszustand aus, fail-closed, dazu `server/opt_forms.py` nach demselben Muster wie
`opt_profile_fields.py`. `ENTSCHEID Q-37-01` sagte "kein eigener Admin-Schalter, abschaltbar
nur über das Bundle". Das ist eine Abweichung, aber in die strenge Richtung, und der
Sicherheitsvertrag führt sie bereits so: "geliefert ist ein eigener Schalter plus Admin-Haken,
also die strengere Fassung".

**Allowlist.** `forms_browse` zeichnet genau `form_id`, `submissions`, `limit` und `offset`
auf, `forms_create` keinen einzigen Parameternamen.

## Was dabei korrigiert wurde

- **Checkliste F, Schalter:** stand als "ein Schalter in `config.py` ... ist ein
  Abweichungsbefund". Zu grob: der Schalter existiert, ist strenger als der Entscheid und im
  Vertrag bewertet. Der Punkt nennt jetzt den Stand und sagt ausdrücklich "kein neuer Befund".
- **Checkliste F, Provider:** falscher Dateiname, jetzt `provider_map.py` mit dem gemessenen
  Inhalt von `PROVIDER_KINDS`.
- **Checkliste F, Allowlist:** die gemessenen Werte stehen jetzt dort, statt "Soll-Befund".
- **Referenzmatrix, Annahme A6:** war "offen". Die Connector-Seite ist jetzt belegt und die
  Annahme damit widerlegt: `limit` hat Standard 50, Mindestwert 1, Höchstwert 200, nicht 20
  und 100. Die Forms-API-Seite und `filteredSubmissionsCount` bleiben ungemessen.

## Eine Fallgrube, die beim ersten Durchgang zuschlug

Die erste Suche nach einem `description`-Feld an der Frage traf einmal zu und hätte als
Befund durchgehen können. Der Suchbereich war zu weit und erfasste auch die Funktionssignatur
von `forms_create`, wo `description` die **Formular**-Beschreibung ist ("Text shown under the
title"), gedeckt durch `ENTSCHEID Q-37-04-nachtrag`. Aufgefallen ist es nur, weil zu jeder
Nullaussage eine Positivkontrolle gehört: die Suche nach `name` musste treffen, und erst der
Vergleich beider Ergebnisse zeigte, dass der Bereich falsch war. Nach exakter Abgrenzung der
Klasse (Zeilen 13 bis 35) ist der Befund eindeutig.

Das ist dieselbe Fehlerform wie dreimal in dieser Phase: ein Ergebnis, das plausibel aussieht
und aus der falschen Quelle stammt.

## Gates

Dieser Plan ändert nur Dateien unter `.planning/phases/37-forms-aus-pr-61/`, deshalb
entfallen die sechs Gates aus 37-RULES Abschnitt 3. Sie sind in dieser Sitzung zuletzt für den
Doku-Commit `1b1e86b8` gelaufen, alle sechs grün (pytest 9694 passed, 35 skipped; Budget 25899
von 26000; ruff check sauber; 459 Dateien formatiert; pyright 0 Fehler; vulture ohne Fund).

## Übergabe an 37-08

Der Live-Vergleich gegen die Referenzmatrix bleibt sinnvoll und ist der letzte offene Punkt
mit echtem Erkenntniswert. Er braucht beide Instanzen und damit einen Docker-Lauf, also die
Vorsichtsmaßnahmen dieser Nacht: Neustartschutz vorher setzen, Opcache-Probe über das
Verhalten und nicht über einen Dateipfad, Playwright-Browser vor dem Rückbau schließen.

## Berichtigung vom 09.12.2026, durch den Live-Lauf 37-08

Zwei Aussagen dieser SUMMARY sind falsch und hier richtiggestellt:

1. **"`provider_classes.py` existiert nicht."** Sie existiert, unter
   `tests/contract/provider_classes.py`. Ich hatte nur `src/` durchsucht und aus dem leeren
   Ergebnis geschlossen, es gebe die Datei nicht. Der Suchraum war zu eng, der Schluss daher
   falsch.
2. **"`forms` ist nicht klassifiziert."** `forms` **ist** dort klassifiziert und beschreibt,
   dass ein Treffer ein Formular mit Titel nennt und auf `/apps/forms/<hash>` verlinkt. Mein
   Befund galt für `PROVIDER_KINDS` in `src/mcp_connector/provider_map.py`, ein anderes Modul
   für einen anderen Zweck (Kategorie der Id-Auflösung, nicht Beschreibung des Treffers).

Aufgefallen ist beides, weil `tests/integration/test_provider_classes_live.py` im Live-Lauf
auf NC 34 rot wurde. Die Ursache ist nicht Forms, sondern `profile_fields.directory` der
Profile-Fields-App; auf NC 35, wo diese App fehlt, ist derselbe Test grün. Das Urteil
"konsistent, kein Befund" für Forms bleibt damit bestehen, aber es stand auf einer falschen
Begründung.

Die Prüfpunkte der Checkliste sind entsprechend berichtigt.

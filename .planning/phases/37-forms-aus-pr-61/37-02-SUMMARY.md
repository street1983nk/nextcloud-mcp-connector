---
phase: 37-forms-aus-pr-61
plan: 02
status: complete
date: 2026-12-07
commits: [43a907f0, bc064a6d, 37351fb3]
base: 01186995
requirements: [FORM-01]
---

# 37-02: Messprogramm der Referenzmessung FORM-01

`scripts/forms_measure.py` spricht Forms roh an (eigener Header, eigener OCS-Leser, eigene
Routenliste), hält jede der 91 Zellen der Rechtehypothese aus 37-RESEARCH.md gegen die
gemessene Antwort und legt die Ergebnisseiten je Rolle so ab, dass 37-03 und 37-04 sie Zelle
für Zelle gegen die Oberfläche halten können. Kein Live-Lauf, kein Docker: das ist 37-03.

## Was entstanden ist

- **`scripts/forms_measure.py`** (1819 Zeilen, ASCII, keine neue Abhängigkeit).
  Unterbefehle `live`, `teardown`, `compare`, `scan`.
  - `live`-Schritte: `baseline`, `setup`, `matrix`, `impersonation`, `results-ui`.
  - `EXPECTED_MATRIX`: 91 Zellen aus 7 Rollen (`owner`, `res`, `sub`, `subself`, `grp`,
    `foreign`, `admin`) und 5 Routen (`forms_owned`, `forms_shared`, `form`, `submissions`,
    `submission`) über F1 bis F5. `compare_cell` urteilt `GLEICH`, `WENIGER_SICHT` oder
    `MEHR_SICHT`; `MEHR_SICHT` schreibt eine `SICHERHEITSBEFUND`-Zeile und beendet den Lauf
    mit Exit 2.
  - `EXPECTED_LIST_FIELDS` plus `check_list_fields` messen Pitfall 2: die Rechteliste der
    Listenantwort hängt `results` an jedes Konto, das selbst eingereicht hat.
  - Datenaufbau als Eigentümer: Konten, Gruppe, F1 mit allen acht Fragetypen, F2 bis F5 mit
    den Zustandsschlüsseln aus "Aufbau". Die Anlegekette zählt ihre Anfragen gegen
    `create_request_count` (Pitfall 8, Positivkontrolle statt Annahme).
  - Rückbau: `teardown` löscht alles mit Präfix `p37`, nimmt die Konten und die Gruppe
    zurück, stellt die zwei Forms-Einstellungen aus der Protokolldatei wieder her und
    vergleicht die Grundlinie vorher gegen nachher (`BASELINE gleich=`).
  - Geheimnisse: jede Zeile geht über `spike.note` und am Ende über `write_protocol` mit dem
    Geheimnis-Scan. Antworttexte sind Zufallsmarker `p37-<hex>`, als Geheimnis angemeldet;
    Formular-Hashes und Kennwörter stehen nur in Dateien unter `--scratch`.
- **`tests/unit/test_forms_measure.py`** (499 Zeilen, 40 Tests, jeder mit Gegenprobe).
- **`.planning/.../raw/37-02-rauchproben.txt`**: drei echte Aufrufe ohne Docker, darunter die
  Positivkontrolle "gepflanzter Befund wird gemeldet" (Exit 2).
- **`vulture_whitelist.py`**: netto unverändert. Der RED/GREEN-Schnitt braucht einen
  temporären Block (32 Namen, Commit `bc064a6d`); er ist mit dem Kernlauf wieder entfernt
  (Commit 37351fb3), weil jeder Name jetzt einen Aufrufer hat.

## Umfang: was der Owner gekürzt hat, und was davon geblieben ist

`ENTSCHEID Q-37-05-umfang` vom 07.12.2026: gemessen wird je Rolle die Ergebnisseite der
Oberfläche gegen die API-Antwort auf NC 34 und NC 35. Nicht mehr gemessen werden Routen,
Seiten, Anlegekette, Drosselung und Suchanbieter.

Damit entfallen die neun Variantenschritte aus Task 3 des Plans (`paging`, `create`,
`chain-error`, `restrict`, `scales`, `appstate`, `throttle`, `search`, `admin`) und der
Schritt `absent`. Geblieben und gebaut ist, was die Matrix braucht:

| Aus dem Plan | Stand | Grund |
|--------------|-------|-------|
| Rollenmatrix `matrix` | gebaut | Kern der Messung |
| `impersonation` | gebaut | die Oberfläche liest als Sitzung, der Connector unter AppAPI; ohne die Paritätszellen bliebe genau diese Lücke offen |
| `results-ui` plus Unterbefehl `compare` | gebaut | der Vergleich gegen die Oberfläche ist der Kern von T-37-F-04 |
| `baseline`, `setup`, `teardown` | gebaut | Datenaufbau und Rückbau, die die Matrix braucht |
| Aufräumtabelle, `AUFGERAEUMT`-Zeilen, Bruteforce-Reset | gebaut (in Task 2 statt Task 3) | 37-RULES Abschnitt 5 verlangt den Reset nach jedem Schritt, der absichtlich 403 erzeugt; die Matrix tut das |
| neun Variantenschritte | gestrichen | Owner-Entscheid |
| Route `questions` in der Matrix | gestrichen | gleiche Rechteprüfung wie `form` (`hasUserAccess`); steht als Routenkatalog in `READ_ROUTES`, wird nicht gemessen |

Es gibt deshalb **keinen dritten Code-Commit** `feat(37-02): variant steps of the forms
measurement`: nach der Kürzung wäre er Füllarbeit. Der Kernlauf und der Vergleich liegen im
Commit 37351fb3.

## Abweichungen vom Plan, benannt und nicht improvisiert

1. **Basis `01186995` statt `ff362feb`** (wie in 37-01 belegt: `ff362feb` ist kein Vorfahr von
   `main`). Der Diffbeweis läuft gegen `01186995`.
2. **Umfang gekürzt** wie oben, inklusive der gestrichenen Route `questions`.
3. **`EXPECTED_MATRIX` liest die Zeile `?type=shared` als Vereinigung.** Die Tabelle in
   37-RESEARCH.md nennt F3 nur in den zwei Spalten ohne eigene Freigabe (`foreign`, `admin`),
   obwohl dieselbe Quelle sagt, dass `getSharedForms` ein "für alle sichtbares" Formular
   jedem Konto zeigt. Die Hypothese führt F3 deshalb in jeder Rollenspalte. Ohne das würde
   jeder Lauf einen falschen `MEHR_SICHT`-Alarm für `res`, `sub`, `subself` und `grp`
   erzeugen, und ein falscher Alarm ist der schnellste Weg, einen echten zu übersehen.
4. **Rolle `grp` zusätzlich aufgenommen** (Konto `f-grp-member`, Gruppe `f-grp`, Freigabe
   `submit`+`results`). 37-RESEARCH nennt den Gruppenpfad optional; der Plan nennt das Konto
   in den Konstanten. Der Gruppenzweig von `getSharesWithUser` ist genau eine der Stellen,
   an der ein Rechtefehler sitzen kann, und kostet nur Tabellenzeilen.
5. **Rolle `admin` im Basic-Modus nur, wenn die Env-Datei ein Admin-Kennwort nennt**
   (`NC_MCP_ADMIN_PASSWORD`, `NC_ADMIN_PASSWORD`, `ADMIN_PASSWORD`). Das Kennwort des
   Administrators gehört nicht diesem Programm; es wird nie gesetzt und nie zurückgesetzt.
   Ohne Kennwort steht `KONTO admin ... appkennwort=nein` im Protokoll, und die Rolle wird
   unter Impersonation gemessen, also auf dem Weg, den der Connector wirklich nimmt.
6. **Der RED-Commit ist absichtlich rot.** 37-RULES Abschnitt 3 verlangt grüne Gates vor
   jedem Commit, der `tests/` berührt; der Plan verlangt in Task 1 ausdrücklich einen
   RED-Commit. Gefahren ist der Hausweg der Phasen 33 bis 35 (`43454f05`, `e0d35586`,
   `79cefab1` unter dem gleichlautenden 35-RULES Abschnitt 3): der RED-Commit `43a907f0`
   trägt nur die Tests, pytest ist dort rot (1 Sammelfehler, `FileNotFoundError`, 0 von 40
   Tests gesammelt), die fünf anderen Gates sind grün. Ab `bc064a6d` ist auch pytest grün.
7. **`uv sync --frozen --extra documents` nachgezogen.** 37-01 hat ohne das Extra
   synchronisiert; pyright war dadurch mit 19 Importfehlern rot, alle aus
   `documents/`-Modulen, keiner aus dieser Arbeit. Die CI benutzt genau diese Zeile
   (`.github/workflows/ci.yml`). `uv.lock` ist unverändert (`git diff --quiet -- uv.lock`,
   Exit 0), keine neue Abhängigkeit. Das Gate ist damit erfüllt und nicht gelockert.
8. **`results-ui` braucht `matrix` im selben Aufruf.** Der Schritt rechnet nicht selbst und
   fragt nichts ab; er schreibt die Zahlen, die `matrix` gemessen hat. Steht `matrix` nicht
   im selben Aufruf, bricht er mit einer Ansage ab, statt eine halbe Datei zu schreiben.
   Alle anderen Schritte sind einzeln lauffähig: `setup`, `matrix` und `impersonation`
   erzeugen ihre Zugänge selbst neu (`ensure_credentials`) und finden die fünf Formulare am
   Label im Titel wieder (`ensure_refs`, `label_of_title`).
9. **Unterbefehl `compare` ist neu** (im Plan nicht genannt). Die Oberfläche liest 37-03 mit
   Playwright; damit der Vergleich nicht per Hand in einer Tabelle landet, trägt 37-03 die
   gesehene Zahl in die Datei aus `results-ui` ein, und `compare` erzeugt daraus die
   `OBERFLAECHE`-Zeilen samt Urteil und Exit 2 bei Befund.

## Gates (37-RULES Abschnitt 3)

Gelaufen auf dem Stand von 37351fb3, alle Exit 0:

- `pytest tests/unit tests/contract`: **9693 passed, 35 skipped** (davon 40 neu in
  `tests/unit/test_forms_measure.py`)
- `check_tool_budget.py`: alle Schalter **25899 Bytes, 35 Werkzeuge**, Budget 26000;
  Standard 19549 Bytes, 28 Werkzeuge; größtes Werkzeug `files_upload` 1377
- `ruff check .`: All checks passed; `ruff format --check .`: 459 Dateien
- `pyright` (latest): 0 errors, 0 warnings
- `vulture src scripts vulture_whitelist.py`: 0 Funde

**Hinweis zum Budget (Pitfall 6 ist eingetreten):** zwischen 25899 und der Decke 26000 liegen
101 Bytes. Das reicht für kein weiteres Werkzeug. Die Neuverankerung (E-v1.9-03) ist damit
nicht mehr "später", sondern der nächste Schritt, sobald ein Werkzeug dazukommt. Diese Phase
rührt die Decke nicht an.

## Nachweise

- **Diffbeweis Teil A:** `git diff --stat 01186995 -- src/ docs/ README* CHANGELOG* appinfo/`
  ist leer. Der gesamte Diff gegen `01186995` umfasst nur
  `scripts/forms_measure.py`, `tests/unit/test_forms_measure.py` und Dateien unter
  `.planning/phases/37-forms-aus-pr-61/`; `vulture_whitelist.py` ist netto unverändert.
- **Kein Forms- oder OCS-Code des Connectors (R9):**
  `grep -n "from mcp_connector.tools\|clients import forms\|clients.forms\|nextcloud.clients import ocs" scripts/forms_measure.py`
  ist leer (auch als Test mit Gegenprobe:
  `test_the_measurement_uses_no_forms_or_ocs_code_of_the_connector`).
  `grep -c "OCS-APIRequest"` ist 1.
- **Verbotene Aufrufformen:** `grep -nE '/shares|"access"' scripts/forms_measure.py | grep -vc 'test setup as owner'`
  ist 0; `grep -cE 'fromId|fileFormat|/export|/token'` ist 0.
- **Umlaut-Audit:** `scripts/forms_measure.py` und `tests/unit/test_forms_measure.py` sind
  reines ASCII (Code und Docstrings englisch, 0 Zeilen mit Nicht-ASCII), ein `ae`/`oe`/`ue`/`ss`
  darin ist also nie ein ersetzter Umlaut. Geprüft wurden die deutschen Dateien dieses Plans:
  `UMLAUT 37-02-SUMMARY.md geprueft=51 fehler=0` (echte Buchstabenpaare wie "dass",
  "bewusst", "Messung", "Ergebnisseite", "Quelle", "neue", "umfasst"; ASCII-Protokollmarker
  wie `AUFGERAEUMT`, `OBERFLAECHE`, `PARITAET`, `geprueft`, `geloescht`,
  `zustandsaendernd`; englische Bezeichner wie `hasUserAccess`, `submissions`, `passed`),
  `UMLAUT 37-02-rauchproben.txt geprueft=4 fehler=1 behoben=1` (aus "gefuellte" wurde
  "gefüllte"; die drei anderen Treffer sind der Protokollmarker `oberflaeche` und
  "Messprogramms").
- **Em-Dash-Probe:** `LC_ALL=C.UTF-8 grep -nP '[\x{2013}\x{2014}]'` über die drei geänderten
  Dateien und die SUMMARY ohne Treffer (Exit 1), davor die Positivkontrolle mit gepflanztem
  Strich (Exit 0).
- **Rauchproben ohne Docker** (`raw/37-02-rauchproben.txt`): gefüllte Vergleichsdatei ohne
  Befund Exit 0; gepflanzter Befund "API sieht mehr als die Seite" Exit 2 mit zwei
  `SICHERHEITSBEFUND`-Zeilen; fehlende Env-Datei Exit 1 mit `ABBRUCH`-Zeile im Protokoll.
  `live --help` nennt `--instance`, `--env-file`, `--steps`, `--out`, `--scratch`.
- **Docker:** in diesem Plan nicht gestartet und nicht gebraucht (`DOCKER ende eigene=0` gilt
  trivial), kein Live-Lauf, keine Tokendatei entstanden.

## Übergabe an 37-03 (NC 34) und 37-04 (NC 35)

Die Messfreigaben liegen vor (`FREIGABE messung-nc34`, `FREIGABE messung-nc35`, Forms bleibt
installiert). Ablauf je Instanz, immer nur eine Instanz gleichzeitig:

1. Stapel starten (Plan, nicht Programm), Forms aus dem Store installieren, Version notieren.
2. `uv run --no-sync python scripts/forms_measure.py live --instance nc34 --env-file <env>
   --steps baseline,setup,matrix,impersonation,results-ui --out
   .planning/phases/37-forms-aus-pr-61/raw/37-03-messungen.txt --scratch <scratch>/p37`
   Exit 0 heißt: keine Zelle sah mehr als die Hypothese erlaubt. Exit 2 heißt Sicherheitsbefund,
   dann 37-RULES Abschnitt 11: anhalten, Befund an den Owner.
3. Oberfläche lesen: die Konten und Kennwörter stehen in `<scratch>/p37/p37-konten-nc34.txt`,
   das Admin-Kennwort in der Env-Datei. Je Zeile der Datei
   `<scratch>/p37/p37-vergleich-nc34.txt` die URL als dieses Konto öffnen und `seite=?` durch
   die Zahl der sichtbaren Antworten ersetzen, oder durch `seite=keine`, wenn es keine
   Ergebnisseite gibt.
4. `... compare --file <scratch>/p37/p37-vergleich-nc34.txt --out <raw>/37-03-messungen.txt`
5. `... teardown --instance nc34 --env-file <env> --out <raw>/37-03-messungen.txt`
   (dieselbe Protokolldatei, denn daraus liest der Rückbau die Grundlinie und die zwei
   Forms-Einstellungen von vorher). `BASELINE gleich=ja` ist die Abnahme.
6. `... scan --env-file <env> <raw>/37-03-messungen.txt` vor dem Commit des Protokolls, dann
   den Scratch-Ordner `p37` löschen (`TOKENDATEIEN geloescht=ja`).

Offen und bewusst offen: ob Forms unter Impersonation dieselben Zellen liefert wie das Konto
selbst, ist eine Messung, keine Annahme; die `PARITAET`-Zeilen entscheiden das in 37-03.

## Self-Check: PASSED

- `scripts/forms_measure.py`, `tests/unit/test_forms_measure.py`,
  `.planning/phases/37-forms-aus-pr-61/raw/37-02-rauchproben.txt` vorhanden.
- Commits `43a907f0`, `bc064a6d`, `37351fb3` im Log von `plan/forms-37`, Autor und Committer
  `street1983nk <k.cherif@outlook.de>`, kein Trailer, kein Schließwort vor `#`.

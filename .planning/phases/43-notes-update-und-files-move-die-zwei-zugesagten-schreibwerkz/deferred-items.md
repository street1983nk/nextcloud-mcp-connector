# Phase 43: zurückgestellte Punkte

Funde außerhalb des Auftrags eines Plans. Sie sind hier benannt und nicht behoben.

## DI-43-01: Lesewerkzeuge nennen bei vollem Kontingent auf Nextcloud 35 nur einen Serverfehler

- **Stand: offen (2026-12-30).** Kein Produktcode geändert.
- **Gefunden in:** Plan 43-22 (`BEFUND 43-22-05` und `43-22-08`, beide `art=server`), für die Werkzeuge gelesen in Plan 43-12.
- **Gemessen:** Ist das Kontingent aufgebraucht, antwortet Nextcloud 35.0.0 auf das GET einer eigenen Datei mit 503, Nextcloud 33.0.12 mit 200, je unter beiden Anmeldewegen (`raw/43-22-files-move.txt:228`, `:235`, `:516`, `:523`). PROPFIND geht auf beiden weiter (207).
- **Folge im Produkt (aus dem Quelltext gelesen, nicht an einer Instanz ausprobiert):**
  - `files_read`, `files_download` und `files_read_as_markdown` melden "Nextcloud reported a server error (503)" mit dem Hinweis, es später erneut zu versuchen (`src/mcp_connector/nextcloud/clients/dav.py:1520-1524`). Das Kontingent kommt nicht vor, und Warten hilft nicht, bis Platz frei ist.
  - Nur diese drei Werkzeuge geben einen ETag heraus. Wer bei vollem Kontingent noch keinen hat, kommt für eine nicht leere Datei gar nicht bis zu `files_move` oder `files_update`, die den Speicher als Grund nennen würden (`dav.py:1363-1367`, `:1005-1009`).
- **Schaden:** keiner an Daten, nur eine irreführende Meldung.
- **Nicht behoben, weil:** Ursache ist der Server, und 43-12 ändert keinen Produktcode. Nach der Quelltextlesung in `BEFUND 43-22-05` ist das Lesen im Zweig `stable35` wieder ausgenommen; ob und in welcher Version das erscheint, ist nicht geprüft.
- **Vorschlag:** den Hinweistext bei 503 auf einem Lesezugriff um das volle Kontingent als möglichen Grund ergänzen. Vorher auf 35 mit dem Werkzeug selbst nachstellen.

## DI-43-02: Das PUT-Tor sieht nur zwei Schreibweisen eines PUT

- **Stand: offen (2026-12-30).** Altlücke, nicht durch 43-13 entstanden. **Vor dem Release schließen, braucht ein Ja des Owners.**
- **Gefunden in:** unabhängige Durchsicht zu 43-13 (M1), in 43-13 nachgestellt.
- **Gemessen:** `_is_put` (`tests/contract/test_no_destructive_calls.py:640`) kennt nur `.put(...)` und `.request("PUT", ...)`. Nicht gezählt werden `request(method="PUT")`, `send(build_request("PUT", ...))`, `getattr(client, "put")(...)`, ein Verb in einer Variablen und ein POST mit `X-HTTP-Method-Override: PUT`.
- **Folge:** Ein neuer PUT in einer dieser Formen käme weder in die Zahl `EXPECTED_PUT_CALLS` noch in die Prüfung auf `If-Match`. Heute betroffen ist kein bekannter Aufruf, `update_note` nutzt die erkannte Form.
- **Nicht behoben, weil:** Die Freigabe `43-13-put-zahl` deckt nur die Zahl 9 und Patch 5.
- **Vorschlag:** jede dieser Formen als gepflanzte Umgehung in `_PLANTED_PUTS` aufnehmen und das Tor erweitern, bis alle gemeldet werden.

## DI-43-03: normalize_etag lässt Zeichen durch, die kein Kopf tragen kann

- **Stand: offen (2026-12-30).** Kein Produktcode geändert.
- **Gefunden in:** unabhängige Durchsicht zu 43-13 (N4), in 43-13 nachgestellt.
- **Gemessen:** `normalize_etag` (`src/mcp_connector/nextcloud/clients/dav.py:959`) nimmt Nicht-ASCII und Steuerzeichen an. Ein ETag mit Umlaut endet in einem rohen `UnicodeEncodeError` statt in einer Meldung. Ein ETag mit NUL ergibt bei `update_note` "Outcome unknown", obwohl kein Byte hinausging.
- **Schaden:** keiner an Daten, es geht nichts hinaus. Die Meldung fehlt oder ist falsch.
- **Nicht behoben, weil:** `dav.py` liegt außerhalb der Freigabe und bedient auch Dateien und Aufgaben.
- **Vorschlag:** in `normalize_etag` nur druckbares ASCII annehmen, mit Test je Aufrufer.

## DI-43-04: Zwei Texte passen noch nicht zu update_note

- **Stand: offen (2026-12-30). Bis dahin nicht veröffentlichen.**
- **Gefunden in:** unabhängige Durchsicht zu 43-13 (N5).
- **Stellen:** Der Kommentar in `tests/contract/test_tool_surface.py:107` sagt weiter, `EXPECTED_PUT_CALLS` stehe bei acht, richtig ist neun. Der Modulkopf von `src/mcp_connector/nextcloud/clients/notes.py` sagt weiter "There is deliberately no update", das ersetzt 43-16.
- **Nicht behoben, weil:** `test_tool_surface.py` liegt außerhalb der Freigabe, und der Modulkopf ist Auftrag von 43-16 mit eigenem Test.

## DI-43-05: Restfenster im Server zwischen ETag-Vergleich und Schreiben

- **Stand: offen als Textregel (2026-12-30).** Im Connector nicht behebbar.
- **Gefunden in:** unabhängige Durchsicht zu 43-13 (N1).
- **Gefolgert, nicht gemessen:** Notes vergleicht den ETag und schreibt danach. Dazwischen liegt ein kleines Fenster, in dem eine andere Änderung landen und überschrieben werden kann.
- **Regel für 43-14, 43-16, 43-19, 43-20 und 43-24:** Kein Text verspricht, ein Überschreiben sei "ausgeschlossen". Richtig ist: Der Schreibvorgang geht nur mit dem gelesenen ETag hinaus, und Nextcloud lehnt ihn ab, wenn der ETag beim Vergleich nicht mehr passt.

## DI-43-06: Ein Zeittest wird rot, wenn der Rechner langsamer läuft

- **Stand: offen (2026-12-31).** Nicht durch 43-14 entstanden, nicht behoben.
- **Gefunden in:** Gates zu 43-14.
- **Gemessen:** `tests/unit/test_documents_docx.py::test_twenty_thousand_paragraphs_convert_quickly` verlangt weniger als 2 s Wanduhr. In drei von sechs vollen Läufen waren es 2,12 bis 2,93 s. Eine halbe Stunde später brauchte der ganze Test einzeln 0,80 bis 1,13 s. Test und Umwandlung sind seit Planstart unverändert, am Planstart sind die Zeiten gleich.
- **Folge:** Ein rotes Gate ohne Fehler im Code, vermutlich wenn mehrere Agenten zugleich testen (nicht bewiesen).
- **Nicht behoben, weil:** Die Datei liegt außerhalb von 43-14, und die Grenze eines roten Tests wird nicht nebenbei angehoben.
- **Vorschlag:** das Wachstum messen statt der Wanduhr, zum Beispiel 20000 gegen 5000 Absätze im selben Lauf.

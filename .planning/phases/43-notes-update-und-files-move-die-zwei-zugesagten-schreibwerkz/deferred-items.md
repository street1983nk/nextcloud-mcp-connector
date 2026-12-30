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

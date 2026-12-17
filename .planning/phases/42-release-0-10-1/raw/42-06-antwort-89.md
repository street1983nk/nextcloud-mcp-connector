# Antwort auf Issue #89 (East US 3, Anhang-Argumente), Entwurf

Posten erst nach dem Store-Release; wer postet, entscheidet der Owner am Checkpoint in 42-13 (FREIGABE kommentar-89).

Sprache des Verlaufs: Englisch (gesamter Verlauf von Issue #89 gelesen, nur lesend, 16.12.2026; Melder jlipworth, ChatGPT Pro Project über stdio, Nextcloud 35.0.3, Triage des Owners vom 15.12.). Der Melder nutzt stdio, darum nennt der Text die Umgebungsvariable zuerst. Das Issue bleibt offen, bis der Melder bestätigt oder der Owner entscheidet.

## Text (englisch, zum Posten)

0.10.1 is in the app store now. `oaisdmntpreastus3.blob.core.windows.net` is built in, next to East US 2 and Denmark East, and the description of `files_upload` now says that with a ChatGPT attachment it takes only `path` and `file`, and that the type comes from the attachment. For further regions there is a list of exact host names: over stdio as in your setup it is `NC_MCP_ATTACHMENT_HOSTS`, in the ExApp the field "Extra hosts for ChatGPT attachments" under Administration settings, Security, MCP Connector. Could you rerun your workbook case and tell me whether the upload reaches Nextcloud now? If it works for you and the connector is useful, an honest rating in the app store helps other people find it.

## Deutsche Übersetzung für den Owner

0.10.1 ist jetzt im App Store. `oaisdmntpreastus3.blob.core.windows.net` ist eingebaut, neben East US 2 und Denmark East, und die Beschreibung von `files_upload` sagt jetzt, dass es mit einem ChatGPT-Anhang nur `path` und `file` nimmt und der Typ aus dem Anhang kommt. Für weitere Regionen gibt es eine Liste exakter Hostnamen: über stdio wie bei dir ist das `NC_MCP_ATTACHMENT_HOSTS`, in der ExApp das Feld "Extra hosts for ChatGPT attachments" unter Administrationseinstellungen, Sicherheit, MCP Connector. Kannst du deinen Fall mit der Arbeitsmappe noch einmal laufen lassen und mir sagen, ob der Upload jetzt in Nextcloud ankommt? Wenn es bei dir läuft und dir der Connector nützt, hilft eine ehrliche Bewertung im App Store anderen, ihn zu finden.

## Hinweise

- Vor dem Posten prüfen, dass 0.10.1 wirklich im Store steht (Nachweise 42-12).
- stdio liest `NC_MCP_ATTACHMENT_HOSTS` aus der Umgebung (`src/mcp_connector/config.py`, Lesepfad über `ENV_ATTACHMENT_HOSTS`).
- Bitte um eine ehrliche Store-Bewertung aufgenommen: jlipworth wurde nie gefragt (Owner-Entscheid 17.12.2026, Prüfung aller 98 Kommentare in raw/42-13-antworten.txt). Die Bitte steht unter einer Bedingung, weil die Bestätigung des Melders noch aussteht.
- Issue wird nicht geschlossen; kein Schließwort vor einer Nummer; kein `@`, außer der Owner wünscht es.

# Antwort auf Issue #84 (Instructions-Satz), Entwurf

Posten erst nach dem Store-Release; wer postet, entscheidet der Owner am Checkpoint in 42-13 (FREIGABE kommentar-84).

Sprache des Verlaufs: Englisch (gesamter Verlauf von Issue #84 gelesen, nur lesend, 16.12.2026; bisher keine Kommentare, nur der Bericht von Excauboi). Das Issue bleibt offen, bis der Melder nachgemessen hat oder der Owner entscheidet.

## Text (englisch, zum Posten)

Thanks for the proposal and the clean control runs. 0.10.1 is in the app store now with your sentence, word for word, right after the first sentence of the server instructions:

> Work on this Nextcloud only through these tools. If a request needs something they do not offer, such as sharing details or file versions, tell the user what is missing and stop. Do not open the Nextcloud web interface in a browser unless the user explicitly asks for it: opening a file there can modify it.

It ends within the first 512 characters in every switch combination, and the tool list is unchanged. The release also covers the point from your limits: error and follow-up hints no longer tell the assistant to open Nextcloud, an app or a browser, they address the user instead, for example "Ask the user to check the file in Nextcloud". Could you run your measurement again in the same workspace when you find the time?

## Deutsche Übersetzung für den Owner

Danke für den Vorschlag und die sauberen Kontrollläufe. 0.10.1 ist jetzt im App Store, mit deinem Satz Wort für Wort direkt nach dem ersten Satz der Server-Instructions:

> (Satz wie oben, englisch, unverändert)

Er endet in jeder Kombination der Schalter innerhalb der ersten 512 Zeichen, und die Tool-Liste bleibt unverändert. Das Release deckt auch den Punkt aus deinen Grenzen ab: Fehler- und Folgehinweise fordern den Assistenten nicht mehr auf, Nextcloud, eine App oder einen Browser zu öffnen, sondern richten sich an den Nutzer, zum Beispiel "Ask the user to check the file in Nextcloud". Könntest du deine Messung im selben Workspace noch einmal laufen lassen, wenn du Zeit findest?

## Hinweise

- Vor dem Posten prüfen, dass 0.10.1 wirklich im Store steht (Nachweise 42-12) und der Satz im ausgelieferten Stand steht (`src/mcp_connector/server/__init__.py`, `instructions=`).
- Keine Bitte um eine Store-Bewertung: der Punkt ist erst erledigt, wenn die Nachmessung vorliegt; die Bitte gehört in den späteren Abschlusskommentar (Entscheid 27.11.).
- Issue wird nicht geschlossen; kein Schließwort vor einer Nummer; kein `@`, außer der Owner wünscht es.

# Antwort auf PR #54 (Anhang-Ersatz), Entwurf

Entfällt: PR #54 reist nicht mit 0.10.0 (FREIGABE umfang)

Posten erst nach dem Store-Release, durch den Owner.

Sprache des Verlaufs: Englisch (gesamter Verlauf von PR #54 gelesen, nur lesend). UMFANG pr54=nein; Owner-Entscheid E-v1.9-05 `FREIGABE aufnahme antwort=option-c datum=2026-12-10` (Zurückstellen auf 0.10.1, Quelle `.planning/phases/38-anhang-ersatz-aus-pr-54/raw/38-freigaben.txt`).

## Verhältnis zum vorhandenen Entwurf aus Phase 38

- `.planning/phases/38-anhang-ersatz-aus-pr-54/raw/38-antwort-entwurf-en.txt` (Commit 36d148ee, 2026-12-10) ist die Zurückstellungs-Antwort für die Zeit VOR dem Release ("0.10.0 is being prepared now"). Sie ist laut Stand vom 10.12. noch nicht gepostet.
- Dieser Text ERSETZT jenen Entwurf: er sagt dasselbe (0.10.1 als Ziel, Rebase plus die vier offenen Review-Punkte, Workflow-Läufe werden nach dem Rebase freigegeben, Beschreibung bleibt wie sie ist), nur aus der Sicht nach dem Store-Release. Der Owner postet genau EINE Nachricht: diese, nach dem Store-Release.
- Falls der Owner den Phase-38-Entwurf vor dem Release doch postet, entfällt dieser Text bis auf den ersten Satz ("0.10.0 is out ... the target is 0.10.1"); dann reicht ein kurzer Hinweis, dass 0.10.0 draußen ist und der Rebase jetzt gegen main laufen kann.

## Text (englisch, zum Posten)

Thanks again for this one, and for your patience. 0.10.0 is in the app store now and ships without this PR; that was a timing call on our side, not a verdict on the feature, and the target is 0.10.1. What it needs from your side is unchanged from the review: a rebase onto current main (the conflict list in my last comment has moved again with the release), and the four open review points: the switched-off behaviour byte-identical to 0.9.x (the etag addition in files_download and the changed hint text), the AI trailer in the commit message, duplicate member names inside a ZIP, and the unbounded decompressed size of the main part. As promised, I will approve the workflow runs as soon as the rebase is up, and please leave the tool description as it is: the byte budget was re-anchored with 0.10.0 and is our side of the fence.

## Deutsche Übersetzung für den Owner

Nochmals danke für diesen PR und für deine Geduld. 0.10.0 ist jetzt im App Store und kommt ohne diesen PR; das war eine Zeitfrage auf unserer Seite, kein Urteil über die Funktion, und das Ziel ist 0.10.1. Was es von deiner Seite braucht, ist unverändert seit dem Review: ein Rebase auf den aktuellen main (die Konfliktliste aus meinem letzten Kommentar hat sich mit dem Release erneut verschoben) und die vier offenen Review-Punkte: das ausgeschaltete Verhalten byte-gleich zu 0.9.x (der ETag-Zusatz in files_download und der geänderte Hinweistext), der KI-Trailer in der Commit-Nachricht, doppelte Mitgliedsnamen in einem ZIP und die unbegrenzte entpackte Größe des Hauptteils. Wie versprochen gebe ich die Workflow-Läufe frei, sobald der Rebase oben ist, und bitte lass die Werkzeugbeschreibung, wie sie ist: das Byte-Budget wurde mit 0.10.0 neu verankert und ist unsere Seite des Zauns.

## Hinweise

- Vor dem Posten prüfen, dass 0.10.0 wirklich im Store steht (Runbook Schritt 8, 39-12).
- Der Phase-38-Entwurf wird dann nicht mehr gepostet (siehe oben).
- Budget zum Nachrechnen für den Owner: 0.10.0 misst 25900 Bytes mit allen Schaltern gegen das Budget 30000; der PR kostete laut Owner-Kommentar 472 Bytes ohne neues Werkzeug. Das ist eine Rechnung, keine Messung des rebasten Stands, darum steht im Text keine Zusage, dass das Budget-Gate grün wird.
- Kein Schließwort vor einer Nummer; kein `@`, außer der Owner wünscht es.

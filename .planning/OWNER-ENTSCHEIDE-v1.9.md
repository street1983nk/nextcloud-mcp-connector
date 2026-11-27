# Owner-Entscheide Milestone v1.9 (Connector 0.10.0)

Zeiten in UTC. Antwort "Ja" (2026-11-27 06:16, Claude-Code-Chat) auf "Darf ich alle Empfehlungen für beide Projekte so übernehmen?"; je Punkt mit Empfehlung vorgelegt.

- E-v1.9-03: Budget nach E1 am Endstand neu verankern, Decke 1400 je Werkzeug bleibt. Entscheid: ja
- E-v1.9-04 / Q-37-01: Forms ohne eigenen Admin-Schalter, abschaltbar nur über das Bundle forms. Entscheid: ja
- E-v1.9-05 / Q-38-01: PR #54 reist in 0.10.0 nur mit, wenn er bis zum Release rebased ist und die vier Lesebefunde (Schalter aus nicht wie 0.9.x, Claude-Trailer, doppelte ZIP-Mitgliedsnamen, unbegrenzte Entpackgröße) geklärt sind; sonst 0.10.1. Entscheid: so
- Q-37-02: Stichtag Forms-PR 2026-12-11; kommt er nicht, geht 0.10.0 nur mit contacts_create, Forms in 0.11.0. Entscheid: so
- Q-36-01: Standard-Adressbuch Option B; ein vom Nutzer selbst geteiltes Buch nur bei ausdrücklicher Nennung. Q-36-02: keine zusätzlichen Felder. Entscheid: ja
- Q-37-03: Datei-Antworten von Forms gegen kein-ki prüfen (wie Tables-Linkzellen). Entscheid: ja
- Q-37-04: PATCH nur mit Positivliste title, description, isRequired und Zähl-Pin EXPECTED_PATCH_CALLS. Entscheid: ja
- Requirements: CONT-06 von 403 auf 404 nach der Messung; CONT-05 "Anzahl der Felder" entfällt. Entscheid: ja
- 36-10: Weg B (nur lokaler Fast-Forward, Push zusammen mit Phase 39). Entscheid: ja

Reihenfolge Docker: seriell, abgestimmt mit Findling 1.7.1 (Phase 46).

- 2026-11-27 (Owner "Ja"): T-36-F-04 und T-36-F-05 aus der unabhängigen secure-phase 36 (416a3303) werden als Lücke behoben, nicht akzeptiert: F-04 Fehlermeldungen nennen den rohen URI-Wert nie (nur "ungültiger Name"); F-05 ein geteilter Name, der nicht genau die Form "Name (Eigentümer)" mit paarigen Klammern hat, wird in beiden Werkzeugen neutral "a shared address book". TDD, ohne Docker, Gates grün, danach erneute unabhängige Prüfung.
- 2026-11-27 (Owner "Ja"): caldav.safe_segment (caldav.py:107-120) nennt den Rohwert ({raw!r}) wie T-36-F-04; geteilte Kalender tragen _shared_by_<konto-id>. Wird im selben Schritt als eigener Test plus Fix mitbehoben (neue ID T-36-F-06), Prüfung danach durch den unabhängigen Prüfer.
- 2026-11-27 (Owner "Ja"): Eigene Phase 36.1 in v1.9 (0.10.0): Kalender- und Aufgabenwerkzeuge zeigen geteilte Kalender und Aufgabenlisten nie mit Eigentümer oder Konto-Id (Hinweise "<Anzeigename> (<uri>)" in tools/calendar.py:201/215, geteilte Aufgabenlisten "name (bob)"); gleiche Regel und gemeinsame Hilfsfunktion wie Kontakte, TDD, Live-Lauf NC34/NC35, unabhängige secure-phase.

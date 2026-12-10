# Entwurf der Store-Texte für 0.10.0 (Plan 39-04, EXAPP-16, D-39-07)

Stand: 2026-12-10, Basis appinfo/info.xml auf 530ce175 (Version 0.9.1, Pin "release 0.9.0", EXPECTED_SHA256 812b1b03...).
info.xml und der SHA-256-Pin bleiben unverändert, bis der Owner diesen Entwurf freigibt.
Umfang laut raw/39-01-tor.txt: UMFANG contacts=ja forms=ja pr54=nein. Darum kein Wort zum Ersetzen aus einem ChatGPT-Anhang.

## 0. Befund vor dem Entwurf: es gibt keine Zeile "New in 0.9.0"

Plan und 39-RULES Abschnitt 7 gehen davon aus, dass info.xml eine Zeile "New in 0.9.0" / "Neu in 0.9.0" / "Nouveau en 0.9.0" trägt, die ersetzt wird, und dass Profile Fields dabei in die normale Liste wandert. Das trifft nicht zu: Mit der Freigabe vom 2026-11-20 (raw/35-freigaben.txt Zeile 4, variante=kurz) ging 0.9.0 mit der kurzen Beschreibung ohne Versionszeile in den Store. Profile Fields steht bereits in der normalen Liste ("Profile Fields (optional)", info.xml Zeilen 68, 84, 100). Auch #65 und 0.9.1 haben die Store-Texte nicht berührt (Pin unverändert grün).

Folge für den Entwurf: es wird nichts ersetzt, sondern je Sprache eine Zeile "New in 0.10.0" neu eingefügt (Planvorgabe und Abnahmekriterium), dazu "Forms (optional)" in der Bereichsliste. Profile Fields, Ordner und Aufgaben stehen unverändert in der Bereichsliste.

Alternative für den Owner (Variante K, kurz wie 0.9.0): keine Versionszeile, nur "Forms (optional)" in der Bereichsliste. Dann fehlen im Store die Grenzen von contacts_create und Forms (nur neu, ungeteilt, Ergebnisrecht); sie stünden nur im README. Der Entwurf empfiehlt die Versionszeile (Variante N), weil sie die neuen Schreibwege mit ihren Grenzen nennt.

## Was sich ändert (Variante N, empfohlen)

1. Bereichsliste: "Forms (optional)" / "Forms (optional)" / "Forms (facultatif)" nach Profile Fields. Kontakte stehen schon in der Liste.
2. Neue Zeile "New in 0.10.0" / "Neu in 0.10.0" / "Nouveau en 0.10.0" direkt nach dem Punkt "Creating works out of the box ..." (Ab-Werk-Punkt), vor den Voraussetzungen.
3. Alles andere wörtlich wie heute: summary (alle drei), OAuth-Punkt, Löschgrenze ("No delete, tasks included" samt Verschiebe-Ausnahme), "no share", kein-ki-Punkt, Ab-Werk-Punkt, Voraussetzungen, Findling-Absatz wörtlich, Doku-Link auf das README je Sprache, Enterprise-Absatz.

Abweichung vom Plan, Punkt (3) "Kontakte als read and create in der Liste": die Bereichsliste der kurzen Form nennt je Bereich kein Verb, nur Einschränkungen (mail read only, optional). Ein "(read and create)" nur bei Kontakten läse sich, als könnten die anderen Bereiche das nicht. Das Anlegen von Kontakten sagt die neue Zeile. Wünscht der Owner die Klammer trotzdem, lautet sie "contacts (read and create)" / "Kontakte (lesen und anlegen)" / "contacts (lecture et création)".

## Belege (gegen den Code gelesen)

Kontakte:
- Beleg: src/mcp_connector/server/reg_contacts.py:36 (contacts_create mit Annotation CREATE_ONLY, ab Werk registriert, kein Schalter; raw/39-01-tor.txt WERKZEUG contacts_create schalter=-)
- Beleg: tests/contract/test_tool_bundles.py:32 (Bundle contacts = contacts_search, contacts_create; es gibt kein Werkzeug zum Ändern oder Löschen eines Kontakts)
- Beleg: src/mcp_connector/nextcloud/clients/carddav.py:684 (PUT mit If-None-Match: *, nie überschreiben)
- Beleg: src/mcp_connector/nextcloud/clients/carddav.py:736 (412 bei belegtem Namen wird zum Konflikt, nichts wird ersetzt)

Forms:
- Beleg: src/mcp_connector/server/opt_forms.py:38 (forms_browse READ_ONLY: Formulare, Fragen, Antworten)
- Beleg: src/mcp_connector/server/opt_forms.py:48 (Docstring: "Submissions need the right to see the results of the form"; die Prüfung macht Forms selbst mit den Rechten des Kontos, Livebeleg raw/39-02-faktencheck.txt:89)
- Beleg: src/mcp_connector/server/opt_forms.py:60 (forms_create CREATE_ONLY, nur Neuanlage)
- Beleg: src/mcp_connector/server/opt_forms.py:68 (Docstring: "The form starts unshared: its owner reviews and publishes it in the Forms app")
- Beleg: src/mcp_connector/nextcloud/clients/forms.py:372 (Rücklesen: shares muss leer sein, sonst Fehler; Forms führt öffentliche Links als Freigaben, leere Liste heißt also keine Freigabe und kein öffentlicher Link)
- Beleg: src/mcp_connector/nextcloud/clients/forms.py:381 (Rücklesen: permitAllUsers und showToAllUsers genau False, also kein Zugang für alle Konten der Instanz)
- Beleg: src/mcp_connector/config.py:780 (forms_enabled: leer oder unbekannt heißt aus, nur ein ausdrückliches Ja schaltet ein)
- Beleg: src/mcp_connector/server/__init__.py:285 (opt_forms wird nur geladen, wenn forms_enabled)
- Beleg: src/mcp_connector/exapp/config_values.py:149 (Admin-Feld forms setzt NC_MCP_FORMS; der Admin schaltet es in den Administrationseinstellungen ein)

"No share" bleibt wahr: forms_create legt keine Freigabe und keinen öffentlichen Link an (forms.py:372 und :381), raw/39-02-faktencheck.txt:83.

Nicht gemessen, bewusst nicht im Text: ob die Suche über alles ("one search across all of it") einen Suchanbieter von Forms erreicht. Der Satz stand schon bei Profile Fields so; er sagt nicht, dass Formularinhalte durchsucht werden. Wünscht der Owner Eindeutigkeit, kann Forms vor dem Wort "and" aus der Liste genommen und nur in der Versionszeile genannt werden.

## 1. summary (alle drei unverändert)

- EN (124 Zeichen): MCP server for Nextcloud: Claude, ChatGPT, n8n and other AI assistants read, search, create and edit, as the signed-in user.
- DE (126 Zeichen): MCP Server für Nextcloud: Claude, ChatGPT, n8n und andere KI-Assistenten lesen, suchen und bearbeiten als angemeldeter Nutzer.
- FR (126 Zeichen): Serveur MCP pour Nextcloud : Claude, ChatGPT, n8n et autres assistants IA lisent, cherchent et modifient, comme l'utilisateur.

Begründung: 124 bis 126 von 128 Zeichen, die Suchwörter MCP server, Claude, ChatGPT, n8n bleiben; "create" (EN) deckt Kontakte und Formulare ab.

## 2. description EN (vollständig, Zeilen mit [GEÄNDERT] oder [NEU] markiert)

```
What MCP Connector does:

- Claude, ChatGPT, n8n or your own agent work in Nextcloud as the signed-in user (OAuth sign-in); a per-account switch pauses access, one click can disconnect an assistant
- Areas: files (Office and PDF as Markdown), folders, calendar, tasks, notes, Deck, contacts, Tables, Talk, mail (read only), Profile Fields (optional), Forms (optional) and one search across all of it   [GEÄNDERT]
- No delete, tasks included; no share; no move except one task when the admin enables changing tasks; nothing in the background, no telemetry
- Files and folders with the collaborative tag kein-ki stay invisible to every assistant
- Creating works out of the box; changing existing text files and tasks is off by default, the admin enables it
- New in 0.10.0: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it   [NEU]
- Requirements: Nextcloud 32 to 35 with AppAPI, runs as an External App

Together with [Findling](https://apps.nextcloud.com/apps/findling), search hits include the contents of your documents, scans included, with exactly the rights of the asking user.

Documentation: [README on GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.md)

### Enterprise

Built-in audit log, off by default; group policies are next.
```

Diff gegen heute (info.xml):

```
alt 68: - Areas: files (Office and PDF as Markdown), folders, calendar, tasks, notes, Deck, contacts, Tables, Talk, mail (read only), Profile Fields (optional) and one search across all of it
neu 68: - Areas: files (Office and PDF as Markdown), folders, calendar, tasks, notes, Deck, contacts, Tables, Talk, mail (read only), Profile Fields (optional), Forms (optional) and one search across all of it
neu 72: - New in 0.10.0: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it
```

## 3. description DE (vollständig)

```
Was der MCP Connector kann:

- Claude, ChatGPT, n8n oder eigene Agenten arbeiten in Nextcloud als der angemeldete Nutzer (OAuth-Anmeldung); ein Schalter je Konto pausiert den Zugriff, ein Klick kann einen Assistenten trennen
- Bereiche: Dateien (Office und PDF als Markdown), Ordner, Kalender, Aufgaben, Notizen, Deck, Kontakte, Tables, Talk, Mail (nur lesen), Profile Fields (optional), Forms (optional) und eine Suche über alles   [GEÄNDERT]
- Kein Löschen, auch nicht von Aufgaben; kein Teilen; kein Verschieben, außer einer einzelnen Aufgabe, wenn der Admin das Ändern von Aufgaben freischaltet; nichts im Hintergrund, keine Telemetrie
- Dateien und Ordner mit dem kollaborativen Tag kein-ki bleiben für jeden Assistenten unsichtbar
- Anlegen geht ab Werk; das Ändern bestehender Textdateien und Aufgaben ist ab Werk aus, der Admin schaltet es frei
- Neu in 0.10.0: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei   [NEU]
- Voraussetzungen: Nextcloud 32 bis 35 mit AppAPI, läuft als External App

Zusammen mit [Findling](https://apps.nextcloud.com/apps/findling) enthalten Suchtreffer die Inhalte Ihrer Dokumente, auch aus Scans, mit genau den Rechten des fragenden Nutzers.

Dokumentation: [README auf GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.de.md)

### Enterprise

Audit-Log eingebaut und ab Werk aus; als Nächstes kommen Gruppen-Policies.
```

Diff gegen heute (info.xml):

```
alt 84: - Bereiche: Dateien (Office und PDF als Markdown), Ordner, Kalender, Aufgaben, Notizen, Deck, Kontakte, Tables, Talk, Mail (nur lesen), Profile Fields (optional) und eine Suche über alles
neu 85: - Bereiche: Dateien (Office und PDF als Markdown), Ordner, Kalender, Aufgaben, Notizen, Deck, Kontakte, Tables, Talk, Mail (nur lesen), Profile Fields (optional), Forms (optional) und eine Suche über alles
neu 89: - Neu in 0.10.0: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei
```

## 4. description FR (vollständig)

```
Ce que sait faire le MCP Connector :

- Claude, ChatGPT, n8n ou vos propres agents travaillent dans Nextcloud comme l'utilisateur connecté (connexion OAuth) ; un interrupteur par compte suspend l'accès, un clic peut déconnecter un assistant
- Domaines : fichiers (Office et PDF en Markdown), dossiers, calendrier, tâches, notes, Deck, contacts, Tables, Talk, mail (lecture seule), Profile Fields (facultatif), Forms (facultatif) et une recherche sur tout   [GEÄNDERT]
- Pas de suppression, tâches comprises ; pas de partage ; pas de déplacement, sauf celui d'une seule tâche quand l'administrateur active la modification des tâches ; rien en arrière-plan, pas de télémétrie
- Les fichiers et dossiers portant l'étiquette collaborative kein-ki restent invisibles pour tout assistant
- La création fonctionne dès l'installation ; la modification des fichiers texte et des tâches existants est désactivée par défaut, l'administrateur l'active
- Nouveau en 0.10.0 : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active   [NEU]
- Prérequis : Nextcloud 32 à 35 avec AppAPI, fonctionne comme External App

Avec [Findling](https://apps.nextcloud.com/apps/findling), les résultats de recherche incluent le contenu de vos documents, numérisations comprises, avec exactement les droits de l'utilisateur qui demande.

Documentation : [README sur GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.fr.md)

### Enterprise

Le journal d'audit est intégré et désactivé par défaut ; ensuite viendront les politiques de groupe.
```

Diff gegen heute (info.xml):

```
alt 100: - Domaines : fichiers (Office et PDF en Markdown), dossiers, calendrier, tâches, notes, Deck, contacts, Tables, Talk, mail (lecture seule), Profile Fields (facultatif) et une recherche sur tout
neu 102: - Domaines : fichiers (Office et PDF en Markdown), dossiers, calendrier, tâches, notes, Deck, contacts, Tables, Talk, mail (lecture seule), Profile Fields (facultatif), Forms (facultatif) et une recherche sur tout
neu 106: - Nouveau en 0.10.0 : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active
```

## 5. Prüfungen am Entwurf

Probelauf auf einer Kopie (git archive von 530ce175 im Scratchpad p39, info.xml der Kopie durch den Entwurf ersetzt, CRLF erhalten, das Repo-info.xml nur gelesen), mit den Tests selbst:

- Grundlauf der Kopie mit unverändertem info.xml (test_exapp_env_setup, test_write_promise_truth, test_store_texts_frozen, test_docs_exclusion_truth, test_config, test_exapp_admin_settings, test_tasks_spike, test_docs_tasks_truth, test_docs_admin_form_truth): 730 passed.
- Dieselben Dateien mit dem Entwurf: 729 passed, 1 failed, und zwar nur test_store_texts_are_unchanged_since_the_frozen_commit (der Pin, erwartet rot bis zur Erneuerung nach der Freigabe). Damit grün: Beschreibungsgates (kein Backtick, keine Tabelle, kein Bild, keine Linie, kein HTML, mindestens zwei Absätze je Sprache, summary unter 128, verbotenes Vokabular, kein gesperrter Postfachname, kein RAG, FAQ-Marker, Enterprise-Marker an allen sechs Stellen), store_delete_problems und store_move_problems je Sprache (die neue Zeile spricht nicht vom Verschieben).
- Gesamtlauf tests/unit und tests/contract auf der Kopie mit dem Entwurf: 9693 passed, 35 skipped, 1 failed (nur der Pin, wie erwartet), 345 s.

PROBE kopie=git-archive-530ce175 entwurf=ja gesamt_passed=9693 skipped=35 failed=1 rot_nur=test_store_texts_are_unchanged_since_the_frozen_commit
- Zeichenzahl: summary EN 124, DE 126, FR 126 (unverändert); description EN 1167 auf 1486 (+319), DE 1282 auf 1635 (+353), FR 1423 auf 1802 (+379).
- Dash-Prüfung (mit Positivkontrolle) dieser Datei: 0 Treffer.
- UMLAUT neue DE-Zeilen (2) geprueft=3 fehler=0 ("neue" zweimal, "Ergebnisse": echt; Positivkontrolle der Suche mit "Strasse Muellers" findet beide).
- FRANZ neue FR-Zeilen (2) geprueft=2 fehler=0 (vor jedem ":" und ";" ein Leerzeichen; Apostroph gerade wie im übrigen info.xml, 0 typografische; Positivkontrolle "a: b" wird gemeldet).
- Schließwort vor "#": 0 Treffer.
- appinfo/info.xml unverändert (git diff --quiet HEAD -- appinfo/info.xml).

## 6. Was nach der Freigabe passiert (Task 3)

Die freigegebenen Zeilen werden byte-genau mit CRLF in appinfo/info.xml eingesetzt (Kommentare und CDATA bleiben). Gegenprobe: test_store_texts_frozen.py muss gegen das geänderte info.xml rot sein. Dann wird der Hash mit _store_texts aus dem Test neu berechnet und gesetzt: FROZEN_AT = "release 0.10.0", neuer EXPECTED_SHA256, EXPECTED_COUNT bleibt 6, Docstring um den Satz "release 0.10.0 renewed it with the owner's decision of <datum> (...)" ergänzt. Danach alle Gates aus 39-RULES Abschnitt 3 grün, ein Commit mit benannten Pfaden.

## 7. Antwortform

`freigabe`, `aenderung: ...` oder `nein`, dazu `variante=N` (Versionszeile, empfohlen) oder `variante=K` (kurz ohne Versionszeile).

# Entwurf der Store-Texte für 0.10.1 (Plan 42-05, REL-01)

Stand: 2026-12-16, Basis appinfo/info.xml auf main 9477cc5c (Version 0.10.0, Pin "release 0.10.0", EXPECTED_SHA256 ec397832...).
info.xml und der SHA-256-Pin bleiben unverändert, bis der Owner diesen Entwurf freigibt. Claude entscheidet nicht und reicht nichts ein.

## 0. Befund vor dem Entwurf: was im Store steht und was sich für Store-Leser ändert

Im Store steht heute der Text aus 0.10.0. Beleg: die sechs Store-Texte (summary und description je EN/DE/FR) haben auf dem Tag v0.10.0 (fd75afa2) und auf main 9477cc5c denselben SHA-256 ec3978326e8f... wie der Pin in tests/unit/test_store_texts_frozen.py (eigenes Skript, raw/42-05-pin_sha.py.txt, PINSHA-Zeilen in raw/42-05-budget.txt). Seit 0.10.0 hat kein Commit die Store-Texte berührt; die beiden Commits auf info.xml seit dem Tag (d8fc506d PR 54, a02f0c44 Admin-Liste) ändern nur Umgebungsvariablen und Admin-Felder.

Was sich mit 0.10.1 für einen Admin ändert, der den Store liest (aus CHANGELOG Unreleased, 13 Einträge, gegen den Code gelesen):

1. Neu: files_update kann eine bestehende Datei bekannten Typs durch einen ChatGPT-Anhang desselben Typs ersetzen, hinter einem eigenen Schalter, ab Werk aus, wirkt nur zusammen mit dem Schalter für das Ändern von Textdateien (PR 54).
2. Neu: der Admin kann weitere exakte Hosts für ChatGPT-Anhänge freigeben (Feld attachment_hosts bzw. NC_MCP_ATTACHMENT_HOSTS, ab Werk leer; issues 88 und 89).
3. Inkompatibel: files_read, files_read_as_markdown und notes_read liefern den Text unter text statt content (issue 59). Das ist die einzige Änderung, die einen bestehenden Client brechen kann.
4. Ohne Store-Relevanz (nur README und CHANGELOG): zwei weitere Azure-Konten von OpenAI eingebaut, Instructions-Satz aus issue 84, Hinweise an den Nutzer statt Öffnen-Imperative, ETag derselben Sekunde, Adressfeld unter 480 px, Deprecation-Warnung, Beschreibungen von files_upload und files_update.

Bleibt der heutige Text wahr? Ja, jede Aussage gilt auch mit 0.10.1 (geprüft Punkt für Punkt, Abschnitt 5): "changing existing text files and tasks is off by default" stimmt weiter, weil auch das Ersetzen per Anhang ab Werk aus ist; "No delete ... no share; no move except one task" stimmt weiter (das Ersetzen ist ein bedingtes Überschreiben mit ETag, kein Löschen, kein Verschieben). Der heutige Text ist also nicht falsch, aber er nennt weder das Ersetzen per Anhang noch den Breaking Change, und er sagt "New in 0.10.0" in einem Release 0.10.1.

Empfehlung des Entwurfs: Variante N, weil der Breaking Change (text statt content) die einzige Änderung ist, die einen Admin vor dem Update etwas angeht, und weil "New in 0.10.0" in 0.10.1 veraltet wirkt. Entscheidung beim Owner.

## Variante N (empfohlen): "New in 0.10.1" ersetzt "New in 0.10.0"

Was sich ändert, je Sprache genau eine Zeile alt gegen zwei Zeilen neu:

1. Die Zeile "New in 0.10.0" / "Neu in 0.10.0" / "Nouveau en 0.10.0" verliert nur ihr Versionsetikett und bleibt sonst Wort für Wort als normaler Listenpunkt stehen: "Contacts and Forms:" / "Kontakte und Forms:" / "Contacts et Forms :". So geht keine 0.10.0-Aussage verloren (Kontakte nie überschrieben, Forms-Ergebnisrecht, ungeteilt ohne öffentlichen Link, Forms ab Werk aus).
2. Direkt danach, vor den Voraussetzungen, eine neue Zeile "New in 0.10.1" / "Neu in 0.10.1" / "Nouveau en 0.10.1" mit drei Fakten: Ersetzen per Anhang hinter eigenem Schalter, Admin-Liste für Anhang-Hosts, Breaking text statt content.
3. Alles andere wörtlich wie heute: summary (alle drei), OAuth-Punkt, Bereichsliste, Lösch-, Teilen- und Verschiebegrenze, kein-ki-Punkt, Ab-Werk-Punkt, Voraussetzungen, Findling-Absatz, Doku-Link auf das README je Sprache, Enterprise-Absatz.
4. Pin: wird nach der Freigabe erneuert (FROZEN_AT "release 0.10.1"); der neue Hash der Variante N wäre 1b66a178... (Rechnung auf der Scratch-Kopie, wird nach der Freigabe am echten info.xml neu gerechnet).

### N.1 description EN (vollständig, Zeilen mit [GEÄNDERT] oder [NEU] markiert)

```
What MCP Connector does:

- Claude, ChatGPT, n8n or your own agent work in Nextcloud as the signed-in user (OAuth sign-in); a per-account switch pauses access, one click can disconnect an assistant
- Areas: files (Office and PDF as Markdown), folders, calendar, tasks, notes, Deck, contacts, Tables, Talk, mail (read only), Profile Fields (optional), Forms (optional) and one search across all of it
- No delete, tasks included; no share; no move except one task when the admin enables changing tasks; nothing in the background, no telemetry
- Files and folders with the collaborative tag kein-ki stay invisible to every assistant
- Creating works out of the box; changing existing text files and tasks is off by default, the admin enables it
- Contacts and Forms: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it   [GEÄNDERT]
- New in 0.10.1: replace an existing file of a known type (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, text) with a ChatGPT attachment of the same type, behind its own switch that is off by default and works only together with changing text files; the admin can allow further exact hosts for ChatGPT attachments; breaking: reading a file or a note returns the text under the key text instead of content   [NEU]
- Requirements: Nextcloud 32 to 35 with AppAPI, runs as an External App

Together with [Findling](https://apps.nextcloud.com/apps/findling), search hits include the contents of your documents, scans included, with exactly the rights of the asking user.

Documentation: [README on GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.md)

### Enterprise

Built-in audit log, off by default; group policies are next.
```

Diff gegen heute (info.xml):

```
alt 72: - New in 0.10.0: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it
neu 72: - Contacts and Forms: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it
neu 73: - New in 0.10.1: replace an existing file of a known type (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, text) with a ChatGPT attachment of the same type, behind its own switch that is off by default and works only together with changing text files; the admin can allow further exact hosts for ChatGPT attachments; breaking: reading a file or a note returns the text under the key text instead of content
```

### N.2 description DE (vollständig)

```
Was der MCP Connector kann:

- Claude, ChatGPT, n8n oder eigene Agenten arbeiten in Nextcloud als der angemeldete Nutzer (OAuth-Anmeldung); ein Schalter je Konto pausiert den Zugriff, ein Klick kann einen Assistenten trennen
- Bereiche: Dateien (Office und PDF als Markdown), Ordner, Kalender, Aufgaben, Notizen, Deck, Kontakte, Tables, Talk, Mail (nur lesen), Profile Fields (optional), Forms (optional) und eine Suche über alles
- Kein Löschen, auch nicht von Aufgaben; kein Teilen; kein Verschieben, außer einer einzelnen Aufgabe, wenn der Admin das Ändern von Aufgaben freischaltet; nichts im Hintergrund, keine Telemetrie
- Dateien und Ordner mit dem kollaborativen Tag kein-ki bleiben für jeden Assistenten unsichtbar
- Anlegen geht ab Werk; das Ändern bestehender Textdateien und Aufgaben ist ab Werk aus, der Admin schaltet es frei
- Kontakte und Forms: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei   [GEÄNDERT]
- Neu in 0.10.1: eine bestehende Datei bekannten Typs (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, Text) durch einen ChatGPT-Anhang desselben Typs ersetzen, mit eigenem Schalter, der ab Werk aus ist und nur zusammen mit dem Ändern von Textdateien wirkt; der Admin kann weitere exakte Hosts für ChatGPT-Anhänge freigeben; inkompatible Änderung: beim Lesen einer Datei oder Notiz steht der Text jetzt unter dem Schlüssel text statt content   [NEU]
- Voraussetzungen: Nextcloud 32 bis 35 mit AppAPI, läuft als External App

Zusammen mit [Findling](https://apps.nextcloud.com/apps/findling) enthalten Suchtreffer die Inhalte Ihrer Dokumente, auch aus Scans, mit genau den Rechten des fragenden Nutzers.

Dokumentation: [README auf GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.de.md)

### Enterprise

Audit-Log eingebaut und ab Werk aus; als Nächstes kommen Gruppen-Policies.
```

Diff gegen heute (info.xml):

```
alt 89: - Neu in 0.10.0: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei
neu 90: - Kontakte und Forms: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei
neu 91: - Neu in 0.10.1: eine bestehende Datei bekannten Typs (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, Text) durch einen ChatGPT-Anhang desselben Typs ersetzen, mit eigenem Schalter, der ab Werk aus ist und nur zusammen mit dem Ändern von Textdateien wirkt; der Admin kann weitere exakte Hosts für ChatGPT-Anhänge freigeben; inkompatible Änderung: beim Lesen einer Datei oder Notiz steht der Text jetzt unter dem Schlüssel text statt content
```

### N.3 description FR (vollständig)

```
Ce que sait faire le MCP Connector :

- Claude, ChatGPT, n8n ou vos propres agents travaillent dans Nextcloud comme l'utilisateur connecté (connexion OAuth) ; un interrupteur par compte suspend l'accès, un clic peut déconnecter un assistant
- Domaines : fichiers (Office et PDF en Markdown), dossiers, calendrier, tâches, notes, Deck, contacts, Tables, Talk, mail (lecture seule), Profile Fields (facultatif), Forms (facultatif) et une recherche sur tout
- Pas de suppression, tâches comprises ; pas de partage ; pas de déplacement, sauf celui d'une seule tâche quand l'administrateur active la modification des tâches ; rien en arrière-plan, pas de télémétrie
- Les fichiers et dossiers portant l'étiquette collaborative kein-ki restent invisibles pour tout assistant
- La création fonctionne dès l'installation ; la modification des fichiers texte et des tâches existants est désactivée par défaut, l'administrateur l'active
- Contacts et Forms : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active   [GEÄNDERT]
- Nouveau en 0.10.1 : remplacer un fichier existant de type connu (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, texte) par une pièce jointe ChatGPT du même type, avec son propre interrupteur, désactivé par défaut et actif seulement avec la modification des fichiers texte ; l'administrateur peut autoriser d'autres hôtes exacts pour les pièces jointes ChatGPT ; changement incompatible : à la lecture d'un fichier ou d'une note, le texte est désormais sous la clé text au lieu de content   [NEU]
- Prérequis : Nextcloud 32 à 35 avec AppAPI, fonctionne comme External App

Avec [Findling](https://apps.nextcloud.com/apps/findling), les résultats de recherche incluent le contenu de vos documents, numérisations comprises, avec exactement les droits de l'utilisateur qui demande.

Documentation : [README sur GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.fr.md)

### Enterprise

Le journal d'audit est intégré et désactivé par défaut ; ensuite viendront les politiques de groupe.
```

Diff gegen heute (info.xml):

```
alt 106: - Nouveau en 0.10.0 : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active
neu 108: - Contacts et Forms : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active
neu 109: - Nouveau en 0.10.1 : remplacer un fichier existant de type connu (docx, xlsx, pptx, OpenDocument, PDF, PNG, JPEG, GIF, WebP, texte) par une pièce jointe ChatGPT du même type, avec son propre interrupteur, désactivé par défaut et actif seulement avec la modification des fichiers texte ; l'administrateur peut autoriser d'autres hôtes exacts pour les pièces jointes ChatGPT ; changement incompatible : à la lecture d'un fichier ou d'une note, le texte est désormais sous la clé text au lieu de content
```

### N.4 summary (alle drei unverändert)

- EN (124 Zeichen): MCP server for Nextcloud: Claude, ChatGPT, n8n and other AI assistants read, search, create and edit, as the signed-in user.
- DE (126 Zeichen): MCP Server für Nextcloud: Claude, ChatGPT, n8n und andere KI-Assistenten lesen, suchen und bearbeiten als angemeldeter Nutzer.
- FR (126 Zeichen): Serveur MCP pour Nextcloud : Claude, ChatGPT, n8n et autres assistants IA lisent, cherchent et modifient, comme l'utilisateur.

## Variante K: Store-Texte unverändert, Pin bleibt

info.xml und tests/unit/test_store_texts_frozen.py bleiben wie sie sind (Pin ec397832, FROZEN_AT "release 0.10.0"). Im Store steht dann mit 0.10.1 weiter wörtlich der folgende Text, inklusive der Zeile "New in 0.10.0". Das Ersetzen per Anhang, die Admin-Liste und der Breaking Change text statt content stehen dann nur im README und im CHANGELOG (und in der GitHub-Release-Notiz aus 42-06).

### K.1 description EN (wörtlich wie heute)

```
What MCP Connector does:

- Claude, ChatGPT, n8n or your own agent work in Nextcloud as the signed-in user (OAuth sign-in); a per-account switch pauses access, one click can disconnect an assistant
- Areas: files (Office and PDF as Markdown), folders, calendar, tasks, notes, Deck, contacts, Tables, Talk, mail (read only), Profile Fields (optional), Forms (optional) and one search across all of it
- No delete, tasks included; no share; no move except one task when the admin enables changing tasks; nothing in the background, no telemetry
- Files and folders with the collaborative tag kein-ki stay invisible to every assistant
- Creating works out of the box; changing existing text files and tasks is off by default, the admin enables it
- New in 0.10.0: create new contacts, an existing contact is never overwritten, changed or deleted; read forms and their responses, responses only with the right to see the results in Forms; create new forms that start unshared and without a public link; Forms is off by default, the admin enables it
- Requirements: Nextcloud 32 to 35 with AppAPI, runs as an External App

Together with [Findling](https://apps.nextcloud.com/apps/findling), search hits include the contents of your documents, scans included, with exactly the rights of the asking user.

Documentation: [README on GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.md)

### Enterprise

Built-in audit log, off by default; group policies are next.
```

### K.2 description DE (wörtlich wie heute)

```
Was der MCP Connector kann:

- Claude, ChatGPT, n8n oder eigene Agenten arbeiten in Nextcloud als der angemeldete Nutzer (OAuth-Anmeldung); ein Schalter je Konto pausiert den Zugriff, ein Klick kann einen Assistenten trennen
- Bereiche: Dateien (Office und PDF als Markdown), Ordner, Kalender, Aufgaben, Notizen, Deck, Kontakte, Tables, Talk, Mail (nur lesen), Profile Fields (optional), Forms (optional) und eine Suche über alles
- Kein Löschen, auch nicht von Aufgaben; kein Teilen; kein Verschieben, außer einer einzelnen Aufgabe, wenn der Admin das Ändern von Aufgaben freischaltet; nichts im Hintergrund, keine Telemetrie
- Dateien und Ordner mit dem kollaborativen Tag kein-ki bleiben für jeden Assistenten unsichtbar
- Anlegen geht ab Werk; das Ändern bestehender Textdateien und Aufgaben ist ab Werk aus, der Admin schaltet es frei
- Neu in 0.10.0: neue Kontakte anlegen, ein bestehender Kontakt wird nie überschrieben, geändert oder gelöscht; Formulare und ihre Antworten lesen, Antworten nur mit dem Recht, die Ergebnisse in Forms zu sehen; neue Formulare anlegen, die ungeteilt und ohne öffentlichen Link starten; Forms ist ab Werk aus, der Admin schaltet es frei
- Voraussetzungen: Nextcloud 32 bis 35 mit AppAPI, läuft als External App

Zusammen mit [Findling](https://apps.nextcloud.com/apps/findling) enthalten Suchtreffer die Inhalte Ihrer Dokumente, auch aus Scans, mit genau den Rechten des fragenden Nutzers.

Dokumentation: [README auf GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.de.md)

### Enterprise

Audit-Log eingebaut und ab Werk aus; als Nächstes kommen Gruppen-Policies.
```

### K.3 description FR (wörtlich wie heute)

```
Ce que sait faire le MCP Connector :

- Claude, ChatGPT, n8n ou vos propres agents travaillent dans Nextcloud comme l'utilisateur connecté (connexion OAuth) ; un interrupteur par compte suspend l'accès, un clic peut déconnecter un assistant
- Domaines : fichiers (Office et PDF en Markdown), dossiers, calendrier, tâches, notes, Deck, contacts, Tables, Talk, mail (lecture seule), Profile Fields (facultatif), Forms (facultatif) et une recherche sur tout
- Pas de suppression, tâches comprises ; pas de partage ; pas de déplacement, sauf celui d'une seule tâche quand l'administrateur active la modification des tâches ; rien en arrière-plan, pas de télémétrie
- Les fichiers et dossiers portant l'étiquette collaborative kein-ki restent invisibles pour tout assistant
- La création fonctionne dès l'installation ; la modification des fichiers texte et des tâches existants est désactivée par défaut, l'administrateur l'active
- Nouveau en 0.10.0 : créer de nouveaux contacts, un contact existant n'est jamais écrasé, modifié ni supprimé ; lire les formulaires et leurs réponses, les réponses seulement avec le droit d'en voir les résultats dans Forms ; créer de nouveaux formulaires qui démarrent sans partage ni lien public ; Forms est désactivé par défaut, l'administrateur l'active
- Prérequis : Nextcloud 32 à 35 avec AppAPI, fonctionne comme External App

Avec [Findling](https://apps.nextcloud.com/apps/findling), les résultats de recherche incluent le contenu de vos documents, numérisations comprises, avec exactement les droits de l'utilisateur qui demande.

Documentation : [README sur GitHub](https://github.com/street1983nk/nextcloud-mcp-connector/blob/main/README.fr.md)

### Enterprise

Le journal d'audit est intégré et désactivé par défaut ; ensuite viendront les politiques de groupe.
```

### K.4 summary

Wie N.4, unverändert.

## 4. Belege (gegen den Code gelesen, main 9477cc5c)

Neue Zeile, Fakt 1 (Ersetzen per Anhang hinter eigenem Schalter):
- Beleg: src/mcp_connector/config.py:744 (files_update_attachment_enabled; :755-756 ohne files_update immer False, "works only together with changing text files"; :758-760 leer oder ungesetzt heißt aus, "off by default")
- Beleg: src/mcp_connector/config.py:721 (files_update_enabled, der Schalter für das Ändern von Textdateien, ab Werk aus)
- Beleg: src/mcp_connector/tools/attachment_type.py:243-246 (SUPPORTED: docx, xlsx, pptx, OpenDocument odt/ods/odp/odg, PDF, PNG, JPEG, GIF, WebP, UTF-8 text; genau die Liste der Zeile)
- Beleg: src/mcp_connector/tools/attachment_type.py:3-8 und :254 (der erwartete Typ kommt aus der bestehenden Datei, "of the same type")
- Beleg: src/mcp_connector/server/__init__.py:74-77 (Instructions nennen das Ersetzen nur, wenn der Anhang-Schalter an ist)
- Beleg: src/mcp_connector/exapp/config_values.py:141 und :159 (Admin-Feld files_update_attachment setzt NC_MCP_FILES_UPDATE_ATTACHMENT)

Neue Zeile, Fakt 2 (Admin-Liste exakter Hosts):
- Beleg: src/mcp_connector/config.py:852-861 (attachment_hosts, ab Werk leer, abgelehnter Wert lässt die Liste leer)
- Beleg: src/mcp_connector/config.py:778 und :817 (MAX_ATTACHMENT_HOSTS 20, parse_attachment_hosts: nur exakte ASCII-Hostnamen, keine Wildcard, keine IP)
- Beleg: src/mcp_connector/tools/files.py:1035-1037 (trusted_host: eingebaute Azure-Konten, Admin-Liste, oaiusercontent.com)
- Beleg: src/mcp_connector/exapp/config_values.py:142 und :160 (Admin-Feld attachment_hosts setzt NC_MCP_ATTACHMENT_HOSTS)
- "exact" ist wörtlich gemeint: die Liste kennt keine Wildcard (config.py Regel "no wildcard, scheme, port, path, user or percent sign").

Neue Zeile, Fakt 3 (Breaking text statt content):
- Beleg: src/mcp_connector/tools/files.py:464 (read, Werkzeug files_read: Schlüssel "text")
- Beleg: src/mcp_connector/tools/files.py:556 (read_as_markdown, Werkzeug files_read_as_markdown: Schlüssel "text")
- Beleg: src/mcp_connector/tools/notes.py:208 (read, Werkzeug notes_read: Schlüssel "text")
- "reading a file or a note" deckt genau diese drei Werkzeuge; files_download bleibt unverändert (CHANGELOG Unreleased, Changed), es liefert keinen Text, sondern Bytes in Stücken. Die Eingabe content von files_update, files_upload und notes_create bleibt; die Zeile spricht nur vom Lesen.

Umbenannte Zeile "Contacts and Forms": Inhalt Wort für Wort aus der vom Owner am 2026-12-10 freigegebenen Zeile (raw/39-freigaben.txt), Belege in raw/39-04-store-entwurf.md; der Code dahinter ist seit 0.10.0 für Kontakte und Forms unverändert in den Aussagen (test_write_promise_truth und test_exapp_env_setup grün, Abschnitt 5).

Bestehende Aussagen, die mit 0.10.1 wahr bleiben müssen:
- "No delete ... no share; no move except one task": das Ersetzen schreibt mit passendem ETag auf denselben Pfad, es löscht und verschiebt nichts (Instructions: "Files are never deleted, moved, renamed or unconditionally overwritten", server/__init__.py:72); tests/contract/test_write_promise_truth.py hält die Lösch- und Verschiebegrenze je Sprache (grün auf beiden Varianten).
- "changing existing text files and tasks is off by default": files_update ab Werk aus (config.py:721), der Anhang-Schalter hängt daran (config.py:755-756).
- "Nextcloud 32 to 35": appinfo/info.xml:173 min-version 32, max-version 35, unverändert.
- Werkzeugzahl und Bytes werden im Store-Text nicht genannt.

## 5. Prüfungen am Entwurf

Probelauf auf einer Kopie (git archive von main 9477cc5c im Scratchpad p42, info.xml der Kopie durch Variante N ersetzt, CRLF erhalten, 0 einzelne LF; das Repo-info.xml nur gelesen):

- Erzeugung: jede alte Zeile genau einmal gefunden (ALT en/de/fr treffer=1), Skript raw/42-05-store_draft.py.txt.
- Variante K (Kopie unverändert) mit test_exapp_env_setup, test_write_promise_truth, test_store_texts_frozen, test_docs_exclusion_truth, test_config, test_exapp_admin_settings, test_tasks_spike, test_docs_tasks_truth, test_docs_admin_form_truth: 763 passed, exit=0.
- Variante N, dieselben Dateien: 762 passed, 1 failed, und zwar nur test_store_texts_are_unchanged_since_the_frozen_commit (der Pin, erwartet rot bis zur Erneuerung nach Freigabe; zugleich Beleg, dass die Kopie ihr eigenes info.xml liest). Damit grün auf N: Beschreibungsgates (kein Backtick, keine Tabelle, kein Bild, keine Linie, kein HTML, mindestens zwei Absätze je Sprache, summary unter 128, verbotenes Vokabular "archiv", kein RAG, FAQ- und Enterprise-Marker, Behauptungsprüfung D-v1.5-02), store_delete_problems und store_move_problems je Sprache (die neue Zeile spricht nicht vom Verschieben; "deleted"/"gelöscht"/"supprimé" der Kontakt-Zeile stand schon in 0.10.0).
- Gesamtlauf tests/unit und tests/contract auf der Kopie mit Variante N: siehe PROBE-Zeile in raw/42-05-budget.txt.
- Zeichenzahl: summary EN 124, DE 126, FR 126 (unverändert); description EN 1486 auf 1909 (+423), DE 1635 auf 2093 (+458), FR 1802 auf 2304 (+502). Neue Zeile EN 417, DE 452, FR 501 Zeichen.
- Dash-Prüfung (Positivkontrolle erkannt) auf Entwurfsskript-Ausgabe, info-N.xml und dieser Datei: 0 Treffer.
- UMLAUT neue bzw. umbenannte DE-Zeilen (2) geprueft=5 fehler=0 ("neue" zweimal, "Ergebnisse", "desselben", "Schlüssel": echt; Positivkontrolle "Strasse Muellers" findet beide).
- FRANZ neue bzw. umbenannte FR-Zeilen (2) geprueft=8 fehler=0 (vor jedem ":" und ";" ein normales Leerzeichen wie im übrigen info.xml, das kein geschütztes Leerzeichen trägt; Apostroph gerade, 0 typografische; Positivkontrolle "a: b" wird gemeldet).
- Schließwort vor "#": 0 Treffer. Keine Emojis.
- appinfo/info.xml im Repo unverändert (git diff --quiet HEAD -- appinfo/info.xml, exit 0).

## 6. Was nach der Freigabe passiert (Task 3)

- variante=K: nichts an info.xml und Pin, Zeile "STORE-TEXT unveraendert pin=ec397832" in raw/42-05-budget.txt, Freigabe-Commit.
- variante=N (oder Änderung): die freigegebenen Zeilen byte-genau mit CRLF in appinfo/info.xml (Kommentare und CDATA bleiben). Gegenprobe: test_store_texts_frozen.py muss gegen das geänderte info.xml rot sein (PIN alt_gegen_neu exit=1). Dann Hash mit _store_texts neu, FROZEN_AT = "release 0.10.1", EXPECTED_COUNT bleibt 6, Docstring um den Satz "release 0.10.1 renewed it with the owner's decision of <datum> (...)" ergänzt. Gates aus 42-RULES C grün, Commit "docs(42-05): store texts for 0.10.1 as approved by the owner".

## 7. Antwortform

`freigabe variante=N` (empfohlen), `freigabe variante=K` (Store-Text unverändert), `aendern: ...` (Wortlaut nennen) oder `nicht-freigegeben`.

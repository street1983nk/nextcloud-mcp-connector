[English](README.md) | **Deutsch** | [Français](README.fr.md)

> Die englische README (README.md) ist die maßgebliche Fassung; diese Übersetzung wird nachgezogen.

# MCP Connector für Nextcloud

[![CI](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/ci.yml/badge.svg)](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/ci.yml)
[![Security scans](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/security.yml/badge.svg)](https://github.com/street1983nk/nextcloud-mcp-connector/actions/workflows/security.yml)
[![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/street1983nk/nextcloud-mcp-connector/badge)](https://scorecard.dev/viewer/?uri=github.com/street1983nk/nextcloud-mcp-connector)
[![OpenSSF Best Practices](https://www.bestpractices.dev/projects/15326/badge)](https://www.bestpractices.dev/projects/15326)
[![Nextcloud App Store](https://img.shields.io/badge/App_Store-mcp__connector-0082c9)](https://apps.nextcloud.com/apps/mcp_connector)
[![Lizenz](https://img.shields.io/badge/Lizenz-AGPL--3.0--or--later-blue)](LICENSE)

Ein kuratierter MCP Server, der Ihr Nextcloud (Dateien und Ordner, Kalender, Aufgaben, Notizen,
Deck, Kontakte, Tables, Talk und Mail) mit KI-Assistenten wie Claude, Cursor, ChatGPT oder Ihren eigenen
Agenten verbindet. Als Nextcloud-ExApp installiert, ist er zugleich sein eigener
OAuth-2.1-Autorisierungsserver.

**Findling + Nextcloud MCP Connector = die Retrieval-Schicht für Ihr eigenes RAG.**
[Findling](https://apps.nextcloud.com/apps/findling) macht den Inhalt Ihrer Dokumente
durchsuchbar, Scans eingeschlossen. Der Connector reicht diese Treffer an jeden MCP-Client
weiter, mit genau den Rechten des fragenden Nutzers; gemessen in
[tests/integration/test_content_hit_fidelity.py](tests/integration/test_content_hit_fidelity.py).
Das Modell bringen Sie mit, und kein Inhalt verlässt Ihren Server.

## Was er kann

- 28 Tools über zehn App-Familien: Dateien, Kalender, Aufgaben (Tasks), Notizen, Deck,
  Kontakte, Tables, Talk, Mail und die cloud-weite Suche; 34, wenn der Admin die optionalen
  Schreib-Tools einschaltet (`files_update`, `files_move`, `tasks_complete`, `tasks_update`,
  `tasks_move`, `notes_update`)
- OAuth 2.1 nach der MCP-Autorisierungsspezifikation: dynamische Client-Registrierung,
  PKCE S256, zielgebundene Token, Refresh-Rotation mit Wiederverwendungserkennung und
  sofortigem Entzug. Claude.ai und ChatGPT bekommen eine URL und sehen nie ein Passwort
  oder App-Passwort
- Jede Anfrage läuft mit den Rechten des angemeldeten Nutzers, die Nextcloud-Berechtigungen
  gelten unverändert, und der Assistent sieht nie mehr als Sie
- Verwaltung je Nutzer: Jedes Konto pausiert oder aktiviert seinen eigenen Zugang und trennt
  einen einzelnen Assistenten, auf der Verbindungsseite unter Einstellungen, Sicherheit,
  MCP Connector
- `prepare_context` bündelt eine Suche, die kommende Woche an Terminen, die wartenden
  Talk-Gespräche und die Zahl ungelesener Mails in einem Aufruf, jede Quelle mit eigenem
  Zeitbudget
- Ein bewusst kleiner Tool-Satz, damit dieser Server neben Ihre anderen MCP Server passt,
  selbst in Clients mit harter Tool-Obergrenze
- Kein Cron, keine Indexierung, keine Telemetrie, keine Kopie Ihrer Daten, und keine
  Zugangsdaten werden je protokolliert

## Was dieser Server nicht kann

- Kein Löschen: kein Tool löscht Dateien, Termine, Aufgaben, Notizen, Karten oder Kontakte;
  das Löschen einer Aufgabe wird bewusst nicht angeboten
- Kein bedingungsloses Überschreiben: `files_upload` lehnt einen vorhandenen Pfad ab.
  Aktiviert der Admin `NC_MCP_FILES_UPDATE`, ersetzt `files_update` eine bestehende
  UTF-8-Textdatei (als `content`) nur dann, wenn ihr ETag dem zuvor gelesenen Wert entspricht;
  geänderte oder gelöschte Dateien werden abgelehnt. Der Versionsverlauf hängt vom
  Speicher-Backend von Nextcloud ab. Ein zweiter Schalter, `NC_MCP_FILES_UPDATE_ATTACHMENT`
  (ab Werk aus und nur zusammen mit `NC_MCP_FILES_UPDATE` wirksam), erlaubt `files_update`
  zusätzlich, eine Datei wie Word, Excel oder PDF durch einen ChatGPT-Anhang zu ersetzen. Der
  Anhang muss vom selben Typ wie die bestehende Datei sein, gleich welchen Typ er angibt: Eine
  Office- oder OpenDocument-Datei wird geöffnet und ihre Struktur geprüft (Verzeichnis der
  ZIP-Datei innerhalb von Grenzen und ohne zwei Einträge gleichen Namens,
  `[Content_Types].xml` oder `manifest.xml`, erstes Element des Hauptteils, der Hauptteil
  entpackt höchstens 64 MiB groß), ein PDF oder Bild nur an den ersten Bytes verglichen, und
  die älteren Dateien doc, xls und ppt lassen sich nicht ersetzen. Das ETag wird unmittelbar
  vor dem Schreiben erneut geprüft. `files_upload` legt außerdem eine neue Datei aus einem
  ChatGPT-Anhang an (dann nur `path` und `file`, der Typ kommt aus dem Anhang). Beide Tools
  laden einen Anhang nur über https von `*.oaiusercontent.com` und von drei genau benannten
  Azure-Blob-Konten von OpenAI (`oaisdmntprdenmarkeast`, `oaisdmntpreastus2` und
  `oaisdmntpreastus3` unter `blob.core.windows.net`). Weitere exakte Hostnamen trägt ein
  Admin im Feld "Extra hosts for ChatGPT attachments" unter Administrationseinstellungen,
  Sicherheit, MCP Connector ein oder setzt sie in `NC_MCP_ATTACHMENT_HOSTS`; beides ist ab
  Werk leer. Die Regeln: [docs/client-setup.md](docs/client-setup.md#host-allow-list)
  (englisch).
- Bestehende Aufgaben bleiben unverändert, solange der Admin den Schalter
  "Bestehende Aufgaben ändern erlauben" (in der Oberfläche englisch "Allow changing existing
  tasks", `NC_MCP_TASKS_UPDATE`) nicht einschaltet; ab Werk ist er aus.
  Ist der Schalter an, können Assistenten jeweils eine Aufgabe ändern, und zwar nur mit dem
  ETag, das `tasks_read` geliefert hat: `tasks_complete` hakt sie ab (zuerst ihre
  Unteraufgaben) oder öffnet sie wieder, `tasks_update` ändert Titel, Beschreibung,
  Fälligkeit, Startdatum, Priorität, Tags oder Elternaufgabe, und `tasks_move` verschiebt sie
  samt ihren Unteraufgaben in eine andere eigene oder mit Schreibrecht geteilte Aufgabenliste.
  Wiederkehrende Aufgaben und Deck-Boards werden abgelehnt. Auf einer laufenden Installation
  ändert der Admin den Schalter mit
  `occ app_api:app:config:set mcp_connector tasks_update --value on --update-only`, siehe
  [docs/exapp-install.md](docs/exapp-install.md#write-switches). Eine Änderung des Schalters
  wirkt, nachdem die App aus- und wieder eingeschaltet wurde.
- Bestehende Notizen bleiben unverändert, solange der Admin `NC_MCP_NOTES_UPDATE` (in der
  Oberfläche englisch "Allow editing existing notes", ab Werk aus) nicht einschaltet. Ist der
  Schalter an, ersetzt `notes_update` jeweils den ganzen Text einer Notiz, und zwar nur mit dem
  ETag, das `notes_read` geliefert hat; eine seither geänderte Notiz wird abgelehnt. Titel,
  Kategorie und Ort bleiben unverändert
- Kein Verschieben und kein Umbenennen von Dateien, Ordnern oder anderen Objekten, mit zwei
  Ausnahmen, die ab Werk aus sind: `tasks_move` für eine einzelne Aufgabe bei eingeschaltetem
  `NC_MCP_TASKS_UPDATE` und `files_move` für eine einzelne Datei bei eingeschaltetem
  `NC_MCP_FILES_MOVE` (in der Oberfläche englisch "Allow moving existing files"), nur mit dem
  zuvor gelesenen ETag, nur in einen vorhandenen Ordner, unter demselben Namen und nie über
  eine vorhandene Datei. Keine Änderung von Freigaben oder Berechtigungen; Binärdateien
  werden über die private Chunk-Montage von Nextcloud hochgeladen und lehnen ein vorhandenes
  Ziel trotzdem ab
- Mail ist strikt lesend: kein Senden, kein Entwurf, kein Verschieben, kein Markieren, kein
  Löschen, kein Anhang-Download
- Formulare bleiben, wo ihr Besitzer sie hingelegt hat: die Forms-Tools teilen oder
  exportieren kein Formular, ändern oder löschen kein bestehendes Formular, keine
  bestehenden Fragen und keine bestehenden Antworten (ein Anlegen schreibt über die eine
  PATCH-Stelle der Codebasis in das gerade angelegte Formular und seine Fragen), und ein
  angelegtes Formular startet ungeteilt: sein
  Besitzer prüft und veröffentlicht es in der Forms-App
  (`NC_MCP_FORMS`, ab Werk aus)
- Kein Admin-Zugriff: Der Server handelt als ein Nutzer und erbt genau dessen Rechte
- Keine Volltextsuche in Dateiinhalten, solange keine Such-App wie Findling installiert ist

Das ist eine Design-Einschränkung und kein Versprechen guten Verhaltens: Ein Contract-Test
liest die Module, erlaubt genau die benannten Ausnahmen (`files_update`, `files_move`,
`notes_update` und die drei Aufgaben-Tools, jeweils nur mit ETag, das MOVE der privaten
Chunk-Montage und je ein MOVE in `move_todo` und `move_file`) und wird bei jedem anderen zerstörenden Aufruf rot,
[tests/contract/test_no_destructive_calls.py](tests/contract/test_no_destructive_calls.py).

## Tools

**read** heißt, das Tool liest nur, **create-only** heißt, es kann neue Objekte anlegen, aber
bestehende nie ändern oder entfernen, **conditional-update** heißt, es ersetzt oder verschiebt
ein bestehendes Objekt nur, solange dessen ETag noch passt, und **modify** heißt, es ändert eine bestehende
Aufgabe, nur mit dem ETag aus `tasks_read` und nur, wenn der Admin es einschaltet. Die Tabelle
wird nicht von Hand gepflegt: Ein
Contract-Test liest die laufende Registry und wird rot, sobald ein Name oder eine Stufe
abweicht.

| Tool | Permission | Was es tut |
|------|------------|------------|
| `files_search` | read | Dateien und Ordner nach Namen über WebDAV search; Inhalte sind nicht indexiert |
| `files_list` | read | Die direkten Kinder eines Ordners, mit Größe und Änderungszeit |
| `files_read` | read | Der Inhalt einer Datei |
| `files_download` | read | Eine beliebig große Datei in begrenzten eingebetteten Ressourcenblöcken |
| `files_read_as_markdown` | read | Eine DOCX-, XLSX-, PPTX- oder PDF-Datei, in Markdown umgewandelt, in Abschnitten |
| `files_upload` | create-only | Eine neue Textdatei, ein Binär-Upload beliebiger Größe in Base64-Blöcken oder eine neue Datei aus einem ChatGPT-Anhang; ein vorhandener Pfad wird abgelehnt, nie überschrieben |
| `files_create_folder` | create-only | Ein neuer Ordner, auf Wunsch samt fehlender Elternordner (höchstens 10 je Aufruf); ein vorhandener Ordner antwortet mit created false, nichts wird überschrieben |
| `files_update` | conditional-update | Ersetzt eine bestehende UTF-8-Textdatei nur mit ihrem zuvor gelesenen ETag, mit `NC_MCP_FILES_UPDATE_ATTACHMENT` auch eine Datei bekannten Typs durch einen ChatGPT-Anhang; nur verfügbar, wenn der Admin `NC_MCP_FILES_UPDATE` aktiviert |
| `files_move` | conditional-update | Verschiebt eine Datei unter demselben Namen in einen anderen vorhandenen Ordner, nur mit ihrem zuvor gelesenen ETag; eine geänderte Datei oder ein dort schon vergebener Name wird abgelehnt, nie überschrieben; nur verfügbar, wenn der Admin `NC_MCP_FILES_MOVE` aktiviert |
| `calendar_list_events` | read | Termine in einem expliziten Zeitraum, mit expliziter Zeitzone |
| `calendar_create_event` | create-only | Ein neuer Termin; bestehende Termine werden nie geändert |
| `tasks_search` | read | Standardmäßig offene Aufgaben, aus eigenen und geteilten Aufgabenlisten; 25 je Seite |
| `tasks_read` | read | Eine Aufgabe mit ihrer Beschreibung (gekürzt) und ihren direkten Unteraufgaben |
| `tasks_create` | create-only | Eine neue Aufgabe; ohne `list` nur, wenn es genau eine eigene Liste gibt und niemand sonst sie sieht, nie in eine Liste, die andere sehen, außer sie wird genannt |
| `tasks_complete` | modify | Hakt eine Aufgabe ab oder öffnet sie wieder, nur mit dem ETag aus `tasks_read`; beim Abhaken werden die Unteraufgaben zuerst mit abgehakt, wiederkehrende Aufgaben werden abgelehnt; nur verfügbar, wenn der Admin `NC_MCP_TASKS_UPDATE` aktiviert |
| `tasks_update` | modify | Ändert oder entfernt die genannten Felder einer Aufgabe (Titel, Beschreibung, Fälligkeit, Start, Priorität, Tags, Elternaufgabe), nur mit dem ETag aus `tasks_read`; alle anderen Zeilen der Aufgabe bleiben, wie sie sind, wiederkehrende Aufgaben werden abgelehnt; nur verfügbar, wenn der Admin `NC_MCP_TASKS_UPDATE` aktiviert |
| `tasks_move` | modify | Verschiebt eine Aufgabe samt Unteraufgaben in eine genannte Liste mit Schreibrecht, nur mit dem ETag aus `tasks_read`; die Unteraufgaben wandern zuerst, ein belegter Name oder eine belegte UID in der Zielliste wird nie überschrieben, Deck-Boards sind nie ein Ziel, wiederkehrende Aufgaben werden abgelehnt; nur verfügbar, wenn der Admin `NC_MCP_TASKS_UPDATE` aktiviert |
| `notes_search` | read | Notizen nach Titel und Inhalt, über den Notes-Suchprovider von Nextcloud |
| `notes_read` | read | Eine Notiz |
| `notes_create` | create-only | Eine neue Notiz; bestehende Notizen werden nie geändert |
| `notes_update` | conditional-update | Ersetzt den ganzen Text einer bestehenden Notiz, nur mit dem ETag aus `notes_read`; Titel, Kategorie und Ort bleiben unverändert; nur verfügbar, wenn der Admin `NC_MCP_NOTES_UPDATE` aktiviert |
| `deck_browse` | read | Deck-Boards, Stapel und Karten |
| `deck_create_card` | create-only | Eine neue Karte in einem Stapel; bestehende Karten werden nie geändert |
| `tables_browse` | read | Tables: die Tabellen, die Spalten einer Tabelle oder ihre Zeilen |
| `tables_create_row` | create-only | Eine Zeile über Spaltentitel; bestehende Zeilen werden nie geändert |
| `talk_browse` | read | Talk-Gespräche und der Verlauf eines davon; Lesen hinterlässt keine Spur |
| `talk_send` | create-only | Eine Nachricht in ein Gespräch; nie bearbeitet oder gelöscht, instanzweit abschaltbar |
| `mail_browse` | read | Mail-Konten, ihre Postfächer und Nachrichtenköpfe; strikt lesend |
| `contacts_search` | read | Kontakte in den Adressbüchern |
| `contacts_create` | create-only | Ein neuer Kontakt; bestehende Kontakte werden nie geändert |
| `profile_fields_browse` | read | Felder der App Profile Fields: eigene Werte, für Administratoren Definitionen, Werte eines Kontos und eine exakte Suche; nur verfügbar, wenn der Admin `NC_MCP_PROFILE_FIELDS_READ` aktiviert |
| `forms_browse` | read | Die Formulare dieses Kontos (die eigenen und die geteilten), ein Formular mit seinen Fragen und Optionen oder ein Fenster seiner Antworten, die Antworten unter ihrer Frage gruppiert; Antworten lesen erfordert das Recht, die Ergebnisse des Formulars zu sehen; nur verfügbar, wenn der Admin `NC_MCP_FORMS` aktiviert |
| `forms_create` | create-only | Ein neues Formular mit seinen Fragen (1 bis 50, in den acht Fragetypen der Forms-App); das Formular startet ungeteilt: sein Besitzer prüft und veröffentlicht es in der Forms-App; nur verfügbar, wenn der Admin `NC_MCP_FORMS` aktiviert |
| `unified_search` | read | Die Unified Search von Nextcloud über alle Provider, rechtegeprüft |
| `prepare_context` | read | Dateien, Notizen, Karten, die nächste Terminwoche, wartende Talk-Gespräche und ungelesene Mails in einem Aufruf |
| `search` | read | OpenAI-kompatibler Sucheinstieg, delegiert an die Unified Search |
| `fetch` | read | OpenAI-kompatibler Abruf, löst eine ID zu Datei, Notiz, Karte, Termin, Mail, Talk-Nachricht, Tabelle oder Aufgabe auf |

Wie die Ordner- und Aufgaben-Tools auf echtem Nextcloud 32 und 35 geantwortet haben und was
ungemessen blieb, zum Beispiel ein neuer Ordner auf nur lesbarem externem Speicher:
[docs/folder-evidence.md](docs/folder-evidence.md) und
[docs/tasks-evidence.md](docs/tasks-evidence.md).

`search` und `fetch` gibt es, weil das ChatGPT-Connector-Profil genau diese zwei Namen und
Schemata verlangt. Sie sind dünne Hüllen um die Tools darüber, keine zweite Implementierung.

Eine Antwort von `unified_search`, mit beiden ehrlichen Fällen darin: ein Treffer, dessen ID
die lesenden Tools auflösen, und ein Provider, dessen Einträge eine URL bleiben statt einer
erfundenen ID. Ein Provider, der ausfällt oder hängt, wird unter `degraded` genannt, damit
eine Teilantwort sichtbar eine Teilantwort ist. Notes, Deck, Tables, Talk und Mail sind
optionale Apps; die Tool-Liste bleibt überall dieselbe, und eine fehlende App wird in einem
Satz beantwortet, nie mit einem leeren Ergebnis.

```json
{"query":"budget","count":2,"results":[{"id":"file:4711","title":"Budget 2026.md","url":"https://cloud.example.org/index.php/f/4711","provider":"files","kind":"file"},{"id":"url:https://cloud.example.org/index.php/call/abc123","title":"Khaled","url":"https://cloud.example.org/index.php/call/abc123","provider":"talk-conversations","kind":"url","resolvable":false}]}
```

### Optionale Profile-Fields-Integration

- `profile_fields_browse`: ein Tool nur zum Lesen für die Nextcloud-App Profile Fields, ab
  Werk aus (Opt-in). 28 Tools im Standard, 29 mit eingeschaltetem Schalter.
- Voraussetzung: Die App Profile Fields ist installiert und aktiviert.
- Schalter: "Allow reading Profile Fields" (`NC_MCP_PROFILE_FIELDS_READ`), wird beim Start
  gelesen. Ein fehlender, ausgeschalteter oder unbekannter Wert lässt das Tool aus.
  - Aus dem App Store installiert: Haken unter Administrationseinstellungen, Sicherheit, MCP
    Connector, setzen oder `occ app_api:app:config:set mcp_connector profile_fields_read --value on`
    ausführen (mit `--update-only`, sobald der Schlüssel existiert). Eine Änderung wirkt,
    nachdem die App einmal deaktiviert und wieder aktiviert wurde.
  - Jeder andere Modus: `NC_MCP_PROFILE_FIELDS_READ=on` in der Umgebung des Servers setzen
    und ihn neu starten.
- Ebenen: `me` liefert die Felder, die das verbundene Konto von sich selbst sehen darf;
  `definitions`, `values` (ausgewählte Schlüssel genau einer UID) und `search` (exakter
  Vergleich, seitenweise) nutzen Routen, die die App Administratoren vorbehält.
- Ausschließlich authentifizierte OCS-GET-Anfragen mit den Berechtigungen des verbundenen
  Kontos. Kein Anlegen, Ändern oder Löschen, keine Änderung der Sichtbarkeit eines Felds.
- Der Schalter steuert nur dieses Tool und ist keine Zugriffskontrolle. Die App registriert
  einen eigenen Suchprovider (`profile_fields.directory`), und `unified_search`, `search`
  und `prepare_context` fragen ihn mit und ohne Schalter. Die Suche folgt den Berechtigungen
  der App: Ein Administrator findet jeden Wert, auch private; jedes andere Konto findet nur
  Werte, die die App ihm zeigt (Sichtbarkeit `users` oder `public`), und nie einen privaten.
  Um Profilwerte aus der Suche herauszuhalten, dienen die Sichtbarkeitseinstellungen der App.
- `profile_fields` ist kein Bundle-Name: `NC_MCP_DISABLED_TOOLS` schaltet dieses Tool nicht,
  und der Name dort stoppt den Server beim Start wie jeder unbekannte Name.
- In der CI auf Nextcloud 34 gegen das Store-Release der App (4.0.0) gemessen,
  [tests/integration/test_profile_fields_live.py](tests/integration/test_profile_fields_live.py).
  Auf Nextcloud 35 nicht gemessen: Der App Store führt für 35 nur einen Nightly der App.

### Optionale Forms-Integration

- `forms_browse` und `forms_create`: ein lesendes und ein nur anlegendes Tool für die
  Nextcloud-App Forms, ab Werk aus (Opt-in). 28 Tools im Standard, 30 mit eingeschaltetem
  Schalter.
- Voraussetzung: Die App Forms ist installiert und aktiviert.
- Schalter: "Allow reading and creating forms" (`NC_MCP_FORMS`), wird beim Start gelesen.
  Ein fehlender, ausgeschalteter oder unbekannter Wert lässt die Tools aus.
  - Aus dem App Store installiert: Haken unter Administrationseinstellungen, Sicherheit, MCP
    Connector, setzen oder `occ app_api:app:config:set mcp_connector forms --value on`
    ausführen (mit `--update-only`, sobald der Schlüssel existiert). Eine Änderung wirkt,
    nachdem die App einmal deaktiviert und wieder aktiviert wurde.
  - Jeder andere Modus: `NC_MCP_FORMS=on` in der Umgebung des Servers setzen und ihn neu
    starten.
- Was sie tun: `forms_browse` listet die Formulare dieses Kontos (die eigenen und die
  geteilten, jüngste Änderung zuerst), liest ein Formular mit seinen Fragen und Optionen oder
  blättert durch die Antworten eines Formulars; Antworten lesen erfordert das Recht, die
  Ergebnisse des Formulars zu sehen. `forms_create` legt ein Formular mit 1 bis 50 Fragen in
  den acht Fragetypen der App an und antwortet mit dem Bearbeitungslink des Formulars.
- Was sie nicht tun: kein Teilen, kein Export, kein Veröffentlichen und kein Bearbeiten
  oder Löschen eines bestehenden Formulars, bestehender Fragen oder bestehender Antworten;
  ein Anlegen schreibt über die eine PATCH-Stelle der Codebasis in das gerade angelegte
  Formular und seine Fragen. Ein angelegtes
  Formular startet ungeteilt: sein Besitzer prüft und veröffentlicht es in der Forms-App.
  Ein Timeout von `forms_create` heißt nicht, dass nichts angelegt wurde: `forms_browse`
  listet, was da ist, bevor der Aufruf wiederholt wird.
- Antworten sind personenbezogene Daten der Menschen, die das Formular ausgefüllt haben. Wer
  sie sehen darf, entscheidet Forms mit den Berechtigungen des verbundenen Kontos; der
  Connector fügt keine eigene Regel hinzu ([docs/privacy.md](docs/privacy.md)).
- Das Audit-Log hält von einem `forms_browse`-Aufruf die Parameternamen `form_id`,
  `submissions`, `limit` und `offset` fest und von einem `forms_create`-Aufruf keinen
  Parameter: alles, was das Anlegen entgegennimmt, ist Inhalt.
- `forms` ist kein Bundle-Name: `NC_MCP_DISABLED_TOOLS` schaltet diese Tools nicht, und der
  Name dort stoppt den Server beim Start wie jeder unbekannte Name.
- Auf Nextcloud 34 mit Forms 5.4.5 gemessen; die CI beweist beide Tools live über die
  Toolschicht,
  [tests/integration/test_forms_live.py](tests/integration/test_forms_live.py).

## Tool-Bundles abschalten

- Variable: `NC_MCP_DISABLED_TOOLS`, Bundle-Namen durch Komma getrennt, wird beim Start gelesen.
- Wo sie gesetzt wird: als Deploy-Umgebungsvariable der ExApp, entweder in den Deploy-Optionen
  des Installations- und Update-Dialogs oder auf der Kommandozeile:
  `occ app_api:app:register mcp_connector --env "NC_MCP_DISABLED_TOOLS=mail,calendar"`
  (bei einer bestehenden Installation vorher abmelden; die Verbindungen der Nutzer bleiben
  erhalten, der Container wird neu erstellt). Das Startprotokoll nennt die abgeschalteten
  Bundles.
- Standard: nicht gesetzt, jedes Bundle ist an.
- Beispiel: `export NC_MCP_DISABLED_TOOLS=mail,calendar`, nützlich, wenn ein zweiter MCP Server
  schon Mail und Kalender anbietet und ein kleineres Modell die beiden verwechselt.
- Bundles und ihre Tools:
  - `calendar`: `calendar_list_events`, `calendar_create_event`
  - `chatgpt`: `search`, `fetch`
  - `contacts`: `contacts_search`, `contacts_create`
  - `context`: `prepare_context`
  - `deck`: `deck_browse`, `deck_create_card`
  - `files`: `files_search`, `files_list`, `files_read`, `files_download`,
    `files_read_as_markdown`, `files_upload`, `files_create_folder` sowie `files_update`
    und `files_move` (nur wenn aktiviert)
  - `mail`: `mail_browse`
  - `notes`: `notes_search`, `notes_read`, `notes_create` und `notes_update` (nur wenn aktiviert)
  - `search`: `unified_search`
  - `tables`: `tables_browse`, `tables_create_row`
  - `talk`: `talk_browse`, `talk_send`
  - `tasks`: `tasks_search`, `tasks_read`, `tasks_create` sowie `tasks_complete`,
    `tasks_update`, `tasks_move` (nur wenn aktiviert)
- Ein unbekannter Name oder alle Namen auf einmal stoppen den Server beim Start mit einer
  Meldung, die die gültigen Namen auflistet.
- Keine Zugriffskontrolle: `search`, `fetch` und `prepare_context` erreichen weiterhin die
  Inhalte eines abgeschalteten Bundles. Um Inhalte vom Assistenten fernzuhalten, dienen die
  Nextcloud-Berechtigungen, das Tag `kein-ki` oder `NC_MCP_FILES_ROOT`.
- ChatGPT-Konnektoren erwarten das Bundle `chatgpt` (`search`, `fetch`).
- Die ExApp deklariert die Variable und protokolliert beim Start, welche Bundles abgeschaltet
  sind.

## Ordner ausnehmen: das Tag kein-ki

Ein Ordner oder eine Datei mit dem kollaborativen Tag `kein-ki` ist für den Assistenten unsichtbar, samt allem darunter.
Prüfen mit `php occ mcp_connector:exclusion:check --admin=<uid>`.
Wichtigste Grenze: Ein Tag oberhalb der Wurzel einer Freigabe schützt den geteilten Ordner beim Empfänger nicht, also den Ordner taggen, den man teilt.
Einrichtung, alle Grenzen und ihre Befunde: [docs/exclusion.de.md](docs/exclusion.de.md).

## Architektur

Ein Container, eine App: der Connector ist eine Nextcloud-ExApp auf Basis von
FastAPI und dem offiziellen MCP-SDK, Streamable HTTP und stdio aus demselben
Server, und er ist sein eigener OAuth-2.1-Authorization-Server mit Brücke in
die Nextcloud-Anmeldung. Jeder Tool-Aufruf ist ein HTTP-Request gegen
Nextclouds eigene APIs (WebDAV, CalDAV, CardDAV, OCS und App-REST-APIs) als
der angemeldete Nutzer; die Rechte gelten unverändert, nichts wird indexiert
oder kopiert.

## Sicherheit

Dieser Server hält **private Daten**, er nimmt **nicht vertrauenswürdige Inhalte** auf (eine
Mail oder eine Talk-Nachricht schreibt jemand anderes, und für eine Mail braucht dieser
Jemand nicht einmal ein Konto auf Ihrer Instanz), und er hat einen **Ausgangskanal**,
`talk_send`. Diese drei zusammen sind das, was Simon Willison die
[Lethal Trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/) nennt, und ein
Sprachmodell trennt Daten nicht zuverlässig von Anweisungen. Deshalb sitzt `talk_send` hinter
dem Administrationsschalter `NC_MCP_TALK_SEND`, der den Ausgangskanal für die ganze Instanz
schließt, während das Lesen unberührt bleibt, und Mail bringt Reichweite mit, bewusst ohne
eigenen Ausgang. Beides macht Prompt Injection nicht unmöglich. Die lange Fassung, mit jeder
Gegenmaßnahme und dem ehrlichen Rest, steht in [docs/privacy.md](docs/privacy.md). Jede
Grenze dieses Servers auf einer Seite, in der Reihenfolge für den Betrieb auf vertraulichen
Daten: [docs/hardening.de.md](docs/hardening.de.md). Die systematische Fassung, Assets,
Angreifer und jede Bedrohung mit dem Test, der die Gegenmaßnahme hält:
[docs/threat-model.md](docs/threat-model.md) (englisch). Die
Schalter liegen unter Einstellungen, Administration, Sicherheit:

![Admin-Einstellungen des MCP Connectors](docs/screenshots/admin-settings-0.10.1.png)

## Installation

Im Nextcloud App Store gelistet als
[MCP Connector](https://apps.nextcloud.com/apps/mcp_connector) und als ExApp installiert:
AppAPI aktivieren, einen Deploy-Daemon registrieren, dann die App ausrollen und aktivieren.
Nextcloud 32 bis 35. Auf 34.0.3 erledigt das die Apps-Verwaltung für Sie, auf älteren
Versionen ist occ der verlässliche Weg. Der Durchlauf mit den genauen Befehlen und den
Fallstricken, die wirklich vorkommen: [docs/exapp-install.md](docs/exapp-install.md).

Seit 0.2.0 läuft der Server auch ohne AppAPI. `nc-mcp-oauth` bedient denselben Endpunkt,
denselben Autorisierungsserver und denselben Zustimmungsbildschirm für eine Nextcloud, die
er über HTTPS erreicht. Weil dort kein AppAPI-Kopffeld das Konto hinter dem Browser nennt,
wird die Zustimmung zusätzlich über die OIDC-Anmeldung bestätigt, der Nextcloud ohnehin
vertraut. Einrichtung, Geheimnisse und Betrieb: [docs/standalone-oauth.md](docs/standalone-oauth.md).

[![MCP Connector im Nextcloud App Store](docs/screenshots/app-store.png)](https://apps.nextcloud.com/apps/mcp_connector)

## Clients

Claude.ai und ChatGPT verbinden sich über OAuth mit einer URL. Claude Desktop, Claude Code,
Cursor und andere lokale Clients starten denselben Server über stdio, mit einem
Nextcloud-App-Passwort:

```bash
uv tool install nextcloud-mcp-connector

export NC_MCP_URL=https://cloud.example.com
export NC_MCP_USER=alice
export NC_MCP_APP_PASSWORD=xxxxx-xxxxx-xxxxx-xxxxx-xxxxx
# Optional: nur dieses Nextcloud-Verzeichnis für die Datei-Tools freigeben
export NC_MCP_FILES_ROOT=/Documents/AI

nc-mcp
```

Derselbe Server spricht Streamable HTTP für entfernte Clients, unter `POST /mcp`, wobei
`NC_MCP_ALLOWED_HOSTS` in der Praxis Pflicht ist. Einrichtung Schritt für Schritt, jede
Umgebungsvariable und die drei Fehler, die wirklich vorkommen:
[docs/client-setup.md](docs/client-setup.md). OAuth für die Administration:
[docs/oauth-setup.md](docs/oauth-setup.md). Automatisierungsplattformen sind auch Clients,
mit einer OAuth-Verbindung je Person: [docs/n8n-setup.md](docs/n8n-setup.md).

Ist `NC_MCP_FILES_ROOT` gesetzt, wird dieses Verzeichnis für die Datei-Tools zu `/`. So wird
zum Beispiel `/scan.pdf` unter `/Documents/AI` aufgelöst, und kein Datei-Tool erreicht die
übergeordneten Ordner.

![Verbindungsseite mit zwei verbundenen Assistenten](docs/screenshots/connections-page-v2.png)

## Datenschutz

Jeder Aufruf geht an Ihr Nextcloud und kommt zurück: Nichts läuft im Hintergrund, kein
Ergebnis wird zwischengespeichert, kein Index gehalten. In den HTTP-Modi reisen die
Zugangsdaten pro Anfrage und werden nie gespeichert. Fragen, die Nutzer stellen:
[docs/faq.md](docs/faq.md).

## Enterprise

Das Audit-Log gehört zu dieser App und nicht zu einem Add-on. Eingeschaltet hält es jeden
Tool-Aufruf fest: das Konto, für das er lief, das Tool, die Zeit, die aufrufende App
und das Ergebnis, nie einen Parameterwert und nie einen Teil eines Ergebnisses. Es ist ab
Werk aus, die Administration schaltet es in den Admin-Einstellungen dieser App ein, und
gelesen wird es mit `occ mcp_connector:audit:read`. Jeder Eintrag ist mit dem vorigen
hash-verkettet, und `occ mcp_connector:audit:verify` prüft die Ketten und nennt die erste
Stelle, an der eine gebrochen ist.

Die Anmeldung über den Identitätsanbieter, den Ihre Organisation ohnehin betreibt, gibt es
seit 0.2.0, im Betrieb ohne AppAPI: die Zustimmung wird über die OIDC-Anmeldung bestätigt,
der Nextcloud über `user_oidc` bereits vertraut. Ein Dienst der Organisation kann außerdem im
Namen eines Nutzers handeln, mit einem Token, das er bei diesem Anbieter eingetauscht hat;
Einrichtung, die gemessenen Grenzen dieses Wegs und was daran noch offen ist, stehen in
[docs/token-exchange.md](docs/token-exchange.md). Auf diesem Weg weiterhin geplant sind
Gruppen-Policies.

Angebot anfordern: admin@infranode.dev

## Entwicklung

```bash
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

`uv run pytest` startet nichts und braucht nichts. `uv run pytest -m matrix` startet den
HTTP-Server als Subprozess, `uv run pytest -m integration` braucht das lokale Test-Nextcloud
aus `compose.test.yml`.

App-ID, Paketnamen und Repository-Name sind eingefroren, siehe
[docs/app-id-freeze.md](docs/app-id-freeze.md).

## Lizenz

AGPL-3.0-or-later, siehe [LICENSE](LICENSE). Spenden: [PayPal](https://www.paypal.com/paypalme/KhaledCherifDev)
und [Stripe](https://buy.stripe.com/3cI14n2ke6AbdTPfG22VG00).

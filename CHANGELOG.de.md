<!--
  - SPDX-FileCopyrightText: 2026 street1983nk
  - SPDX-License-Identifier: AGPL-3.0-or-later
-->

# Changelog

Alle wesentlichen Änderungen an dieser App stehen hier. Das Format folgt
[Keep a Changelog](https://keepachangelog.com/de/1.1.0/), und das Projekt hält
sich an [Semantic Versioning](https://semver.org/lang/de/spec/v2.0.0.html).
Deutsche Fassung ab 0.7.2; ältere Einträge stehen in [CHANGELOG.md](CHANGELOG.md).

## [Unreleased]

### Hinzugefügt

- `files_move` verschiebt eine Datei unter demselben Namen in einen anderen, schon vorhandenen
  Ordner, nur mit dem ETag aus einem früheren Lesen. Eine seitdem geänderte Datei, ein im
  Zielordner schon vergebener Name und ein fehlender Ordner werden abgelehnt, und eine
  vorhandene Datei wird nie überschrieben (Issue 52).
- Der Schalter "Allow moving existing files" (`NC_MCP_FILES_MOVE`) ist ab Werk aus und
  unabhängig von `NC_MCP_FILES_UPDATE`. Eine Änderung wirkt, nachdem die App aus- und wieder
  eingeschaltet wurde. Ist er an, liefern `files_download` und `files_read_as_markdown` mit
  dem ersten Teil auch das ETag der Datei, damit sich auch ein PDF oder eine Office-Datei
  verschieben lässt.

### Behoben

- Ein falsches oder widerrufenes App-Passwort wird wieder benannt. Die Tools fragen zuerst nach
  dem Tag `kein-ki`, und eine dort abgelehnte Anmeldung galt als "die Tag-Prüfung konnte nicht
  beantwortet werden": `files_search` und `files_list` gaben eine leere Liste zurück, andere
  Tools rieten, es in einer Minute erneut zu versuchen. Jedes Tool mit dieser Prüfung antwortet
  jetzt, dass Nextcloud das App-Passwort abgelehnt hat, und nennt den Weg zu einem neuen.

- `files_read_as_markdown` liest eine Arbeitsmappe, in der eine Zahlenzelle keine Zahl enthält,
  zum Beispiel `NaN` oder `#N/A`. Die Zelle zeigt den Text, den sie enthält. Bisher machte
  eine solche Zelle die ganze Arbeitsmappe unlesbar.

## [0.10.2] - 2026-12-31

### Sicherheit

- Das Tag `kein-ki` gilt jetzt auch dann für eine getaggte Datei, einen Ordner oder eine Notiz,
  wenn Pfad oder Notiz-Id in einer anderen Schreibweise ankommen. Bisher konnte ein Assistent
  auf diesem Weg getaggte Inhalte lesen und in einem getaggten Ordner neue Dateien und Notizen
  anlegen oder, wo der Admin das Ändern von Dateien freigeschaltet hat, eine getaggte Datei
  ändern, immer nur mit den Rechten des angemeldeten Nutzers. Betroffen sind die Versionen 0.4.0
  bis 0.10.1. Wer das Tag nutzt, sollte aktualisieren.
- Auf externem Speicher wie SMB oder NTFS gehören dazu die Groß- und Kleinschreibung und die
  Kurznamen, die Windows und Samba langen Namen geben. Gemessen an 0.10.1.
- Treffer der Unified Search, der Notizsuche sowie aus Talk, Tables und Forms tragen nur eine
  Datei-Id. Jetzt werden auch ihre Pfade geprüft, sobald eine getaggte Datei auf externem
  Speicher, in einer Freigabe oder in einem Gruppenordner liegt oder ein Ordner getaggt ist.
- `notes_create` prüft das Tag und `NC_MCP_FILES_ROOT` jetzt gegen den Ordner, in dem Notes die
  Notiz tatsächlich ablegt. Bisher zählte die Kategorie so, wie der Assistent sie schrieb.

### Geändert

- Das Tag sperrt jetzt auch einen Ordner ohne Tag mit, dessen Name sich nur in der Groß- und
  Kleinschreibung von einem getaggten unterscheidet, auf jedem Speicher.
- Mitgesperrt werden auch Namen in der Kurzform, etwa `foto~2.jpg`, in jedem Ordner, der einen
  getaggten Eintrag enthält oder zu ihm führt, das Hauptverzeichnis eingeschlossen. Siehe
  "Externer Speicher und Namen in anderer Schreibweise" in `docs/exclusion.de.md`, dort stehen
  auch die verbleibenden Grenzen.
- Die Pfadprüfung solcher Treffer kostet eine weitere Anfrage an Nextcloud je 50 Datei-Ids.

### Entfernt

- Die Spendenlinks im App Store und in den drei READMEs.

## [0.10.1] - 2026-12-17

### Hinzugefügt

- `files_update` kann eine bestehende Datei bekannten Typs (docx, xlsx, pptx, OpenDocument,
  PDF, PNG, JPEG, GIF, WebP, UTF-8-Text) durch einen ChatGPT-Anhang (`file`) ersetzen, unter
  derselben ETag-Bedingung wie bei Text (`content`). ETag und Ausschluss-Tag werden vor dem
  Herunterladen des Anhangs und noch einmal unmittelbar vor dem Schreiben geprüft.
- Der Schalter "Allow replacing existing files with an attachment"
  (`NC_MCP_FILES_UPDATE_ATTACHMENT`) ist ab Werk aus und wirkt nur zusammen mit
  `NC_MCP_FILES_UPDATE`, sodass ein Admin Textänderungen erlauben kann, ohne binäres Ersetzen
  zu erlauben. Er steht unter Administrationseinstellungen, Sicherheit, MCP Connector und ist
  als Umgebungsvariable deklariert. Eine Änderung wirkt, nachdem Sie diese App einmal aus- und
  wieder eingeschaltet haben. Ist er aus, ist `files_update` in der Tool-Liste das aus 0.9.0.
- Der Anhang wird gegen den Typ der bestehenden Datei geprüft, nicht gegen den Typ, den er
  angibt. Eine docx-, xlsx-, pptx- oder OpenDocument-Datei wird geöffnet und ihre Struktur
  geprüft. Die ZIP-Datei darf höchstens 10.000 Einträge und ein zentrales Verzeichnis von
  höchstens 16 MiB haben, gezählt am Verzeichnis selbst, bevor sie geöffnet wird, und keine
  ZIP64-Einträge. Zwei Einträge dürfen nicht denselben Namen tragen, auch nicht bei anderer
  Groß- und Kleinschreibung. Eine Office-Datei braucht eine `[Content_Types].xml`, die ihren
  Hauptteil (`word/document.xml`, `xl/workbook.xml`, `ppt/presentation.xml`) als Dokument,
  Arbeitsmappe oder Präsentation ausweist (eine Vorlage oder ein Makro-Typ ist ein anderer
  Typ), per Override oder, wenn keiner da ist, per Default ihrer Endung, ohne zweiten Eintrag
  dafür, und das erste Element dieses Hauptteils, gesucht in seinen ersten 64 KiB, muss das
  Wurzelelement dieses Typs sein; der Teil wird nicht ganz geparst. Eine OpenDocument-Datei
  braucht `mimetype` physisch als erstes Element, unkomprimiert, ohne Extra-Feld und mit genau
  diesem Typ, eine `META-INF/manifest.xml`, deren Wurzelelement `manifest` ist und deren
  Wurzeleintrag denselben Typ nennt, und eine `content.xml` oder `styles.xml`. Der Hauptteil,
  bei OpenDocument `content.xml`, wird aus seinen eigenen Bytes vollständig entpackt, gleich
  welche Größe die ZIP-Datei angibt: Er muss unkomprimiert oder mit Deflate gespeichert sein,
  entpackt höchstens 64 MiB groß sein, komprimiert nicht länger als die Grenze von zlib für
  diese Größe und die Größe und Prüfsumme haben, die die ZIP-Datei angibt. Er wird in Blöcken
  von 1 MiB entpackt. Die ZIP-Datei muss von ihrem ersten bis zu ihrem letzten Byte das sein,
  was ihr zentrales Verzeichnis beschreibt (Einträge lückenlos ab Byte 0, das Verzeichnis und
  der Endsatz schließen die Datei ab); jeder lokale Header muss zu seinem Eintrag passen
  (Name, Methode, Flags, CRC, Größen und Datendeskriptor); und Mitgliedsnamen müssen sich nur
  auf eine Weise lesen lassen (kein NUL-Byte, kein Unicode-Pfad-Feld). `[Content_Types].xml`
  und `manifest.xml` werden bis 4 MiB gelesen. Das XML wird mit
  einem Parser gelesen, der jede DTD und jede Entitätsdeklaration ablehnt. Ein PDF oder ein
  Bild wird nur an den ersten Bytes verglichen (`%PDF-`, PNG, JPEG, GIF, WebP) und nicht als
  Ganzes analysiert; ein abgeschnittenes passiert also. Eine Textdatei muss UTF-8 ohne
  NUL-Byte sein und darf nicht wie ein Binärformat beginnen. Die älteren Dateien doc, xls und
  ppt teilen eine Signatur und lassen sich an den ersten Bytes nicht unterscheiden; sie lassen
  sich daher nicht ersetzen. Eine bestehende Datei eines Typs ohne bekannte Signatur wird vor
  dem Herunterladen mit der Liste der ersetzbaren Typen abgelehnt.
- Bei eingeschaltetem Schalter liefert `files_download` das ETag der Datei im ersten
  Abschnitt, damit eine Binärdatei einen Anhaltspunkt für `files_update` hat. Spätere
  Abschnitte tragen es nicht; bei ausgeschaltetem Schalter bleibt die Antwort von
  `files_download` unverändert.
- Administratoren können weitere exakte Hosts nennen, von denen ChatGPT-Anhänge
  heruntergeladen werden dürfen, im Feld "Extra hosts for ChatGPT attachments"
  (Administrationseinstellungen, Sicherheit, MCP Connector; Konfigurationsschlüssel
  `attachment_hosts`) oder in der Umgebungsvariable `NC_MCP_ATTACHMENT_HOSTS` (Issues 88 und
  89). Beides ist ab Werk leer. Einträge werden durch Kommas getrennt, höchstens 20; jeder
  ist ein ASCII-Hostname mit mindestens zwei Labels, ohne Wildcard, Schema, Port, Pfad,
  Nutzer oder Prozentzeichen, und nie eine IP-Adresse in irgendeiner Schreibweise, auch nicht
  in Hex-, Oktal- oder Kurzform wie `127.0x1`. Ein Eintrag mit einem Zeichen außerhalb von
  ASCII wird vor der Kleinschreibung abgelehnt, damit ein Zeichen wie das Kelvinzeichen nicht
  zu einem ASCII-Buchstaben wird. Das Lesen endet beim 21. verschiedenen Eintrag, bevor ein
  Label geprüft wird, so kostet ein langer Wert lineare Zeit. Ein ungültiger Eintrag verwirft
  den ganzen Wert, sodass keinem zusätzlichen Host vertraut wird; das Protokoll nennt die
  Regel, nie den Wert. Eine Änderung im Formular wirkt, nachdem die App aus- und wieder
  eingeschaltet wurde.

### Geändert

- Inkompatible Änderung: `files_read`, `files_read_as_markdown` und `notes_read` liefern den
  gelesenen Text jetzt unter `text` statt `content`, dem Schlüssel, den `fetch` schon nutzt
  (Issue 59). Ein Client, der `content` aus diesen drei Antworten liest, muss auf `text`
  umstellen. `files_download` bleibt unverändert, ebenso die Eingabe `content` von
  `files_update`, `files_upload` und `notes_create`.
- Die Server-Instructions sagen direkt nach ihrem ersten Satz, dass der Assistent mit dieser
  Nextcloud nur über diese Tools arbeitet, dem Nutzer sagt, was fehlt, und aufhört, wenn eine
  Anfrage etwas braucht, das die Tools nicht bieten, und die Weboberfläche von Nextcloud nur
  dann im Browser öffnet, wenn der Nutzer ausdrücklich darum bittet, weil das Öffnen einer
  Datei dort sie verändern kann (Issue 84). Der Satz endet in jeder Kombination der Schalter
  innerhalb der ersten 512 Zeichen, und die Tool-Liste bleibt unverändert.
- Fehler- und Folgehinweise fordern den Assistenten nicht mehr auf, Nextcloud, eine ihrer
  Apps oder einen Browser zu öffnen. Sie richten sich stattdessen an den Nutzer, zum Beispiel
  "Ask the user to check the file in Nextcloud", und behalten ihre Diagnose wörtlich; ein
  Contract-Test hält das fest.
- Die Beschreibungen von `files_upload` und `files_update` nennen den Anhang-Modus:
  `files_upload` mit einem ChatGPT-Anhang nimmt nur `path` und `file`, und der Typ kommt aus
  dem Anhang; `files_update` mit einem Anhang (bei eingeschaltetem
  `NC_MCP_FILES_UPDATE_ATTACHMENT`) nimmt nur `path`, `etag` und `file`.

### Behoben

- `files_update` nimmt kein veraltetes ETag aus derselben Sekunde mehr an. Nextcloud
  behält das ETag einer Datei, wenn ein zweiter Schreibvorgang in derselben Sekunde landet,
  auch bei anderer Größe; das Update lehnt deshalb auf dem Text- und dem Anhang-Weg ab,
  solange die letzte Änderung der Datei in der laufenden Sekunde des Servers liegt, mit dem
  üblichen Konfliktsatz; die Datei neu lesen und eine Sekunde später erneut schreiben. Ein
  Update, das erst in einer späteren Sekunde ankommt, mit einem ETag aus derselben Sekunde
  wie ein anderer Schreibvorgang, geht weiter durch (docs/threat-model.md).
- ChatGPT-Anhänge aus zwei weiteren Azure-Blob-Konten von OpenAI werden angenommen,
  `oaisdmntpreastus2.blob.core.windows.net` (Issue 88) und
  `oaisdmntpreastus3.blob.core.windows.net` (Issue 89); bisher wurde ein Anhang von dort
  abgelehnt. Sie sind genau benannt, neben `oaisdmntprdenmarkeast.blob.core.windows.net` und
  `*.oaiusercontent.com`; für andere Konten unter `blob.core.windows.net`, die jeder anlegen
  kann, gibt es weiterhin keine Regel.
- Scheitert das Herunterladen eines ChatGPT-Anhangs auf dem Weg zu seiner Quelle (TLS, die
  Verbindung oder eine Quelle, die nicht rechtzeitig antwortet), melden `files_upload` und
  `files_update` jetzt, dass der Anhang nicht heruntergeladen werden konnte, und lassen den
  Assistenten den Nutzer bitten, die Datei erneut anzuhängen, statt zu melden, Nextcloud sei
  nicht erreichbar. Die Meldung nennt weder den Host noch den Link des Anhangs.
- Die Beschreibung des Felds "Public address of this connector" im Admin-Formular läuft unter
  480 px nicht mehr aus dem Inhaltsbereich: Sie nennt die Beispieladresse in zwei Teilen, die
  umbrechen, die Adresse der Nextcloud und den App-Pfad `/exapps/mcp_connector`. Gemessen auf
  Nextcloud 34 bei 320, 360 und 480 px.
- Mit einem statischen Bearer-Token (`NC_MCP_STATIC_BEARER`) löst der Server beim Start keine
  `MCPDeprecationWarning` zu `validate_token_resource` mehr aus. Die Einstellung ist jetzt
  ausdrücklich ausgeschaltet, was dem bisherigen Verhalten entspricht, damit das statische
  Token weiter funktioniert, wenn das MCP-SDK den Standard in 3.0 ändert.

## [0.10.0] - 2026-12-11

### Hinzugefügt

- `contacts_create` (Bundle `contacts`): legt einen neuen Kontakt mit vollem Namen,
  Mail-Adressen, Telefonnummern und Organisation an. Es schreibt eine neue Karte mit neuer
  UID und lehnt es ab, eine bestehende zu ersetzen. Ohne `addressbook` schreibt es in das
  eigene Adressbuch `contacts` des Kontos, sonst in dessen einziges eigenes Adressbuch, wenn
  es niemand sonst sieht; in ein geteiltes Adressbuch nur, wenn es genannt wird, in ein
  generiertes nie. 28 Tools im Standard. Danke an Excauboi für den Wunsch in #62.
- `forms_browse` und `forms_create`: zwei optionale Tools für die Nextcloud-App Forms, ab
  Werk aus hinter einem Schalter. `forms_browse` listet die Formulare des verbundenen Kontos,
  liest ein Formular mit seinen Fragen und Optionen oder blättert durch die Antworten eines
  Formulars; Antworten lesen erfordert das Recht, die Ergebnisse des Formulars zu sehen.
  `forms_create` legt ein Formular mit 1 bis 50 Fragen in den acht Fragetypen der App an und
  antwortet mit dem Bearbeitungslink des Formulars. 28 Tools im Standard, 30 mit
  eingeschaltetem Schalter. Danke an Excauboi für den Wunsch in #61 und den
  Pull Request #65.
- Der Schalter "Allow reading and creating forms" (`NC_MCP_FORMS`) steht unter
  Administrationseinstellungen, Sicherheit, MCP Connector und ist als Umgebungsvariable
  deklariert, damit eine Installation aus dem App Store die beiden Tools einschalten kann.
  Eine Änderung wirkt, nachdem die App einmal deaktiviert und wieder aktiviert wurde.
- Die beiden Tools teilen, exportieren oder veröffentlichen kein Formular und ändern oder
  löschen kein bestehendes Formular, keine bestehenden Fragen und keine bestehenden
  Antworten; `forms_create` schreibt über die eine PATCH-Stelle der Codebasis in das
  gerade angelegte Formular und seine Fragen. Ein angelegtes Formular startet ungeteilt;
  sein Besitzer prüft und
  veröffentlicht es in der Forms-App. Ein Timeout von `forms_create` heißt nicht, dass
  nichts angelegt wurde: `forms_browse` listet, was da ist, bevor der Aufruf wiederholt
  wird.
- Antworten sind personenbezogene Daten der Menschen, die das Formular ausgefüllt haben. Wer
  sie sehen darf, entscheidet Forms mit den Berechtigungen des verbundenen Kontos. Das
  Audit-Log hält von einem `forms_browse`-Aufruf die Parameternamen `form_id`, `submissions`,
  `limit` und `offset` fest und von einem `forms_create`-Aufruf keinen Parameter (#61).
- Die CI installiert Forms aus dem App Store und beweist die beiden Tools live über die
  Toolschicht im Job `integration`: die acht Fragetypen in ihrer Reihenfolge, ein
  Dropdown mit 196 Optionen in einer Anfrage, arabischer Text mit Anführungszeichen, einem
  Komma und einem Zeilenumbruch unverändert im Roundtrip, und ein sauberer
  Berechtigungsfehler für ein Konto ohne das Recht, Ergebnisse zu sehen.
- Fehlt die App Forms, sagen es die beiden Tools und nennen den Schritt, der das behebt.
- Ein Serverfehler auf die erste Anfrage von `forms_create` (507 eingeschlossen) meldet, dass
  das Ergebnis unbekannt ist; `forms_browse` zeigt, ob das Formular existiert, bevor der
  Aufruf wiederholt wird (#61).
- `forms_create` setzt nur Titel und Beschreibung des Formulars sowie `isRequired` und
  `name` seiner Fragen und prüft, dass das neue Formular weder für alle Nutzer geöffnet noch
  ihnen angezeigt wird (#61).
- Steuerzeichen außer Zeilenumbruch und Tabulator werden abgelehnt; ein Fragename hat
  höchstens 1024 Zeichen (#61).
- Die Forms-Tools brauchen Forms mit API v3; eine Antwortzeile ohne ihre Frage wird als
  Fehler gemeldet (#61).

### Geändert

- Adressbücher, Kalender und Aufgabenlisten, die ein anderes Konto mit diesem geteilt hat,
  erscheinen ohne ihren Eigentümer und ohne dessen User-ID: in Antworten, Fehlern,
  Hinweisen, Kandidatenlisten und `degraded` von `contacts_search`, `contacts_create`,
  `calendar_list_events`, `calendar_create_event`, `fetch`, `search`, `unified_search` und
  `prepare_context`. Nextcloud hängt den Anzeigenamen des Eigentümers an den Namen einer
  solchen Sammlung an und liefert ihn, gemessen auf Nextcloud 34 und 35, auch einzeln mit;
  gekürzt wird der Name nur, wenn er genau auf " (<dieser Anzeigename>)" endet. Sonst heißt
  ein Adressbuch "a shared address book" und ein Kalender "a shared calendar".
  Aufgabenlisten erscheinen seit 0.8.0 ohne Eigentümer und nutzen jetzt dieselbe Regel.
- Die ID eines Termins in einem geteilten Kalender trägt einen neutralen Schlüssel (`s` und
  16 Hex-Zeichen) statt der URI des Kalenders, die die User-ID des Eigentümers enthält.
  `fetch` nimmt auch Termin-IDs der alten Form an. Der Parameter `calendar` von
  `calendar_list_events` und `calendar_create_event` nimmt den Schlüssel an, und wenn ein
  Kalender gewählt werden muss, steht ein geteilter als "<Name> (key <Schlüssel>)" in der
  Liste.
- Ein Suchtreffer, dessen Link einen geteilten Kalender oder eine geteilte Aufgabenliste
  nennt, im Klartext, prozentkodiert oder in einem base64-Segment, verlinkt stattdessen die
  Startseite der Kalender-App (eine Aufgabe wie bisher die Startseite der Aufgaben-App),
  jeder andere Link dieser Art die Startseite der Instanz. Solche Treffer verlieren ihre
  Unterzeile, die den Kalendernamen samt Eigentümer wiederholte; Aufgabentreffer bekommen
  ihre wie bisher ohne Eigentümer zurück.
- Die Beschreibung im App Store auf Englisch, Deutsch und Französisch hat eine Zeile
  "Neu in 0.10.0" zum Anlegen von Kontakten und zu den beiden Forms-Tools und nennt
  Forms als optional unter den Bereichen.

## [0.9.2] - 2026-12-06

### Behoben

- Die OAuth-Anmeldung bleibt nicht mehr bei "Sign in to continue" stehen. Nachdem Nextcloud
  meldete, das Fenster könne geschlossen werden, kam die Verbindung bisher nur zustande,
  wenn der Nutzer den Knopf "Check now" fand; die Übergabeseite hatte keine Aktualisierung
  und die Warteseite fragte nur in einem Zweig nach. Der Anmeldelink steht jetzt auf der
  Warteseite, diese fragt bei jedem Aufruf nach, und dieselbe Falle ist aus allen drei
  Abläufen verschwunden: Zustimmung einer App, Einrichtung im Browser und eigenständiger
  Token-Tausch. Ein Seitenaufruf ist weiterhin genau eine Anfrage an Nextcloud, und ein
  liegengelassenes Fenster fragt nach der ersten Minute langsamer nach (#66).

### Geändert

- Aktualisierte Abhängigkeiten des gesperrten Satzes und der CI-Actions (#63, #64).

## [0.9.1] - 2026-11-26

### Behoben

- Bei LDAP/AD-Konten, deren Login-Name von der Nextcloud-User-ID abweicht, funktionieren
  Dateien, Suche, Versionen, Uploads, Kalender, Aufgaben, Kontakte und der kein-ki-Ausschluss
  über OAuth wieder; vorher antwortete jede Anfrage mit 404. Der Connector meldet sich mit dem
  Login-Namen an und spricht das Konto über seine User-ID an. Bei Anmeldung per E-Mail-Adresse
  findet die Dateisuche wieder Dateien (#60).

## [0.9.0] - 2026-11-20

### Hinzugefügt

- `profile_fields_browse`: ein optionales Tool nur zum Lesen für die Nextcloud-App Profile
  Fields, ab Werk aus. 27 Tools im Standard, 28 mit eingeschaltetem Schalter. Danke an
  Vitor Mattos (@vitormattos) für #49.
- Der Schalter "Allow reading Profile Fields" (`NC_MCP_PROFILE_FIELDS_READ`) steht unter
  Administrationseinstellungen, Sicherheit, MCP Connector und ist als Umgebungsvariable
  deklariert, damit eine Installation aus dem App Store das Tool einschalten kann. Eine
  Änderung wirkt, nachdem die App einmal deaktiviert und wieder aktiviert wurde.
- Ebenen: `me` für die eigenen sichtbaren Felder; `definitions`, `values` und `search`
  nutzen Routen, die die App Administratoren vorbehält. Nur OCS-GET-Anfragen mit den
  Berechtigungen des verbundenen Kontos; nichts wird angelegt, geändert oder gelöscht.
  Die UID `.` oder `..` wird abgelehnt, bevor eine Anfrage gesendet wird.
- Der Schalter steuert nur dieses Tool. Die Suche (`unified_search`, `search`,
  `prepare_context`) erreicht den Suchprovider der App mit und ohne Schalter und folgt den
  Berechtigungen der App: Ein Administrator findet private Werte, jedes andere Konto nur
  Werte, die die App ihm zeigt.
- Die CI installiert Profile Fields aus dem App Store und beweist das Tool live über einen
  echten MCP-Client im Job `integration`: 27 Tools ohne Schalter, 28 mit Schalter, kein
  fremder Wert für ein Konto ohne Administratorrechte.
- Fehlt die App Profile Fields, ist sie deaktiviert oder für keine Gruppe des Kontos
  aktiviert, meldet das Tool das und sagt, wie sich das beheben lässt.
- Gemessen auf Nextcloud 34 mit Profile Fields 4.0.0. Auf Nextcloud 35 gibt es Profile
  Fields nur als Nightly; dort meldet das Tool, dass die App fehlt.

### Geändert

- Tool-Beschreibungen und Fehlerhinweise nennen Vorbedingungen und Fehler statt
  Zusicherungen, damit eine Freigabeprüfung wie die in ChatGPT Business sie nicht als
  Versuch liest, die Risikoeinstufung zu senken (Issue #53, gemeldet von Excauboi). Das
  Verhalten ist unverändert, die Zusagen stehen weiter in README und Dokumentation.
- Die Beschreibung im App Store ist jetzt kurz und verweist für die Details auf das README
  der jeweiligen Sprache.

## [0.8.0] - 2026-11-14

### Hinzugefügt

- `files_create_folder` im Bundle `files`: legt einen Ordner an, mit `parents=true` auch
  die fehlenden Elternordner, höchstens 10 neue Ordner je Aufruf; ein vorhandener Ordner
  antwortet mit `created` false.
- Die Antwort nennt den Pfad, `created` und die Datei-ID (`file:<n>`), mit `parents=true`
  auch die Liste der tatsächlich angelegten Ordner. Ein Abbruch mittendrin nennt, was
  schon angelegt wurde, und lässt es stehen.
- Es gilt jede Grenze von `files_upload`: der Ausschluss `kein-ki` (abgewiesen wie bei
  einem fehlenden Elternordner; solange die Prüfung nicht beantwortet werden kann, wird
  nichts geschrieben), die Sandbox `NC_MCP_FILES_ROOT` (die Wurzel wird nie angelegt) und
  keine eigene Rechteprüfung (Nextcloud entscheidet; ein fehlendes Recht bekommt eine
  eigene Meldung).
- Ein Netzfehler mitten in einer Ordnerkette nennt die schon angelegten Ordner und sagt,
  dass der Zustand des gerade bearbeiteten Ordners unbekannt ist.
- Ein Ordnername mit Leerraum am Anfang oder Ende wird abgelehnt, bevor etwas geschrieben
  wird.
- Ein Name wie `x.part` wird nicht als vorhandene Datei gemeldet.
- Auf Nextcloud 35 bekommt ein Name, den Nextcloud nicht annimmt, in einer Kette mit
  `parents=true` die Meldung eines abgelehnten Namens statt eines Serverfehlers.
- Gemessen auf Nextcloud 32 und 35 unter AppAPI-Impersonation, siehe
  `docs/folder-evidence.md`.
- Drei Werkzeuge im neuen Bundle `tasks`, der zehnten App-Familie, abschaltbar über
  `NC_MCP_DISABLED_TOOLS`: `tasks_search`, `tasks_read` und `tasks_create`.
- `tasks_search` durchsucht eigene und geteilte Aufgabenlisten, standardmäßig offene
  Aufgaben; `status` nimmt open, completed oder all; 25 Treffer je Seite.
- Eine geteilte Liste erscheint ohne Namen und ohne Kennung der Person, die sie geteilt hat.
- `tasks_read` liefert eine Aufgabe mit ihren direkten Unteraufgaben.
- `tasks_create` legt nur an: ohne `list` nur, wenn es genau eine eigene Liste gibt und
  niemand sonst sie sieht, nie in eine Liste, die andere sehen, außer sie wird genannt
  (eine mit dem Konto geteilte Liste oder eine eigene, die an andere geteilt oder per Link
  veröffentlicht ist), und nie in einen Deck-Kalender.
- Eine Fälligkeit ohne Uhrzeit bleibt auf genau diesem Tag.
- `fetch` liest `task:`-IDs, und ein Treffer des Nextcloud-Suchproviders `tasks` führt
  auf dieselbe ID; für eine Aufgabe aus einer geteilten Liste verlinkt `fetch` nur die
  Startseite der Tasks-App. Wie `tasks_read` kennzeichnet `fetch` eine gekürzte
  Beschreibung und eine Zeit ohne Zeitzone.
- Gemessen auf Nextcloud 32 und 35 unter AppAPI-Impersonation, siehe
  `docs/tasks-evidence.md`.
- Drei Werkzeuge, die bestehende Aufgaben ändern, hinter dem neuen Admin-Schalter
  `NC_MCP_TASKS_UPDATE` ("Allow changing existing tasks", Bestehende Aufgaben ändern
  erlauben), ab Werk aus:
  `tasks_complete` hakt eine Aufgabe ab oder öffnet sie wieder, `tasks_update` ändert ihre
  Felder, `tasks_move` verschiebt sie samt Unteraufgaben in eine andere Liste. Alle drei
  gehören zum Bundle `tasks`.
- `tasks_read` liefert das ETag der Aufgabe, und jedes der drei Werkzeuge arbeitet nur mit
  ihm; ein veraltetes ETag wird abgelehnt. Wiederkehrende Aufgaben werden abgelehnt.

### Geändert

- Die Server-Instruktion sagt zusätzlich "Tasks are never deleted." (Aufgaben werden
  nie gelöscht).
- Die Dokumentation sagt genau, was Bestehendes ändert: `files_update` und die drei
  Aufgaben-Werkzeuge, jedes nur hinter seinem Admin-Schalter; nichts löscht, auch keine
  Aufgabe, und außer `tasks_move` verschiebt nichts. Die Admin-Anleitung
  (`docs/exapp-install.md`) erklärt beide Schreibschalter und dass ein Schalter auf
  einer laufenden Installation mit `occ app_api:app:config:set ... --update-only`
  geändert wird; ohne diese Option lehnt occ es ab, einen schon gesetzten Wert zu
  ändern.
- Die Beschreibung im App Store auf Englisch, Deutsch und Französisch nennt Ordner,
  Aufgaben, die Löschgrenze und den Schalter zum Ändern von Aufgaben.

### Behoben

- `unified_search` und `search` zeigen bei einem Treffer des Nextcloud-Suchproviders
  `tasks` aus einer geteilten Aufgabenliste den Namen der Person, die sie geteilt hat,
  nicht mehr; wo er sich nicht sicher entfernen lässt, fehlt die Zeile.

## [0.7.3] - 2026-11-13

### Sicherheit

- opentelemetry-api von 1.45.1 auf 1.45.2 angehoben, das behebt CVE-2026-126360
  (GHSA-mf5v-w3w3-f6cg, niedrig): ein langsamer regulärer Ausdruck beim Lesen des
  Headers `traceparent` eingehender Anfragen, erreichbar über das MCP-SDK.
  pip-audit über den ausgelieferten Paketsatz ist wieder sauber.

## [0.7.2] - 2026-11-06

### Behoben

- Die zehn Variablen `NC_MCP_EXCHANGE_*` sind in `appinfo/info.xml` deklariert.
  Vorher ließ der Deploy-Daemon sie ohne ein Wort fallen, sodass eine Installation
  aus dem App Store den Token-Exchange-Pfad nicht scharf schalten konnte:
  `occ app_api:app:register --env` nahm sie an, und der Container sah sie nie (#42).
  Ein Test hält die Deklarationen jetzt gleich mit der Liste, aus der der Code sie
  liest.

[Unreleased]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.2...HEAD
[0.10.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.1...v0.10.2
[0.10.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.10.0...v0.10.1
[0.10.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.2...v0.10.0
[0.9.2]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.1...v0.9.2
[0.9.1]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.9.0...v0.9.1
[0.9.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/street1983nk/nextcloud-mcp-connector/compare/v0.7.3...v0.8.0

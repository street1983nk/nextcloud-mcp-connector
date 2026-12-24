[English](hardening.md) | Deutsch | [Français](hardening.fr.md)

# Den Connector auf vertraulichen Daten betreiben

Jede Grenze, die dieser Server bietet, auf einer Seite, in der Reihenfolge,
in der ein Administrator sie ziehen sollte. Jeder Abschnitt nennt den
Mechanismus, wogegen er schützt, und, wo es darauf ankommt, wogegen er
**nicht** schützt. Die ausführlichen Dokumente sind am Ende der Abschnitte
verlinkt.

## 1. Die Grenze, die zählt: die Nextcloud-Berechtigungen

Jede Anfrage läuft mit den Rechten des angemeldeten Nutzers gegen die eigenen
APIs von Nextcloud; der Assistent kann nie mehr sehen als die Person, die ihn
verbunden hat. Es gibt in diesem Server kein zweites Rechtemodell, das driften
könnte. Das ist die tragende Wand: alles Weitere verengt die Fläche, aber
nichts Weiteres ersetzt sie.

Praktische Folge: für eine Automation (n8n und Ähnliches) ein Konto
verbinden, das nur die Rechte des Auftrags trägt, kein persönliches Konto und
nie ein Admin-Konto.

## 2. Ausschließen, was der Assistent nie sehen darf: der kein-ki-Tag

Ein Ordner oder eine Datei mit dem kollaborativen Tag `kein-ki` verschwindet
für den Assistenten samt allem darunter, in jedem Werkzeug, jeder Suche und
jedem Kontextbündel.

- Die Einrichtung prüfen, bevor man ihr vertraut:
  `php occ mcp_connector:exclusion:check --admin=<uid>`
- Die wichtigste Grenze: ein Tag **oberhalb der Wurzel einer Freigabe**
  schützt den freigegebenen Ordner beim Empfänger nicht. Den Ordner taggen,
  der geteilt wird.
- Alle Grenzen, mit den Befunden dahinter: [exclusion.de.md](exclusion.de.md).

## 3. Die Dateifläche verengen: NC_MCP_FILES_ROOT

Mit `NC_MCP_FILES_ROOT=/Dokumente/KI` wird dieses Verzeichnis zur Wurzel der
Dateiwerkzeuge, und kein Dateiwerkzeug erreicht die Ordner darüber. Sinnvoll,
wenn der Assistent nur einen Arbeitsbereich braucht; alles andere ist über
die Dateiwerkzeuge dann gar nicht mehr erreichbar.

## 4. Den Ausgang schließen: NC_MCP_TALK_SEND

Dieser Server hält private Daten, nimmt fremde Inhalte entgegen und hat genau
einen Ausgang, `talk_send`. Diese drei zusammen sind die Lethal Trifecta, und
eine Zutat zu entfernen ist der stärkste verfügbare Zug: `talk_send`
instanzweit abschalten (Einstellungen, Verwaltung, Sicherheit) schließt den
Ausgang, das Lesen bleibt unberührt. Mail ist absichtlich nur lesbar und
bringt keinen eigenen Ausgang mit.

Wenn der Assistent nicht in Talk schreiben muss: abschalten, und diese ganze
Klasse von Datenabfluss endet an der Instanzgrenze.

## 5. Was das Abschalten von Bündeln NICHT tut

`NC_MCP_DISABLED_TOOLS` versteckt Werkzeuge, damit Clients mit kleinen
Modellen oder harten Werkzeuglimits weniger davon sehen. Es ist **keine
Zugriffskontrolle**: `search`, `fetch` und `prepare_context` erreichen die
Inhalte eines abgeschalteten Bündels weiterhin. Das gilt auch für das Bündel
`tasks`: ist `tasks` abgeschaltet, liest `fetch` weiterhin eine `task:`-ID,
und `search` findet Aufgaben weiterhin über den Suchprovider von Nextcloud.
Die Grenze sind und bleiben die Abschnitte 1, 2 und 3. Das steht auch im
README und wird hier bewusst wiederholt, weil es die verführerischste
Fehllesart der Konfiguration dieses Servers ist.

## 6. Prompt Injection: der ehrliche Rest

Eine Mail oder eine Talk-Nachricht schreibt jemand anderes, ein Dokument oder
eine Aufgabe in einer geteilten Liste womöglich auch, und ein Sprachmodell
trennt Daten nicht zuverlässig von Anweisungen. Eine vollständige Abwehr ist
nicht bekannt. Dieser Server begrenzt stattdessen den Schaden:

- kein Werkzeug löscht etwas, auch keine Aufgabe, und keines benennt um oder
  ändert Freigaben oder Rechte; verschoben wird nur mit `tasks_move`, und
  zwar eine einzelne Aufgabe samt ihren Unteraufgaben, und mit `files_move`,
  und zwar eine einzelne Datei in einen vorhandenen Ordner und nie über eine
  vorhandene Datei; `files_upload` legt
  nur neu an, ebenso `contacts_create`, das nur neue Kontakte anlegt und in
  ein Adressbuch, das andere sehen, nur schreibt, wenn der Aufruf es nennt,
- jede Änderung an Bestehendem steht hinter einem Schalter, der ab Werk aus
  ist, und braucht das unmittelbar zuvor gelesene ETag: `NC_MCP_FILES_UPDATE`
  für `files_update` (bestehende UTF-8-Textdateien), `NC_MCP_FILES_MOVE` für
  `files_move`, `NC_MCP_TASKS_UPDATE` für `tasks_complete`, `tasks_update` und
  `tasks_move`. Alle ausgeschaltet lassen,
  solange der Assistent sie nicht braucht; ein Contract-Test schlägt bei
  jedem anderen destruktiven Aufruf fehl. Nextcloud behält das ETag einer
  Datei, wenn ein zweiter Schreibvorgang in derselben Sekunde landet, auch bei
  anderer Größe, und nichts anderes, was Nextcloud meldet, unterscheidet die
  beiden. `files_update` lehnt deshalb auf dem Text- und dem Anhang-Weg ab,
  solange die letzte Änderung der Datei in der laufenden Sekunde des Servers
  liegt (verglichen mit dem Date derselben Antwort), mit demselben
  Konfliktsatz wie bei einem veralteten ETag. Solche veralteten Schreibvorgänge,
  gemessen auf Nextcloud 34 und 35, wurden in 158 von 158 Fällen abgelehnt, und die Datei
  behielt den Inhalt des anderen Schreibers. Es bleibt: Ein Update, das erst in
  einer späteren Sekunde ankommt, mit einem ETag aus derselben Sekunde wie ein
  anderer Schreibvorgang, geht weiter durch, weil Nextcloud nichts dafür
  kennzeichnet. Updates mindestens eine Sekunde nach dem letzten Schreiben
  wurden nie abgelehnt (80 von 80); ein Update direkt nach dem eigenen
  Schreiben des Assistenten in derselben Sekunde wird abgelehnt (80 von 80)
  und geht nach erneutem Lesen eine Sekunde später durch,
- das Ersetzen einer Binärdatei hat einen eigenen Schalter:
  `NC_MCP_FILES_UPDATE_ATTACHMENT` ist ab Werk aus und wirkt nur zusammen mit
  `NC_MCP_FILES_UPDATE`, sodass ein Admin Textänderungen erlauben kann, ohne das
  Ersetzen von Word-, Excel- oder PDF-Dateien zu erlauben. Ist er an, muss der
  ChatGPT-Anhang vom selben Typ wie die bestehende Datei sein, bevor etwas
  geschrieben wird, gleich welchen Typ er angibt: Eine Office- oder
  OpenDocument-Datei wird geöffnet und ihre Struktur geprüft (Verzeichnis der
  ZIP-Datei innerhalb von Grenzen und ohne zwei Einträge gleichen Namens,
  `[Content_Types].xml` oder `manifest.xml`, erstes Element des Hauptteils, und
  der Hauptteil, aus seinen eigenen Bytes vollständig entpackt, höchstens 64 MiB
  groß, in Blöcken entpackt und mit der Größe und Prüfsumme, die die ZIP-Datei angibt;
  und die ZIP-Datei von ihrem ersten bis zu ihrem letzten Byte das, was ihr zentrales
  Verzeichnis beschreibt: Einträge lückenlos ab Byte 0, Verzeichnis und Endsatz schließen
  die Datei ab, jeder lokale Header passt zu seinem Eintrag, und Mitgliedsnamen lassen
  sich nur auf eine Weise lesen, ohne NUL-Byte und ohne Unicode-Pfad-Feld), ein PDF oder
  Bild
  nur an den ersten Bytes verglichen, und die älteren Dateien doc, xls und ppt
  lassen sich nicht ersetzen,
- einen ChatGPT-Anhang (`files_upload`, und `files_update` mit eingeschaltetem
  Anhang-Schalter) lädt der Connector nur über https auf Port 443, ohne einer
  Weiterleitung zu folgen, von `*.oaiusercontent.com` und drei exakt benannten
  Azure-Blob-Konten von OpenAI: `oaisdmntprdenmarkeast`, `oaisdmntpreastus2` und
  `oaisdmntpreastus3`, jeweils unter `.blob.core.windows.net`. Weitere exakte
  Hosts kommen nur aus der Admin-Liste `attachment_hosts` (Formularfeld "Extra
  hosts for ChatGPT attachments" unter Administrationseinstellungen, Sicherheit,
  MCP Connector) oder aus `NC_MCP_ATTACHMENT_HOSTS`; ab Werk ist sie leer. Die
  Liste nimmt Hostnamen und sonst nichts: höchstens 20 Einträge, durch Kommas
  getrennt, nur ASCII (ein Eintrag mit einem anderen Zeichen wird abgelehnt,
  bevor er kleingeschrieben wird), mindestens zwei Labels, nur Buchstaben,
  Ziffern und Bindestriche (kein Platzhalter, kein Schema, kein Port, kein Pfad,
  kein Benutzer, kein Prozentzeichen), und das letzte Label muss mit einem
  Buchstaben beginnen; das lehnt eine IPv4-Adresse in jeder Schreibweise ab,
  dezimal mit Punkten ebenso wie oktal, hexadezimal und Kurzformen wie
  `127.0x1`. Ein ungültiger Eintrag verwirft den ganzen Wert und protokolliert
  die verletzte Regel, sodass keinem zusätzlichen Host vertraut wird. Was bleibt:
  Die Liste prüft den Namen, nicht die Adresse, zu der er aufgelöst wird. Ein
  Admin, der bewusst einen internen DNS-Namen einträgt, lässt den Connector von
  diesem Host laden; die Vertrauensgrenze ist hier das Admin-Recht. Die Liste
  daher leer lassen, solange kein Upload für einen vertrauenswürdigen Host
  abgelehnt wurde,
- Inhalte kommen mit ihrer Herkunft als Strukturfeldern zurück, der Client
  kann sehen, woher ein Text stammt,
- der Ausgang lässt sich instanzweit schließen (Abschnitt 4).

Was bleibt, mit jeder Gegenmaßnahme im Einzelnen: [privacy.md](privacy.md)
(englisch). Auf der Client-Seite die Schreibbestätigungen des Assistenten
angeschaltet lassen, wenn der Client sie anbietet.

## 7. Das Audit-Log anschalten

Standardmäßig aus, ein Schalter in den Administrationseinstellungen dieser App.
Angeschaltet wird jeder Werkzeugaufruf festgehalten mit Konto, Werkzeug,
Zeit, aufrufender App und Ausgang, nie mit einem Parameterwert oder einem
Teil eines Ergebnisses. Die Einträge sind Hash-verkettet;
`occ mcp_connector:audit:read` liest sie und `occ mcp_connector:audit:verify`
nennt das erste gebrochene Glied, falls manipuliert wurde. Auf vertraulichen
Daten ist das der Unterschied zwischen "wir glauben, es war nichts" und "wir
können zeigen, was war".

## 8. Lokal heißt nicht, dass das Modell lokal ist

Dieser Server indexiert, puffert und kopiert nichts, und kein Inhalt verlässt
die eigenen Maschinen, **außer** zu dem Assistenten, der gefragt hat. Ein
Cloud-Assistent erhält die Auszüge, die seine Werkzeuge holen. Wenn das für
die eigenen Daten nicht tragbar ist, gehört ein lokales Modell dazu; der
Connector kann ein entferntes Modell nicht lokal machen.

Eine Ausnahme, und sie enthält keine Inhalte: Der Connector merkt sich je
Konto 60 Sekunden lang, welche Apps und Funktionen die Nextcloud meldet,
damit eine kurze Folge von Werkzeugaufrufen dieselbe Frage nicht erneut
stellt. Sichtbar wird das, unmittelbar nachdem ein Administrator eine App
installiert hat: ein Werkzeug, das in dieser Minute aufgerufen wird, kann
weiterhin antworten, die App sei nicht installiert. Eine Minute warten
genügt. Die Momentaufnahme wird bewusst auch dann gehalten, wenn eine
optionale App darin fehlt, denn ein erneuter Versuch würde eine wirklich
fehlende App verschleiern.

## 9. Vor dem Produktivbetrieb: selbst einbrechen

Diese Proben einmal durchspielen, als zweiter Nutzer und als der verbundene
Nutzer, und die Ergebnisse zu den Betriebsnotizen legen:

1. `php occ mcp_connector:exclusion:check --admin=<uid>` meldet keinen Befund.
2. Eine mit `kein-ki` getaggte Datei ist über `files_search`,
   `unified_search`, `search`, `fetch` und `prepare_context` nicht erreichbar.
3. Eine Datei, die aus einem Ordner **in** das Konto geteilt wurde, dessen
   Tag oberhalb der Freigabewurzel sitzt: bestätigen, dass sie erreichbar
   ist, und dann den geteilten Ordner selbst taggen, wenn sie es nicht sein
   darf (Abschnitt 2).
4. Eine Datei, die der verbundene Nutzer in Nextcloud nicht lesen darf, ist
   über kein Werkzeug erreichbar.
5. Mit abgeschaltetem `NC_MCP_TALK_SEND` verweigert `talk_send` instanzweit.

Der Freigabefall aus Abschnitt 2 ist der, den echte Installationen falsch
machen; mit der eigenen Ordnerstruktur testen, nicht nur auf dem Papier.

## 10. Profile Fields: ein Opt-in-Werkzeug und eine Suche, die nicht darauf wartet

`profile_fields_browse` liest die Felder der App Profile Fields. Es ist
standardmäßig aus und wird nur mit `NC_MCP_PROFILE_FIELDS_READ=on`
registriert, gesetzt als Deploy-Variable oder über das Kästchen "Allow
reading Profile Fields" unter Administrationseinstellungen, Sicherheit, MCP
Connector. Eine
Änderung wirkt, nachdem die App einmal deaktiviert und wieder aktiviert
wurde.

- Was es liest: die eigenen Werte des verbundenen Kontos; bei einem
  Administratorkonto zusätzlich die Felddefinitionen, ausgewählte Werte
  eines anderen Kontos über dessen UID und eine exakte Suche nach einem
  Feldwert. Es sendet ausschließlich OCS-GET-Anfragen und ändert nichts.
- Wessen Regeln gelten: die der App. Der Connector reicht die
  Berechtigungen des verbundenen Kontos durch und fügt keine eigene Regel
  hinzu; ein Konto ohne Administratorrechte weist die App auf den
  Administrator-Routen ab.
- Der Schalter ist **keine Zugriffskontrolle**. Die App registriert einen
  eigenen Suchprovider, und `unified_search`, `search` und `prepare_context`
  fragen ihn mit und ohne Schalter. Diese Suche folgt den Berechtigungen der
  App: Ein Administratorkonto findet private Werte anderer Konten, jedes
  andere Konto nur Werte, die die App ihm zeigt.
- Folge: Abschnitt 1 gilt uneingeschränkt. Kein Administratorkonto mit
  einem Assistenten verbinden. Ist eines verbunden, liegen private
  Profilwerte in Reichweite der Suche, egal wie dieser Schalter steht. Wer
  einen Wert aus der Suche heraushalten will, nutzt die
  Sichtbarkeitseinstellungen der App.
- Das Audit-Log (Abschnitt 7) hält von einem solchen Aufruf höchstens die
  Namen `level`, `limit` und `offset` fest, nie eine UID, einen
  Feldschlüssel oder einen Wert.

Gehalten von `tests/unit/test_profile_fields_tools.py` und
`tests/contract/test_audit_surface.py`. Das Verhalten gegen eine laufende
Nextcloud (34, Profile Fields 4.0.0), die Suche eingeschlossen, misst
`tests/integration/test_profile_fields_live.py`, und dieser Test läuft nur
in der CI. Auf Nextcloud 35 nicht gemessen.

## 11. Forms: zwei Opt-in-Werkzeuge und Antworten als personenbezogene Daten

`forms_browse` und `forms_create` arbeiten auf der App Forms. Beide sind
standardmäßig aus und werden nur mit `NC_MCP_FORMS=on` registriert, gesetzt
als Deploy-Variable oder über das Kästchen "Allow reading and creating
forms" unter Administrationseinstellungen, Sicherheit, MCP Connector. Eine
Änderung wirkt, nachdem die App einmal deaktiviert und wieder aktiviert
wurde.

- Was sie erreichen: `forms_browse` listet die Formulare des verbundenen
  Kontos (die eigenen und die geteilten), liest ein Formular mit seinen
  Fragen und Optionen oder blättert durch die Antworten eines Formulars;
  Antworten lesen erfordert das Recht, die Ergebnisse des Formulars zu
  sehen. `forms_create` legt ein Formular mit seinen Fragen an. Beide
  handeln mit den Berechtigungen des verbundenen Kontos und fügen keine
  eigene Regel hinzu.
- Was sie in Ruhe lassen: kein Teilen, kein Export, kein Veröffentlichen und
  kein Bearbeiten oder Löschen eines bestehenden Formulars, bestehender
  Fragen oder bestehender Antworten; ein Anlegen schreibt über die eine
  PATCH-Stelle der Codebasis in das gerade angelegte Formular und seine
  Fragen. Ein angelegtes Formular startet ungeteilt; sein Besitzer prüft und
  veröffentlicht es in der Forms-App.
- Wessen Daten hier wandern: eine Antwort ist die Angabe der Person, die das
  Formular ausgefüllt hat, personenbezogene Daten und unvertrauenswürdiger
  Text zugleich. Bei eingeschaltetem Schalter erreicht sie den Assistenten
  wie jedes andere Leseergebnis, und bei einem gehosteten Assistenten
  verlässt sie den Server Richtung Anbieter dieses Assistenten (privacy.md
  führt das aus).
- Das Audit-Log (Abschnitt 7) hält von einem `forms_browse`-Aufruf höchstens
  die Parameternamen `form_id`, `submissions`, `limit` und `offset` fest und
  von einem `forms_create`-Aufruf keinen Parameter: alles, was das Anlegen
  entgegennimmt, ist Inhalt.

Gehalten von `tests/unit/test_forms_tools.py` und
`tests/contract/test_audit_surface.py`. Das Verhalten gegen eine laufende
Nextcloud (34, Forms 5.4.5) misst `tests/integration/test_forms_live.py`,
und dieser Test läuft nur in der CI.

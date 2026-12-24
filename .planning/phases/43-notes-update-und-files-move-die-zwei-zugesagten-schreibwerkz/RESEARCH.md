# Phase 43: notes_update und files_move, die zwei zugesagten Schreibwerkzeuge - Research

**Recherchiert:** 2026-12-22
**Domäne:** Nextcloud Notes REST API v1 (optimistic concurrency control) und WebDAV MOVE auf Files (sabre/dav 4.7.x unter Nextcloud 32 bis 35)
**Confidence:** HIGH für die Quellenlage (Primärquelle ist in beiden Fällen der Quellcode der ausgeliefernden App plus die offizielle API-Doku), LOW für das Laufzeitverhalten (keine einzige Messung in dieser Sitzung, MEAS-01 ist genau dafür da)

---

## Zusammenfassung

Die beiden Außenfragen sind unterschiedlich ausgegangen.

**Notes: die Zusage trägt, besser als erwartet.** Die Annahme im Auftrag, Nextcloud nutze in der Notes-App historisch ein eigenes Feld statt eines HTTP-ETags, ist nur halb richtig. Die Notes-App führt tatsächlich ein eigenes, selbst berechnetes ETag in der Tabelle `notes_meta`, das nichts mit dem Datei-ETag von Nextcloud zu tun hat. Sie liefert dieses ETag aber seit API 1.2 (Notes 4.1, Juni 2021) **zusätzlich als echten HTTP-Kopf `ETag`** aus und wertet auf `PUT /notes/{id}` einen echten HTTP-Kopf `If-Match` aus, mit 412 bei Abweichung. Es gibt also keinen Ersatzmechanismus, den wir nachbauen müssten: die Notes-API spricht genau das Muster, das `files_update` schon fährt. Der einzige Formatunterschied ist, dass das JSON-Feld `etag` den Wert **ohne** Anführungszeichen trägt und die Server-Prüfung die Anführungszeichen selbst wieder dranschreibt; `dav.normalize_etag` erzeugt genau diese Form aus einem blanken Token und passt damit ohne Änderung.

**Files-MOVE: der Mechanismus trägt, aber mit zwei Fallstricken, die CalDAV nicht gezeigt hat.** `If-Match` wird für **jede** DAV-Methode in `Sabre\DAV\Server::invokeMethod` ausgewertet, also auch für MOVE, und zwar **vor** allem anderen. Die Statuscodes liegen im Quellcode offen: 412 bei belegtem Ziel mit `Overwrite: F`, 409 bei fehlendem Zielordner, 423 bei gesperrter Datei, 507 bei überschrittenem Kontingent. Neu gegenüber CalDAV ist erstens, dass `If-Match` auf einer Collection (Ordner) **nie** passen kann, weil sabre nur für `IFile` überhaupt ein ETag einsetzt, und zweitens, dass der Kontingent-Zweig auf MOVE in Nextcloud 32 gar nicht greift und ab 33 für jede Datei greift. Das ist der einzige gefundene Verhaltensunterschied im Fenster 32 bis 35.

**Der teuerste Befund steht nicht in der Frage.** Ein `PUT /notes/{id}`, das `title` oder `category` mitschickt, lässt die Notes-App serverseitig die Datei **verschieben**, den Kategorieordner bei Bedarf **anlegen** und den alten Kategorieordner, wenn er dadurch leer wird, **rekursiv löschen**. Das Versprechen "kein Löschen" (TOOL-09, T-01-41) würde durch ein `notes_update`, das `category` oder `title` schreiben darf, also nicht nur formal, sondern tatsächlich gebrochen, und zwar an einer Stelle, die das Vertragstor `test_no_destructive_calls.py` nicht sieht, weil der MOVE und das DELETE im PHP der Notes-App stattfinden und nicht in unserem Code.

**Primäre Empfehlung:** `notes_update` schreibt **ausschließlich `content`** (Entscheid für den Owner, siehe Offene Entscheidungen). Damit bleibt das Versprechen "kein Löschen" wörtlich wahr, das Werkzeug braucht genau ein Feld plus ETag, und der ganze Umbenenn- und Ordnerlöschzweig der Notes-App wird nie betreten. `files_move` folgt `tasks.move_todo` eins zu eins, bleibt auf **Dateien** beschränkt (Ordner sind durch `If-Match` technisch ausgeschlossen, nicht nur durch Entscheid) und mappt 412, 409, 403, 404 und 423 auf **einen** Konfliktsatz ohne Weiterreichen des sabre-Meldungstexts.

---

## Vorgaben, die diese Recherche bindet

Es gibt keine CONTEXT.md für Phase 43 (`.planning/phases/43-.../` enthält nur `.gitkeep`). Bindend sind damit ROADMAP und REQUIREMENTS.

### Gesetzte Entscheidungen (aus ROADMAP Phase 43 und REQUIREMENTS)

- MEAS-01: **Vor jeder Zeile Produktcode** wird gemessen, ob die Notes-REST-API v1 ein ETag liefert und `If-Match` auf `PUT /notes/{id}` auswertet, und ob Files-DAV auf MOVE mit `If-Match` dieselben Antworten gibt wie CalDAV. Fällt eine Messung aus, wird die betroffene Zusage dem Melder gegenüber **korrigiert statt umgebaut**.
- NUPD-01: `notes_update` nur mit Schalter `NC_MCP_NOTES_UPDATE`, nur mit **genau einem starken ETag**, Abweisung des Falls "gleiche Sekunde" wie bei `files_update`; mit Schalter aus ist die Werkzeugliste byte-gleich zu 0.10.1. Per Vorgabe aus.
- NUPD-02: Das Versprechen in `nextcloud/clients/notes.py` wird **ersetzt, nicht überschrieben**; der neue Wortlaut nennt, was gilt und was weiterhin nicht geht (kein Löschen); Bedrohungsmodell trägt den neuen Eintrag samt Gegenmaßnahme; `notes_read` liefert den ETag aus, **ohne** dass ein Inhaltsfeld in den Audit-Eintrag gerät.
- FMOV-01: `files_move` nur mit Schalter `NC_MCP_FILES_MOVE`, nur bei unveränderter Quelle, Zielordner vorhanden und schreibbar, Ziel frei (`Overwrite: F`, nur 201 gilt, 204 wird laut gemeldet). Vorbild `tasks.move_todo`. Per Vorgabe aus.
- FMOV-02: Veraltete Quelle, belegtes Ziel, getaggte Quelle und getaggtes Ziel bekommen **dieselbe** Konfliktmeldung; dritte Ausnahme im Vertragstor trägt eine schriftliche Begründung; bei nicht prüfbarer Sicht wird **fail-closed ohne jeden Request** abgebrochen.

### Offene Owner-Entscheidung, die diese Phase mitbringt

Darf `files_move` auch umbenennen, also Ziel im selben Ordner mit neuem Namen? Zusage #52 spricht nur vom Verschieben, das Vertragstor verbietet Umbenennen bisher ausdrücklich (`tests/contract/test_no_destructive_calls.py`, Zeile 109: `"MOVE": "no tool may rename anything, and a MOVE lives only in its two named places"`). Die Recherche liefert dazu einen harten Befund, siehe Abschnitt 3.2.

### Projekt-Randbedingungen (aus CLAUDE.md)

- Code und README Englisch, Projektkommunikation Deutsch, keine Em-Dashes, echte Umlaute in deutschen Texten.
- Security: Der MCP darf nie mehr sehen als der angemeldete Nutzer; **keine destruktiven Writes**.
- Solo-Betrieb: Wartungsaufwand pro Feature zählt, kuratiert schlank schlägt breit.
- Zielfenster: `min-version 32`, `max-version 35`, gemessen gegen eine laufende 35.0.0 (`docs/nc35-evidence.md`).
- Python 3.13, httpx roh für alle Nextcloud-User-APIs, keine zusätzliche DAV-Bibliothek.
- Gates: `ruff` Vollsatz, `pyright` basic, `vulture` lokal grün.

---

## 1. Notes REST API v1: ETag und If-Match

### 1.1 Die Antwort auf die Frage

**Ja, beides.** `GET /notes/{id}` liefert einen HTTP-Kopf `ETag`, und `PUT` auf dieselbe Ressource wertet `If-Match` aus. Es gibt **keinen** Ersatzmechanismus und nichts nachzubauen.

Die API-Doku sagt es wörtlich [CITED: github.com/nextcloud/notes, `docs/api/v1.md`, Abschnitt "Get single note", Zeile 129]:

> **HTTP Header**: `ETag` (see [HTTP ETag](https://en.wikipedia.org/wiki/HTTP_ETag)). The value is identical to the note's attribute `etag` (see section [Note attributes](#note-attributes)).

Und für den PUT [CITED: `docs/api/v1.md`, Abschnitt "Update note (`PUT /notes/{id}`)", Zeile 189]:

> | `If-Match` | HTTP header, optional | Use this for optimistic concurrency control (optional, but strongly recommended in order to prevent lost updates). As value of this HTTP header, the client has to use the last known note's etag (see section [Note attributes](#note-attributes)). If the note has changed in the meanwhile (concurrent change), the update request is blocked with HTTP status 412 (see below). Otherwise, the request will be processed normally. | 1.2 |

Der vom Auftrag verlangte Abschnitt zu Konflikten und gleichzeitigem Bearbeiten heißt "Preventing lost updates and conflict solution" und nennt den Mechanismus beim Namen [CITED: `docs/api/v1.md`, Zeilen 426 bis 433]:

> While changing a note using a Notes client, the same note may be changed by another client.
> In order to prevent lost updates of those concurrent changes, the notes API uses a well established mechanism called [optimistic concurrency control](https://en.wikipedia.org/wiki/Optimistic_concurrency_control).
> For this purpose, notes have the attribute `etag` which is an identifier that changes if (and only if) the note changes on the server.
> Clients have to store the `etag` for every note and send its value with every update request (HTTP header `If-Match`, see section [Update note](#update-note-put-notesid)).

Der 412-Zweig ist ebenfalls dokumentiert [CITED: `docs/api/v1.md`, Zeile 210]:

> Update cannot be performed since the note has been changed on the server in the meanwhile (concurrent change). The body contains the current note's state from server (see section [Note attributes](#note-attributes)), example see section [Get single note](#get-single-note-get-notesid). The client should use this response data in order to perform a conflict solution (see section [Preventing lost updates and conflict solution](#preventing-lost-updates-and-conflict-solution)).

**Der Satz "The body contains the current note's state from server" ist sicherheitsrelevant und gehört in die Planung:** die 412-Antwort trägt die **vollständige Notiz samt `content`** im Rumpf. Siehe 1.5.

### 1.2 Das genaue Format, Quelle ist der Server-Code

Die Doku allein reicht hier nicht, weil das Anführungszeichen entscheidet. Drei Quellcodestellen klären es:

**a) Die Vergleichsfunktion** [VERIFIED: github.com/nextcloud/notes, `lib/Controller/Helper.php`, Zeilen 38 bis 50 im Tag `v6.1.2`, wörtlich]:

```php
public function getNoteWithETagCheck(int $id, IRequest $request) : Note {
    $userId = $this->getUID();
    $note = $this->notesService->get($userId, $id);
    $ifMatch = $request->getHeader('If-Match');
    if ($ifMatch) {
        $matchEtags = preg_split('/,\s*/', $ifMatch);
        $meta = $this->metaService->update($userId, $note);
        if (!in_array('"' . $meta->getEtag() . '"', $matchEtags)) {
            throw new ETagDoesNotMatchException($note);
        }
    }
    return $note;
}
```

Was daraus folgt, Punkt für Punkt:

| Beobachtung im Code | Folge für `notes_update` |
|---|---|
| `'"' . $meta->getEtag() . '"'` | Der Kopf muss den Wert **in Anführungszeichen** tragen. Das JSON-Feld `etag` ist blank, der Kopf `ETag` der GET-Antwort ist bereits in Anführungszeichen. Beide Wege führen zum selben Kopfwert. |
| `if ($ifMatch)` | **Ohne** Kopf wird gar nicht geprüft: der PUT überschreibt bedingungslos. Der Kopf ist bei uns also Pflicht, nie optional. |
| `in_array(...)` gegen den Stern | `If-Match: *` wird **nicht** gesondert behandelt und matcht deshalb nie, der Server antwortet 412. Das ist der Unterschied zu sabre, wo der Stern die Prüfung überspringt. `dav.normalize_etag` lehnt den Stern ohnehin vorher ab, der Server deckt uns hier zusätzlich. |
| `preg_split('/,\s*/', $ifMatch)` | Eine Komma-Liste wird akzeptiert. NUPD-01 verlangt genau ein ETag, also muss die Liste bei uns scheitern, nicht beim Server. `dav.normalize_etag` tut das. |
| Kein `W/`-Handling | Ein schwaches Validierungszeichen matcht nie. Auch das fängt `dav.normalize_etag` vorher ab. |

**b) Der ETag-Kopf der GET-Antwort** [VERIFIED: github.com/nextcloud/notes, `lib/Controller/NotesApiController.php`, Methode `get()`, wörtlich]:

```php
$note = $this->service->get($this->helper->getUID(), $id);
$noteData = $this->helper->getNoteData($note, $exclude);
$response = new JSONResponse($noteData);
$response->setETag($noteData['etag']);
```

und das Anführungszeichen kommt aus dem Server-Framework [VERIFIED: github.com/nextcloud/server, `lib/public/AppFramework/Http/Response.php`, Zeilen 241 bis 242, wörtlich]:

```php
if ($this->ETag) {
    $mergeWith['ETag'] = '"' . $this->ETag . '"';
}
```

**c) `PUT` setzt keinen ETag-Kopf.** Die Methode `update()` endet mit `return $this->helper->getNoteData($note);` und ruft **kein** `setETag` [VERIFIED: `lib/Controller/NotesApiController.php`, Methode `update()`]. Der neue ETag nach einem erfolgreichen Update kommt also aus dem **Rumpf** (`etag`), nicht aus dem Kopf. Das ist der Unterschied zu Files, wo der PUT den neuen ETag im Kopf zurückgibt (gemessen in `docs/spike-tasks.md`, 3.1).

**Konsequenz für unseren Code:** `dav.normalize_etag` (`nextcloud/clients/dav.py`, Zeilen 956 bis 975) quotet ein blankes Token und lehnt Stern, Leerwert, `W/` und Listen ab. Genau das braucht Notes. Es ist **keine** eigene Normalisierung nötig, und `notes_read` sollte den ETag in der **gequoteten** Form ausliefern, damit ein einziges Format durch beide Werkzeugfamilien läuft.

### 1.3 Woraus der Notes-ETag berechnet wird, und was das für "gleiche Sekunde" bedeutet

Das ist die Stelle, an der sich entscheidet, ob `notes_update` das Muster `_changed_this_second` aus `tools/files.py` überhaupt braucht.

[VERIFIED: github.com/nextcloud/notes, `lib/Service/MetaService.php`, Methode `generateEtag`, wörtlich]:

```php
private function generateEtag(Meta &$meta, Note $note) : string {
    $data = [
        $note->getId(),
        $note->getTitle(),
        $note->getModified(),
        $note->getCategory(),
        $note->getFavorite(),
        $note->getReadOnly(),
        $meta->getContentEtag(),
    ];
    return md5(json_encode($data));
}
```

und der Inhalts-ETag [VERIFIED: ebenda, Methode `generateContentEtag`, wörtlich]:

```php
private function generateContentEtag(Note $note) : string {
    try {
        return Util::retryIfLocked(function () use ($note) {
            return md5($note->getContent());
        }, 3);
```

Der Kopf der Datei erklärt die Konstruktion selbst [CITED: ebenda, Klassenkommentar]:

> Hence, instead of using the real content for generating the note's ETag, it uses a "content ETag" which is a hash over the content. Additionally to the file events, this "content ETag" is updated if Nextcloud's "file ETag" has changed (but again, the "file ETag" is just an indicator, since it is not a hash over the content).

Das klingt zunächst nach genau der Falle von `files_update`: wenn der Inhalts-ETag nur dann neu berechnet wird, wenn sich das Datei-ETag geändert hat, und das Datei-ETag bei zwei Schreibvorgängen in derselben Sekunde gleich bleibt (gemessen in Plan 41-03, siehe `docs/hardening.md`, Zeile 80), dann bliebe auch der Notes-ETag gleich.

**Der API-Pfad umgeht das aber.** `MetaService::update()` ist die Methode, die `getNoteWithETagCheck` und `getNoteData` aufrufen, und sie erzwingt die Neuberechnung [VERIFIED: ebenda, Methode `update`, wörtlich]:

```php
public function update(string $userId, Note $note) : Meta {
    $meta = null;
    try {
        $meta = $this->metaMapper->findById($userId, $note->getId());
    } catch (\OCP\AppFramework\Db\DoesNotExistException $e) {
    }
    if ($meta === null) {
        $meta = $this->createMeta($userId, $note);
    } elseif ($this->updateIfNeeded($meta, $note, true)) {
        $this->metaMapper->update($meta);
    }
    return $meta;
}
```

Das dritte Argument `true` ist `$forceUpdate`, und in `updateIfNeeded` steht [VERIFIED: ebenda, wörtlich]:

```php
$generateContentEtag = $forceUpdate || !$meta->getContentEtag();
```

Also: **im API-Pfad wird `md5($content)` bei jedem Lesen und bei jeder If-Match-Prüfung frisch aus dem echten Inhalt gebildet.** Der Umweg über das Datei-ETag gilt nur für den Synchronisationspfad (`getAll`). Daraus folgt die Arbeitshypothese: **der Fall "gleiche Sekunde" existiert für Notes nicht**, weil der Inhalt selbst gehasht wird und nicht sein Zeitstempel.

Zwei Einschränkungen bleiben, beide müssen in die Messung:

1. **ABA.** Schreibt jemand A, dann B, dann wieder A innerhalb des Lesefensters, ist der ETag am Ende derselbe wie am Anfang. Das ist der Preis jedes Inhaltshashs und bei Files genauso. Kein neues Risiko.
2. **Unlesbarer Inhalt.** `generateContentEtag` fängt `\Throwable` und gibt bei Fehler `''` zurück. Ein `contentEtag` von `''` geht trotzdem in den Hash ein. Zwei Notizen, deren Inhalt beide nicht lesbar sind, bekämen denselben Inhaltsanteil. Praktisch harmlos (die `id` steckt mit im Hash), aber die Messung sollte den `error`-Fall einmal sehen.

**Haltung gegenüber NUPD-01:** NUPD-01 verlangt "Abweisung des Falls gleiche Sekunde wie bei `files_update`". Das ist eine gesetzte Entscheidung und steht nicht zur Debatte. Die Recherche liefert nur den Befund, dass die Ursache bei Notes vermutlich nicht greift. Der billigste Weg, beides zu erfüllen: die Prüfung trotzdem einbauen (sie kostet keinen zusätzlichen Request, `modified` kommt aus dem Rumpf der Leseantwort) **und** die Messung M-N6 fahren, die belegt, ob sie je auslöst. Ergibt die Messung, dass der ETag in derselben Sekunde wechselt, bleibt die Prüfung als Gürtel neben dem Hosenträger und wird als solche dokumentiert, nicht als Notwendigkeit behauptet.

### 1.4 Die Statuscodes der Notes-API

[VERIFIED: github.com/nextcloud/notes, `lib/Controller/Helper.php`, Methode `handleErrorResponse`, wörtlich]:

```php
try {
    $data = Util::retryIfLocked($respond);
    $response = $data instanceof JSONResponse ? $data : new JSONResponse($data);
} catch (\OCA\Notes\Controller\ETagDoesNotMatchException $e) {
    $response = new JSONResponse($this->getNoteData($e->note), Http::STATUS_PRECONDITION_FAILED);
} catch (\OCA\Notes\Service\NoteDoesNotExistException $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_NOT_FOUND);
} catch (\OCA\Notes\Service\InsufficientStorageException $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_INSUFFICIENT_STORAGE);
} catch (\OCA\Notes\Service\NoteNotWritableException $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_FORBIDDEN);
} catch (\OCP\Files\InvalidPathException $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_BAD_REQUEST);
} catch (\OCP\Lock\LockedException $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_LOCKED);
} catch (\Throwable $e) {
    $this->logException($e);
    $response = $this->createErrorResponse(Http::STATUS_INTERNAL_SERVER_ERROR);
}
```

| Status | Ursache | Unser Zweig |
|---|---|---|
| 200 | Update angenommen, Rumpf trägt die Notiz mit dem **neuen** `etag` | Erfolg, neuen ETag aus dem Rumpf zurückgeben |
| 400 | ungültige ID oder `InvalidPathException` | bestehender 400-Zweig von `ocs._status_error` |
| 401 | keine gültige Anmeldung | bestehender Zweig |
| 403 | `NoteNotWritableException`, also eine Notiz, die ohne Schreibrecht geteilt wurde (`readonly: true`) | Berechtigungszweig |
| 404 | Notiz nicht vorhanden | muss zum selben Konfliktsatz werden wie 412, sonst Existenz-Orakel |
| **412** | ETag passt nicht, **Rumpf = vollständige Notiz samt `content`** | **Konfliktsatz, Rumpf wird nie weitergereicht** |
| 423 | `LockedException` nach allen Wiederholungen | eigener Satz wie bei `files_update` |
| 507 | `InsufficientStorageException` | bestehender 507-Zweig |
| 500 | alles übrige | bestehender Zweig |

**Lücke in unserem Code:** `ocs._status_error` (`nextcloud/clients/ocs.py`, Zeilen 266 bis 322) kennt 400, 401, 403, 404, 998, 429, 507 und 5xx, aber **keinen 412-Zweig**. Ein 412 fällt heute in den Sammelsatz "Nextcloud answered ... with an unexpected status 412" und ist damit kein `ConflictError`. Der Plan braucht entweder einen 412-Zweig in `_status_error` oder eine eigene Statusbehandlung in `clients/notes.py`, nach dem Vorbild von `tasks._check_change`.

**Wichtig für das Weiterreichen von Text:** `parse_app_json` baut den Zusatz `Nextcloud says: "..."` aus `payload.get("message")`. Eine Notiz hat kein Feld `message`, der Zusatz bleibt also leer, und der `content` leckt auf diesem Weg **nicht** in die Fehlermeldung. Das ist Glück, kein Design, und gehört als Negativtest festgenagelt: ein 412 mit einer Notiz, deren `content` eine eindeutige Zeichenkette trägt, darf diese Zeichenkette weder in der Werkzeugantwort noch im Audit-Eintrag zeigen.

### 1.5 Die Sperre kostet bis zu vier Sekunden

[VERIFIED: github.com/nextcloud/notes, `lib/Service/Util.php`, wörtlich]:

```php
public static function retryIfLocked(callable $f, int $maxRetries = 5, int $sleep = 1) {
    for ($try = 1; $try <= $maxRetries; $try++) {
        try {
            return $f();
        } catch (\OCP\Lock\LockedException $e) {
            if ($try >= $maxRetries) {
                throw $e;
            }
            sleep($sleep);
        }
    }
}
```

`handleErrorResponse` wickelt **jeden** API-Aufruf darin ein. Eine gesperrte Notiz blockiert den Request also bis zu vier Sekunden, bevor 423 kommt. Das trifft unsere Regel aus Fallgrube 4 (ein Write bekommt keinen eigenen Timeout, weil ein angekommener Write nicht als nicht angekommen gemeldet werden darf): der HTTP-Timeout des Clients muss diese vier Sekunden überleben, sonst meldet der Connector "Ausgang unbekannt", obwohl der Server noch sauber 423 geantwortet hätte. Der aktuelle Timeout-Wert ist zu prüfen.

### 1.6 Versionslage der Notes-App im Fenster 32 bis 35

Verglichen wurden die ausgelieferten Tags, nicht `main` [VERIFIED: github.com/nextcloud/notes, `appinfo/info.xml` je Tag]:

| Notes | `<nextcloud min-version max-version>` | `getNoteWithETagCheck` | `update()` im Controller | `setETag` in `get()` |
|---|---|---|---|---|
| 4.13.1 | 28 bis 34 | byte-gleich | byte-gleich | vorhanden |
| 5.0.2 | 30 bis 32 | byte-gleich | byte-gleich | vorhanden |
| 6.0.2 | 33 bis 35 | byte-gleich | byte-gleich | vorhanden |
| 6.1.2 | 33 bis 36 | byte-gleich | byte-gleich | vorhanden |

"byte-gleich" heißt hier: `diff` der jeweiligen Methode gegen `v6.1.2` liefert keine Zeile. Der einzige Unterschied in `handleErrorResponse` ist, dass 4.13.1 und 5.0.2 der Hilfsmethode `createErrorResponse` noch die Exception mitgeben (`createErrorResponse($e, Http::STATUS_...)`) und dass der Zweig `InvalidPathException` erst ab 6.1 existiert. **Kein Verhaltensunterschied in ETag oder If-Match über das ganze Fenster.**

Auch die API-Doku ist stabil: `docs/api/v1.md` in `v6.1.2` ist identisch mit `main`, und die `If-Match`-Zeile steht in `v4.13.1` schon wortgleich (dort Zeile 171).

**Was daraus für die Messung folgt:** auf Nextcloud 32 läuft **nicht** Notes 6.x, sondern 5.0.x oder 4.13.x. Die Messung muss also mindestens eine Instanz am unteren Rand (32 mit Notes 5.0.2) und eine am oberen Rand (35 mit Notes 6.1.x) sehen. Die Capability-Prüfung `check_api_version` in unserem Client deckt den Generationswechsel ab, nicht den Appversionswechsel.

### 1.7 Umbenennen gegen Verschieben in der Notes-App, der teure Befund

Die Frage des Auftrags war, ob die Notes-App den Dateinamen aus dem Titel ableitet und beim Schreiben selbst umbenennt. **Ja, und sie tut noch mehr.**

Die Doku sagt es für Titel und Kategorie [CITED: `docs/api/v1.md`, Note attributes]:

> The note's title is also used as filename for the note's file. Therefore, some special characters are automatically removed and a sequential number is added if a note with the same title in the same category exists. When saving a title, the sanitized value is returned and should be adopted by your client.

> Every note is assigned to a category. By default, the category is an empty string (not null), which means the note is uncategorized. Categories are mapped to folders in the file backend. Illegal characters are automatically removed and the respective folder is automatically created. Sub-categories (mapped to sub-folders) can be created by using `/` as delimiter.

Der Code zeigt, was "automatically created" praktisch heißt [VERIFIED: github.com/nextcloud/notes, `lib/Service/Note.php`, Tag `v6.1.2`, wörtlich]:

```php
public function setCategory(string $category) : void {
    $this->noteUtil->ensureNoteIsWritable($this->file);
    $this->setTitleCategory($this->getTitle(), $category);
}

/**
 * @throws \OCP\Files\NotPermittedException
 */
public function setTitleCategory(string $title, ?string $category = null) : void {
    $this->noteUtil->ensureNoteIsWritable($this->file);
    if ($category === null) {
        $category = $this->getCategory();
    }
    $oldParent = $this->file->getParent();
    $currentFilePath = $this->noteUtil->getRoot()->getFullPath($this->file->getPath());
    $fileSuffix = '.' . pathinfo($this->file->getName(), PATHINFO_EXTENSION);

    $folder = $this->noteUtil->getCategoryFolder($this->notesFolder, $category);
    $filename = $this->noteUtil->generateFileName($folder, $title, $fileSuffix, $this->getId());
    $newFilePath = $folder->getPath() . '/' . $filename;

    // if the current path is not the new path, the file has to be renamed
    if ($currentFilePath !== $newFilePath) {
        $this->file->move($newFilePath);
        $this->noteUtil->moveAttachmentFolder($oldParent, $folder, $this->getId());
    }
    $this->noteUtil->deleteEmptyFolder($oldParent, $this->notesFolder);
}
```

und [VERIFIED: github.com/nextcloud/notes, `lib/Service/NoteUtil.php`, Tag `v6.1.2`, wörtlich]:

```php
public function deleteEmptyFolder(Folder $folder, Folder $notesFolder) : void {
    $content = $folder->getDirectoryListing();
    $isEmpty = !count($content);
    $isNotesFolder = $folder->getPath() === $notesFolder->getPath();
    if ($isEmpty && !$isNotesFolder) {
        $this->util->logger->debug('Deleting empty category folder ' . $folder->getPath());
        $parent = $folder->getParent();
        $folder->delete();
        $this->deleteEmptyFolder($parent, $notesFolder);
    }
}
```

Ein `PUT /notes/{id}` mit `title` oder `category` löst serverseitig also aus:

1. `getCategoryFolder(...)`: **legt den Zielordner an**, wenn er fehlt, inklusive Unterordnerkette bei `/` in der Kategorie.
2. `generateFileName(...)`: **saniert den Titel** und hängt bei Namenskollision ` (2)`, ` (3)` an. Der tatsächlich gespeicherte Titel kann also ein anderer sein als der gesendete.
3. `$this->file->move(...)`: **verschiebt oder benennt die Datei um**.
4. `moveAttachmentFolder(...)`: **verschiebt den Anhangsordner mit**.
5. `deleteEmptyFolder(...)`: **löscht den alten Kategorieordner, wenn er dadurch leer wird, und rekursiv dessen Elternordner** bis hinauf zum Notizenordner.

Schritt 5 läuft **unabhängig davon**, ob der Pfad sich geändert hat, er steht außerhalb des `if`. Bleibt die Datei liegen, ist der Ordner nicht leer und nichts passiert. Wandert sie weg und war sie die einzige Datei, löscht die Notes-App einen Ordner im Dateibestand des Nutzers.

**Welche Felder lösen das aus?** Der Controller entscheidet das [VERIFIED: `lib/Controller/NotesApiController.php`, Methode `update()`, wörtlich]:

```php
$note = $this->helper->getNoteWithETagCheck($id, $this->request);
if ($content !== null && $content !== $note->getContent()) {
    $note->setContent($content);
}
if ($modified !== null && $modified !== $note->getModified()) {
    $note->setModified($modified);
}
if ($title !== null && $title !== $note->getTitle()) {
    $note->setTitleCategory($title, $category);
} elseif ($category !== null && $category !== $note->getCategory()) {
    $note->setCategory($category);
}
if ($favorite !== null && $favorite !== $note->getFavorite()) {
    $note->setFavorite($favorite);
}
```

Die Signatur ist [VERIFIED: ebenda]:

```php
public function update(
    int $id,
    ?string $content = null,
    ?int $modified = null,
    ?string $title = null,
    ?string $category = null,
    ?bool $favorite = null,
) : JSONResponse {
```

Alle Felder sind `null`-Default. **Ein Rumpf, der nur `content` trägt, betritt `setTitleCategory` nie.** Das ist der Hebel: `notes_update`, das ausschließlich `content` schreibt, löst weder Verschieben noch Anlegen noch Löschen aus. `setContent` ruft nur `ensureNoteIsWritable`, `ensureSufficientStorage` und `putContent`.

Das ist zugleich die Begründung dafür, dass die Zusage an Harlekink (#58) mit einem reinen Inhalts-Update vollständig erfüllt ist: gewünscht war das Ändern einer Notiz, nicht das Umsortieren des Dateibestands.

---

## 2. WebDAV MOVE auf Files: If-Match und Statuscodes

Quellen sind der Code, nicht Blogposts: `sabre-io/dav` (von Nextcloud 32 **und** 35 gleichermaßen als `"sabre/dav": "^4.7.0"` eingebunden, geprüft in `nextcloud/3rdparty/composer.json` an den Tags `v32.0.0` und `v35.0.0`) und `nextcloud/server`, `apps/dav`.

### 2.1 If-Match wird auf MOVE ausgewertet, und zwar zuerst

Der Beleg ist die zentrale Methodenschleife [VERIFIED: github.com/sabre-io/dav, `lib/DAV/Server.php`, Methode `invokeMethod`, wörtlich]:

```php
if (!$this->emit('beforeMethod:'.$method, [$request, $response])) {
    return;
}

if (self::$exposeVersion) {
    $response->setHeader('X-Sabre-Version', Version::VERSION);
}

$this->transactionType = strtolower($method);

if (!$this->checkPreconditions($request, $response)) {
    $this->sapi->sendResponse($response);

    return;
}

if ($this->emit('method:'.$method, [$request, $response])) {
```

`checkPreconditions` hängt **nicht** an einer Methode, sondern läuft für jede. MOVE eingeschlossen. Und sie läuft **vor** `method:MOVE`, also bevor `httpMove` überhaupt auf das Ziel schaut.

Die Prüfung selbst [VERIFIED: ebenda, Methode `checkPreconditions`, wörtlich]:

```php
if ($ifMatch = $request->getHeader('If-Match')) {
    try {
        $node = $this->tree->getNodeForPath($path);
    } catch (Exception\NotFound $e) {
        throw new Exception\PreconditionFailed('An If-Match header was specified and the resource did not exist', 'If-Match');
    }

    // Only need to check entity tags if they are not *
    if ('*' !== $ifMatch) {
        // There can be multiple ETags
        $ifMatch = explode(',', $ifMatch);
        $haveMatch = false;
        foreach ($ifMatch as $ifMatchItem) {
            // Stripping any extra spaces
            $ifMatchItem = trim($ifMatchItem, ' ');

            $etag = $node instanceof IFile ? $node->getETag() : null;
            if ($etag === $ifMatchItem) {
                $haveMatch = true;
            } else {
                // Evolution has a bug where it sometimes prepends the "
                // with a \. This is our workaround.
                if (str_replace('\\"', '"', $ifMatchItem) === $etag) {
                    $haveMatch = true;
                }
            }
        }
        if (!$haveMatch) {
            if ($etag) {
                $response->setHeader('ETag', $etag);
            }
            throw new Exception\PreconditionFailed('An If-Match header was specified, but none of the specified ETags matched.', 'If-Match');
        }
    }
}
```

Drei Befunde, die direkt in die Planung gehen:

1. **Fehlende Quelle gibt 412, nicht 404.** `An If-Match header was specified and the resource did not exist` ist ein `PreconditionFailed`. Eine gelöschte und eine veraltete Quelle fallen also schon serverseitig auf denselben Status. Das hilft FMOV-02.
2. **Der Stern überspringt die Prüfung.** `if ('*' !== $ifMatch)` bedeutet: `If-Match: *` verlangt nur Existenz. `dav.normalize_etag` lehnt den Stern vorher ab, das bleibt Pflicht.
3. **Eine Collection hat kein ETag.** `$node instanceof IFile ? $node->getETag() : null` heißt: ein Ordner liefert `null`, kein gesendeter Wert kann `null` sein, also 412 in jedem Fall. **`files_move` kann Ordner technisch nicht mit `If-Match` verschieben.** Das ist keine Entscheidung, das ist eine Eigenschaft von sabre, und sie begründet die Beschränkung auf Dateien harter als jeder Entscheid.

Das Format des Files-ETags passt dazu [VERIFIED: github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Node.php`, wörtlich]:

```php
public function getETag(): string {
    return '"' . $this->info->getEtag() . '"';
}
```

Starkes, gequotetes Validierungszeichen, exakt die Ausgabe von `dav.normalize_etag`.

### 2.2 Die Statuscodes, nach Reihenfolge im Ablauf

[VERIFIED: github.com/sabre-io/dav, `lib/DAV/Server.php`, Methode `getCopyAndMoveInfo`, wörtlich]:

```php
$overwrite = $request->getHeader('Overwrite') ?? 'T';
if ('T' == strtoupper($overwrite)) {
    $overwrite = true;
} elseif ('F' == strtoupper($overwrite)) {
    $overwrite = false;
}
// We need to throw a bad request exception, if the header was invalid
else {
    throw new Exception\BadRequest('The HTTP Overwrite header should be either T or F');
}
list($destinationDir) = Uri\split($destination);

try {
    $destinationParent = $this->tree->getNodeForPath($destinationDir);
    if (!$destinationParent instanceof ICollection) {
        throw new Exception\UnsupportedMediaType('The destination node is not a collection');
    }
} catch (Exception\NotFound $e) {
    // If the destination parent node is not found, we throw a 409
    throw new Exception\Conflict('The destination node is not found');
}

try {
    $destinationNode = $this->tree->getNodeForPath($destination);

    // If this succeeded, it means the destination already exists
    // we'll need to throw precondition failed in case overwrite is false
    if (!$overwrite) {
        throw new Exception\PreconditionFailed('The destination node already exists, and the overwrite header is set to false', 'Overwrite');
    }
} catch (Exception\NotFound $e) {
    // Destination didn't exist, we're all good
    $destinationNode = false;
}

$requestPath = $request->getPath();
if ($destination === $requestPath) {
    throw new Exception\Forbidden('Source and destination uri are identical.');
}
if (substr($destination, 0, strlen($requestPath) + 1) === $requestPath.'/') {
    throw new Exception\Conflict('The destination may not be part of the same subtree as the source path.');
}
```

und der Erfolgsfall [VERIFIED: github.com/sabre-io/dav, `lib/DAV/CorePlugin.php`, Methode `httpMove`, wörtlich]:

```php
// If a resource was overwritten we should send a 204, otherwise a 201
$response->setHeader('Content-Length', '0');
$response->setStatus($moveInfo['destinationExists'] ? 204 : 201);
```

Daraus die vollständige Tabelle der Antworten auf die vier Fälle der Frage, plus die übrigen:

| Fall | Status | Woher | Quelle |
|---|---|---|---|
| Quelle seit dem Lesen verändert (`If-Match` veraltet) | **412** | `checkPreconditions`, vor allem anderen | sabre `Server.php` |
| Quelle gelöscht, `If-Match` gesetzt | **412** | `checkPreconditions` | sabre `Server.php` |
| `If-Match` auf einem Ordner | **412** (immer) | `$node instanceof IFile ? ... : null` | sabre `Server.php` |
| Ziel vorhanden, `Overwrite: F` | **412** | `getCopyAndMoveInfo` | sabre `Server.php` |
| Ziel vorhanden, kein `Overwrite`-Kopf | **204** und das alte Ziel ist weg | `httpMove`, Default `'T'` | sabre, CalDAV-Messung bestätigt (`docs/spike-tasks.md` 4.2: Ziel landet im Papierkorb) |
| **Zielordner fehlt** | **409** | `Exception\Conflict('The destination node is not found')` | sabre `Server.php` |
| Zielordner existiert, ist aber keine Collection | 415 | `UnsupportedMediaType` | sabre `Server.php` |
| Ziel gleich Quelle | 403 | `Forbidden('Source and destination uri are identical.')` | sabre `Server.php` |
| Ziel im Unterbaum der Quelle | 409 | `Conflict` | sabre `Server.php` |
| Kein `Destination`-Kopf | 400 | `BadRequest('The destination header was not supplied')` | sabre `Server.php` |
| `Overwrite` weder T noch F | 400 | `BadRequest` | sabre `Server.php` |
| Erfolg auf freiem Namen | **201** | `httpMove` | sabre `CorePlugin.php` |
| **Datei gesperrt** | **423** | `LockedException` aus `View::rename` wird zu `FileLocked` | Nextcloud, siehe 2.3 |
| **Kontingent überschritten** | **507** | `QuotaPlugin::beforeMove` | Nextcloud, siehe 2.4 |
| Zielordner nicht beschreibbar | **403** | `Directory::moveInto` | Nextcloud, siehe 2.3 |
| Zielordner für den Nutzer unsichtbar | **409** (nicht 403) | `getNodeForPath` wirft `NotFound`, daraus wird `Conflict` | sabre `Server.php` |

Der letzte Punkt ist für FMOV-02 wichtig: ein Ziel, das der Nutzer nicht sehen darf, antwortet wie ein fehlendes Ziel. Der Server baut hier von sich aus kein Orakel.

### 2.3 Die Nextcloud-Seite: Berechtigungen und Sperren

[VERIFIED: github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Directory.php`, Methode `moveInto`, Tag `v35.0.0`, wörtlich]:

```php
try {
    $sameFolder = ($sourceDir === $destinationDir);
    // if we're overwriting or same folder
    if ($targetNodeExists || $sameFolder) {
        // note that renaming a share mount point is always allowed
        if (!$this->fileView->isUpdatable($destinationDir) && !$isMovableMount) {
            throw new \Sabre\DAV\Exception\Forbidden();
        }
    } else {
        if (!$this->fileView->isCreatable($destinationDir)) {
            throw new \Sabre\DAV\Exception\Forbidden();
        }
    }

    if (!$sameFolder) {
        // moving to a different folder, source will be gone, like a deletion
        // note that moving a share mount point is always allowed
        if (!$this->fileView->isDeletable($sourcePath) && !$isMovableMount) {
            throw new \Sabre\DAV\Exception\Forbidden();
        }
    }

    $fileName = basename($destinationPath);
    try {
        $this->fileView->verifyPath($destinationDir, $fileName);
    } catch (InvalidPathException $ex) {
        throw new InvalidPath($ex->getMessage());
    }

    $renameOkay = $this->fileView->rename($sourcePath, $destinationPath);
    if (!$renameOkay) {
        throw new \Sabre\DAV\Exception\Forbidden('');
    }
} catch (StorageNotAvailableException $e) {
    throw new ServiceUnavailable($e->getMessage(), $e->getCode(), $e);
} catch (ForbiddenException $ex) {
    throw new Forbidden($ex->getMessage(), $ex->getRetry(), $ex);
} catch (LockedException $e) {
    throw new FileLocked($e->getMessage(), $e->getCode(), $e);
}
```

Daraus drei Dinge:

1. **Verschieben braucht zwei Rechte, Umbenennen nur eines.** Ein echtes Verschieben (`!$sameFolder`) verlangt `isCreatable` am Ziel **und** `isDeletable` an der Quelle, weil die Quelle verschwindet, "like a deletion". Ein Umbenennen im selben Ordner verlangt nur `isUpdatable`. Siehe 3.2.
2. **Die Sperre wird zu 423.** `LockedException` wird `FileLocked`, und die trägt den Status explizit [VERIFIED: github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Exception/FileLocked.php`, wörtlich]:

```php
public function getHTTPCode() {
    return 423;
}
```

Die Sperre kommt dabei nicht vom DAV-Plugin: `LockPlugin` sperrt ausdrücklich nur bei PUT [VERIFIED: `apps/dav/lib/Connector/Sabre/LockPlugin.php`, wörtlich: `if ($request->getMethod() !== 'PUT') { return; }`]. Beim MOVE sperrt die Dateischicht selbst [VERIFIED: github.com/nextcloud/server, `lib/private/Files/View.php`, Methode `rename`, Tag `v35.0.0`, wörtlich]:

```php
$this->lockFile($source, ILockingProvider::LOCK_SHARED, true);
try {
    $this->lockFile($target, ILockingProvider::LOCK_SHARED, true);
```

mit späterem `changeLock(..., LOCK_EXCLUSIVE, true)` auf beide Seiten. Eine Sperre auf **Quelle oder Ziel** führt also zu 423.

3. **`rename` kann still `false` liefern.** Dann wird daraus `Forbidden('')`, also ein 403 **mit leerer Meldung**. Das ist der Sammelzweig für alles, was die Dateischicht nicht als Exception meldet. Ein 403 beim MOVE sagt deshalb nicht zwingend "kein Recht".

### 2.4 Kontingent, und hier liegt der einzige Versionsunterschied

[VERIFIED: github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/QuotaPlugin.php`, Tag `v35.0.0`, wörtlich]:

```php
$server->on('beforeWriteContent', [$this, 'beforeWriteContent'], 10);
$server->on('beforeCreateFile', [$this, 'beforeCreateFile'], 10);
$server->on('method:MKCOL', [$this, 'onCreateCollection'], 30);
$server->on('beforeMove', [$this, 'beforeMove'], 10);
$server->on('beforeCopy', [$this, 'beforeCopy'], 10);
```

```php
public function beforeMove(string $sourcePath, string $destinationPath): bool {
    $sourceNode = $this->server->tree->getNodeForPath($sourcePath);
    if (!$sourceNode instanceof IFile) {
        return true;
    }

    try {
        // The final path is not known yet, check quota on the parent of the destination
        $quotaPath = $this->getPathForDestination($destinationPath);
    } catch (\Exception $e) {
        // Optionally log: e.g. ('Quota check failed during beforeMove: ' . $e->getMessage());
        return true;
    }

    return $this->checkQuota($quotaPath, $sourceNode->getSize());
}
```

und [VERIFIED: ebenda, Methode `checkQuota`, wörtlich]:

```php
if ($length > $freeSpace) {
    $msg = $isDir
        ? "Insufficient space in $normalizedPath. Cannot create directory"
        : "Insufficient space in $normalizedPath";
    throw new InsufficientStorage($msg);
}
```

Beachte außerdem: `if ($freeSpace === false || $freeSpace < 0) { return true; }`. Ein unbekanntes oder unbegrenztes Kontingent lässt den MOVE durch.

**Der Versionsunterschied.** `diff` der Methode `beforeMove` zwischen den Tags:

| Nextcloud | erste Zeile der Methode | Wirkung |
|---|---|---|
| **32.0.0** | `if (!$sourceNode instanceof FutureFile) { return true; }` | Nur Chunk-Zusammenbau wird geprüft. Ein MOVE einer normalen Datei wird **nicht** auf das Kontingent geprüft. **Kein 507.** |
| **33.0.0** | `if (!$sourceNode instanceof IFile) { return true; }` | **Jede** Datei wird geprüft. 507 möglich. |
| **34.0.0** | identisch zu 33 | identisch |
| **35.0.0** | identisch zu 33 | identisch |

`diff` der Methode `moveInto` in `Directory.php` über dieselben Tags zeigt nur die Umbenennung der Schnittstelle `MoveableMount` zu `IMovableMount` (ab 34) und eine entfernte Leerzeile. **Kein Verhaltensunterschied.**

### 2.5 Die sabre-Version, und warum kein `Depth`-Kopf mitgehen darf

Nextcloud 32 und 35 binden beide `"sabre/dav": "^4.7.0"` ein. Der aktuelle Stand des `master` ist 4.7.1 [VERIFIED: github.com/sabre-io/dav, `lib/DAV/Version.php`: `public const VERSION = '4.7.1';`]. Ein `diff` von 4.7.0 gegen `master` zeigt:

- `checkPreconditions`: nur eine Umstellung der `If-None-Match`-Verzweigung (GET gibt 304 statt in den `else`-Zweig zu laufen). **Kein Verhaltensunterschied für `If-Match`.**
- `getCopyAndMoveInfo`: 4.7.1 hat eine **neue** Prüfung des `Depth`-Kopfs ergänzt (`The HTTP Depth header may only be "infinity", 0 or a positive integer`).
- `httpMove`: 4.7.1 lehnt jedes `Depth` außer `infinity` mit 400 ab (`The HTTP Depth header must only contain "infinity" for MOVE`).

Weil der Default bei fehlendem Kopf `'infinity'` ist, ist der sichere Weg auf **beiden** Patchständen derselbe: **keinen `Depth`-Kopf senden.** `tasks.move_todo` tut das bereits nicht. Die Messung sollte die eingesetzte sabre-Version der Testinstanzen festhalten, damit der Befund zuordenbar bleibt.

---

## 3. Entscheidungsrelevante Eigenheiten

### 3.1 Notes: Umbenennen passiert im Server, nicht bei uns

Siehe 1.7. Zusammengefasst als Entscheidungsgrundlage:

| Gesendetes Feld | Serverseitige Nebenwirkung | Vertragstor sieht es? |
|---|---|---|
| `content` | nur `putContent`, plus Speicherprüfung | ja, ist ein reiner Write |
| `modified` | `touch` auf die Datei | ja |
| `favorite` | Tag-Pflege, kein Dateizugriff | ja |
| `title` | **Datei umbenennen**, Ordner anlegen, Anhangsordner mitziehen, alten Ordner rekursiv löschen wenn leer | **nein**, passiert im PHP der Notes-App |
| `category` | dasselbe wie `title` | **nein** |

Das Vertragstor `tests/contract/test_no_destructive_calls.py` prüft **unseren** Quelltext auf MOVE, DELETE, COPY und PROPPATCH. Ein serverseitiger MOVE plus DELETE, den ein harmloser `PUT` mit zwei JSON-Feldern auslöst, ist für das Tor unsichtbar. Darum ist "nur `content`" nicht nur die schlanke, sondern auch die ehrliche Variante: sie macht die Zusage des Tors wieder wahr.

### 3.2 Files: Umbenennen ist der leichtere Fall, nicht der schwerere

Der Befund aus `Directory::moveInto` dreht die Intuition um. Für die offene Owner-Entscheidung ist das die harte Faktenlage:

| | Umbenennen (gleicher Ordner) | Verschieben (anderer Ordner) |
|---|---|---|
| geprüftes Recht am Ziel | `isUpdatable($destinationDir)` | `isCreatable($destinationDir)` |
| geprüftes Recht an der Quelle | keines | `isDeletable($sourcePath)` |
| Kommentar im Code | `// if we're overwriting or same folder` | `// moving to a different folder, source will be gone, like a deletion` |
| Risiko aus Sicht des Nutzers | Datei bleibt, wo sie ist, Name ändert sich | Datei verlässt ihren Ordner, Nextcloud behandelt das wie ein Löschen am alten Ort |

Nextcloud selbst stuft das Verschieben also als das **riskantere** ein, weil es an der Quelle ein Löschrecht verlangt. Das spricht nicht dafür, Umbenennen zu verbieten, während Verschieben erlaubt wird. Es spricht dafür, die Entscheidung bewusst zu treffen statt sie aus der alten Formulierung des Vertragstors abzuleiten.

Was dabei gleich bleibt, egal wie entschieden wird: `Overwrite: F` plus `If-Match` plus "nur 201 gilt" deckt beide Fälle, und ein Umbenennen auf einen belegten Namen antwortet mit demselben 412 wie ein Verschieben auf ein belegtes Ziel. Zusatzaufwand für das Umbenennen: null in der Transportschicht, nur in der Argumentprüfung und in der Beschreibung.

**Empfehlung an den Owner (Claude-Ermessen, nicht gesetzt):** Beim Verschieben bleiben. Die Zusage in #52 spricht vom Verschieben, die Werkzeugbeschreibung bleibt kürzer (`MAX_TOOL_BYTES` ist knapp: 26394 von 30000 Bytes bei allen Schaltern an, Stand 0.10.1), und der Satz im Vertragstor muss dann nur um die dritte MOVE-Heimat erweitert werden statt in seiner Aussage gedreht. Umbenennen lässt sich jederzeit als eigenes Werkzeug nachlegen, wenn ein Melder danach fragt.

### 3.3 Das Existenz-Orakel, das der Server nicht verhindern kann

FMOV-02 verlangt, dass veraltete Quelle, belegtes Ziel, getaggte Quelle und getaggtes Ziel denselben Satz bekommen. Der Server liefert dafür eine gute Ausgangslage (412 in allen Serverfällen, 409 für unsichtbares Ziel), aber nicht die ganze Strecke:

- `checkPreconditions` läuft **vor** der Zielprüfung. Ein Aufrufer mit einem frischen, selbst gelesenen ETag bekommt ein 412 also **nur** dann, wenn das Ziel belegt ist. Damit erfährt er die Existenz des Ziels, obwohl er es vielleicht nicht sehen darf.
- Die sabre-Meldungstexte unterscheiden die Fälle wörtlich (`none of the specified ETags matched` gegen `The destination node already exists, and the overwrite header is set to false`).

Beides zusammen heißt: **die Gleichheit der Antwort muss von unserer Seite kommen, nicht vom Server.** Konkret: (1) Sichtprüfung des Ziels vor dem Request, fail-closed ohne jeden Request bei nicht prüfbarer Sicht, (2) derselbe `ConflictError`-Satz für 412, 409, 404 und 403, (3) der sabre-Meldungstext wird **nie** in die Werkzeugantwort übernommen. Punkt 3 unterscheidet sich von `tasks.move_todo`, das bei CalDAV Listennamen nennen darf, weil dort die Sichtbarkeit vorab aus der Discovery feststeht.

---

## 4. Empfohlene Bauweise

### 4.1 Standard-Stack

Keine neuen Pakete. Beide Werkzeuge kommen mit dem vorhandenen Bestand aus:

| Baustein | Woher | Zweck |
|---|---|---|
| `httpx.AsyncClient` | vorhanden | ein Request je Write, kein Retry |
| `dav.normalize_etag` | `nextcloud/clients/dav.py`, Zeilen 956 bis 975 | passt unverändert für Notes **und** Files |
| `tasks.move_todo` | `nextcloud/clients/tasks.py`, Zeilen 555 bis 586 | Blaupause für den MOVE, inklusive "nur 201 gilt" und "kein eigener Timeout" |
| `tools/files._update_preconditions` | `tools/files.py`, Zeilen 1246 bis 1290 | Blaupause für die Vorprüfung, inklusive `_changed_this_second` und dem einen Konfliktsatz |
| `ocs.parse_app_json` | `nextcloud/clients/ocs.py`, Zeile 182 | Notes antwortet als App-Route, nicht als OCS-Hülle (Fallgrube 9) |
| `errors.ConflictError` | vorhanden | der eine Konfliktsatz beider Werkzeuge |

**Package Legitimacy Audit:** entfällt. Diese Phase installiert kein einziges externes Paket. `pyproject.toml` bleibt unberührt.

### 4.2 Muster für `notes_update`

```python
# Blueprint: tools/files._update_preconditions + clients/tasks._check_change
# 1. Check the switch (NC_MCP_NOTES_UPDATE); without it the tool does not exist
# 2. Normalize the ETag BEFORE anything leaves this process
wanted = dav.normalize_etag(etag)          # '"be284e00..."' from 'be284e00...'
# 3. Read first (same visibility, tag and path checks as notes_read), compare the
#    ETag, and rule out the "same second" from 'modified' against the Date header
#    (fail-closed when either is missing)
# 4. Exactly one PUT, exactly one field in the body
response = await client.put(
    api_url(creds, f"/notes/{note_id}"),
    json={"content": content},             # no title, no category: see 1.7
    headers={**_HEADERS, "Content-Type": "application/json", "If-Match": wanted},
    auth=creds.auth(),
)
# 5. 200 -> success; the new ETag comes from the BODY (PUT sends no ETag header)
#    412 -> ConflictError; the body is discarded (it carries the full content)
#    404 -> the very same ConflictError (no existence oracle)
#    403 -> readonly note; 423 -> locked; 507 -> out of space
```

### 4.3 Muster für `files_move`

```python
# Blueprint: clients/tasks.move_todo, word for word including its comments
etag = dav.normalize_etag(etag)
response = await client.request(
    "MOVE",
    dav.file_url(creds, source),
    headers={
        "Destination": dav.file_url(creds, destination),
        "Overwrite": "F",
        "If-Match": etag,
    },
    auth=creds.auth(),
)
# no Depth header (sabre 4.7.1 rejects anything but infinity; the default is infinity)
# no timeout of its own around the write (pitfall 4)
# only 201 is success. A 204 means the server replaced the destination in spite of
# Overwrite: F, and that is reported loudly, never as success.
```

Vor dem Request, fail-closed und ohne jeden Request bei nicht prüfbarer Sicht:

1. Quelle ist eine Datei, kein Ordner (Ordner scheitern an `If-Match` ohnehin immer, aber mit einer unbrauchbaren Meldung).
2. Quelle sichtbar, nicht getaggt, innerhalb `NC_MCP_FILES_ROOT`, ETag passt, nicht "gleiche Sekunde".
3. Zielordner vorhanden, sichtbar, nicht getaggt, innerhalb `NC_MCP_FILES_ROOT`, beschreibbar.
4. Zielname im Zielordner frei (`Overwrite: F` ist der Gürtel, die Vorprüfung der Hosenträger, damit der 412 nicht erst vom Server kommt und damit kein Orakel entsteht).

### 4.4 Was nicht selbst gebaut wird

| Problem | Nicht bauen | Stattdessen | Warum |
|---|---|---|---|
| ETag-Normalisierung für Notes | eigener Notes-Normalisierer | `dav.normalize_etag` | Das Notes-Vergleichsformat (`'"' . etag . '"'`) ist exakt die Ausgabe dieser Funktion |
| Konfliktauflösung für Notes | Merge nach dem Vorbild der API-Doku (diff-match-patch) | 412 an den Aufrufer melden, der liest neu | Die Doku richtet sich an Notizclients mit lokalem Zustand. Ein MCP-Server hat keinen lokalen Zustand zu mergen, und ein Automerge wäre ein stiller Write |
| Umbenennen und Kategorisieren von Notizen | `title` und `category` im PUT mitschicken | weglassen | Löst serverseitig MOVE, Ordner anlegen und rekursives Löschen leerer Ordner aus (1.7) |
| Ordner verschieben | `files_move` für Collections öffnen | Dateien only | `If-Match` kann auf einer Collection nie passen (2.1) |
| Retry bei 423 | eigene Warteschleife | einmal melden | Notes wartet serverseitig schon bis zu vier Sekunden (1.5); ein zweiter Versuch von außen verdoppelt das und verletzt "ein Request je Write" |
| Zielordner anlegen | `MKCOL` im MOVE-Pfad | fehlender Ordner ist ein Konflikt | FMOV-01 verlangt einen **vorhandenen** Zielordner; `folders_create` existiert bereits als eigenes Werkzeug |

---

## 5. Häufige Fallen

### Falle 1: Der blanke ETag aus dem JSON passt nicht in den Kopf
**Was schiefgeht:** `If-Match: be284e00488c61c101ee28309d235e0b` wird von Notes **nie** akzeptiert, weil der Server `'"' . $etag . '"'` vergleicht. Ergebnis: 412 bei jedem Versuch, obwohl der ETag stimmt.
**Warum:** Das JSON-Feld `etag` ist blank, der HTTP-Kopf `ETag` ist gequotet, beide tragen denselben Wert.
**Vermeiden:** `dav.normalize_etag` auf jeden eingehenden Wert, immer. Und `notes_read` die **gequotete** Form ausliefern, damit ein Modell nicht zwischen zwei Formaten wählen muss.
**Warnzeichen:** 412 im allerersten Live-Test, unmittelbar nach einem frischen Lesen.

### Falle 2: Kein `If-Match` heißt bei Notes nicht "vorsichtig", sondern "überschreibe"
**Was schiefgeht:** `if ($ifMatch)` überspringt die Prüfung still. Ein vergessener Kopf überschreibt den fremden Stand ohne jede Meldung.
**Vermeiden:** Der Kopf wird im Client gesetzt, nicht im Tool-Layer durchgereicht, und ein Negativtest belegt, dass er in jedem Aufruf steht.
**Warnzeichen:** Ein Test, der ohne ETag arbeitet und trotzdem grün ist.

### Falle 3: Der 412-Rumpf von Notes trägt den vollen Inhalt
**Was schiefgeht:** Die Konfliktantwort ist die ganze Notiz, `content` eingeschlossen. Landet sie im Log, im Audit-Eintrag oder in der Fehlermeldung, ist der Inhalt draußen.
**Vermeiden:** Den Rumpf im 412-Zweig verwerfen, bevor irgendetwas daraus gelesen wird. Negativtest mit einer Kanarien-Zeichenkette im Inhalt.
**Warnzeichen:** Eine Fehlermeldung, die länger ist als ein Satz.

### Falle 4: Der MOVE prüft `If-Match` vor dem Ziel, nicht nachher
**Was schiefgeht:** Man schließt aus 412 auf "Ziel belegt" und baut die Meldung entsprechend. Tatsächlich kann 412 auch "Quelle veraltet" oder "Quelle weg" heißen, und welcher Fall es war, verrät nur der sabre-Text, den wir nicht weiterreichen dürfen.
**Vermeiden:** Ein Satz für alle. Die Unterscheidung macht der Aufrufer durch erneutes Lesen, nicht die Meldung.

### Falle 5: 204 auf einen MOVE ist kein Erfolg
**Was schiefgeht:** `httpMove` antwortet `destinationExists ? 204 : 201`. Ein 204 trotz `Overwrite: F` bedeutet, dass der Kopf nicht angekommen ist (Proxy) oder der Server ihn ignoriert hat, und dann liegt das vorherige Ziel im Papierkorb. Bei CalDAV wurde genau das gemessen (`docs/spike-tasks.md` 4.2, `ueberschrieben=ja altes_ziel=papierkorb`).
**Vermeiden:** Wie `tasks.move_todo`: nur 201 ist Erfolg, 204 wird laut gemeldet.

### Falle 6: Auf Nextcloud 32 gibt es kein 507 beim MOVE, auf 33 bis 35 schon
**Was schiefgeht:** Ein Test, der 507 auf 32 erwartet, schläft; ein Produktcode ohne 507-Zweig fällt auf 35 in den Sammelsatz.
**Vermeiden:** Zweig bauen, auf beiden Rändern messen, den Unterschied in der Spike-Doku festhalten.
**Warnzeichen:** Ein Kontingenttest, der nur auf einer Instanz lief.

### Falle 7: Ein skipif-Test auf eine fehlende Instanz schläft in CI
Bekannte Lehre vom 18.12. Gilt hier doppelt, weil beide Werkzeuge nur gegen eine echte Instanz belegbar sind. Der Live-Beweis gehört in die Spike-Doku mit Rohmessungen, nicht in einen bedingten pytest.

### Falle 8: Die Werkzeugzahl steht an mehr Stellen, als man denkt
Regel vom 06.12.: Bei jeder Änderung der Werkzeugzahl alle Stellen in allen drei READMEs anfassen und die Zahl vorher **messen**, nicht schätzen. Stand 0.10.1: 28 Werkzeuge per Vorgabe, 35 mit allen Schaltern an, Budget 19571 beziehungsweise 26394 Bytes bei einer Decke von 30000. Zwei neue Werkzeuge gehen in die Zahl "mit allen Schaltern an", nicht in die Vorgabe-Zahl, und der Kanarie-Lauf muss die neue Zahl kennen.

---

## 6. Sicherheitsdomäne

`security_enforcement` ist in `.planning/config.json` nicht gesetzt, gilt also als an.

### Betroffene ASVS-Kategorien

| ASVS | Betroffen | Standardmaßnahme in dieser Phase |
|---|---|---|
| V4 Access Control | ja | Durchgriff bleibt: beide Werkzeuge arbeiten nur im Kontext des angemeldeten Nutzers. Zusätzlich Sicht-, Tag- und Wurzelprüfung vor jedem Write, fail-closed |
| V5 Input Validation | ja | `dav.normalize_etag` (genau ein starker ETag), `_path_id` für Notiz-IDs, `dav.safe_path` für Quelle und Ziel |
| V7 Error Handling and Logging | ja | Ein Konfliktsatz für alle Konfliktursachen, kein Weiterreichen von Servermeldungen, nur `reason` darf in ein Log (T-18-01) |
| V8 Data Protection | ja | Der 412-Rumpf von Notes trägt den Inhalt und wird verworfen; `notes_read` bekommt den ETag, ohne dass ein Inhaltsfeld in den Audit-Eintrag gerät (NUPD-02) |
| V2, V3, V6 | nein | Keine eigene Anmeldung, keine Sitzung, keine eigene Kryptografie in dieser Phase |

### Bedrohungsmuster

| Muster | STRIDE | Gegenmaßnahme |
|---|---|---|
| Verlorenes Update: fremder Stand wird still überschrieben | Tampering | `If-Match` ist Pflicht, Stern, Leerwert, schwache Validierungszeichen und Listen werden vor dem Request abgelehnt |
| Existenz-Orakel: aus der Antwort auf verborgene Dateien schließen | Information Disclosure | Ein Satz für 412, 409, 404, 403; Sichtprüfung vorab; sabre-Text nie weiterreichen |
| Inhaltsleck über die Konfliktantwort | Information Disclosure | 412-Rumpf verwerfen, Kanarien-Negativtest |
| Stiller Löschvorgang über `notes_update` mit `category` | Tampering, Denial | Nur `content` schreiben; Begründung in 1.7 und im neuen Wortlaut des Modulkopfs |
| MOVE überschreibt ein belegtes Ziel | Tampering | `Overwrite: F`, nur 201 gilt, 204 wird laut gemeldet |
| Ersetztes Versprechen wird nur überschrieben statt ersetzt | Repudiation | NUPD-02 verlangt den neuen Wortlaut plus Eintrag im Bedrohungsmodell samt Gegenmaßnahme; T-01-41 wird nicht gelöscht, sondern fortgeschrieben |

### Was am Versprechen in `nextcloud/clients/notes.py` ersetzt werden muss

Heute steht dort (Zeilen 13 bis 15):

> There is deliberately no update and no delete function. The server promise is that it cannot overwrite or remove anything, and the cheapest way to keep a promise like that is to never write the code that could break it (TOOL-09, threat T-01-41).

Der neue Wortlaut muss nach NUPD-02 drei Dinge nennen: dass es ein Update gibt, dass es weiterhin kein Löschen gibt, und wodurch das Update eingegrenzt ist. Die Recherche liefert dafür die präzise Grenze: ein Update, das **nur `content`** schreibt, betritt `setTitleCategory` nicht und damit weder den MOVE noch das rekursive Löschen leerer Kategorieordner. Diese Begründung gehört in den Kopf, nicht nur die Behauptung.

---

## 7. Stand der Technik

| Früher | Heute | Seit | Bedeutung |
|---|---|---|---|
| Notes-API ohne Konfliktschutz | `etag`-Attribut, `ETag`-Kopf, `If-Match`, 412 | API 1.2, Notes 4.1, Juni 2021 | Die Zusage #58 ist mit einem standardkonformen Muster erfüllbar, kein Eigenbau |
| Notes benennt Dateien automatisch nach dem Inhalt um | Titel und Dateiname getrennt, kein Auto-Rename nach Inhalt | API 1.0, Notes 3.3, Mai 2020 | Der Titel ist seitdem ein eigenes, schreibbares Feld, und genau deshalb löst er den Rename aus |
| Anhänge in einem gemeinsamen Ordner | Anhänge in einem notizeigenen Ordner, per API löschbar | Notes 6.1, ohne neue API-Version | `moveAttachmentFolder` zieht beim Rename mit; ein weiterer Grund, `title` nicht zu schreiben |
| Kontingentprüfung beim MOVE nur für Chunk-Zusammenbau | Kontingentprüfung für jede Datei | Nextcloud 33 | Der 507-Zweig wird ab 33 gebraucht |
| Docker Socket Proxy als Deploy-Ziel | HaRP | Nextcloud 32 | Der Produktionsweg der Messung muss über HaRP laufen, wie in Phase 30 |

**Veraltet und nicht mehr nutzen:**

- `PUT /notes/{id}` ohne `If-Match`: überschreibt bedingungslos, obwohl die Doku den Kopf als "strongly recommended" führt.
- `updateAutoTitle` in `NotesApiController`: trägt `@deprecated this was used in API v0.2 only, use #update() instead`.

---

## 8. Umgebung

| Abhängigkeit | Gebraucht für | Verfügbar | Fallback |
|---|---|---|---|
| Laufende Nextcloud 35 mit Notes 6.1.x | MEAS-01 oberer Rand, Live-Beweis | vorhanden (`compose.nc35.yml`, `docs/nc35-evidence.md`) | keiner, ohne Messung gilt nichts |
| Laufende Nextcloud 32 mit Notes 5.0.x | MEAS-01 unterer Rand, Kontingentunterschied | zu prüfen, Compose-Datei für 32 nicht im Baum gesehen | Notes 4.13.1 läuft auf 28 bis 34 und wäre die Alternative auf 32 |
| Nextcloud 34 (bereits für 0.10.1 genutzt) | Mittelfeld | vorhanden laut `docs/store-submission.md` | ersetzt 32 **nicht**, weil der Kontingentunterschied genau zwischen 32 und 33 liegt |
| HaRP-Weg (`http://caddy`) | Produktionsweg der Messung | in Phase 30 gemessen, Muster vorhanden | keiner |
| `exapp_impersonation.log` | Positivkontrolle "Nextcloud nennt das Konto" | in Phase 30 genutzt | keiner |
| Zweiter Messnutzer plus Freigaben mit und ohne Schreibrecht | 403/404-Unterscheidung, readonly-Notiz | in Phase 30 aufgebaut (`spike30a`, `spike30b`) | keiner |

---

## 9. Annahmen-Protokoll

Alles, was in diesem Dokument **nicht** aus Code oder Doku belegt ist. Jede Zeile ist eine Messaufgabe, nicht ein Befund.

| # | Annahme | Abschnitt | Risiko, wenn falsch |
|---|---|---|---|
| A1 | Der `ETag`-Kopf der Notes-GET-Antwort kommt unverändert durch HaRP und den Reverse Proxy beim Connector an | 1.2 | `notes_read` liefert keinen ETag, `notes_update` ist unbaubar wie geplant. Umgehung: ETag aus dem Rumpf nehmen, der denselben Wert trägt |
| A2 | Unter AppAPI-Impersonation verhält sich die Notes-API genauso wie unter App-Passwort | 1.2 | Der ExApp-Pfad bräuchte eine Sonderbehandlung. Bei CalDAV war es gleich (`docs/spike-tasks.md`, `IF-MATCH GLEICH appapi_basic=ja`) |
| A3 | Der Notes-ETag wechselt auch bei zwei Inhaltsänderungen in derselben Sekunde | 1.3 | `_changed_this_second` wäre für Notes nicht nur Vorsicht, sondern Pflicht, und ohne sie wäre NUPD-01 verletzt |
| A4 | Ein `PUT` mit nur `content` im Rumpf lässt Titel, Kategorie und Dateipfad unberührt | 1.7, 4.2 | Die Eingrenzung des Versprechens trägt nicht, und `notes_update` löst doch MOVE und Ordnerlöschen aus |
| A5 | Die 412-Antwort von Notes fällt in unserem Client nicht in einen Zweig, der den Rumpf in Text verwandelt | 1.4 | Inhaltsleck. `parse_app_json` liest `payload.get("message")`, eine Notiz hat kein solches Feld, aber gemessen ist das nicht |
| A6 | `If-Match` auf einem Files-MOVE verhält sich wie bei CalDAV: aktuell 201, veraltet 412, nichts verschoben | 2.1 | Die Zusage #52 ist nicht wie geplant baubar und muss gegenüber budachst korrigiert werden |
| A7 | Ein belegtes Ziel mit `Overwrite: F` antwortet auf Files mit 412 und lässt beide Seiten unverändert | 2.2 | Ein Überschreiben im Files-Baum, also genau der destruktive Write, den es nicht geben darf |
| A8 | Ein fehlender Zielordner antwortet auf Files mit 409 | 2.2 | Ein anderer Status fällt in den Sammelsatz |
| A9 | Eine gesperrte Quelle oder ein gesperrtes Ziel antwortet mit 423, und wie lange der Server dafür braucht | 2.3 | Falscher Timeout, "Ausgang unbekannt" statt klarer Meldung |
| A10 | Auf 33 bis 35 löst ein MOVE in ein Ziel mit zu wenig freiem Platz 507 aus, auf 32 nicht | 2.4 | Schlafender Test oder fehlender Zweig |
| A11 | Der ETag und die Datei-ID überleben den Files-MOVE (bei CalDAV blieb der ETag gleich) | 2.2 | Folgeaufrufe mit dem alten ETag scheitern unerwartet |
| A12 | Nextcloud 32 ist als Messinstanz verfügbar oder herstellbar | 8 | Der Kontingentunterschied bleibt unbelegt, und damit MEAS-01 unvollständig |
| A13 | Die Testinstanzen fahren sabre/dav 4.7.0 oder 4.7.1, nicht etwas Älteres aus einem Distributionspaket | 2.5 | Die Depth-Aussage und die Zuordnung der Befunde hängen in der Luft |

---

## 10. Offene Fragen für die Messung

Das ist der Auftrag an den Spike aus MEAS-01. Jeder Punkt ist einzeln messbar: Befehl, erwartete Antwort, Gegenprobe. Vorbild für Form und Strenge ist `docs/spike-tasks.md` (Abbruchkriterium als Funktion, Positivkontrolle je Messung, Rohzeilen in `raw/`). Ziel der Ablage: `docs/spike-notes-move.md` plus `raw/`.

Alle Messungen laufen **zweimal**: unter AppAPI-Impersonation und unter App-Passwort, und die Gleichheit wird wie in Phase 30 als eine Zeile `... GLEICH appapi_basic=ja` festgehalten. Und sie laufen auf **zwei** Instanzen: 32 (Notes 5.0.2) und 35 (Notes 6.1.x), für die Kontingentfrage zusätzlich 33 oder 34.

### Teil A: Notes

**M-N1. Liefert `GET /notes/{id}` einen ETag-Kopf, und stimmt er mit dem Rumpffeld überein?**
*Befehl:* `GET /index.php/apps/notes/api/v1/notes/<id>` mit `Accept: application/json`, Antwortkopf und Rumpf mitschneiden.
*Erwartet:* Kopf `ETag: "<hex>"` in Anführungszeichen, Rumpffeld `etag` derselbe Hex-Wert ohne Anführungszeichen.
*Gegenprobe:* Derselbe Aufruf über den Produktionsweg (ExApp-Container gegen `http://caddy`), um auszuschließen, dass der Kopf unterwegs verloren geht. Zweite Gegenprobe: derselbe Aufruf mit falschem `APP_SECRET` liefert 401 und keinen ETag.
*Protokollzeile:* `NOTES-ETAG auth=<appapi|basic> status=200 kopf=<wert> rumpf=<wert> gleich=<ja|nein>`

**M-N2. Nimmt `PUT /notes/{id}` den gequoteten ETag an?**
*Befehl:* `PUT` mit Rumpf `{"content": "<neuer Text>"}` und `If-Match: "<etag aus M-N1>"`.
*Erwartet:* 200, der Rumpf trägt den **neuen** `etag`, ein erneutes `GET` liefert den gesendeten Text byte-gleich.
*Gegenprobe:* Derselbe `PUT` mit falschem `APP_SECRET` ändert nichts (Datenbank-Hash der Datei vorher gleich nachher).
*Protokollzeile:* `NOTES-IF-MATCH aktuell auth=<...> status=200 etag_vorher=<...> etag_nachher=<...> inhalt_neu=<ja|nein> kopf_etag_auf_put=<ja|nein>`
*Abbruchkriterium `abort_notes_if_match()`:* nicht ausgelöst nur dann, wenn Status 200, der ETag danach ein anderer ist, der Inhalt der gesendete ist, und M-N3 genau 412 liefert.

**M-N3. Lehnt `PUT` einen veralteten ETag ab?**
*Befehl:* Derselbe `PUT` noch einmal mit dem ETag aus M-N1 (jetzt veraltet).
*Erwartet:* 412, die Notiz ist danach unverändert (ETag gleich, Inhalt byte-gleich).
*Gegenprobe:* Hash des Dateiinhalts vor und nach dem Versuch gleich, über den zweiten Anmeldeweg gelesen.
*Zusatzbeobachtung, sicherheitsrelevant:* Trägt der 412-Rumpf das Feld `content`? Eine Kanarien-Zeichenkette in den Inhalt legen und nachsehen.
*Protokollzeile:* `NOTES-IF-MATCH veraltet auth=<...> status=412 unveraendert=<ja|nein> rumpf_hat_content=<ja|nein> kanarie_im_rumpf=<ja|nein>`

**M-N4. Was macht `If-Match: *`, und was macht ein fehlender Kopf? (Negativkontrollen)**
*Befehl:* Zwei `PUT` auf eine vorhandene Notiz, einmal mit `If-Match: *`, einmal ganz ohne den Kopf.
*Erwartet (aus dem Code abgeleitet, zu bestätigen):* Stern gibt 412 (er matcht nie), fehlender Kopf gibt 200 und überschreibt bedingungslos.
*Zweck:* Begründet schriftlich, warum der Kopf bei uns Pflicht ist und warum `dav.normalize_etag` den Stern ablehnt.
*Protokollzeile:* `NOTES-PUT if-match-stern status=<...> ueberschrieben=<ja|nein>` und `NOTES-PUT ohne-if-match status=<...> ueberschrieben=<ja|nein>`

**M-N5. Wechselt der Notes-ETag bei zwei Inhaltsänderungen in derselben Sekunde?**
*Befehl:* Lesen, dann zwei `PUT` mit unterschiedlichem Inhalt so schnell wie möglich hintereinander, jeweils mit dem gerade gelesenen ETag; die Serversekunde aus dem `Date`-Kopf mitschneiden. Mindestens 20 Durchgänge, damit "in derselben Sekunde" auch wirklich vorkommt.
*Erwartet (Hypothese aus 1.3):* Der ETag wechselt **immer**, weil der API-Pfad `md5($content)` erzwingt. Gegenhypothese: er bleibt gleich, dann greift die Falle von `files_update` auch hier.
*Gegenprobe:* Dieselbe Folge mit zwei Schreibvorgängen, die **denselben** Inhalt schreiben; dort muss der ETag gleich bleiben (das ist die Positivkontrolle dafür, dass der Hash wirklich vom Inhalt abhängt). Zusätzlich: der `modified`-Wert aus dem Rumpf wird mitgeschrieben, damit sichtbar wird, ob die Sekunde überhaupt dieselbe war.
*Protokollzeile:* `NOTES-SEKUNDE lauf=<n> date=<...> modified=<...> etag1=<...> etag2=<...> gewechselt=<ja|nein>` plus eine Zusammenfassung `NOTES-SEKUNDE SUMME gleiche_sekunde=<n> davon_etag_gleich=<n>`
*Was davon abhängt:* ob `_changed_this_second` für `notes_update` Pflicht (NUPD-01 wäre sonst verletzt) oder zusätzliche Vorsicht ist. Beides ist baubar, aber nur eines ist ehrlich dokumentierbar.

**M-N6. Was passiert bei einem `PUT` mit `title` oder `category`? (Belegt den Verzicht)**
*Befehl:* Auf einer **Wegwerf**-Notiz in einer Kategorie, in der sie die einzige Datei ist: `PUT` mit `{"content": "...", "category": "<neue Kategorie>"}`, Dateibaum vorher und nachher per PROPFIND auflisten.
*Erwartet (aus 1.7):* Die Datei liegt danach im neuen Kategorieordner, der neue Ordner wurde **angelegt**, der alte Kategorieordner ist **gelöscht**.
*Gegenprobe:* Dieselbe Notiz mit einer zweiten Datei im selben Ordner; dann darf der alte Ordner nicht verschwinden. Und ein `PUT` mit **nur** `content` darf den Pfad nicht anfassen (das ist die eigentliche Messung für A4).
*Protokollzeile:* `NOTES-KATEGORIE alt=<pfad> neu=<pfad> alter_ordner_danach=<vorhanden|geloescht> datei_verschoben=<ja|nein>` und `NOTES-NUR-CONTENT pfad_vorher=<...> pfad_nachher=<...> gleich=<ja|nein>`
*Zweck:* Dieser eine Messblock trägt die Entscheidung, `notes_update` auf `content` zu beschränken, und den neuen Wortlaut des Modulkopfs (NUPD-02).

**M-N7. Readonly-Notiz, gesperrte Notiz, volles Kontingent**
*Befehl:* (a) `PUT` auf eine Notiz aus einer Freigabe ohne Schreibrecht. (b) `PUT` auf eine Notiz, deren Datei durch einen parallelen Prozess gesperrt ist, mit Wanduhr-Messung. (c) `PUT` mit einem Inhalt größer als das verbleibende Kontingent.
*Erwartet:* (a) 403, Notiz beim Eigentümer unverändert. (b) 423 nach bis zu vier Sekunden (`retryIfLocked`, 5 Versuche, 1 s Pause). (c) 507.
*Gegenprobe:* (a) Lesen als Eigentümer zeigt den alten Inhalt. (b) Ein `PUT` auf die **nicht** gesperrte Nachbarnotiz im selben Lauf antwortet sofort. (c) Ein 1-KiB-`PUT` in dasselbe Konto antwortet ebenfalls 507 (Positivkontrolle, dass das Kontingent wirkt, wie in `docs/spike-tasks.md` M1.5).
*Protokollzeile:* `NOTES-READONLY status=403 beim_eigentuemer_unveraendert=<ja|nein>`, `NOTES-SPERRE status=423 dauer_s=<...>`, `NOTES-KONTINGENT status=507 geschrieben=<ja|nein>`
*Was davon abhängt:* der HTTP-Timeout um den Write (Fallgrube 4).

**M-N8. Welche Notes-Version läuft wo?**
*Befehl:* `GET /ocs/v2.php/cloud/capabilities` und `occ app:list`, auf beiden Instanzen.
*Erwartet:* Auf 35 Notes 6.1.x, auf 32 Notes 5.0.x oder 4.13.x. Die `api_version`-Capability muss eine 1.x nennen, sonst greift `check_api_version`.
*Protokollzeile:* `NOTES-VERSION nc=<32|35> notes=<...> api_versions=<...>`

### Teil B: Files MOVE

**M-F1. MOVE einer Datei mit aktuellem `If-Match`**
*Befehl:* `MOVE /remote.php/dav/files/<user>/<quelle>` mit `Destination`, `Overwrite: F`, `If-Match: "<etag aus PROPFIND>"`, kein `Depth`.
*Erwartet:* 201, Quelle danach 404, Ziel 200, Inhalt byte-gleich, Datei-ID gleich; ob der ETag gleich bleibt, ist Beobachtung (bei CalDAV blieb er gleich).
*Gegenprobe:* Auflistung des Zielordners über den zweiten Anmeldeweg; derselbe MOVE mit falschem `APP_SECRET` verschiebt nichts; Positivkontrolle `exapp_impersonation.log` nennt den Messnutzer und `mcp_connector` für die Methode `MOVE`.
*Zusatz:* Derselbe MOVE über den Produktionsweg (ExApp-Container gegen `http://caddy`, `Destination` auf `http://caddy`).
*Protokollzeile:* `FILES-MOVE eigen auth=<...> status=201 quelle_danach=404 ziel_danach=200 fileid_gleich=<...> etag_vorher=<...> etag_nachher=<...> inhalt_gleich=<ja|nein>`
*Abbruchkriterium `abort_files_move()`:* nicht ausgelöst nur dann, wenn Status 201, Quelle danach 404, Ziel lesbar, Inhalt byte-gleich **und** M-F2 genau 412 ohne Verschiebung liefert.

**M-F2. MOVE mit veraltetem `If-Match`**
*Befehl:* Datei lesen, ändern, dann MOVE mit dem alten ETag.
*Erwartet:* 412, nichts verschoben, Quelle unverändert.
*Gegenprobe:* Datenbank- oder Hashvergleich der Quelle vorher und nachher; Auflistung des Zielordners zeigt nichts Neues.
*Protokollzeile:* `FILES-MOVE if-match-veraltet status=412 verschoben=nein quelle_unveraendert=<ja|nein> meldung=<sabre-text>`

**M-F3. MOVE auf ein belegtes Ziel, mit und ohne `Overwrite: F`**
*Befehl:* (a) mit `Overwrite: F`. (b) derselbe Aufruf ohne den Kopf, auf einer Wegwerf-Datei.
*Erwartet:* (a) 412, beide Seiten unverändert. (b) 204, das bisherige Ziel ist weg (bei CalDAV lag es im Papierkorb; für Files ist der Papierkorb der Files-App zu prüfen).
*Gegenprobe:* Hash des Zielobjekts vor und nach dem Versuch; bei (b) Nachsehen im Papierkorb.
*Protokollzeile:* `FILES-MOVE belegt-overwrite-f status=412 ueberschrieben=nein` und `FILES-MOVE belegt-ohne-kopf status=204 ueberschrieben=ja altes_ziel=<papierkorb|weg>`
*Zweck:* begründet "Overwrite F ist Pflicht" und "nur 201 gilt" schriftlich.

**M-F4. MOVE in einen fehlenden Zielordner**
*Befehl:* `Destination` zeigt in einen Ordner, den es nicht gibt.
*Erwartet:* 409 `The destination node is not found`.
*Gegenprobe:* Derselbe Aufruf, nachdem der Ordner angelegt wurde, gibt 201.
*Protokollzeile:* `FILES-MOVE ziel-ordner-fehlt status=409 verschoben=nein`

**M-F5. MOVE in einen Ordner ohne Schreibrecht und in einen unsichtbaren Ordner**
*Befehl:* (a) `Destination` in eine Freigabe ohne Schreibrecht. (b) `Destination` in einen Ordner eines anderen Nutzers, der gar nicht geteilt ist.
*Erwartet:* (a) 403 oder 404 (bei CalDAV war es 404, nicht 403). (b) 409, weil `getNodeForPath` `NotFound` wirft.
*Gegenprobe:* Lesen als Eigentümer des Zielordners zeigt, dass nichts angekommen ist.
*Protokollzeile:* `FILES-MOVE ziel-ro status=<...> verschoben=nein` und `FILES-MOVE ziel-fremd status=<...> verschoben=nein`
*Was davon abhängt:* welche Statuscodes auf denselben Konfliktsatz gemappt werden müssen (FMOV-02).

**M-F6. MOVE einer gesperrten Datei**
*Befehl:* Parallel eine Sperre auf Quelle setzen, dann MOVE; danach dasselbe mit einer Sperre auf dem Ziel.
*Erwartet:* 423 in beiden Fällen, nichts verschoben, Wanduhr-Dauer notieren.
*Gegenprobe:* Der MOVE einer nicht gesperrten Nachbardatei im selben Lauf antwortet 201.
*Protokollzeile:* `FILES-MOVE sperre=<quelle|ziel> status=423 dauer_s=<...> verschoben=nein`

**M-F7. MOVE bei überschrittenem Kontingent, auf 32 und auf 35**
*Befehl:* Kontingent des Zielorts so setzen, dass der freie Platz kleiner ist als die Dateigröße (zum Beispiel ein Group Folder oder eine Freigabe mit eigenem Kontingent), dann MOVE.
*Erwartet:* Auf 33 bis 35 **507** (`Insufficient space in <pfad>`). Auf 32 **201**, weil `beforeMove` dort nur `FutureFile` prüft.
*Gegenprobe:* Positivkontrolle wie in `docs/spike-tasks.md` M1.5: ein `PUT` von 2 KiB in dasselbe Ziel liefert 507, das Kontingent wirkt also, bevor der MOVE gemessen wird. Zweite Gegenprobe: bei unbegrenztem Kontingent (`$freeSpace < 0`) geht derselbe MOVE durch.
*Protokollzeile:* `FILES-MOVE kontingent nc=<32|33|34|35> status=<...> verschoben=<ja|nein> erwartet=<201|507>`
*Zweck:* belegt den einzigen gefundenen Versionsunterschied im Fenster 32 bis 35 und begründet den 507-Zweig.

**M-F8. MOVE eines Ordners mit `If-Match`**
*Befehl:* `MOVE` auf einen Ordner mit einem `If-Match`, das den per PROPFIND gelesenen `getetag` des Ordners trägt.
*Erwartet:* 412, nichts verschoben, weil sabre für eine Collection kein ETag einsetzt.
*Gegenprobe:* Derselbe MOVE **ohne** `If-Match` gibt 201 (Positivkontrolle, dass der Ordner grundsätzlich verschiebbar wäre und der 412 wirklich vom ETag kommt).
*Protokollzeile:* `FILES-MOVE ordner-if-match status=412 verschoben=nein` und `FILES-MOVE ordner-ohne-if-match status=201 verschoben=ja`
*Zweck:* belegt schriftlich, dass die Beschränkung auf Dateien technisch und nicht nur politisch ist.

**M-F9. Umbenennen im selben Ordner (nur wenn der Owner es erlaubt)**
*Befehl:* `MOVE` mit `Destination` im selben Ordner unter neuem Namen, mit `Overwrite: F` und `If-Match`.
*Erwartet:* 201. Auf einem Ordner, in dem der Nutzer `isUpdatable`, aber **nicht** `isCreatable` hat, müsste das Umbenennen gelingen und das Verschieben scheitern (siehe 3.2).
*Gegenprobe:* Derselbe Name, der schon belegt ist, gibt 412.
*Protokollzeile:* `FILES-MOVE umbenennen status=<...> rechte=<updatable|creatable>`
*Status:* Nur messen, wenn der Owner die offene Entscheidung zugunsten des Umbenennens trifft. Sonst entfällt der Punkt.

**M-F10. Form des `Destination`-Kopfs und die sabre-Version**
*Befehl:* `MOVE` mit `Destination` (a) als voller URL, (b) nur als Pfad, (c) mit fremdem Host. Zusätzlich die sabre-Version der Instanz feststellen (`X-Sabre-Version`-Kopf, falls `exposeVersion` an ist, sonst aus `3rdparty/composer.lock` im Container).
*Erwartet:* Bei CalDAV wurden alle drei Formen mit 201 angenommen und nur der Pfad ausgewertet. Für Files zu bestätigen. Und: sabre 4.7.0 oder 4.7.1.
*Gegenprobe:* Nach jedem Aufruf nachsehen, in welcher Instanz die Datei gelandet ist.
*Protokollzeile:* `FILES-MOVE destination=<voll|pfad|fremder-host> status=<...> ziel=<pfad>` und `SABRE version=<...> quelle=<kopf|composer.lock>`

### Teil C: Was die Messung nach Hause bringen muss

- Eine Spike-Doku `docs/spike-notes-move.md` mit allen Rohzeilen unter `raw/`, nach dem Muster von `docs/spike-tasks.md`.
- Zwei Abbruchkriterien als Funktion, nicht als Prosa: `abort_notes_if_match()` und `abort_files_move()`. Löst eines aus, wird die betroffene Zusage dem Melder gegenüber **korrigiert**, nicht umgebaut (MEAS-01), und der Befund geht mit Rohantwort an den Owner, bevor eine Zeile Produktcode entsteht.
- Für jede Messung eine Positivkontrolle, die zeigt, dass der Messaufbau überhaupt greift. Zwei gleich alte Testinstanzen sind keine Kontrolle.
- Die Belegzeilen stehen in der Datei, nicht nur in der Shell.

---

## Quellen

### Primär (HIGH, Quellcode und offizielle API-Doku, in dieser Sitzung geöffnet)

- github.com/nextcloud/notes, `docs/api/v1.md` (Tags `main`, `v6.1.2`, `v4.13.1`; `main` und `v6.1.2` sind identisch) - ETag-Kopf auf GET, `If-Match` auf PUT, 412-Rumpf, Abschnitt "Preventing lost updates and conflict solution", Titel-als-Dateiname, Kategorie-als-Ordner, Minor-Version-Tabelle
- github.com/nextcloud/notes, `lib/Controller/Helper.php` (Tags `main`, `v6.1.2`, `v6.0.2`, `v5.0.2`, `v4.13.1`) - `getNoteWithETagCheck`, `handleErrorResponse`
- github.com/nextcloud/notes, `lib/Controller/NotesApiController.php` (dieselben Tags) - `get()` mit `setETag`, `update()` mit Signatur und Feldlogik, `updateAutoTitle` als deprecated
- github.com/nextcloud/notes, `lib/Service/MetaService.php` - `update()` mit `forceUpdate=true`, `updateIfNeeded`, `generateEtag`, `generateContentEtag`, Klassenkommentar zum Datei-ETag
- github.com/nextcloud/notes, `lib/Service/Note.php` und `lib/Service/NoteUtil.php` (Tag `v6.1.2`) - `setTitleCategory`, `setCategory`, `setContent`, `deleteEmptyFolder`, `ensureSufficientStorage`, `generateFileName`
- github.com/nextcloud/notes, `lib/Service/Util.php` - `retryIfLocked(maxRetries 5, sleep 1)`
- github.com/nextcloud/notes, `appinfo/info.xml` (Tags `v4.13.1`, `v5.0.2`, `v6.0.2`, `v6.1.0`, `v6.1.2`) - Versionsfenster `nextcloud min-version/max-version`
- github.com/sabre-io/dav, `lib/DAV/Server.php` (Branch `master` = 4.7.1, Tag `4.7.0`) - `invokeMethod`, `checkPreconditions`, `getCopyAndMoveInfo`
- github.com/sabre-io/dav, `lib/DAV/CorePlugin.php` (`master`, `4.7.0`) - `httpMove`, 201 gegen 204
- github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Directory.php` (Tags `v32.0.0`, `v33.0.0`, `v34.0.0`, `v35.0.0`) - `moveInto` mit allen Berechtigungszweigen; `diff` über die vier Tags
- github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/QuotaPlugin.php` (Tags `v32.0.0`, `v33.0.0`, `v34.0.0`, `v35.0.0`) - `initialize`, `beforeMove`, `checkQuota`; der Unterschied `FutureFile` gegen `IFile`
- github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/LockPlugin.php` - sperrt nur bei PUT
- github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Exception/FileLocked.php` - `getHTTPCode()` gibt 423
- github.com/nextcloud/server, `apps/dav/lib/Connector/Sabre/Node.php` - `getETag()` gibt den gequoteten starken ETag
- github.com/nextcloud/server, `lib/private/Files/View.php` (Tag `v35.0.0`) - `rename` sperrt Quelle und Ziel
- github.com/nextcloud/server, `lib/public/AppFramework/Http/Response.php` - `ETag`-Kopf wird in Anführungszeichen gesetzt
- github.com/nextcloud/3rdparty, `composer.json` (über `nextcloud/server` Tags `v32.0.0` und `v35.0.0`) - `"sabre/dav": "^4.7.0"` in beiden

### Im Repo geöffnet (HIGH für den Ist-Zustand des Produkts)

- `src/mcp_connector/nextcloud/clients/notes.py` - der zu ersetzende Versprechenstext, Zeilen 13 bis 15
- `src/mcp_connector/nextcloud/clients/tasks.py` - `move_todo` (Zeilen 555 bis 586), `_check_change`, `_check_relocation`, `_unknown_outcome`, `_not_writable`
- `src/mcp_connector/nextcloud/clients/dav.py` - `normalize_etag` (956 bis 975), `_check_update` (978 bis 1016) mit den Zweigen 423 und 507
- `src/mcp_connector/nextcloud/clients/ocs.py` - `parse_app_json` (182), `_check_transport` (203), `_status_error` (266 bis 322), **ohne** 412-Zweig
- `src/mcp_connector/tools/files.py` - `_update_conflict` (1233), `_update_preconditions` (1246), `_changed_this_second` (1292)
- `src/mcp_connector/tools/notes.py` - `read()` (159) und die sieben ausgelieferten Felder, ohne `etag`
- `tests/contract/test_no_destructive_calls.py` - `MOVE_HOMES`, `EXPECTED_MOVE_CALLS = 2`, der Satz in Zeile 109, die Formprüfung des MOVE-Aufrufs
- `docs/spike-tasks.md` - die CalDAV-Messungen M3.x und M4.x, die hier als Vergleichsmaßstab dienen
- `docs/hardening.md`, `docs/privacy.md`, `docs/threat-model.md` - der Wortlaut zur Falle "gleiche Sekunde"
- `docs/store-submission.md` - Werkzeugzahl und Budget im Stand 0.10.1

### Nicht benutzt

Keine Blogposts, keine Forenbeiträge, keine Suchmaschinen-Zusammenfassungen. Die Frage war nach Code und Doku gestellt und ist daraus beantwortet.

---

## Metadaten

**Confidence je Bereich:**

| Bereich | Stufe | Begründung |
|---|---|---|
| Notes: ETag und If-Match existieren | HIGH | Offizielle API-Doku **und** der Vergleichscode der App, über vier ausgelieferte Tags byte-gleich |
| Notes: exaktes Kopfformat | HIGH | Drei unabhängige Codestellen (Vergleich, `setETag`, `Response::getHeaders`) |
| Notes: Rename- und Ordnerlöschzweig | HIGH | `Note::setTitleCategory` und `NoteUtil::deleteEmptyFolder` wörtlich |
| Notes: "gleiche Sekunde" greift nicht | MEDIUM | Aus `forceUpdate=true` und `md5($content)` korrekt abgeleitet, aber nicht gemessen. A3 |
| Files: If-Match wirkt auf MOVE | HIGH für den Mechanismus, LOW für das Laufzeitverhalten | `checkPreconditions` läuft nachweislich für jede Methode; für Files aber nie gemessen (CalDAV schon). A6 |
| Files: Statuscodes 412, 409, 415, 403, 400, 201, 204 | HIGH | Alle aus sabre `Server.php` und `CorePlugin.php` wörtlich |
| Files: 423 und 507 | HIGH für den Pfad, MEDIUM für die Auswirkung | Exceptions und Statuscodes belegt; ob sie unter unseren Bedingungen auslösen, ist A9 und A10 |
| Versionsunterschied 32 bis 35 | HIGH | `diff` der betroffenen Methoden über vier Tags; genau ein Unterschied gefunden |
| Alles Laufzeitverhalten | LOW | Null Messungen in dieser Sitzung. Genau dafür existiert MEAS-01 |

**Recherchedatum:** 2026-12-22
**Gültig bis:** etwa 2027-01-21 für die Codebefunde (die Notes-If-Match-Stelle ist seit mindestens Notes 4.13 unverändert, sabre 4.7.x ist stabil). Kürzer, sobald Nextcloud 36 ins Fenster kommt: die Notes-6.1-Reihe deckt bereits `max-version 36` ab, `QuotaPlugin` und `Directory::moveInto` wären dann neu zu diffen.

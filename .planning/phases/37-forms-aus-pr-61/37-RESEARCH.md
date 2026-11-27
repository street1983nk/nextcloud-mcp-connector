# Phase 37: Forms aus PR #61, Recherche

**Recherchiert:** 2026-11-27
**Domäne:** Nextcloud Forms API v3 (Forms 5.x), Rechteprüfung, neues Bundle `forms` im Connector, Review eines fremden PR
**Confidence:** HIGH für Routen und Rechte (Quelltext v5.4.4 gelesen), MEDIUM für Laufzeitverhalten unter AppAPI (nur live klärbar, Teil der Messung FORM-01)

## Summary

Die Rechte von Forms sitzen vollständig in `FormsService::getFormIfAllowed()` und `getPermissions()`; es gibt **keinen Admin-Durchgriff**: ein Administrator ohne Freigabe hat in Forms genau die Rechte eines Fremdkontos (leere Rechteliste, 403), es sei denn, das Formular ist für alle Konten freigegeben (`access.permitAllUsers`). Antworten liefert nur `GET /api/v3/forms/{formId}/submissions` (und die Einzelroute `.../submissions/{id}`); beide prüfen `canSeeResults()`, und das ist weiter als "hat das Ergebnisrecht": wer selbst eingereicht hat, kommt durch, sieht aber **nur die eigenen Antworten** (`$canSeeAllSubmissions`). Genau das zeigt auch die Ergebnisseite von Forms. Die Referenzmessung braucht deshalb sechs statt fünf Rollen (Freigabe ohne Ergebnisrecht einmal ohne, einmal mit eigener Einreichung) und eine Variante "für alle Konten freigegeben".

Der wichtigste Befund für das Review: **`forms_create` kommt ohne PATCH nicht aus.** `POST /api/v3/forms` nimmt keine Parameter (nur `fromId` zum Klonen) und legt ein Formular mit leerem Titel an; Titel und Beschreibung setzt nur `PATCH /api/v3/forms/{id}`, und `isRequired` einer Frage nur `PATCH .../questions/{qid}`. Beide PATCH-Routen sind generische Setter (`'set' . ucfirst($key)`) und dieselben Routen, über die `access` (Veröffentlichung für alle), `ownerId` (Besitzübergabe), `path`/`fileFormat` (Tabellendatei verknüpfen), `confirmationEmailEnabled` (ausgehende Mail), `state` (archivieren) und Sperren gesetzt werden. Heute gibt es im ganzen Connector keinen einzigen PATCH. Die Muss-Punkte FORM-05 und FORM-06 sind also nur mit einer **Positivliste** haltbar: PATCH nur auf die im selben Aufruf angelegten Ids, nur mit den Schlüsseln `title`, `description` (Formular) und `isRequired` (Frage), gehalten von einer AST-Nadel mit Zähl-Pin wie `EXPECTED_PUT_CALLS`.

Die bestehende Nadel `"/share"` in `tests/contract/test_no_destructive_calls.py` trifft `/api/v3/forms/{id}/shares` schon heute (Teilstring), ebenso `"/transfer"` und `".delete("`. Neu nötig sind Forms-eigene Nadeln (Klonen `fromId`, Export `/submissions/export`, Datei-Upload `/submissions/files`, Einreichen per POST auf `/submissions`, Umordnen `newOrder`, Download `fileFormat`, Token `/api/v3/token`) und eine Liste der erlaubten Pfadformen wie `ALLOWED_TALK_ROUTES`. Forms antwortet auf jeden 403/404 der Rechteprüfung mit einer Bruteforce-Drosselung je Quell-IP (`ThrottleFormAccessMiddleware`); da alle Konten des Connectors über eine IP kommen, kann ein Modell, das Ids rät, alle Nutzer bremsen.

**Hauptempfehlung:** Teil A jetzt ausführen: unabhängiges Messprogramm `scripts/forms_measure.py` (rohes httpx, Basic-Auth je Konto plus ein Impersonationszweig, Playwright gegen die Ergebnisseite), sechs Rollen plus Varianten, NC 34 mit Forms 5.4.4 (zusätzlich 5.3.8 als untere Linie) und NC 35 mit Forms 5.4.4; parallel die Review-Checkliste unten als Entwurf in `raw/` ablegen. Teil B erst gegen den echten PR planen.

<user_constraints>
## User Constraints (aus 37-CONTEXT.md)

### Locked Decisions
Gesperrt (Owner, 26.11.2026, in #61 gepostet, von Excauboi bestätigt)
- D-37-01: keine Freigabe, kein öffentlicher Link, auch nicht hinter einem Schalter; die Person veröffentlicht in Forms (README "No share changes").
- D-37-02: Antworten nur mit genau den Rechten der Ergebnisseite von Forms.
- D-37-03: `forms_create` legt nur neu an; kein Werkzeug ändert oder löscht ein Formular, Fragen oder Antworten.
- D-37-04: PR nach dem Muster von #54 (Unit-, Contract-, Integrationstests gegen Nextcloud mit Forms).
- D-37-05: Claude kommentiert und reviewt NICHT auf GitHub; Review-Befunde nur als Entwurf in `raw/` für den Owner. Fremden PR nie ohne Antwort des Beitragenden oder Owner-Freigabe umbauen, fertigstellen oder mergen.

### Claude's Discretion / offen beim Owner
- Q-37-01 (E-v1.9-04): Forms ohne eigenen Admin-Schalter, nur über Bundle `forms` abschaltbar? Vorschlag ja (beide Werkzeuge sind lesend oder nur anlegend, wie Kalender).
- Q-37-02: Stichtag, bis zu dem der PR reviewbar sein muss, damit Forms in 0.10.0 reist (sonst 0.10.0 ohne Forms).
- Frei (Claude): Gestaltung der Referenzmessung, der Review-Checkliste und der Gegenproben, soweit FORM-01 und R9 sie nicht festlegen.

### Deferred / Out of Scope
- Formulare freigeben, veröffentlichen, öffentliche Links anlegen, auch hinter einem Schalter (E-v1.9-01)
- Formulare, Fragen oder Antworten ändern oder löschen; Antworten im Namen der Person abgeben
- Release, Store-Text und Budget-Neuverankerung (Phase 39)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Beschreibung (gekürzt) | Was die Recherche dafür liefert |
|----|------------------------|---------------------------------|
| FORM-01 | Eigene Referenzmessung der Forms-Rechte (fünf Rollen, Routen, Forms fehlt) | Abschnitt "Referenzmessung": Rechtelogik aus dem Quelltext, sechs Rollen plus Varianten, Routenmatrix, Erwartungswerte als Hypothesen, Drosselungs-Falle |
| FORM-02 | Bundle `forms`, kein eigener Schalter, `NC_MCP_DISABLED_TOOLS`, klarer Hinweis ohne Forms | `reg_forms.py` (nicht `opt_*`), Capability `forms.apiVersions` enthält `v3`, `capabilities.require_app` um `forms` erweitern, Liste der Dateien, die sich bewegen |
| FORM-03 | `forms_browse`: Listen (eigene + geteilte), Formular mit Fragen, Antworten seitenweise, nur Forms-Rechte | Routen `GET /api/v3/forms?type=owned|shared`, `GET /api/v3/forms/{id}`, `GET .../submissions?limit&offset&query`, Kappung 1000, `filteredSubmissionsCount`, Projektion ohne `shares` |
| FORM-04 | `forms_create`: ein Aufruf, acht Typen, `isRequired`, Optionen, < 1400 Bytes, Abbruch nennt Angelegtes | Aufrufkette (2 + n + r + o Anfragen), Vorprüfung aller Grenzen vor dem ersten POST, keine Wiederholung, Teilerfolg-Antwort |
| FORM-05 | Keine Share-API, kein öffentlicher Link, keine Zugriffsfelder, Nadel mit Gegenprobe | Vorhandene Nadel `"/share"` trifft schon; PATCH-Schlüssel-Positivliste; neue Nadeln mit Gegenbeweis-Zeilen |
| FORM-06 | Nichts ändert/löscht Bestehendes; Destruktiv-Gate und Audit; Fremdtext im Threat Model | PATCH nur auf eigene neue Ids, `EXPECTED_PATCH_CALLS`, `PARAM_ALLOWLIST`/`FORBIDDEN_PARAMS` (`questions` neu), Threat-Model-Absatz |
| FORM-07 | Review als Entwurf, Merge nach Antwort und Freigabe, Integrationstests, Live NC 34/35 | Review-Checkliste, Integrations-Topologie (Forms per `occ app:install forms`), Live-Plan, Provider-Klassifikation `forms` |
</phase_requirements>

## Project Constraints (aus CLAUDE.md und REQUIREMENTS.md R1 bis R9)

- Sprache: Code und README Englisch, Projektkommunikation Deutsch mit echten Umlauten, keine Gedankenstriche (U+2013, U+2014), keine Emojis.
- Security: der MCP sieht nie mehr als der angemeldete Nutzer; keine destruktiven Writes.
- Python 3.13, mcp 2.x (`MCPServer`), httpx roh, uv als Toolchain; kein `python -c`, kein `python -` (R6), Skripte als Datei mit `uv run`, Mess- und Probeprogramme nie unter `src/`.
- R1-Gates in jedem Plan: `pytest tests/unit tests/contract -p no:xdist`, `scripts/check_tool_budget.py`, `ruff check`, `ruff format --check`, `pyright` (PYRIGHT_PYTHON_FORCE_VERSION=latest), `vulture`.
- R2 dreisprachig DE/EN/FR inkl. drei CHANGELOGs; R3 Produkttexte als Faktenliste.
- R4/R5/D-37-05: keine GitHub-Kommentare oder Reviews durch Claude; fremden PR nicht umbauen oder mergen ohne Antwort und Owner-Freigabe.
- R7 Docker seriell, RAM-Gate 4 GiB, fremde Container (`avs-*`, Findling) nie anfassen; Regeln aus 35-RULES.md Abschnitt 5.
- R8 Commits lokal mit `git -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -- <pfad>`, ohne Trailer, nie closes/fixes/resolves vor einer Nummer.
- R9 Gegenproben nie mit dem Muster der Umsetzung; Positivkontrolle.
- Issue #53: Werkzeugtexte enthalten keine Zusicherungen ("never shares" o. ä.), nur Vorbedingungen und Fehler im Präsens (`tests/contract/test_tool_text_assurances.py`).

## Architectural Responsibility Map

| Fähigkeit | Primäre Schicht | Sekundär | Begründung |
|-----------|-----------------|----------|------------|
| Rechteprüfung Formular, Fragen, Antworten | Nextcloud Forms (`FormsService`) | keine | D-37-02: kein Nachbau im Connector; jede Entscheidung kommt aus der Antwort von Forms (Status, Liste) |
| Liste eigene/geteilte Formulare | Forms-API (`GET /api/v3/forms`) | Connector: zwei Aufrufe zusammenführen | Forms trennt `owned` und `shared` |
| Projektion, Kürzung, Seitenhandles | Connector (`tools/forms.py`) | `paging`, `marks` | Schema-Diät, Truncation-Marks, Budget |
| Anlegen (Formular, Fragen, Optionen) | Forms-API | Connector: Vorprüfung und Teilerfolg-Bericht | Connector kann nicht löschen, also muss er vorher prüfen und nachher ehrlich berichten |
| App-Erkennung | Nextcloud-Capabilities (`forms.apiVersions`) | `capabilities.require_app` | Muster SRV-04 (Tables, Talk) |
| Abschalten | Connector (`NC_MCP_DISABLED_TOOLS`, Bundle `forms`) | keine | E-v1.9-04 |
| Audit | Connector (`graceful`, `audit/allowlist.py`) | keine | nur Parameternamen |

## Standard Stack

Keine neue Abhängigkeit. Die Phase baut nur auf dem vorhandenen Stack (httpx, mcp 2.x, pydantic, respx in Tests). Package Legitimacy Audit entfällt: es wird nichts installiert.

| Baustein im Repo | Zweck für Forms |
|------------------|-----------------|
| `nextcloud/clients/ocs.py` (`ocs_get`, `ocs_post`, `parse_ocs`) | Forms ist eine OCS-App unter `/ocs/v2.php/apps/forms/api/v3`; ein `ocs_patch` fehlt und wäre neu (Review-Ereignis) |
| `nextcloud/capabilities.py` (`require_app`, `Capabilities.has`) | `has()` kennt heute `notes`, `deck`, `tables`, `spreed`, `mail`; `forms` muss als Flag dazukommen, unbekannte Namen sind dort ein Programmierfehler |
| `paging`, `tools/marks.py` | Seitenhandle und Kürzungsmarken wie `tables_browse` |
| `server/__init__.py` (`CREATE_ONLY`, `READ_ONLY`, `graceful`, `compact`, `bundle_names`) | Registrierung; Bundle-Name ist der Suffix von `reg_forms.py` |

## Forms API v3: die gesicherten Fakten

Quelle für alles in diesem Abschnitt: `nextcloud/forms` Tag `v5.4.4` (`lib/Controller/ApiController.php`, `lib/Service/FormsService.php`, `lib/Constants.php`, `lib/Db/FormMapper.php`, `lib/Middleware/ThrottleFormAccessMiddleware.php`, `lib/Capabilities.php`, `docs/API_v3.md`), per `gh api` gelesen am 2026-11-27. Gegengelesen an `v5.3.8` und `v5.2.10`: Signaturen von `getSubmissions`, `canSeeResults`, `newForm` identisch; `newQuestion` hat erst ab 5.3 `subtype` und `position`. [VERIFIED: github.com/nextcloud/forms v5.4.4]

### Allgemein
- Basis `<base>/ocs/v2.php/apps/forms`, Header `OCS-APIRequest: true` (sonst 412 "CSRF check failed"), `Accept: application/json`, bei Bodies `Content-Type: application/json`. Antwort im OCS-Umschlag `ocs.meta`/`ocs.data`. [CITED: docs/API_v3.md]
- Alle Routen tragen `#[NoAdminRequired]` und `#[CORS]`; der vorhandene Hinweis in `ocs_post` (kein `Origin`-Header unter Impersonation) gilt auch hier. [VERIFIED: ApiController.php]
- Capability: `{"forms": {"version": "<x.y.z>", "apiVersions": ["v3"]}}`. [VERIFIED: lib/Capabilities.php]

### Versionen im Store (App-Store-API `api/v1/platform/<v>/apps.json`, 2026-11-27)

| Nextcloud | Forms-Versionen (stabil) | Spezifikation |
|-----------|--------------------------|---------------|
| 32 | 5.3.3 bis 5.3.8 | 5.3.x |
| 33 | 5.3.8, 5.4.0 bis 5.4.4 | |
| 34 | 5.3.0 bis 5.3.8, 5.4.0 bis 5.4.4 | 5.4.x: `>=33.0.0 <36.0.0` |
| 35 | 5.4.0 bis 5.4.4 | |

5.4.4 erschien am 24.11.2026, 5.4.3 am 20.11.2026: die Version wird beim Messen notiert und für Teil B neu geprüft. [VERIFIED: apps.nextcloud.com API]

### Routen, die der Connector braucht

| Zweck | Methode und Route | Rechteprüfung in Forms |
|-------|-------------------|------------------------|
| Eigene Formulare | `GET /api/v3/forms` (Standard `type=owned`) | `findAllByOwnerId(currentUser)` |
| Geteilte Formulare | `GET /api/v3/forms?type=shared` | `getSharedForms`: Nutzer-, Gruppen-, Team-Freigaben, dazu "für alle sichtbar" (`access_enum` SHOWN, nur wenn `allowPermitAll` und `allowShowToAll` an); abgelaufene nur mit `canSeeResults`; eigene ausgeschlossen |
| Formular mit Fragen und Optionen | `GET /api/v3/forms/{formId}` | `getFormIfAllowed(SUBMIT)` = `hasUserAccess`: Eigentümer, `permitAllUsers` (bei `allowPermitAll`), oder Freigabe an Nutzer/Gruppe/Team |
| Nur Fragen | `GET /api/v3/forms/{formId}/questions` | `hasUserAccess` (wie oben) |
| Antworten | `GET /api/v3/forms/{formId}/submissions?limit=&offset=&query=` | `getFormIfAllowed(RESULTS)` = `canSeeResults`; danach alle Antworten nur mit Recht `results`, sonst nur eigene |
| Eine Antwort | `GET /api/v3/forms/{formId}/submissions/{submissionId}` | wie oben; fremde Einreichung ohne `results` = 403 |
| Formular anlegen | `POST /api/v3/forms` (ohne Body) | `configService->canCreateForms()` (Admin-Einstellung `restrictCreation`/`creationAllowedGroups`), sonst 403 |
| Titel, Beschreibung setzen | `PATCH /api/v3/forms/{formId}` Body `{"keyValuePairs": {...}}` | `getFormIfAllowed(EDIT)`, setzt Sperre `lockedBy`/`lockedUntil` (+15 min) |
| Frage anlegen | `POST /api/v3/forms/{formId}/questions` Body `type`, `text` (optional `subtype`, `position` ab 5.3) | EDIT; nicht archiviert; Typ in `ANSWER_TYPES`, `datetime` abgelehnt |
| Pflichtfrage setzen | `PATCH /api/v3/forms/{formId}/questions/{questionId}` `{"keyValuePairs":{"isRequired":true}}` | EDIT |
| Optionen anlegen | `POST /api/v3/forms/{formId}/questions/{questionId}/options` Body `optionTexts: [..]` | EDIT; nur `dropdown`, `multiple`, `multiple_unique`, `ranking` (und `grid`), sonst 400 |

### Antworten: Seiten und Form
- `limit` wird serverseitig auf 1 bis `SUBMISSIONS_LIMIT_MAX` = 1000 geklemmt; ohne `limit` kommen **alle** Antworten (Tables-Falle, pitfall 1). `offset` Standard 0. Sortierung neueste zuerst. `filteredSubmissionsCount` ist die Gesamtzahl für das Konto (alle oder nur eigene) und Grundlage für `truncated`/`next`. [VERIFIED: ApiController.php:1264-1343, Constants.php]
- `fileFormat=csv|ods|xlsx` auf derselben Route schaltet auf Datei-Download um (nur mit `results`): der Connector darf den Parameter nie senden.
- Antwortobjekt: `id`, `formId`, `userId`, `timestamp`, `answers[]` mit `id`, `submissionId`, `questionId`, `text`, `fileId` (Datei-Antworten), optional `questionName`; dazu `userDisplayName`. Anonyme Formulare: `userId` = `anon-user-<md5 zufällig>` je Einreichung, Anzeigename "Anonymous response". Antworten auf gelöschte Fragen fehlen. Längen: Antworttext bis 4096 Zeichen. [VERIFIED: SubmissionService.php, Db/Answer.php, Constants.php]
- `GET /api/v3/forms/{id}` liefert auch `shares[]` (bei Link-Freigaben steht der **öffentliche Token** in `shareWith`), `access`, `hash`, `fileId`/`filePath` der verknüpften Tabelle, `confirmationEmail*`. Das bekommt jedes Konto mit Zugriff, nicht nur der Eigentümer (`getForm` filtert nicht; nur `getPublicForm` entfernt diese Felder). [VERIFIED: FormsService.php:213-305]

### Die Rechtelogik im Wortlaut (v5.4.4)
- `getPermissions`: Eigentümer = `PERMISSION_ALL` (`edit`, `embed`, `results`, `results_delete`, `submit`); sonst Vereinigung der Rechte aller Freigaben an Nutzer, Gruppe, Team; ist die leer und `permitAllUsers` an (und erlaubt), dann nur `submit`. **Kein Zweig für Administratoren.** [VERIFIED: FormsService.php:418-445]
- `canSeeResults` = eigene Einreichungen > 0 **oder** `results` in den Rechten. [VERIFIED: FormsService.php:464-467, gleich in 5.3.8 und 5.2.10]
- `getPartialFormArray` (Listen) hängt `results` an die Rechteliste an, wenn das Konto selbst eingereicht hat, und `submissionCount` ist dann die Zahl der **eigenen** Einreichungen. Die Rechteliste der Listenantwort ist also kein Beleg für "darf alle Antworten sehen". [VERIFIED: FormsService.php:256-285]
- Fehlerfälle von `getFormIfAllowed` werfen `NoSuchFormException` (403 bei fehlendem Recht, sonst nicht gefunden); `ThrottleFormAccessMiddleware` setzt darauf `$response->throttle(['action' => 'form'])`. Die Routen `newForm`, `getForm`, `updateForm`, `getSubmissions` tragen zusätzlich `#[BruteForceProtection(action: 'form')]`. [VERIFIED: Middleware, ApiController.php]

### Was es zusätzlich gibt und nie gebaut werden darf

| Route oder Feld | Wirkung | Bezug |
|-----------------|---------|-------|
| `POST/PATCH/DELETE /api/v3/forms/{id}/shares[/{shareId}]` | Freigabe, öffentlicher Link (Share-Typ 3), Rechte, eigener Token | D-37-01, FORM-05 |
| `GET /api/v3/token` | Token für eigenen Link | FORM-05 |
| PATCH-Schlüssel `access` (`permitAllUsers`, `showToAllUsers`) | Veröffentlichung an alle Konten | FORM-05 |
| PATCH-Schlüssel `ownerId` | Besitzübergabe | FORM-06 |
| PATCH-Schlüssel `path`+`fileFormat`, `fileId` | Tabellendatei anlegen/verknüpfen (schreibt in Files) | FORM-06 |
| PATCH-Schlüssel `confirmationEmailEnabled`, `...Subject`, `...Body`, `...QuestionId` | Bestätigungsmail an Einreichende: ausgehender Kanal | FORM-05/06 |
| PATCH-Schlüssel `state`, `lockedBy`/`lockedUntil`, `expires`, `opens`, `isAnonymous`, `submitMultiple`, `allowEditSubmissions`, `maxSubmissions`, `submissionMessage`, `showExpiration` | Zustand und Verhalten des Formulars | D-37-03 |
| `POST /api/v3/forms?fromId=` / `POST .../questions?fromId=` | Klonen | D-37-03 |
| `DELETE` auf Formular, Frage, Option, Antworten | Löschen | D-37-03 |
| `PATCH .../questions` und `.../options` mit `newOrder` | Umordnen | D-37-03 |
| `PATCH .../options/{optionId}` | Option ändern | D-37-03 |
| `POST /api/v3/forms/{id}/submissions`, `PUT .../submissions/{sid}`, `POST .../submissions/files/{qid}` | Einreichen/ändern im Namen der Person, Datei-Upload | Out of Scope |
| `POST /api/v3/forms/{id}/submissions/export` | schreibt eine Datei in Files | D-37-03 |
| `GET .../submissions?fileFormat=` | Datei-Download aller Antworten | Projektion umgangen |

## Architecture Patterns

### Systemfluss (Soll, für das Review)

```
MCP-Client
   |
   v
reg_forms.py  (forms_browse READ_ONLY, forms_create CREATE_ONLY, @graceful -> Audit nur Namen)
   |
   v
tools/forms.py
   |-- capabilities.require_app("forms")  --nein-->  ToolError "Forms is not installed ..." (keine Forms-Anfrage)
   |
   |-- browse(): kein Argument   -> GET forms?type=owned + GET forms?type=shared -> zusammenführen, projizieren
   |            form_id          -> GET forms/{id} -> projizieren (ohne shares, access, hash-Token, file*, confirmationEmail*)
   |            submissions=true -> GET forms/{id}/submissions?limit&offset -> projizieren, kürzen, next
   |            403/404 von Forms -> ToolError mit Satz, keine Wiederholung
   |
   |-- create(): Vorprüfung aller Eingaben (Typen, Längen, Optionen je Typ, Höchstzahlen)  --Fehler--> ToolError, 0 Anfragen
   |            POST forms -> id
   |            PATCH forms/{id} {title, description}
   |            je Frage in Reihenfolge: POST questions {type,text} -> qid
   |                                     [isRequired] PATCH questions/{qid} {isRequired:true}
   |                                     [Optionen]   POST questions/{qid}/options {optionTexts}
   |            Abbruch an Schritt k -> ToolError/Antwort mit form_id, url, angelegten Frage-Indizes, fehlgeschlagenem Schritt
   v
nextcloud/clients/forms.py  (nur die Pfadformen der Positivliste; kein shares, kein DELETE, kein fromId)
   |
   v
Nextcloud /ocs/v2.php/apps/forms/api/v3  (Rechte, Sperre, Drosselung)
```

### Dateien, die ein vollständiger PR berührt (aus PR #49 und #54 abgeleitet)

PR #49 (Profile Fields, neue Familie) ist das nähere Vorbild für die Dateiliste, PR #54 für Testtiefe und Changelogs. Erwartet:

- neu: `src/mcp_connector/server/reg_forms.py` (nicht `opt_forms.py`: ohne Schalter wird das Bundle automatisch über `bundle_names()` gefunden), `src/mcp_connector/tools/forms.py`, `src/mcp_connector/nextcloud/clients/forms.py`, `tests/unit/test_forms_client.py`, `tests/unit/test_forms_tools.py`, `tests/integration/test_forms_live.py` (oder `test_forms_roundtrip.py`)
- geändert: `nextcloud/capabilities.py` (Flag `forms`), `audit/allowlist.py` (`PARAM_ALLOWLIST` für beide, `questions` in `FORBIDDEN_PARAMS`), `tests/contract/test_tool_surface.py` (`EXPECTED_TOOLS`, Zählliteral 27 auf 29 bzw. mit `contacts_create` 30, `CREATE_TOOLS`), `tests/contract/test_tool_bundles.py` (`BUNDLE_TOOLS["forms"]`), `tests/contract/tool_classes.py`, `tests/contract/test_no_destructive_calls.py` (Forms-Nadeln, Pfadliste, PATCH-Pin), `tests/contract/provider_classes.py` (Provider-Id `forms`, sonst wird `test_provider_classes_live` rot, sobald Forms installiert ist), `scripts/check_tool_budget.py` (Messzeile), `scripts/acceptance_all_tools.py`, `vulture_whitelist.py`, `docs/threat-model.md`, `docs/privacy.md`, `docs/hardening*.md` (Bundle abschaltbar), `README*.md` (Werkzeugliste, "cannot do"), drei `CHANGELOG*`, ggf. `.github/workflows/ci.yml` (Forms in der CI-Nextcloud).
- nicht erwartet: `config.py`, `exapp/admin_settings.py`, `exapp/config_values.py`, `exapp/ui/strings.py`, `entry_exapp.py`. Taucht dort ein Forms-Schalter auf, weicht der PR von E-v1.9-04 ab (Owner-Frage, kein stiller Umbau).

### Muster 1: Optionale App ohne Schalter (Vorbild Tables)
`reg_tables.py` registriert immer; ein fehlendes Tables beantwortet `capabilities.require_app` vor der ersten App-Anfrage mit einem Satz (SRV-04). Forms genauso: `tools/list` bleibt unabhängig vom Konto (cachebar, Budget-Gate stabil). [VERIFIED: src/mcp_connector/server/reg_tables.py, tools/tables.py:134]

### Muster 2: Lesen mit erzwungenem Limit (Vorbild `tables_client.get_rows_simple`)
`limit` als Schlüsselwortargument ohne Standard, Obergrenze im Connector deutlich unter 1000 (Vorschlag: Standard 20, Höchstwert 100, plus Byte-Kappe je Antworttext mit Kürzungsmarke; Antworttexte bis 4096 Zeichen machen sonst aus 100 Einreichungen mit 10 Fragen leicht 4 MB). [Annahme: Zahlen sind Vorschlag, nicht gemessen]

### Muster 3: Ein Schreibversuch, keine Wiederholung (Vorbild `tables_create_row`, T-08-10)
Kein Retry auf keiner Ebene; die Werkzeugbeschreibung sagt, dass ein Timeout nicht "nichts angelegt" bedeutet und mit `forms_browse` nachzulesen ist.

### Anti-Patterns
- **Rechte aus der Listenantwort ableiten** (`permissions` enthält bei Einreichenden ein künstliches `results`): verboten; das Recht ist die Antwort der Antworten-Route.
- **Eigenständige Rechteprüfung oder Vorab-Filter** im Connector (D-37-02, Muss-Punkt 2).
- **Antworten über die verknüpfte Tabellendatei lesen** (`fileId`/`filePath`, `files_read`): Umweg an der Ergebnisseite vorbei.
- **`opt_forms.py` mit Schalter**: weicht von E-v1.9-04 ab.
- **`GET /api/v3/forms/{id}` ungefiltert durchreichen**: gibt dem Modell Link-Tokens aus `shares` und Freigabeziele.
- **Aufräumen per DELETE nach Teilerfolg**: der Connector kann und darf nicht löschen; ehrlich berichten statt aufräumen.

## Don't Hand-Roll

| Problem | Nicht bauen | Stattdessen | Warum |
|---------|-------------|-------------|-------|
| Wer darf Antworten sehen | eigene Prüfung über Freigaben/`permissions` | Status und Liste von `GET .../submissions` | Forms kennt Gruppen, Teams, `permitAllUsers`, eigene Einreichungen; jeder Nachbau weicht ab |
| App vorhanden | Probe-Request auf eine Forms-Route | `capabilities.require_app("forms")` + `apiVersions` enthält `v3` | Muster SRV-04, keine 404-Kaskade, keine Drosselung |
| OCS-Umschlag, Header | eigener Parser | `ocs.parse_ocs`, `OCS_HEADERS` | 412/HTML-Login-Fallen sind dort schon benannt |
| Seitenhandles | eigenes Format | `paging` wie `tables_browse` | einheitliche `truncated`/`next`-Form |
| Audit | Werte loggen | `graceful` + `PARAM_ALLOWLIST` | nur Namen (T-18-01) |

## Referenzmessung FORM-01 (Teil A, sofort ausführbar)

### Grundsätze
- Programm `scripts/forms_measure.py`, Aufruf nur `uv run --no-sync python scripts/forms_measure.py <sub> ...` (R6), Unterbefehle nach dem Muster `scripts/tasks_measure.py` (`live`, `teardown`, `scan`), Helfer (RAM-Gate, Geheimnis-Scan) per Pfad aus `scripts/tasks_spike.py` laden, nicht kopieren.
- **Unabhängig vom PR (R9):** rohes httpx gegen die Forms-Routen, keine Zeile aus `src/mcp_connector/tools/forms.py` oder `clients/forms.py` (die gibt es noch nicht, und das soll für die Messung so bleiben). Zwei Zugänge: (a) Basic-Auth mit App-Passwort je Konto, (b) ein AppAPI-Impersonationszweig für dieselben Abfragen, damit Teil B die Parität "Connector unter Impersonation = Konto selbst" belegen kann.
- **Positivkontrolle:** dieselbe Abfrage als Eigentümer muss jeweils Daten liefern, sonst ist ein 403 der anderen Rollen nichts wert.
- Protokoll nur mit Status, Zahlen, Ids und Ja/Nein-Marken, nie Antworttexte oder Tokens; jede Zeile durch den Geheimnis-Scan; Ablage `.planning/phases/37-forms-aus-pr-61/raw/37-01-messungen.txt`.
- Aufräumen: alles Angelegte per `occ` oder als Eigentümer über die Forms-Oberfläche entfernen (die Messung ist Testharness, nicht Connector; DELETE liegt außerhalb von `src/` und berührt das Destruktiv-Gate nicht), danach Abgleich gegen eine Grundlinie.

### Aufbau (je Instanz)
- Konten: `f-owner`, `f-res` (Freigabe `submit`+`results`), `f-sub` (Freigabe nur `submit`, reicht **nicht** ein), `f-subself` (Freigabe nur `submit`, reicht **selbst** ein), `f-foreign` (keine Freigabe), `admin` (Administrator ohne Freigabe). Optional `f-group` (Freigabe über Gruppe mit `results`), um den Gruppenpfad von `getSharesWithUser` zu belegen.
- Formulare von `f-owner` (in der Forms-Oberfläche oder per API als Eigentümer angelegt, außerhalb des Connectors):
  - F1 geteilt an die Konten oben, mit Fragen aller acht Typen aus #61, drei Einreichungen (`f-owner`, `f-subself`, `f-res`).
  - F2 "für alle Konten freigegeben" (`permitAllUsers` an, `showToAllUsers` aus), eine Einreichung von `f-owner`.
  - F3 "für alle sichtbar" (`permitAllUsers` und `showToAllUsers` an).
  - F4 abgelaufen (`expires` in der Vergangenheit), geteilt an `f-sub` und `f-res`.
  - F5 anonym (`isAnonymous`), eine Einreichung von `f-subself`.

### Matrix: Rolle x Route (Hypothesen aus dem Quelltext, live zu bestätigen)

| Route | owner | res | sub (ohne eigene) | subself | foreign | admin ohne Freigabe |
|-------|-------|-----|-------------------|---------|---------|---------------------|
| `GET forms` (owned) | F1 bis F5 | keine | keine | keine | keine | keine |
| `GET forms?type=shared` | keine | F1, F4 | F1 (F4 nicht: abgelaufen, kein Ergebnisrecht) | F1, F5 | F3 | F3 |
| `GET forms/{F1}` | 200 | 200 | 200 | 200 | 403 | 403 |
| `GET forms/{F2}` | 200 | 200 | 200 | 200 | 200 (permitAll) | 200 (permitAll) |
| `GET forms/{F1}/submissions` | 200, 3 | 200, 3 | 403 | 200, **1 (nur eigene)** | 403 | 403 |
| `GET forms/{F2}/submissions` | 200, 1 | 403 | 403 | 403 | 403 | 403 |
| `GET forms/{F1}/submissions/{fremde Id}` | 200 | 200 | 403 | 403 | 403 | 403 |
| Listenfeld `permissions` F1 | alle fünf | submit, results | submit | submit, **results (künstlich)** | entfällt | entfällt |
| Listenfeld `submissionCount` F1 | 3 | 3 | fehlt | 1 | entfällt | entfällt |

Je Zelle protokollieren: HTTP-Status, `ocs.meta.statuscode`, Zahl der Einreichungen, `filteredSubmissionsCount`, Ids (keine Texte), Header `X-Nextcloud-Bruteforce-Throttled` falls vorhanden.

### Weitere Schritte
1. **Ergebnisseite gegen API (Playwright, je Rolle):** `/index.php/apps/forms/<hash>/results` als jedes Konto öffnen; Zahl und Ids der sichtbaren Antworten gegen die Matrix vergleichen (besonders `subself`: Ergebnisseite zeigt nur die eigene Antwort; `sub`: keine Ergebnisseite). Die Ergebnisseite ist die Referenz von D-37-02. [Annahme bis gemessen: die Oberfläche ruft dieselbe Route `GET .../submissions` auf]
2. **Seiten:** F1 mit 25 Einreichungen auffüllen; `limit=10&offset=0/10/20`, `limit=0` (wird zu 1), `limit=5000` (wird zu 1000), ohne `limit` (alle); `filteredSubmissionsCount` je Fall; Reihenfolge neueste zuerst.
3. **Anlegekette (als `f-owner`, roh):** `POST forms` (Status 201? `title` leer, `access` false/false, `shares` leer: Positivbeleg für D-37-01), `PATCH` Titel und Beschreibung, je Typ `POST questions` mit `text`, `PATCH isRequired`, `POST options` für die drei Auswahltypen; zählen, wie viele Anfragen ein Formular mit zehn Fragen braucht. Danach `GET forms/{id}`: `lockedBy` = Eigentümer, `lockedUntil` etwa +15 min; Oberfläche desselben Kontos kann das Formular bearbeiten, ein Konto mit `edit`-Freigabe bekommt "locked" (Annahme, messen).
4. **Fehler mitten in der Kette:** dritte Frage mit `POST options` auf einen `short`-Typ (400) oder ungültigem `type` (400): bestätigen, dass Formular und erste Fragen bleiben; damit ist belegt, was der Teilerfolg-Bericht nennen muss. Dazu `restrictCreation` an, Konto außerhalb der erlaubten Gruppen: `POST forms` = 403, nichts angelegt.
5. **`linearscale` und `date` ohne `extraSettings`:** wie zeigt die Oberfläche eine Skala ohne `optionsLowest`/`optionsHighest`? Kann man sie einreichen? [Annahme: Standardwerte der Oberfläche; ungeprüft]
6. **Forms fehlt:** `occ app:disable forms`: Capabilities ohne `forms`? Status jeder Route oben (erwartet 404, Annahme), danach `occ app:enable forms`. Variante "Forms nur für eine Gruppe aktiviert" (`occ app:enable forms --groups=...`): Capability und Routen für ein Konto außerhalb der Gruppe. [Annahme: Capability fehlt für Nichtmitglieder]
7. **Drosselung:** zehn 403-Abfragen von `f-foreign` hintereinander, danach eine erlaubte Abfrage von `f-owner` von derselben IP: Verzögerung messen (Header, Laufzeit); unter Impersonation wiederholen (kommt alles über die IP des ExApp-Containers bzw. HaRP?). Danach `occ security:bruteforce:reset <ip>`. Ergebnis entscheidet, wie streng `forms_browse` mit unbekannten Ids umgehen muss.
8. **Unified Search:** Provider-Id `forms` in `GET /ocs/v2.php/search/providers`, Form eines Treffers (Link mit Hash), damit `provider_classes.py` ihn klassifizieren kann.
9. **Admin-Rest:** Admin mit eigener Einreichung über F2 (permitAll) sieht nur die eigene; Admin bekommt nichts über `?type=shared` außer F3. Beleg für "kein Admin-Durchgriff" (Gegensatz zu Profile Fields, Restrisiko 5 im Threat Model).

### Instanzen und Versionen
- NC 34 (`nc-mcp-exapp`, 34.0.3): Forms 5.4.4 aus dem Store (`occ app:install forms`), Version notieren; zusätzlich einmal 5.3.8 (letzte 5.3, auch für NC 32), wenn `occ app:install` eine Version zulässt, sonst Tarball aus dem Store-Release, sonst als offene Lücke notieren.
- NC 35 (`nc35-*`): Forms 5.4.4.
- Docker nach 35-RULES.md Abschnitt 5: seriell, `docker ps` vorher, RAM-Gate, nie `down`, am Ende `DOCKER ende eigene=0`.

## Review-Checkliste für den PR (Teil B, Entwurf nach `raw/`, nie auf GitHub)

### A. Keine Freigabe, kein öffentlicher Link (FORM-05, D-37-01)
- [ ] Kein Pfad mit `/shares` oder `/share` in `src/` (die vorhandene Nadel `"/share"` muss grün bleiben, ohne neue Ausnahme für Forms).
- [ ] Kein `/api/v3/token`, kein `shareHash`, kein `permitAllUsers`, `showToAllUsers`, `access`, `isAnonymous`, `embed` als gesendeter Schlüssel.
- [ ] Neue Nadeln mit Gegenbeweis-Zeile je Nadel (Muster `TABLES_ROUTES`/`TALK_ROUTES`), geschrieben in der f-String-Schreibweise des Projekts.
- [ ] Antwortprojektion von `forms_browse` enthält weder `shares` noch Link-Tokens noch `access`; ein Unit-Test pflanzt eine Link-Freigabe in die Fixture und prüft, dass der Token nicht in der Antwort steht.
- [ ] Integrationstest: nach `forms_create` liefert `GET forms/{id}` als Eigentümer `shares == []` und `access` false/false (Positivbeleg, nicht nur Abwesenheit von Code).

### B. Antworten an die Forms-Rechte gebunden (FORM-03, D-37-02)
- [ ] Antworten nur über `GET /api/v3/forms/{id}/submissions` (und ggf. `.../submissions/{sid}`); kein `fileFormat`, kein `/export`, kein Lesen der verknüpften Datei.
- [ ] Keine eigene Rechteentscheidung: kein Verzweigen auf `permissions`, `ownerId`, Gruppen; 403 von Forms wird zu einem Satz ohne Wiederholung.
- [ ] Kein Admin- oder Systemkontext, keine Dienstkonto-Credentials, nur `deps.resolve_clients(ctx)`.
- [ ] `limit` immer gesetzt (nie ohne), Höchstwert im Connector, `truncated`/`next` aus `filteredSubmissionsCount`.
- [ ] Integrationstests decken alle sechs Rollen ab, mit `subself` (nur eigene) und `admin` (403) als Negativfälle; Ergebnis deckungsgleich mit der Referenzmessung FORM-01 (Gegenprobe durch unsere Messung, nicht durch die Tests des PR).

### C. Nur Neuanlage, nichts Bestehendes ändern (FORM-04, FORM-06, D-37-03)
- [ ] Schreibende Aufrufe nur: `POST forms` (ohne `fromId`), `PATCH forms/{neue id}`, `POST forms/{neue id}/questions` (ohne `fromId`), `PATCH forms/{neue id}/questions/{neue qid}`, `POST forms/{neue id}/questions/{neue qid}/options`.
- [ ] Die Ids der PATCH- und Unter-POST-Aufrufe stammen nachweislich aus den Antworten desselben Aufrufs; kein Parameter von `forms_create` nimmt eine bestehende Formular- oder Frage-Id.
- [ ] PATCH-Schlüssel als feste Positivliste: Formular `title`, `description`; Frage `isRequired` (ggf. `description`, falls Fragenbeschreibungen gewollt sind, dann begründen). Gate-Test pflanzt `ownerId`, `access`, `state`, `path`, `confirmationEmailEnabled` und wird rot.
- [ ] Erster PATCH im Projekt: ein Pin `EXPECTED_PATCH_CALLS` (wie `EXPECTED_PUT_CALLS = 7`) mit Gegenprobe "eine PATCH mehr ändert die Zahl"; `ocs_patch` (falls neu) nur von `clients/forms.py` benutzt.
- [ ] Vorprüfung aller Eingaben vor dem ersten POST: Typ aus genau den acht Werten von #61 (`short`, `long`, `multiple`, `multiple_unique`, `dropdown`, `date`, `linearscale`, `file`), Optionen nur bei `multiple`, `multiple_unique`, `dropdown` und dort Pflicht, Längen `formTitle` 256, `formDescription` 8192, `questionText` 2048, `optionText` 1024, Höchstzahl Fragen und Optionen, leere Texte. Ein Fehler kostet null Anfragen.
- [ ] Teilerfolg: Abbruch an Schritt k liefert `form_id`, Link, Zahl und Indizes der angelegten Fragen, den fehlgeschlagenen Schritt; kein DELETE, kein zweiter Versuch; Unit-Test je Abbruchstelle (nach POST forms, nach PATCH, mitten in den Fragen, bei Optionen).
- [ ] Annotation `CREATE_ONLY` (nicht idempotent); `forms_create` in `CREATE_TOOLS`, `forms_browse` `READ_ONLY`; die PATCHes auf das eigene neue Objekt im Docstring von `clients/forms.py` begründet.
- [ ] Keine Einreich-Route (`POST .../submissions`, `.../submissions/files`), kein `PUT`.

### D. Budget (Muss-Punkt 4)
- [ ] `scripts/check_tool_budget.py` vor dem PR (main: 22938 Bytes, 32 Werkzeuge, Standard 18611/27) und nach dem PR gemessen, Messzeile im Skript.
- [ ] `forms_browse` und `forms_create` je unter 1400 Bytes (Vorbilder: `profile_fields_browse` 910, `mail_browse` 1178, `tasks_create` 1363). `forms_create` mit verschachtelter Fragenliste ist das Risiko: Typ als Enum, keine Beispiele im Schema, keine `$defs`.
- [ ] Gesamtbudget: Rest 3062 Bytes reicht für `contacts_create` (Phase 36) plus beide Forms-Werkzeuge nur im günstigsten Fall. Die Decke wird nicht gehoben; die Budget-Neuverankerung ist Phase 39 (E-v1.9-03, Owner offen). Wird `check_tool_budget.py` durch den PR rot, ist das ein R1-Bruch im Plan, der den PR aufnimmt, und vorab mit dem Owner zu klären (siehe Pitfall 6).

### E. Fremdtext und Injektion (Muss-Punkt 5, FORM-06)
- [ ] `docs/threat-model.md` nennt Antworttexte, Fragen- und Optionstexte fremder Formulare und Anzeigenamen als nicht vertrauenswürdige Eingabe (A2), Absatz nach dem Muster "Text from shared task lists"; dazu, was eine eingeschleuste Anweisung erreichen kann (neue Formulare anlegen, sonst nichts) und was nicht (nicht freigeben, nicht ändern, nicht einreichen).
- [ ] Datei-Antworten (`fileId`) und verknüpfte Tabelle (`fileId`/`filePath`): Entscheid zu `kein-ki` dokumentiert (siehe Open Question 3).
- [ ] Werkzeugtexte ohne Zusicherungen (Issue #53): kein "never shares", sondern z. B. "The new form is unpublished; publish it in Forms." `test_tool_text_assurances.py` grün.

### F. Bundle, Audit, Struktur (FORM-02)
- [ ] `reg_forms.py`, kein Schalter, `BUNDLE_TOOLS["forms"] == {"forms_browse", "forms_create"}`, `NC_MCP_DISABLED_TOOLS=forms` getestet (frischer Interpreter wie in `test_tool_bundles.py`).
- [ ] `capabilities.has("forms")` plus `apiVersions` enthält `v3`; Satz bei fehlendem Forms; Unit-Test ohne Forms-Anfrage.
- [ ] `PARAM_ALLOWLIST`: `forms_browse` z. B. `form_id`, `submissions`, `limit`, `cursor`; `forms_create` nur Namen ohne Inhalt; `questions` in `FORBIDDEN_PARAMS` (Inhaltsfeld wie `values`), `title`/`description` stehen dort schon.
- [ ] `provider_classes.py` klassifiziert die Provider-Id `forms` (Treffer nennt einen Formulartitel, keine Datei).
- [ ] R1-Gates grün, DE/EN/FR in README und CHANGELOG, Fakten in den READMEs stimmen (Hausregel README-Faktencheck).

## Common Pitfalls

### Pitfall 1: "Ohne Ergebnisrecht" heißt nicht "keine Antworten"
**Was schiefgeht:** Ein Test erwartet 403 für jede Freigabe ohne `results`, das Konto hat aber eingereicht und bekommt 200 mit der eigenen Antwort. **Warum:** `canSeeResults` zählt eigene Einreichungen. **Vermeiden:** Rolle `subself` getrennt messen und testen; das ist korrektes Verhalten und deckt sich mit der Ergebnisseite. **Warnzeichen:** Test oder Code, der auf `permissions` verzweigt.

### Pitfall 2: Rechteliste der Listen ist geschönt
`getPartialFormArray` hängt `results` an, sobald das Konto eingereicht hat. Wer daraus "darf alle Antworten sehen" ableitet, zeigt dem Modell eine falsche Aussage. Empfehlung: in der Liste `permissions` nicht ausgeben oder klar als Forms-Feld kennzeichnen.

### Pitfall 3: `POST /api/v3/forms` hat keinen Titel
Formular entsteht mit leerem Titel und `access` false/false; Titel nur per PATCH. Bricht der PATCH ab, steht ein leeres Formular beim Eigentümer. Teilerfolg-Bericht muss diesen Fall nennen.

### Pitfall 4: PATCH ist ein generischer Setter
`updateForm` ruft für jeden Schlüssel `set<Key>()` auf; sperrt nur `id`, `hash`, `ownerId` (außer als Einzelschlüssel = Übergabe), `created`, `lastUpdated`, `lockedBy`, `lockedUntil`, `accessEnum`. Alles andere, auch `access` und `confirmationEmailEnabled`, ist setzbar. Ohne Positivliste im Connector reicht ein späterer Schlüssel für eine Veröffentlichung.

### Pitfall 5: Bruteforce-Drosselung trifft alle Konten des Connectors
Jeder 403/404 aus `getFormIfAllowed` wird gedrosselt (`throttle(['action' => 'form'])`), Nextcloud zählt je Quell-IP. Ein Modell, das Formular-Ids rät, bremst jeden Nutzer derselben Connector-Instanz. **Vermeiden:** keine Wiederholung, Hinweis "list forms first" im Fehlertext, in der Messung `occ security:bruteforce:reset` zwischen Schritten. Ob Anfragen unter AppAPI-Impersonation mitgezählt werden, ist offen (Messschritt 7). [VERIFIED Code; Laufzeit unter AppAPI: Annahme]

### Pitfall 6: Budget wird im PR-Plan rot, nicht erst in Phase 39
R1 verlangt `check_tool_budget.py` grün in jedem Plan. Mit `contacts_create` und zwei Forms-Werkzeugen liegt der Endstand geschätzt bei 25900 bis 26700 Bytes ohne PR #54 (Annahme aus den Schätzungen in REQUIREMENTS.md). Reihenfolge klären: Budget-Neuverankerung vorziehen (Owner-Freigabe E-v1.9-03) oder den PR-Plan so schneiden, dass die Messzeile und das neue Budget im selben Plan liegen.

### Pitfall 7: Forms-Installation macht fremde Gates rot
Sobald die Test-Nextcloud Forms hat, liefert die Unified Search den Provider `forms`; `tests/integration/test_provider_classes_live.py` scheitert an jeder unbekannten Id. Außerdem ändert sich die Navigation (für Mail-Erkennung irrelevant, aber in `test_srv06_degradation.py`-artigen Abgleichen sichtbar). Klassifikation gehört in denselben PR.

### Pitfall 8: Zahl der Anfragen und Timeout
Ein Formular mit n Fragen, davon r Pflicht und o Auswahlfragen, kostet 2 + n + r + o Anfragen (zehn Pflicht-Auswahlfragen: 32). Jede setzt die Formularsperre neu. Ohne Höchstzahl wird ein großer Entwurf zum Timeout mitten in der Kette. Höchstzahl Fragen (Vorschlag 30) und Optionen (Vorschlag 50 je Frage) vor dem ersten POST prüfen. [Annahme: Zahlen nicht gemessen]

### Pitfall 9: `subtype`/`position` erst ab Forms 5.3
`newQuestion` von 5.2.10 kennt weder `subtype` noch `position`. Der Connector unterstützt NC 32 bis 35; NC 32 bekommt im Store 5.3.x. Empfehlung: beide Parameter nie senden, Fragen in Eingabereihenfolge anhängen.

### Pitfall 10: Abgelaufene geteilte Formulare verschwinden
`?type=shared` blendet abgelaufene Formulare aus, wenn das Konto kein `canSeeResults` hat. Kein Fehler, aber ein Testfall (F4).

## Code Examples

### Erlaubte Aufrufformen (Vorschlag als Positivliste im Gate, Muster `ALLOWED_TALK_ROUTES`)
```python
# Source: abgeleitet aus nextcloud/forms v5.4.4 ApiController.php; Schreibweise nach clients/talk.py
FORMS_PREFIX = "/apps/forms/api/v3/forms"
ALLOWED_FORMS_ROUTES = (
    '    await ocs.ocs_get(client, creds, FORMS_PREFIX, params={"type": kind}),',
    '    await ocs.ocs_get(client, creds, f"{FORMS_PREFIX}/{form}"),',
    '    await ocs.ocs_get(client, creds, f"{FORMS_PREFIX}/{form}/submissions", params=params),',
    '    await ocs.ocs_post(client, creds, FORMS_PREFIX, {}),',
    '    await ocs.ocs_patch(client, creds, f"{FORMS_PREFIX}/{new_form}", {"keyValuePairs": pairs}),',
    '    await ocs.ocs_post(client, creds, f"{FORMS_PREFIX}/{new_form}/questions", body),',
    '    await ocs.ocs_patch(client, creds, f"{FORMS_PREFIX}/{new_form}/questions/{new_q}", body),',
    '    await ocs.ocs_post(client, creds, f"{FORMS_PREFIX}/{new_form}/questions/{new_q}/options", body),',
)
```
Neue Nadeln (Vorschlag) mit je einer Gegenbeweis-Zeile: `"fromId"`, `"/submissions/export"`, `"/submissions/files"`, `"newOrder"`, `"fileFormat"`, `"/api/v3/token"`, `"permitAllUsers"`, `"showToAllUsers"`, `"confirmationEmail"`, `"ownerId"` (nur in `clients/forms.py`, sonst kollidiert es mit Lesecode anderer Familien: im Gate auf Forms-Module beschränken). Das Einreichen (`POST .../submissions`) teilt den Pfad mit dem Lesen und braucht deshalb die AST-Prüfung "kein POST auf einen Pfad, der auf `/submissions` endet".

### Erzwungenes Limit (Muster `tables_client.get_rows_simple`)
```python
# Source: Muster aus src/mcp_connector/nextcloud/clients/tables.py; Forms-Parameter aus ApiController.php:1264
async def get_submissions(client, creds, form_id: int, *, limit: int, offset: int) -> dict[str, Any]:
    # limit has no default on purpose: without it Forms returns every submission (pitfall 1)
    response = await ocs.ocs_get(
        client, creds, f"{FORMS_PREFIX}/{form_id}/submissions",
        params={"limit": limit, "offset": offset},
    )
    return _as_dict(ocs.parse_ocs(response, what="the submissions of a form"), "submissions")
```

## State of the Art

| Alt | Aktuell | Seit | Wirkung |
|-----|---------|------|---------|
| API v2 (`/api/v2/form/...`, POST für Updates) | API v3 (`/api/v3/forms/...`, PATCH/PUT) | Forms 5.0 (v2 entfernt) | nur v3 bauen; Capability `apiVersions: ["v3"]` |
| Zugriff über `access`-Typen inkl. Legacy-Link | Freigaben in `/shares`, `access` nur noch `permitAllUsers`/`showToAllUsers` | Forms 3/5 | öffentlicher Link ist eine Freigabe (Share-Typ 3) |
| `mandatory` | `isRequired` | API v2 | |
| `datetime`-Frage | abgelehnt beim Anlegen | 5.x | nicht anbieten |
| Fragen ohne Untertyp | `subtype` (grid, ab main auch `linearscale` rating/promoter) | 5.3 / main | nicht senden |

Auf `main` (nach 5.4.4) neu: `opens` (Öffnungsdatum); vor dem Öffnen ist `questions` für Konten ohne Bearbeitungs- oder Ergebnisrecht leer bzw. 403. Für Teil B prüfen, ob eine neue Forms-Version das mitbringt. [VERIFIED: diff docs/API_v3.md main gegen v5.4.4]

## Assumptions Log

| # | Annahme | Abschnitt | Risiko, wenn falsch |
|---|---------|-----------|---------------------|
| A1 | Die Ergebnisseite der Forms-Oberfläche nutzt `GET .../submissions` und zeigt Einreichenden ohne `results` nur die eigene Antwort | Messung Schritt 1 | D-37-02-Vergleich hätte eine andere Referenz |
| A2 | Mit deaktiviertem Forms fehlt `forms` in den Capabilities und die Routen antworten 404 | Messung Schritt 6 | Hinweistext und Unit-Test falsch |
| A3 | Forms nur für Gruppen aktiviert: Capability fehlt für Nichtmitglieder | Messung Schritt 6 | Kaskade statt Hinweis für diese Konten |
| A4 | Drosselung zählt auch unter AppAPI-Impersonation je IP des ExApp/HaRP | Pitfall 5 | Schwere des Drossel-Risikos |
| A5 | `linearscale` ohne `extraSettings` ist in der Oberfläche brauchbar | Messung Schritt 5 | `forms_create` legt unbrauchbare Skalen an |
| A6 | Limits Standard 20, Höchstwert 100, 30 Fragen, 50 Optionen | Muster 2, Pitfall 8 | nur Vorschläge; Budget und Laufzeit messen |
| A7 | Endstand Budget 25900 bis 26700 Bytes ohne PR #54 | Pitfall 6 | Reihenfolge Budget-Neuverankerung |
| A8 | Formularsperre (+15 min) stört die Person beim Veröffentlichen nicht, weil sie dasselbe Konto ist | Messung Schritt 3 | verwirrende "locked"-Meldung bei Mitbearbeitern |
| A9 | Der Form-Hash im Weblink `/apps/forms/<hash>` ist kein Geheimnis (Zugriff verlangt Anmeldung und Recht) | Projektion | Link im Werkzeugergebnis wäre zu entfernen |

## Open Questions (RESOLVED)

1. **Q-37-01 Schalter (E-v1.9-04):** offen beim Owner. Empfehlung ja (kein Schalter), weil `forms_create` nur neu anlegt und unveröffentlicht lässt; wie `calendar_create_event`. RESOLVED: Owner-Checkpoint 37-01 Task 2 (`ENTSCHEID Q-37-01`), geprüft in 37-07 Task 1 (Struktur F).
2. **Q-37-02 Stichtag:** offen beim Owner. RESOLVED: Owner-Checkpoint 37-01 Task 3 (`ENTSCHEID Q-37-02`), ausgewertet im PR-Gate 37-06 Task 1.
3. **Neu, Q-37-03 `kein-ki` und Forms:** Datei-Antworten tragen `fileId` einer hochgeladenen Datei im Ordner `Forms/` des Eigentümers; die verknüpfte Tabelle (`fileId`/`filePath`) ist eine gespeicherte Kopie aller Antworten. Nach dem Muster D-28-14 (Tables-Linkzellen) müsste eine Datei-Antwort auf eine getaggte Datei wie eine leere Antwort aussehen. Soll `forms_browse` das tun, und soll ein Formular, dessen verknüpfte Tabelle `kein-ki` trägt, seine Antworten zurückhalten? Empfehlung: Datei-Antworten gegen den Guard prüfen (wie Tables), Tabellenpfad nicht ausgeben; zweites als Owner-Entscheid. RESOLVED: Owner-Checkpoint 37-01 Task 2 (`ENTSCHEID Q-37-03`, Teile a und b), Checkliste E (37-05 Task 2), Probe in 37-07 Task 2 (`KEIN-KI`), Threat Model in 37-12 Task 3.
4. **Neu, Q-37-04 erster PATCH:** Der Owner sollte vor dem Review wissen, dass Forms ohne PATCH kein Formular mit Titel anlegen kann und dass die Lösung eine Schlüssel-Positivliste auf eigenen neuen Ids ist. Das ändert die README-Zeile nicht ("cannot change existing"), braucht aber einen Satz in `docs/threat-model.md`. RESOLVED: Owner-Checkpoint 37-01 Task 2 (`ENTSCHEID Q-37-04`), Checkliste C (37-05 Task 2), Nadeln und Pin in 37-07 Task 1, Threat Model in 37-12 Task 3.
5. **Budget-Reihenfolge (Pitfall 6):** Neuverankerung vor Aufnahme des PR oder im selben Plan. RESOLVED: Neuverankerung vor dem Merge in 37-10 (Messung am Merge-Stand, Checkpoints `budget-e1` und `push-budget`).
6. **Fragenbeschreibung:** Question hat `description` (bis 4096); #61 nennt sie nicht. Nicht anbieten, außer Excauboi begründet es. RESOLVED: Prüfpunkt "Fragenbeschreibung" in Checkliste C (37-05 Task 2) und `PRUEFPUNKT C-BESCHREIBUNG` in 37-07 Task 1.

## Environment Availability

| Abhängigkeit | Gebraucht von | Verfügbar | Version | Fallback |
|--------------|---------------|-----------|---------|----------|
| `gh` (nur lesend) | PR/Issue lesen, Forms-Quelltext | ja | geprüft am 27.11. | WebFetch |
| `jq` | Store-API auswerten | ja | WinGet | Skript mit `uv run` |
| Docker, NC 34 (`nc-mcp-exapp`), NC 35 (`nc35-*`) | FORM-01, FORM-07 | nicht geprüft (Auftrag: kein Docker in der Recherche) | 34.0.3 / 35.x laut 35-RULES.md | keiner; R7-Gate vor jedem Start |
| Forms aus dem Store | FORM-01, FORM-07 | Store-API: 5.4.4 für NC 34 und 35, 5.3.8 für NC 32 bis 34 | 5.4.4 | Store-Tarball |
| Playwright | Ergebnisseite je Rolle | im Projekt für Owner-Abnahmen genutzt | nicht geprüft | Screenshots von Hand, als Lücke markieren |

Keine fehlende Abhängigkeit ohne Fallback bekannt; die Docker-Verfügbarkeit klärt der ausführende Plan.

## Security Domain

| ASVS-Kategorie | Gilt | Kontrolle |
|----------------|------|-----------|
| V2 Authentication | ja, unverändert | bestehende OAuth/AppAPI-Schicht; keine neue Credential-Art |
| V3 Session | nein | stateless |
| V4 Access Control | ja, Kern | ausschließlich Forms (`getFormIfAllowed`); kein Nachbau, kein Admin-Kontext; Messung FORM-01 als Gegenprobe |
| V5 Input Validation | ja | pydantic-Schema (Enum der acht Typen), Vorprüfung Längen/Zahlen vor dem ersten POST, Ids als int |
| V6 Cryptography | nein | |
| V8 Data Protection | ja | Projektion ohne `shares`/Tokens/`access`/`file*`/`confirmationEmail*`; Audit nur Namen |

| Bedrohung | STRIDE | Gegenmittel |
|-----------|--------|-------------|
| Eingeschleuste Anweisung in Antworttext veröffentlicht Formular | Elevation/Disclosure | keine Share-Route, PATCH-Positivliste, Nadeln mit Gegenbeweis |
| Modell liest Antworten ohne Ergebnisrecht | Disclosure | nur die Forms-Route, Rollenmatrix live |
| Modell ändert/löscht bestehendes Formular | Tampering | PATCH nur auf Ids aus demselben Aufruf, kein DELETE, Pin `EXPECTED_PATCH_CALLS` |
| Bestätigungsmail als ausgehender Kanal | Disclosure | `confirmationEmail*` nie gesendet (Nadel) |
| Id-Raten drosselt alle Konten | DoS | keine Wiederholung, Hinweis "erst listen", Messung Schritt 7 |
| Link-Token im Werkzeugergebnis | Disclosure | `shares` nie projizieren, Unit-Test mit gepflanztem Token |

## Sources

### Primary (HIGH)
- `gh api repos/nextcloud/forms/contents/...?ref=v5.4.4`: `lib/Controller/ApiController.php` (Routen, Prüfungen, `updateForm`-Setter, `checkForbiddenKeys`, `checkAccessUpdate`), `lib/Service/FormsService.php` (`getFormIfAllowed`, `getPermissions`, `canSeeResults`, `canDeleteResults`, `hasUserAccess`, `getSharedForms`, `getForm`, `getPartialFormArray`, `obtainFormLock`), `lib/Constants.php` (Rechte, Typen, Längen, `SUBMISSIONS_LIMIT_MAX`), `lib/Db/FormMapper.php` (`findSharedForms`), `lib/Middleware/ThrottleFormAccessMiddleware.php`, `lib/Capabilities.php`, `lib/Service/SubmissionService.php`, `lib/Db/Answer.php`, `lib/Search/SearchProvider.php`, `appinfo/info.xml` (NC 33 bis 35), `docs/API_v3.md` (v5.4.4 und main)
- Gegenlesen `v5.3.8` und `v5.2.10` (`ApiController.php`, `FormsService.php`)
- `https://apps.nextcloud.com/api/v1/platform/{32,33,34,35}.0.0/apps.json` (Forms-Versionen)
- Repo: `src/mcp_connector/server/__init__.py`, `reg_tables.py`, `tools/tables.py`, `nextcloud/clients/tables.py`, `nextcloud/clients/ocs.py`, `nextcloud/capabilities.py`, `audit/allowlist.py`, `scripts/check_tool_budget.py`, `scripts/tasks_measure.py`, `tests/contract/test_no_destructive_calls.py`, `test_tool_surface.py`, `test_tool_bundles.py`, `provider_classes.py`, `test_tool_text_assurances.py`, `docs/threat-model.md`, `docs/exclusion.md`; `gh issue view 61`, `gh pr view 54 --json files`, `gh pr view 49 --json files`, `gh pr list --state all` (nur gelesen)

### Secondary / Tertiary
- keine; Laufzeitverhalten unter AppAPI und der Oberfläche ist als Annahme markiert und Teil der Messung

## Metadata

**Confidence:**
- Routen und Rechte: HIGH (Quelltext des aktuellen Releases, an zwei älteren Releases gegengelesen)
- Architektur im Repo: HIGH (Vorbilder gelesen)
- Laufzeit (Drosselung unter AppAPI, App deaktiviert, Oberfläche): MEDIUM bis LOW, bewusst in die Messung verlegt
- Budget-Endstand: LOW (Schätzung)

**Recherchedatum:** 2026-11-27
**Gültig bis:** 2026-12-11 (Forms veröffentlicht derzeit etwa wöchentlich; vor Teil B Version und `docs/API_v3.md` neu prüfen)

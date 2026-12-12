# MCP Connector für Nextcloud (Arbeitstitel)

## What This Is

Ein schlankes MCP-only-ExApp für Nextcloud: Nutzer installieren es per Klick aus dem Nextcloud App Store und verbinden damit ihre Nextcloud (Dateien, Kalender, Notizen, Aufgaben, Kontakte, Deck, Talk, Tables, Mail strikt lesend) als Werkzeug mit KI-Assistenten wie Claude, MUCGPT, Cursor oder eigenen Agenten. Zielgruppe v1: Entwickler und Selfhoster; ab Phase 2 deutsche Behörden und Unternehmen mit Datenschutz-Anforderungen (souveräner Arbeitsplatz, openDesk).

## Core Value

Die zugänglichste und sauberste MCP-Anbindung für Nextcloud: per Klick installierbar, spec-konformes OAuth statt App-Passwort-Gebastel, und der Assistent sieht niemals mehr als der angemeldete Nutzer. Seit v1.7 auf Wunsch weniger: was das System-Tag `kein-ki` trägt, sieht er gar nicht.

## Current Milestone: v1.10 Community-Nacharbeiten (Release 0.10.1)

**Goal:** Die gesammelten Community-Nacharbeiten aus v1.9 als Release 0.10.1 in den Store bringen: PR #54 (files_update aus einem ChatGPT-Anhang) landet nach vollem Review, die drei offenen Melder-Themen (#84 Server-Instructions, #59 content-zu-text, ETag-Mitigation) und die drei kleinen Befunde aus Phase 39 werden geschlossen, danach Antworten an die Melder.

**Target features:**
- PR #54 von Excauboi mergen: `files_update` ersetzt eine vorhandene Datei bekannten Typs aus einem ChatGPT-Anhang, hinter `NC_MCP_FILES_UPDATE_ATTACHMENT` (FUPD-01 bis FUPD-03 aus v1.9, Phase-38-Material; Rebase e774fae liegt vor, CI gruen)
- Issue #84: ein Satz in den Server-Instructions haelt den Assistenten auf den Connector-Tools statt der Nextcloud-Weboberflaeche (Vorschlag mit Messung 3/3 zu 0/3 liegt vor); dazu die beiden Hinweise "Open the file in Nextcloud" in documents/ pruefen
- Issue #59: `files_read`, `files_read_as_markdown` und `notes_read` antworten mit `text` statt `content` (Testbuild-Branch test/261211-issue59-text-key, dem Melder zugesagt)
- ETag-Mitigation fuer `files_update` (sekundengenaue Nextcloud-ETags, Befund 39-06, Weg A dokumentiert, jetzt Produktgegenmittel)
- Drei kleine Befunde: Kommentarfix "frozen 27-tool" (server/__init__.py), Adressfeld-Ueberlauf unter 480 px, MCPDeprecationWarning validate_token_resource
- Release 0.10.1: Doku/READMEs/CHANGELOGs DE/EN/FR, Budget- und Faktencheck, Volltest, Tag, Store-Submit, Nachweise; Antworten an die Melder nach dem Store-Release

**Out of scope:** `files_move` (Issue #52) und `notes_update` (Issue #58) bleiben eigene spaetere Milestones (Owner-Fokus: nach 0.10.1 ist PII Redaction dran).

Die Phasenordner 25 bis 39 bleiben in .planning/phases/ liegen, weil Doku, Tests, Skripte und das Runbook auf sie verweisen (Entscheid beim v1.7-Abschluss, seitdem beibehalten).

## Current State

**v1.9 shipped 2026-12-11, Release 0.10.0 im Store** (kein separates Milestone-Audit, wie v1.5 bis v1.8; 21/24 Requirements, FUPD-01 bis FUPD-03 mit Phase 38 auf 0.10.1 zurueckgestellt; vier secure-phase-Vertraege mit threats_open 0; 9694 Unit- und Contract-Tests, CI auf main 919c1fe9 gruen inkl. canary-nc35): Ein Assistent legt mit `contacts_create` einen neuen Kontakt an (neue Karte, neue UID, nie ersetzen, nie loeschen; ohne Nennung nur ins eigene Adressbuch). Hinter `NC_MCP_FORMS` (ab Werk aus) liest `forms_browse` Formulare, Fragen und Antworten mit genau den Rechten der Forms-Ergebnisseite (36/36 Rollen-Zellen gemessen) und legt `forms_create` ein neues, unveroeffentlichtes Formular ohne Freigabe und ohne oeffentlichen Link an; beide aus PR #65 von Excauboi nach eigener Referenzmessung. Hereingeteilte Adressbuecher, Kalender und Aufgabenlisten erscheinen ohne Eigentuemernamen. 28 Werkzeuge im Standard (19550 Bytes), 35 mit allen Schaltern (25900 Bytes), Budget 30000 nach E1. Release: lightweight Tag v0.10.0 auf fd75afa2, store-submit HTTP 201, fuenf Nachweise mit ZAHLEN-Gegenprobe; #61/#62/#66 beantwortet und geschlossen, PR #54 mit 0.10.1-Zusage kommentiert. ETag-Grenze (sekundengenau) dokumentiert statt verschleiert. Nebenlaeufig im Milestone-Zeitraum: 0.9.1 (28.11., Issue #60) und 0.9.2 (06.12., Issue #66).

**v1.8 shipped 2026-11-14, Release 0.8.0 im Store** (kein separates Milestone-Audit, wie v1.5 bis v1.7; 33/33 Requirements, TMOD-07 seit 12.11. Out of Scope; Phasen 31 bis 33 goal-backward verifiziert, Phase 34 mit 48/48 must-haves, Phase 30 als Mess-Spike mit Messbericht docs/spike-tasks.md; 8217 Unit- und Contract-Tests, CI-Lauf 43580117707 auf main 00525cb grün inkl. canary-nc35): Ein Assistent legt mit `files_create_folder` Ordner an, wahlweise mit fehlenden Elternordnern (höchstens 10 je Aufruf), hinter Ausschluss `kein-ki`, Sandbox, Paartest, Kanarie und Audit (#44). Die zehnte Familie `tasks` sucht, liest und legt Aufgaben über CalDAV VTODO an, mit `task:`-Id über `fetch` und Suchprovider, ohne je still in eine fremdsichtbare Liste zu schreiben und ohne Deck-Karten (#32). Hinter `NC_MCP_TASKS_UPDATE` (ab Werk aus) hakt `tasks_complete` eine einzelne Aufgabe ab oder öffnet sie wieder, ändert `tasks_update` ihre Felder und verschiebt `tasks_move` sie samt Unteraufgaben in eine andere Liste, jeweils nur mit gelesener ETag; nichts löscht, auch keine Aufgabe. Die Schreibzusage ist in READMEs, Server-Instruktion, Doku und Store-Text darauf präzisiert und von einem Test gegen die Registry gehalten. 27 Werkzeuge im Standard (18770 Bytes), 31 mit allen Schaltern (22198 Bytes), Budget 26000. Release: Tag v0.8.0 auf b4b6518, store-submit HTTP 201; #32 und #44 beantwortet und geschlossen. Nebenläufig im Milestone-Zeitraum: Releases 0.7.0 (28.10.), 0.7.1 (02.11.), 0.7.2 (06.11.) und 0.7.3 (13.11.).

**v1.7 shipped 2026-10-01** (kein separates Milestone-Audit, wie v1.5 und v1.6; 14/14 Requirements, alle fünf Phasen goal-backward verifiziert, fünf secure-phase-Läufe mit threats_open 0, 5312 Unit- und Contract-Tests, CI-Lauf 36861555478 auf 5a89219 grün inkl. canary-nc35 und SBX-01 gegen echten Findling): Eine Datei oder ein Ordner mit dem kollaborativen System-Tag `kein-ki` (Groß-/Kleinschreibung egal, alle gleichnamigen Varianten, Subtree über die Segmentregel) erscheint in keiner Tool-Antwort mehr, weder als Treffer noch als Inhalt, Ausschnitt, Digest oder eingesetzter Dateiname. Getaggt antwortet byte-gleich wie nicht existent; ist die Prüfung nicht beantwortbar, hält jede Familie ihre dateitragenden Einträge zurück und meldet genau einen degraded-Eintrag, im Erfolgsfall ohne Zähler. Ein REPORT je Antwort (Single-Flight), Fail-closed hängt am REPORT-Ausgang, nicht an der Capability. Pfadlose Findling-, Notes- und comments-Treffer laufen durch dieselbe Sandbox. Die Grenze ist ein Gate: Klassifikations-Freeze 12/3/7, Kanarie über alle 22 Werkzeuge in vier Modi, 14 byte-gleiche Live-Paare, AST-Nadeln gegen jeden Tag-Schreibpfad. `occ mcp_connector:exclusion:check` prüft Existenz, Sichtbarkeit und Varianten nur lesend; docs/exclusion.md (EN/DE/FR) nennt 17 ehrliche Grenzen mit Befundlinks. NICHT released: der Filter reist mit 0.4.0 (geplant nach PR #14), die Store-Texte sind per SHA-256-Pin unverändert. Nebenläufig im Milestone-Zeitraum: Releases 0.3.0 (26.09., Exchange-Pfad und PR-#8-Features), 0.3.1 und 0.3.2 (Hotfixes zu Issues #10, #11, #12), PR #13 gemergt.

**v1.6 shipped 2026-09-26** (kein separates Milestone-Audit, wie v1.5; 15/15 Requirements, jede Phase goal-backward verifiziert, secure-phase 24 mit 38/38 Threats, 4428 Tests): Der Connector nimmt einen nach RFC 8693 getauschten Keycloak-Token (F13-Orchestrator) an und handelt unter dem gemappten Nextcloud-Konto, ohne die Rechtegrenze aufzuweichen. Der Pfad ist ab Werk aus, im Aus-Zustand byte-gleich zu vorher, vor-authentisch gedrosselt, hash-verkettet auditiert (actor-Spalte, Abweisungskette x:exchange), per `occ mcp_connector:exchange:check` ohne Live-Zugriff verprobbar und in docs/token-exchange.md mit ehrlich markierten Grenzen dokumentiert. Zwei-Konten-Negativbeweis gemessen (docs/exchange-evidence.md). Die vier F13-Entscheidungen bleiben Konfiguration mit dokumentierten Defaults; die Rolle von `occ oauth2:add-client` ist als offene F13-Antwort markiert (Owner 24.09.). Akzeptiert: T-24-32 (mitfahrende Nextcloud-Anmeldung entscheidet vor dem Token; gemessen, dokumentiert, keine Rechteausweitung; R-24-05, Owner 26.09.). NICHT released: der Exchange-Pfad reist erst mit 0.3.0 (nur mit Owner-Freigabe). Nebenläufig im Milestone-Zeitraum: Community-PR #8 (piAreSquare) gemergt (files_download, Chunk-Upload, NC_MCP_FILES_ROOT-Sandbox), main darauf rebased.

**v1.5 shipped 2026-08-31, Abschluss nachgetragen 2026-09-18** (kein Milestone-Audit): Release 0.1.11 (gekürzter Trifecta-Absatz, Autorenkontakt admin@infranode.dev), zeitboxierter openDesk-Spike auf OpenProject mit Fragenliste für den ISV-Call, Audit-Log als erster Enterprise-Baustein (hash-verkettet, ab Werk aus, Phasen 18+19 inkl. Bedienung und Textnachzug). Zwischen v1.5 und v1.6 ausserhalb von Milestones: PR #6 Standalone-OAuth (DaniW42, 0.2.0) und PR #7 Anzeigename gemergt, Releases 0.2.0 (nur GitHub/ghcr) und 0.2.1 (Store, Textrelease).

**v1.4 shipped 2026-08-28** (Audit passed 4/4, Release 0.1.10 live im Store): Die Store-Beschreibung trägt jetzt einen kurzen Enterprise-Abschnitt mit dem Kontakt admin@infranode.dev, und die private Outlook-Adresse ist aus dem öffentlichen Manifest verschwunden. Dazu die Doku-Reste aus v1.3: Übersetzungsfehler in README.fr/de, hängende Changelog-Linkdefinition, Ampersand-Kommentar, chronologische Nachweistabelle, und die Reichweite des Vokabular-Gates gegenüber .planning ist als begründete Ausnahme mit Halter-Test entschieden. Kein Code geändert: dieselben 21 Werkzeuge, Budget 15712/18000. Lehre des Milestones: Beweisdokumente brauchen dieselbe Faktenprüfung wie Code, und ein als behoben gebuchter Review-Befund ohne nachgefahrenen Beleg ist schlimmer als ein offener.

**v1.3 shipped 2026-08-26** (Audit passed 6/6, Release 0.1.9 live im Store): Konsistenz- und Härtungs-Schulden aus v1.2 geschlossen (`message_truncated` je Ebene eine Bedeutung, Id-Codec einzige Quelle, AST-Gate gegen Privat-Durchgriffe, drei Security-Nachzieher als Regressionstests). CIMD nach den v1.1-Review-Fixes live NACHGEMESSEN statt behauptet (Messweg A, echter Client, POST /register = 0, Gegenprobe mit abgeschaltetem Schalter). Enterprise-Fake-Door (ISV-Vorhaben) in READMEs und Store-Beschreibungen EN/DE/FR, ohne Preis, Kontakt k.cherif@outlook.de; Owner-Entscheid D-07: kein Issue, keine Enterprise-Interna im Repo. GitHub-Actions auf Node-24-Majors (setup-uv exakt gepinnt), per CI-Lauf und release.yml-Dry-Run validiert. Codebasis: ~2812 Tests grün, Budget 15711/18000 über 21 Tools.

**v1.2 shipped 2026-08-25** (Audit passed 17/17, Release 0.1.8 live im Store): 21 Tools über neun Familien. Talk (Konversationen/Verlauf nachweislich nebenwirkungsfrei lesen, Senden als einziger direkter Nachrichtenkanal, instanzweit abschaltbar per NC_MCP_TALK_SEND), Tables (lesen über drei Ebenen, Zeile anlegen über Spaltentitel), Mail strikt lesend (Konten/Postfächer/Envelopes/Volltext, AST-Grep-Gate gegen jeden Schreibaufruf, Lethal-Trifecta-Doku). prepare_context mit vier Beinen (Termine, Suche, Talk-Digest, Mail-Ungelesen-Zähler), je eigenes Zeitbudget und degraded-Eintrag, live gemessen. fetch löst sieben Id-Arten auf (file/note/card/event/mail/message/table). Budget-Gate erstmals gesenkt statt angehoben: 18000 aus 15612 gemessenen Bytes. Codebasis: ~2770 Tests grün, ruff/pyright/vulture sauber.

**v1.1 shipped 2026-08-20** (Audit passed 7/7, Verification 6/6, Security 74/74): CIMD als DCR-Alternative live bewiesen (Claude Code verbindet ohne Registrierung), SSRF-gehärteter Dokumentabruf, RFC-8252-Loopback-Portregel, CIMD als fünfter Admin-Settings-Wert, Cursor-Befund gemessen und per BL-14 entschieden ("sichtbar machen plus Doku", D-35 steht), Ein-Klick-Story auf NC 34.0.3 wörtlich wahr (Store-UI zeigt beide Knöpfe), Conference-Demo-Runbook (82 s, durchgefahren) plus Lightning-Talk-Entwurf. Phase 7 (MUCGPT/F13/BaerGPT) per Owner-Entscheid deferred, extern getaktet. **Release 0.1.3 ist seit 21.08. live im Store** (Owner-Freigabe erteilt, alle Runbook-Proofs geschlossen; trägt CIMD, Loopback-Portregel, Admin-CIMD-Schalter, E5-Ausweg, F2 serverInfo.version). Codebasis: ~2208 Unit-/Contract-Tests grün, ruff/pyright/vulture sauber.

**v1.0 shipped 2026-08-20.** Release 0.1.2 ist live im Nextcloud App Store
(apps.nextcloud.com/apps/mcp_connector), 16 Tools, OAuth 2.1 E2E gegen Claude.ai und
ChatGPT bewiesen, Per-User-Verwaltung live, Purge/Deinstallation live bewiesen, alle 27
v1-Requirements erfüllt (Audit passed). Codebasis: Python 3.13, mcp 2.0, ~1800 Unit-/
Contract-Tests grün, ruff/pyright/vulture sauber. Offene Posten im BACKLOG (BL-01..05,
BL-12 MUCGPT-Verprobung wartet auf it@M-Antwort).

## Next Milestone Goals

Kandidaten nach v1.10 (Stand 2026-12-12; Release 0.10.1 ist jetzt Current Milestone):
- **Zugesagte Feature-Wuensche:** `files_move` als opt-in (Issue #52, Owner-Zusage vom 17.11.), `notes_update` (Issue #58)

Aeltere Kandidaten (Stand v1.8, unveraendert gueltig):
- **Tag-Alias `no-ai` neben `kein-ki`:** eigene kleine Phase nach 0.8.0 (Entscheid 13.11.2026); die Schreibweise beim Owner erfragen, bevor geplant wird. Berührt D-v1.7-01 (fester Tag-Name, keine Konfiguration), deshalb ein fester zweiter Name, kein Konfigurationswert
- **Audit-Grund "unspecified" bei veraltetem ETag:** offen aus Phase 34 (34-11): ein mit veralteter ETag abgelehnter Schreibversuch trägt im Audit heute den Grund "unspecified"
- **Forum-Post zu 0.8.0:** zurückgestellt, bis PII Redaction und Audio & Video Search fertig sind; der Owner postet
- **Enterprise-Governance auf dem Tag (EXCL-F01):** instanzweite Policies, Allow-Mode, Blocked-Access-Beweis im Audit-Log, Vier-Augen; bezahlte Schicht, erst nach dem Fabrice-Call
- **F13-Wiederaufnahme**, sobald Denny Mattern antwortet: EXCH-F01, EXCH-F02, CLIENT-02
- Enterprise-/ISV-Spur: Fake-Door-Auswertung ab Oktober, Findling-Pro-Entscheid vertagt auf 03.11.
- openDesk in der Breite (v2.0), Mail-Entwürfe/Talk-Threads, MUCGPT/BaerGPT-Verprobung (CLIENT-01/03): unverändert spätere Kandidaten

## Requirements

### Validated

- ✓ Kontakt anlegen ohne Ueberschreib-Risiko , v1.9 (contacts_create live auf NC 34 und 35, 412 bei belegter UID, Ablehnung fuer generierte, fremde und nur-lesbare Buecher)
- ✓ Forms lesen mit exakt den Rechten der Ergebnisseite , v1.9 (36/36 Rollen-Zellen gleich dem, was Forms gewaehrt; Community-PR nach Referenzmessung aufgenommen)
- ✓ Geteilte Sammlungen ohne Eigentuemernamen , v1.9 (Phase 36.1, Antworten, Fehler, Hinweise und Suchtreffer gemessen)
- ✓ Release-Pipeline mit Beleg-Disziplin , v1.9 (jede Aussenwirkung mit eigener Owner-Freigabe; Belegzeile muss in der Datei stehen, zweimal vom secure-phase-Lauf erzwungen)
- ✓ Als ExApp per Klick aus dem Nextcloud App Store installierbar (AppAPI/Deploy Daemon) , v1.0 (Store-Release 0.1.0..0.1.2; Ein-Klick-Lücke via Declarative Admin-Settings geschlossen)
- ✓ MCP-Spec-konformes OAuth 2.1 , v1.0 (Claude.ai und ChatGPT verbinden sich nur mit der Resource-URL; DCR, PKCE, Rotation mit Reuse-Detection)
- ✓ Per-User-Verwaltung in den Nextcloud-Settings , v1.0 (Verbindungsseite unter Settings/Security, Pause wirkt an allen 4 Autorisierungspunkten)
- ✓ Kuratierte Tool-Basis , v1.0 (16 Tools, Budget-Gate 12500 Bytes, Contract-Test gegen die aktive Registry)
- ✓ prepare_context , v1.0 (Suche + Terminwoche in einem Aufruf, Marker-Filter gegen Text-Fälschung)
- ✓ Risikoarme Writes, destruktive Ops konstruktionsbedingt ausgeschlossen , v1.0 (AST-Grep-Gate, Zwei-Konten-Negativbeweis); seit 0.8.0 mit den benannten Ausnahmen `files_update` und den drei Aufgabenwerkzeugen, je nur mit ETag und nur bei eingeschaltetem Schalter (ab Werk aus), Löschen weiter ausgeschlossen
- ✓ Transport stdio + Streamable HTTP, App-Passwort + Login Flow v2 , v1.0
- ✓ App-Store-Einreichung vor der Nextcloud Conference September 2026 , v1.0 (eingereicht 2026-08-19, fünf Wochen vor Termin)
- ✓ Contribution-Fix an nextcloud/context_agent#227 , v1.0 (Fork + DCO-signierter Fix, Disclosure in #203)
- ✓ Client ID Metadata Documents als DCR-Alternative, SSRF-geprüft , v1.1 Phase 6 (Claude Code verbindet sich live ohne Registrierung; DCR-Kontrollen greifen wortgleich, kein Fetch außerhalb von /authorize)
- ✓ Cursor-Verhalten gemessen statt vermutet, Loopback-Portfrage beantwortet , v1.1 Phase 6 (Teilregistrierung wirkt live mit 201; Cursor scheitert belegt an seiner eigenen cursor://-Adresse, Owner-Entscheid BL-14 "sichtbar machen plus Doku"; RFC-8252-7.3-Portregel eingebaut und mit wechselnden Ports live bestätigt)
- ✓ NC-34.0.3-UI-Smoke: Ein-Klick-Installation über die Store-UI nachgewiesen , v1.1 Phase 6 (Deploy-and-enable- und Remove-Knopf gemessen, Doku/Store-Text EN/DE/FR sagen das Gemessene)
- ✓ Conference-Demo-Material , v1.1 Phase 6 (Runbook einmal komplett durchgefahren, 82 s; Lightning-Talk-Entwurf, CfP-Schließung im Kopf vermerkt)
- ✓ Talk-Familie: lesen nebenwirkungsfrei (vier Leseparameter live gemessen), senden token-adressiert und admin-abschaltbar , v1.2 (TALK-01..04)
- ✓ Tables-Familie: drei Lese-Ebenen gekappt, Zeile anlegen über Spaltentitel mit Vorab-Ablehnungen , v1.2 (TABLES-01..02)
- ✓ Mail-Familie strikt lesend inkl. Volltext, Filtergrammatik und AppAPI-Erreichbarkeitsbeweis , v1.2 (MAIL-01..04)
- ✓ Lethal-Trifecta ausdrücklich adressiert (Doku + Store-Text dreisprachig + TALK-04-Schalter) , v1.2 (SEC-01)
- ✓ prepare_context mit Talk-Digest und Mail-Zählern, gemessen statt geschätzt , v1.2 (CTX-01..02)
- ✓ Budget-Gate auf Messung verankert (18000), Suchtreffer aus Talk/Tables auflösbar , v1.2 (TOOL-15..16)
- ✓ Release 0.1.8 im Store mit vier Nachweisen und Owner-Tag-Gate , v1.2 (EXAPP-07)
- ✓ Konsistenz-Nachzieher: eine Bedeutung je Antwortschlüssel, Id-Codec als einzige Quelle, keine Privat-Durchgriffe (AST-Gate) , v1.3 (TOOL-17..19)
- ✓ Security-Nachzieher als Regressionstests statt Prüfschritte, Vokabular-Gate in voller Reichweite , v1.3 (SEC-02)
- ✓ CIMD live nachgemessen: echter Client verbindet ohne Registrierung, Gegenprobe mit Schalter aus, selbsttragende Proof-Zeile , v1.3 (EXAPP-08)
- ✓ Release 0.1.9 im Store mit elf Proof-Zeilen, Owner-Tag-Gate und Signatur über das heruntergeladene Asset , v1.3 (EXAPP-09)
- ✓ Doku-Reste aus v1.3 geschlossen und Vokabular-Gate-Reichweite entschieden , v1.4 (DOC-01, DOC-02, SEC-03)
- ✓ Release 0.1.10 im Store mit dem gekürzten Enterprise-Abschnitt und dem Kontaktwechsel auf admin@infranode.dev , v1.4 (EXAPP-10)
- ✓ Release 0.1.11, openDesk-Spike (OpenProject, Fragenliste für den ISV-Call) und Audit-Log als erster Enterprise-Baustein , v1.5 (Abschluss nachgetragen 2026-09-18)
- ✓ Eine gehärtete Schlüsselsatz-Schicht (oauth/jwks.py: Abkühlzeit, Single-Flight, fail-closed), PyJWT 2.14 + cryptography 50.0.1 , v1.6 (EXCH-01, DEP-01)
- ✓ Vollständige Keycloak-JWS-Prüfung als freistehende Funktionen, jede Abweichung ein eigener detailfreier Grund , v1.6 (EXCH-02, EXCH-03)
- ✓ Exchange-Pfad als Kette hinter unveränderter Transportgrenze: eigener Namensraum ab Werk aus, formbasierte Weiche, vor-authentische Drossel, Aus-Zustand byte-gleich , v1.6 (CONF-01, EXCH-04, EXCH-05)
- ✓ Konto-Mapping ohne stille Kontoanlage (zwei Profile, kanonischer Principal), AppAPI-Impersonation fail-closed, Standalone-Bindung mit Enrollment und sofortigem Widerruf , v1.6 (MAP-01, MAP-02, CRED-01, CRED-02)
- ✓ Audit-Anschluss (actor-Spalte, gebremste Abweisungskette), Trockenlauf-Kommando, Zwei-Konten-Negativbeweis gemessen, Einrichtungsdoku mit ehrlichen F13-Grenzen , v1.6 (AUDIT-07, EXCH-06, EXCH-07, EXCH-08)
- ✓ Ausschluss-Tag `kein-ki` in allen dateitragenden Familien: Subtree, ein REPORT je Antwort, fail-closed mit drei Zuständen, getaggt byte-gleich zu nicht existent, Talk setzt keine getaggten Dateinamen ein , v1.7 (EXCL-01 bis EXCL-06)
- ✓ Sandbox-Parität für pfadlose Findling-Treffer und Notes , v1.7 (SBX-01, SBX-02; SBX-01 im CI gegen echten Findling)
- ✓ Die Grenze als Gate: Klassifikations-Freeze, Kanarie über alle Werkzeuge, byte-gleiche Paare auch im Ausfall, AST-Nadeln gegen Tag-Schreibpfade , v1.7 (GATE-01 bis GATE-03, EXCL-07)
- ✓ Prüfkommando `occ mcp_connector:exclusion:check` und dreisprachige Betreiberdoku mit ehrlichen Grenzen , v1.7 (OPS-01, DOC-03)
- ✓ Store-Text-Erwähnung des Tags `kein-ki` in drei Sprachen , Release 0.4.0 (EXCL-F02; `appinfo/info.xml` des Tags v0.4.0 nennt das Tag in EN, DE und FR)
- ✓ Mess-Spike für Aufgaben und Ordner gegen echte Instanzen, kein Abbruchkriterium ausgelöst , v1.8 (MESS-01 bis MESS-06; Messbericht docs/spike-tasks.md)
- ✓ Ordner anlegen über `files_create_folder` hinter der v1.7-Kette, live auf Nextcloud 35 und 32 unter Impersonation , v1.8 (FOLD-01 bis FOLD-06; docs/folder-evidence.md)
- ✓ Tasks-Bundle suchen, lesen, anlegen als zehnte Familie, `task:`-Id über `fetch` und Suchprovider , v1.8 (TASK-01 bis TASK-09; docs/tasks-evidence.md)
- ✓ Eine einzelne Aufgabe abhaken, wieder öffnen, ändern und verschieben, nur mit gelesener ETag und hinter `NC_MCP_TASKS_UPDATE`; kein Löschen , v1.8 (TMOD-01 bis TMOD-06, TMOD-08; TMOD-07 per Owner-Entscheid 12.11.2026 gestrichen)
- ✓ Doku, präzisierte Schreibzusage, dreisprachiger Store-Text und Release 0.8.0 im Store , v1.8 (DOC-04, DOC-05, EXAPP-13 bis EXAPP-15)

### Active

- [ ] v1.9: Kontakt anlegen über `contacts_create` (CONT-01 bis CONT-06, Issue #62)
- [ ] v1.9: Forms lesen und anlegen über `forms_browse` und `forms_create` aus dem PR von Excauboi (FORM-01 bis FORM-07, Issue #61)
- [ ] v1.9: Ersetzen aus einem ChatGPT-Anhang aus PR #54 (FUPD-01 bis FUPD-03, Owner-Bestätigung offen)
- [ ] v1.9: Budget, Doku und Release 0.10.0 (BUDG-01, DOC-06, EXAPP-16 bis EXAPP-18)
- [ ] Enterprise-Governance auf dem Tag (EXCL-F01, bezahlte Schicht, nach dem Fabrice-Call)
- [ ] Tag-Alias `no-ai` neben `kein-ki` (eigene kleine Phase nach 0.8.0, Schreibweise beim Owner erfragen)
- [ ] Audit-Grund "unspecified" bei veraltetem ETag klären (offen aus 34-11)

(Weiter extern getaktet: MUCGPT/F13/BaerGPT-Verprobungen, files_update via Community-PR nach Design-Issue #9.)

### Out of Scope

- openDesk-Suite-Breite (OpenProject, XWiki, Matrix, OX) - Phase 3 nach Oktober 2026, eigener Meilenstein
- Tool-Flut (100+ Tools) - bewusste Gegenposition zum Platzhirsch; Client-Tool-Limits (z.B. Cursor 80) machen Flut zum Nachteil
- Destruktive Operationen (Löschen, Überschreiben, Teilen/Freigaben ändern) - Sicherheitsversprechen der v1: "kann konstruktionsbedingt nichts zerstören". Löschen bleibt auch in 0.8.0 ausgeschlossen, auch für Aufgaben (E13, Owner 12.11.2026); die einzigen Ausnahmen beim Ändern sind `files_update` hinter `NC_MCP_FILES_UPDATE` und das Abhaken, Ändern und Verschieben einer einzelnen Aufgabe hinter `NC_MCP_TASKS_UPDATE`, je ab Werk aus und nur mit gelesenem ETag
- Aufgabenlisten anlegen, umbenennen oder löschen; wiederkehrende Aufgaben ändern oder abhaken; mehrere Aufgaben je Aufruf, ausgenommen die Unteraufgaben einer genannten Aufgabe beim Abhaken und Verschieben (Owner, 12.11.2026); eine Aufgabe löschen (Owner, 12.11.2026, Auswahl "Löschen raus"); Zwischenzustände, Erinnerungen und `ATTACH`; Deck über CalDAV; Kalendertermine ändern (v1.8, Owner 11.11.2026; die Ausnahme von der Zeile darüber für eine einzelne Aufgabe steht im Milestone-Abschnitt und in den Key Decisions E8, E13, E14)
- Ordner umbenennen, verschieben oder löschen; ein Schalter `create_parents` an `files_upload` - wäre ein stiller Zweitschreiber (v1.8)
- Eigener LLM/RAG-Index - der MCP liefert Daten, das Modell sitzt beim Client; semantische Suche hat der Platzhirsch (Qdrant+Ollama), wir differenzieren über Zugänglichkeit und Auth
- Konfigurierbarer Tag-Name oder Aliase für den Ausschluss - jede Konfigurationsstelle wäre eine Fail-open-Stelle (D-v1.7-01)
- "n Einträge zurückgehalten"-Zähler in Antworten - Existenz-Orakel (D-v1.7-02); nur der degraded-Eintrag bei gescheiterter Prüfung
- Schließung der Freigabe-Grenze beim Ausschluss-Tag - plattformseitig, als Grenze dokumentiert (docs/exclusion.md)
- Konkurrenz zum Nextcloud Assistant/context_agent als Agent-Plattform - wir sind bewusst MCP-only (genau die in context_agent#203 gewünschte, unerfüllte Nische)

## Context

**Marktlage (recherchiert 14.08.2026):**
- Offizieller MCP-Server existiert versteckt in der ExApp context_agent: nur statische App-Passwort-Bearer (kein OAuth, Issue #74), skaliert laut eigener Doku nicht, aktuell inkompatibel mit MCP-SDK >= 1.28 (Issue #227), MCP-only-ExApp explizit gewünscht und abgelehnt/nicht gebaut (Issue #203)
- Community-Platzhirsch cbcoutinho/nextcloud-mcp-server: 324 Stars, sehr aktiv, 110+ Tools über 12 Apps, AGPL, Login Flow v2, semantische Suche; kein ExApp, kein spec-konformes OAuth, keine Per-User-Verwaltung in der NC-UI
- Unbesetzte Lücken = unsere Differenzierer: (1) MCP-Authorization-Spec-OAuth, (2) Per-User-Verwaltung in Nextcloud-Settings, (3) Remote-Skalierbarkeit, (4) MCP-only-ExApp im Store

**Wiederverwendbare Basis:** InfraNode-MCP (C:\Users\Student\infranode-api\src\infranode\mcp\, live auf mcp.infranode.dev): Tool-Annotationen, Schema-Diät (-27% Tokens), Graceful-Degradation-Wrapper, ASGI-Rate-Limiting, freistehende testbare Tool-Funktionen, Registry-Listing-Playbook.

**Nextcloud-API-Matrix (recherchiert):** WebDAV (Dateien + SEARCH), CalDAV, CardDAV, Notes-REST, Deck-REST, Unified Search OCS (berechtigungstreu, parallelisierbar über Provider). OCS immer mit OCS-APIRequest: true + Accept: application/json.

**MCP-Spec-Lage (korrigiert 14.08. nach Stack-Research):** mcp 2.0.0 ist seit 28.07.2026 GA (stabil), 1.x ist Maintenance-only. Entscheidung: mcp>=2.0,<3 (bedient 2025er- und 2026er-Stateless-Clients aus demselben Endpoint), dokumentierter Fallback-Pin >=1.29,<2. Kein Session-State in Tools (Pagination über Handles).

**Strategisches Umfeld:** Dataport/Brandmann-Termin 21.08. GESTRICHEN (keine Rückmeldung seit 13.07., Owner-Entscheid 20.08.), DFKI/Porta ab 25.08., MUCGPT 2.0 kann MCP (Abnehmer-Story München/Stuttgart, Verprobung deferred bis it@M antwortet), ZenDiS/openDesk als Phase-3-Ziel. Nextcloud Conference September 2026 = Launch-Anker (CfP zu; Demo + Talk-Entwurf liegen bereit).

## Constraints

- **Timeline**: v1 lauffähig + App-Store-Einreichung vor der Nextcloud Conference September 2026 - harte Deadline, notfalls Scope kürzen, nie den Termin
- **Tech stack**: Python 3.13 + offizielles MCP-SDK (mcp[cli] ~1.27), uv als Toolchain (lokales System-Python ist defekt), Docker/WSL2 für lokale Test-Nextcloud
- **Lizenz**: AGPL-3.0 - passt zur Nextcloud-Ökosystem-Kultur und maximiert die Chance offizieller Übernahme
- **Repo**: public auf GitHub street1983nk (privates Konto, NICHT Akara-GitLab) - Konto-Trennungs-Regel
- **Solo-Betrieb**: Ein Entwickler; Wartungsaufwand pro Feature zählt, kuratiert schlank schlägt breit
- **Sprache**: Code/README Englisch (internationales Nextcloud-Publikum), Projektkommunikation Deutsch; keine Em-Dashes, echte Umlaute in deutschen Texten
- **Security**: Der MCP darf nie mehr sehen als der angemeldete Nutzer (Berechtigungs-Durchgriff); keine destruktiven Writes bis auf die eng benannte Ausnahme, eine einzelne Aufgabe abzuhaken, wieder zu öffnen, in den genannten Feldern zu ändern und in eine andere Liste zu verschieben, nur mit gelesenem ETag und nur bei eingeschaltetem `NC_MCP_TASKS_UPDATE` (ab Werk aus), sowie `files_update` mit ETag hinter `NC_MCP_FILES_UPDATE`; Löschen bleibt ausgeschlossen, auch für Aufgaben

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| PR #54 nicht in 0.10.0 (Q-38-01 option-c, 10.12.2026) | kein Rebase, vier Lesebefunde ungeklaert, keine Reaktion; Termin schlaegt Umfang | ✓ Good , 0.10.0 ohne Wartezeit im Store, PR #54 sauber auf 0.10.1 vertagt mit oeffentlicher Zusage |
| ETag-Sekundengrenze dokumentieren statt Release anhalten (Weg A, 10.12.2026) | NC-Verhalten, kein 0.10.0-Delta; Produktgegenmittel als 0.10.1-Kandidat | ✓ Good , ehrliche Grenze in Threat-Model/Privacy/Hardening, Release puenktlich |
| Issue-Antworten nach dem Store-Release direkt posten lassen (Owner hebt D-39-06 am 11.12. auf) | Melder warten; Entwuerfe waren freigegeben, Release war draussen | ✓ Good , drei Issues am Release-Tag geschlossen, Zusagen oeffentlich |
| MCP-only-ExApp statt Standalone-Server oder context_agent-Konkurrenz | Explizit nachgefragte, unbesetzte Nische (context_agent#203); Store-Distribution = Zugänglichkeits-Vorsprung | ✓ Good , im Store gelandet, Nische bestätigt (Release-Ankündigung in #203 positiv aufgenommen) |
| OAuth 2.1 nach MCP-Authorization-Spec als Kern-Differenzierer | Meistgefordertes Feature im Ökosystem (context_agent#74); niemand hat es | ✓ Good , Claude.ai und ChatGPT verbinden plug-and-play, E2E gemessen |
| Kuratiert schlank (~15-20 Tools) statt Tool-Flut | Client-Tool-Limits real; Platzhirsch hat Breite schon; Schema-Diät-Patterns vorhanden | ✓ Good , 16 Tools bei 11268/12500 Bytes Budget |
| mcp>=2.0,<3 statt 1.x (revidiert 14.08.) | 2.0.0 seit 28.07. GA; v2 bedient alte und neue Clients aus einem Endpoint | ✓ Good , Matrix-Test SDK 1.29 + 2.x gegen dieselbe URL grün |
| Contribution-Fix an context_agent#227 als Flanke | Sichtbarkeit + Goodwill beim Nextcloud-Team vor der Conference | ✓ Good , Fix eingereicht, Disclosure platziert |
| AGPL-3.0 | Ökosystem-Kultur; Übernahme-Chance wichtiger als maximale Wiederverwendbarkeit | ✓ Good |
| Risikoarme Writes, destruktive Ops ausgeschlossen | "Kann nichts zerstören" ist Verkaufsargument, kein Mangel; seit 0.8.0 präzisiert: nichts löscht (auch keine Aufgabe, E13), Ändern nur über `files_update` und die drei Aufgabenwerkzeuge, je mit ETag und Schalter ab Werk aus | ✓ Good , als Gate implementiert (AST-Grep), Kern der Store-Beschreibung und des LinkedIn-Narrativs |
| Fail-closed bei DCR-redirect_uris revidiert zu Teilregistrierung (20.08.) | Cursor registriert 3 URIs auf einmal, eine unzulässige sperrte den ganzen Client aus | ✓ Good , wirkt live (201 mit den zwei zulässigen Adressen); Cursor scheitert danach an sich selbst (schickt die verworfene cursor://-Adresse an /authorize) |
| BL-14 "sichtbar machen plus Doku" statt cursor://-Registrierung (Owner, 20.08.) | D-35 steht (Desktop-Schemes kann jede App abfangen); E5-Seite nennt den App-Passwort-Ausweg, Doku den Grund | ✓ Good , Phase 6 verified 6/6, kein Sicherheitsversprechen aufgeweicht |
| MUCGPT-Verprobung als geführte Lücke abgenommen (Owner, 20.08.) | Braucht fremde Instanz (it@M); Protokoll einlösbar dokumentiert | , Pending (Mail gesendet, Antwort ausstehend) |
| v1.2 "Kuratierte Breite" vorgezogen statt auf Store-Feedback zu warten (Owner, 21.08.) | Talk/Tables/Mail sind die meistgefragten Familien; Schlankheit bleibt über Schema-Diät und Budget-Gate | ✓ Good , 21 Tools bei 15657/18000 Bytes, Gate gesenkt statt angehoben |
| talk_send kommt, hinter neuem Admin-Schalter (Owner, 21.08., Lethal-Trifecta-Entscheid) | Ausgangskanal gehört der Administration; Kette benannt statt beschwiegen | ✓ Good , Ende-zu-Ende gemessen, SEC-01 dreisprachig im Store-Text |
| Mail strikt lesend, kein Schreibpfad im Client | Sensibelste Familie; "kann nichts zerstören" bleibt wörtlich wahr | ✓ Good , AST-Grep-Gate mit 9 Nadeln + Gegenproben, live nebenwirkungsfrei bewiesen |
| Release-Signatur immer über das heruntergeladene Asset, Branch-Push vor dem Tag | tar.gz nicht byte-reproduzierbar (45710 lokal vs 45546 publiziert bei 0.1.8); Store-Links zeigen auf main | ✓ Good , Runbook Schritt 4/6 präzisiert, Skript-Ausgabe entschärft (eb05a6f); bei 0.1.9 wörtlich eingehalten (47546 lokal vs 47264 publiziert, Verified OK) |
| Enterprise-Fake-Door mit dem Release 0.1.9 ausgeliefert (Owner, 25.08., ISV-Vorhaben) | Store liest das Manifest nur beim Upload; READMEs waren ohnehin offen; Signale messen statt bauen | , Pending (Go-Kriterium: >=5 Org-Signale in 6 Wochen oder 1 Ankerkunde; Auswertung ab Oktober) |
| D-07: kein Enterprise-Issue, keine Enterprise-Interna im Repo (Owner, 26.08.) | Interne Messkriterien gehören nicht vor die Zielgruppe, die gemessen wird | ✓ Good , Entwurf + Go-Kriterium aus dem Repo entfernt (f9b3d2d), nur lokal beim Owner |
| CIMD-Nachmessung über Messweg A gegen den Kandidaten VOR dem Tag (25.08.) | Beweis darf nicht von der Owner-Freigabe abhängen; Quellstand == Tag-Stand per leerem Diff belegt | ✓ Good , echter Client, POST /register = 0, Gegenprobe 0 Sockets |
| D-v1.6-01: Exchange-Vollmacht über AppAPI-Impersonation (ExApp) bzw. vorab gebundene Autorisierung (Standalone), keine neue Vollmachtsklasse (Owner, 18.09.) | Rechtegrenze bleibt bei Nextcloud; keine stille Kontoanlage, kein Provisioning je Nutzer | ✓ Good , beide Wege gemessen (Impersonationslog, 200-dann-401-Widerruf) |
| Nur entscheidungsunabhängige Teile bauen, F13-Abhängiges als Konfiguration mit Defaults (Milestone-Prämisse 18.09.) | Kein Warten auf externe Antworten; Spec-Note-Zusage einhalten | ✓ Good , 15/15 Requirements ohne eine einzige F13-Antwort geliefert, Andockpunkte dokumentiert |
| Rolle von occ oauth2:add-client als OFFENE F13-Antwort markiert statt geraten (Owner, 24.09., Checkpoint 24-09) | Eine geratene Empfehlung in einer Einrichtungsdoku baut falsche Instanzen | , Pending (Frage liegt bei F13, ein Test hält die Markierung) |
| T-24-32 akzeptiert statt Code-Mitigation (Owner, 26.09., R-24-05) | Gemessen, dokumentiert, keine Rechteausweitung; vorgesehener Betrieb ist Server-zu-Server ohne zweite Anmeldung | ✓ Good , Härtung in middleware.py bleibt als Option benannt |
| D-v1.7-01/02: fester Tag-Name `kein-ki` ohne Konfiguration, kein Zurückgehalten-Zähler (Owner, 26.09.) | Konfigurationsstellen sind Fail-open-Stellen, ein Zähler ist ein Existenz-Orakel | ✓ Good , Paartests belegen Byte-Gleichheit getaggt gegen nicht existent, auch im Ausfall |
| D-25-05: Fail-closed hängt am REPORT-Ausgang, nicht an der systemtags-Capability; Notes werden gebaut; ein REPORT je Antwort (Owner, 27.09., nach Messung) | Mess-Spike: App-aus lässt REPORT auf NC 32 bis 35 unverändert, Notiz-Id gleich fileid, PostgreSQL 0,182 s bei 5000 Treffern | ✓ Good , die Architektur stand vor dem ersten Code auf Messungen; SQLite-Grenze als ehrliche Doku-Grenze |
| D-26-01/02: nur das Tag als Ausschlussliste, kein Admin-Schalter (Owner, 27.09.) | Eine zweite Liste oder ein Schalter wäre eine zweite Fail-open-Stelle | ✓ Good , ein Weg, ein Prüfkommando statt Schalter |
| Wanduhr prepare_context mit Begründung abgenommen statt weiter optimiert (Owner, 28.09.) | Code nach 27-10 gegen die abwechselnde Kontrolle nicht messbar langsamer; Rauschen größer als die Reserve | , Pending (Schwellen unverändert dokumentiert, Request-Seite belegt; nach 0.4.0 erneut messen) |
| D-28-21: Talk-Datei-Räume im Suchprovider talk-conversations filtern (Owner, nach Kanarie-Fund) | Die Kanarie fand einen echten Abfluss des getaggten Dateinamens | ✓ Good , Kanarie danach in allen vier Modi 22/22 grün |
| PR #8 nach 4 Tagen Funkstille selbst fertiggestellt und gemergt (25.09.) | Sollte den Beitrag nicht verfallen lassen; verstiess aber gegen die Owner-Ansage "erst handeln, wenn er antwortet" | ⚠ Revisit , Regel seitdem: fremde PRs nie ohne Antwort des Beitragenden oder fallbezogene Owner-Freigabe fertigstellen |
| E1 (v1.8): Größenbudget der Werkzeugliste nach der Hausregel anheben (Messung plus 15 Prozent, auf 500 gerundet), Decke je Werkzeug bleibt 1400 (Owner, 11.11.2026, "Wie empfohlen") | Die neuen Werkzeuge passen nicht in 2294 freie Bytes (gemessen 15706 von 18000 bei 23 Werkzeugen); schmaler schneiden hieße Beschreibungen ohne Beispiel | , Umgesetzt in 0.8.0: Budget 26000 Bytes, gemessen 22198 mit allen Schaltern an (31 Werkzeuge), 18770 im Standard (27 Werkzeuge) |
| E2 (v1.8): eigenes Bundle `tasks` als zehnte Familie (Owner, 11.11.2026, "Wie empfohlen") | Getrennt abschaltbar; Bundle-Namen sind eingefrorene öffentliche API, eine spätere Umsortierung wäre ein Bruch | , Umgesetzt in 0.8.0 (Phase 32) |
| E3 (v1.8): `task:`-Id über `fetch` und Provider `tasks` auflösbar, eigener Plan, verschiebbar (Owner, 11.11.2026, "Wie empfohlen"; am selben Tag bekräftigt: bleibt drin) | Jede andere adressierbare Art ist über `fetch` lesbar | , Umgesetzt in 0.8.0 (Phase 32, TASK-09) |
| E4 (v1.8): Schreibziel ohne `list` nur bei genau einer eigenen Liste, sonst Fehler mit den Namen; nie still in geteilte Listen (Owner, 11.11.2026, "Wie empfohlen") | Lehre WR-04 aus dem Kalender-Bundle; für Aufgaben gibt es keinen festen Standard-URI | , Umgesetzt in 0.8.0 (Phase 32, TASK-06) |
| E5 (v1.8): vorhandener Ordner ist Erfolg mit `created: false`, nach Prüfung, dass dort ein Ordner liegt (Owner, 11.11.2026, "Wie empfohlen") | Der Anwendungsfall aus #44 ist "anlegen, falls er fehlt"; 405 unterscheidet nicht zwischen Ordner und Datei | , Umgesetzt in 0.8.0 (Phase 31, FOLD-03) |
| E6 (v1.8): keine Aufgabenliste: `tasks_create` Fehler mit Ausweg, `tasks_search` leere Antwort mit Hinweis (Owner, 11.11.2026, "Wie empfohlen") | Ein frisches Konto hat keine Aufgabenliste; beim Suchen ist das der Normalzustand, beim Anlegen muss der Nutzer handeln | , Umgesetzt in 0.8.0 (Phase 32, TASK-03) |
| E7 (v1.8): Umfang `tasks_create`: summary, list, description, due, priority, timezone, parent; tags und DTSTART später (Owner, 11.11.2026, "Wie empfohlen"). Geändert: `tags` und Startdatum kommen in 0.8.0 (Owner, 11.11.2026, "Das hatte ich übersehen am besten alles in 8.0 ziehen so dass kein 8.1 nötig ist") | Kein 0.8.1; jedes Feld kostet Budget und Testmatrix, deshalb bleibt die Decke je Werkzeug das Maß | , Umgesetzt in 0.8.0 (Phase 32, TASK-05) |
| E8 (v1.8): kein Abhaken, Ändern, Löschen in 0.8.0, im Store-Text sagen; Abhaken als Kandidat für 0.8.1 (Owner, 11.11.2026, "Wie empfohlen"). Geändert: Abhaken kommt in 0.8.0 (Owner, 11.11.2026, "Warte abhacken in 8.0"). Erneut erweitert: Abhaken, Wiederöffnen und Ändern von Titel, Beschreibung, Fälligkeit, Startdatum, Priorität, Tags und Elternaufgabe in 0.8.0, kein 0.8.1 (Owner, 11.11.2026, "Das hatte ich übersehen am besten alles in 8.0 ziehen so dass kein 8.1 nötig ist") | Erster ändernder Schreibzugriff auf ein bestehendes Objekt; von der Recherche nicht abgedeckt, deshalb eigene Phase 33 hinter dem Mess-Spike, nur mit gelesener ETag, jeder Teil abtrennbar | , Umgesetzt in 0.8.0 (Phase 33; Zusage "create-only" wird in Phase 34 präzisiert, DOC-05) |
| E9 (v1.8): Deck-Kalender (`app-generated--`) ausschließen, lesend und schreibend (Owner, 11.11.2026, "Wie empfohlen") | Doppelung zu den Deck-Werkzeugen und Abfluss der Kartenbeschreibung, die `deck_browse` bewusst zurückhält | , Umgesetzt in 0.8.0 (Phase 32, TASK-01) |
| E10 (v1.8): Deckel für neu angelegte Ordnersegmente je Aufruf: 10 (Owner, 11.11.2026, "Wie empfohlen") | Schutz vor beliebig tiefen Bäumen; im Fehlerfall bleibt weniger liegen, weil der Connector nicht löschen kann | , Umgesetzt in 0.8.0 (Phase 31, FOLD-02) |
| E11 (v1.8): Store-Text dreisprachig neu, Entwurf vor dem Release dem Owner zeigen (Owner, 11.11.2026, "Wie empfohlen") | Der SHA-256-Pin der Store-Texte ist nur mit Owner-Entscheid zu erneuern | , Umgesetzt in 0.8.0 (Phase 34, EXAPP-13) |
| E12 (v1.8): Gruppenordner mit ACL vor dem Release messen statt nur dokumentieren, mit Negativtest (Owner, 11.11.2026, "Wie empfohlen"; Präzisierung des Owners im Auftrag) | Der Melder von #44 arbeitet fast nur mit Gruppenordnern und ACL; im Projekt nie gemessen | , Umgesetzt in 0.8.0 (Phase 30, MESS-02) |
| E13 (v1.8): Löschen einer Aufgabe bedingt in 0.8.0: nur wenn der Mess-Spike auf Nextcloud 32 bis 35 belegt, dass eine per CalDAV gelöschte Aufgabe im Papierkorb des Kalenders landet und wiederherstellbar bleibt, auch mit abgeschaltetem Papierkorb und für geteilte Listen; sonst kein Löschen, ohne neue Rückfrage, als bewusste Grenze im Store-Text (Owner, 11.11.2026, "Deine Empfehlung für 1 und 2"; Punkt 1 war Löschen). Geändert: kein Löschen in 0.8.0, obwohl die Messung "wiederherstellbar" ergab (Owner, 12.11.2026, Auswahl "Löschen raus"; Anlass seine Frage "Wollten wir das löschen nicht weg lassen ? Der Aufwand gegen Nutzung") | Wäre der erste destruktive Schreibzugriff; vertretbar nur, wenn nichts endgültig verloren geht. Wenn gebaut: Papierkorb-Prüfung vor dem Löschen, Elternaufgabe löscht ihre Unteraufgaben mit (Owner, 12.11.2026, A21), Annotation destruktiv, eng benannte Ausnahme im Destruktiv-Gate | , Gestrichen (Owner 12.11.2026); Messung Phase 30, MESS-06. Ergebniswort der Messung vom 11.11.2026: "wiederherstellbar" (`docs/spike-tasks.md`, Abschnitt 4.5), sie bleibt als Beleg; TMOD-07 ist seit dem 12.11.2026 Out of Scope, die Grenze steht im Store-Text |
| E14 (v1.8): Verschieben einer Aufgabe in eine andere Liste fest in 0.8.0 (Owner, 11.11.2026, "Deine Empfehlung für 1 und 2"; Punkt 2 war Verschieben) | Regeln wie bei den anderen ändernden Zugriffen: ETag, Schreibrecht auf Quelle und Ziel, nie in Deck-Kalender, nie still in geteilte Listen, Audit; `MOVE` unter AppAPI-Impersonation und Unteraufgaben werden gemessen, nicht geraten | , Umgesetzt in 0.8.0 (Messung Phase 30, MESS-06; Bau Phase 33, TMOD-08) |
| E15 (v1.8): Eigener Admin-Schalter für die ändernden Aufgaben-Werkzeuge, ab Werk aus, nach dem Vorbild `NC_MCP_FILES_UPDATE` (Owner, 12.11.2026, "Empfehlungen übernehmen"; vom Orchestrator übermittelt, vorgelegt war die Empfehlung aus `docs/spike-tasks.md`, Abschnitt 10.3). Mit derselben Antwort entschieden: wiederkehrende Aufgaben bleiben für ändernde Zugriffe abgelehnt (A15), Unteraufgaben werden beim Abhaken der Elternaufgabe mit abgehakt (A16), Unteraufgaben ziehen beim Verschieben mit und werden mitgelöscht (A21) | Empfehlung nach vorab festgelegter Regel, Auslöser S1: das Ergebniswort für das Löschen ist "wiederherstellbar", 0.8.0 liefert damit erstmals ein destruktives Werkzeug aus; S2 bis S4 nicht ausgelöst, kein Auslöser ungemessen. Preis: die Kette von `NC_MCP_FILES_UPDATE` (12 Fundstellen in Quelltext und Store-Manifest, 38 Testtreffer, 15 Stellen in öffentlichen Texten) samt Admin-Settings. Welche Werkzeuge der Schalter im Einzelnen umfasst, ist nicht eigens festgelegt und wird in der discuss-phase von Phase 33 geklärt | , Umgesetzt in 0.8.0 (Phase 33, TMOD-01) |
| Werkzeugschnitt v1.8: Abhaken und Wiederöffnen (`tasks_complete`, Arbeitsname) getrennt von `tasks_update`; Verschieben als eigenes Werkzeug, das Löschen entfällt seit dem 12.11.2026 (Planung 11.11.2026, vom Owner delegiert) | Decke 1400 Bytes je Werkzeug, der häufigste Fall bleibt ohne Feldschema, jeder Teil ist abtrennbar, der Audit-Eintrag nennt die Handlung | , Pending (Namen frieren mit der Registrierung in Phase 33 ein) |
| E-v1.9-01: Forms ohne jede Freigabe, kein öffentlicher Link, auch nicht hinter einem Schalter; Antworten nur mit genau den Rechten der Ergebnisseite von Forms; `forms_create` legt nur neu an (Owner, 26.11.2026, Antwort in #61 gepostet, von Excauboi bestätigt) | README-Zusage "No share changes"; ein öffentlicher Link ist in Forms eine Freigabe (`POST /api/v3/forms/{formId}/shares`) | , Pending (PR von Excauboi steht aus) |
| E-v1.9-02: `contacts_create` nur Anlegen mit `If-None-Match: *`, ohne eigenen Schalter wie `calendar_create_event`; wir schreiben es (Owner, 26.11.2026, Antwort in #62 gepostet; Excauboi: "Please go ahead with this one") | Anlegen überschreibt nichts; ein Schalter für ein reines Anlegewerkzeug wäre uneinheitlich zum Kalender | , Pending (Phase 36) |
| E-v1.9-03 (Planung 27.11.2026, Owner-Bestätigung offen): Budget nach Hausregel E1 am gemessenen Endstand von 0.10.0 neu verankern, Decke je Werkzeug bleibt 1400; Forms ohne eigenen Schalter, abschaltbar über das neue Bundle `forms`; PR #54 als eigene Phase in 0.10.0 | Rest 3062 Bytes bei geschätzt 2900 bis 3750 Bytes für die drei Werkzeuge plus rund 470 Bytes aus PR #54 | , Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check - still the right priority?
3. Audit Out of Scope - reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-12-12 beim Start von Milestone v1.10 (Community-Nacharbeiten, Release 0.10.1); davor 2026-11-27 beim Start von Milestone v1.9 (Forms und Kontakte anlegen, Release 0.10.0); davor 2026-11-14 nach Abschluss von Milestone v1.8 (Release 0.8.0 im Store)*

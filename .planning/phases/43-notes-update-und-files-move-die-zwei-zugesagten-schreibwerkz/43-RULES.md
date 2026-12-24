# Phase 43: Rahmen für alle Pläne (verbindlich)

Jeder Plan (43-01 bis 43-24; 43-21 bis 43-24 seit dem 24.12.2026, D-43-10) bindet diese Datei im `<context>` ein. Sie gilt für jeden Task, auch wenn der Task sie nicht wiederholt. Bei Widerspruch zwischen einem Plan und dieser Datei gilt die strengere Regel; im Zweifel anhalten und den Owner fragen. Vorlagen: `.planning/phases/41-melder-themen-und-kleine-befunde/41-RULES.md` und `.planning/phases/38-anhang-ersatz-aus-pr-54/38-RULES.md` (Abschnitte 3, 5, 6, 9). Faktenbasis der ganzen Phase ist `RESEARCH.md`; keine Zeile Produktcode darf einer Aussage dort widersprechen, ohne dass die Messung sie widerlegt hat.

## 0. Owner-Entscheide dieser Phase

Es gibt keine CONTEXT.md. Die folgenden vier Entscheide stammen aus der Hauptsitzung vom 20.12. und 22.12.2026 und wirken wie gesetzte Entscheidungen. Jeder Plan nennt die Kennung, die er umsetzt.

- **D-43-01** (gesetzt, 22.12.2026): **Beide** zugesagten Werkzeuge werden gebaut, als **eine** Phase mit zwei Werkzeugsträngen und gemeinsamem Vorspann (Messung) und Nachspann (Oberfläche, Kanarie, Live-Beweis, Doku). Kein Strang wird vertagt, keiner verkürzt.
- **D-43-02** (gesetzt, 22.12.2026): Die **zwei Mess-Spikes sind die ersten Pläne**. Ohne sie ist keine der beiden Zusagen belegbar. Die Messstruktur ist die aus `RESEARCH.md` Abschnitt 10 (M-N1 bis M-N8, M-F1 bis M-F10, je mit Befehl, erwarteter Antwort, Gegenprobe und Protokollzeile, dazu die zwei Abbruchkriterien als Funktion). Sie wird **übernommen, nicht neu erfunden**.
- **D-43-03** (gesetzt, 22.12.2026): **`notes_update` schreibt ausschließlich `content`.** Begründung in `RESEARCH.md` 1.7: ein PUT mit `title` oder `category` ruft in der Notes-App `setTitleCategory`, das die Datei verschiebt, den Anhangsordner mitzieht und den alten Kategorieordner löscht, wenn er dadurch leer wird, rekursiv bis zum Notizenordner. Das Vertragstor `tests/contract/test_no_destructive_calls.py` sähe davon nichts, weil es im PHP der fremden App geschieht. Nur mit dieser Beschränkung bleibt die Zusage "kein Löschen" wörtlich wahr. Das ist eine Vorgabe, kein Vorschlag: kein Plan darf `title`, `category`, `favorite` oder `modified` in den Rumpf des PUT aufnehmen.
- **D-43-04** (gesetzt, 24.12.2026, Owner): **`files_move` verschiebt nur, es benennt nicht um.** Beleg: `raw/43-freigaben.txt`, Zeile `FREIGABE d-43-04 antwort=nur-verschieben-kein-umbenennen datum=2026-12-24 beleg=pr95-4284eab2-kein-zielname-parameter-nur-folder art=owner-ok-auf-ausdrueckliche-frage`. Umgesetzt ist der Entscheid schon im gemergten PR 95 (Squash `4284eab2`, siehe D-43-10): das Werkzeug hat keinen Zielnamen-Parameter, nur `folder`; das Ziel ist immer `<folder>/<basename(source)>` (`src/mcp_connector/tools/files.py:1420`), derselbe Ordner wird vor jedem Request mit "files_move does not rename" abgelehnt (`:1415-1419`), und der Schematest `tests/unit/test_files_move.py:356-367` hält die Parameter genau bei `path`, `folder` und `etag` (Abgleich `raw/43-filesmove-abgleich-pr95.md`, Abschnitt 2, Zeile 43-11). Folgen: M-F9 entfällt; der Satz im Vertragstor behält seine Aussage, nur die Zahl der MOVE-Heimaten ist gewachsen (`tests/contract/test_no_destructive_calls.py:111`); Umbenennen als eigenes Werkzeug steht als BL-23 in `.planning/BACKLOG.md` und gehört nicht in diese Phase. Der Entscheidungspunkt in 43-11 Task 2 ist damit beantwortet, der Plan trägt `status: superseded`.
  - *Überholt, Stand vom 22.12.2026, bleibt als Beleg stehen:* **D-43-04** (OFFEN, Entscheidungspunkt in Plan 43-10): Darf `files_move` auch **umbenennen**, also ein Ziel im selben Ordner unter neuem Namen? Hausempfehlung, im Plan als solche gekennzeichnet: **beim Verschieben bleiben**, Umbenennen ausdrücklich ausschließen und diesen Ausschluss durch einen Test absichern, der einen geänderten letzten Pfadabschnitt (den Dateinamen) ablehnt. Gegenargument, das der Checkpoint mitführen muss: Nextcloud stuft das **Verschieben** als das riskantere ein, weil `Directory::moveInto` dafür zusätzlich ein Löschrecht an der Quelle verlangt (`RESEARCH.md` 3.2). Technisch wichtig und unabhängig vom Entscheid: beim DAV ist Umbenennen derselbe Aufruf wie Verschieben, nur mit anderem `Destination`, also ist es **implizit erlaubt, solange es nicht ausdrücklich verboten wird**. Bis zur Antwort gilt die Hausempfehlung als Bauannahme; 43-16 setzt den Ausschluss um und 43-10 dreht ihn nur, wenn der Owner so entscheidet.
- **D-43-05** (gesetzt, 22.12.2026): **Phase 43 arbeitet im primären Arbeitsbaum auf `main`.** In `.planning/config.json` stehen dafür `workflow.use_worktrees: false` und `git.allow_default_branch_commits: true`. Anlass: der Schutz-Hook von GSD 1.25.0 verlangt sonst einen Worktree je Ausführer, und Abschnitt B samt Eingangs-Gate verlangen `main`.
- **D-43-06** (gesetzt, 22.12.2026): **Der NC35-Stapel darf neu angelegt werden.** Gemessen am 22.12.2026: `docker ps -a` zeigt keinen `nc35-*`- und keinen `nc-mcp-exapp-*`-Container mehr, die Volumes (`nc-mcp-nc35_nextcloud-nc35-data`, `nc-mcp-nc35_nc35-harp-certs`, `nc-mcp-exapp_*`), die Netze und die Images sind noch da; wer die Container entfernt hat, ist unbelegt. Abschnitt E wird dafür ergänzt: erlaubt ist `docker compose -f compose.nc35.yml up -d --wait` auf den vorhandenen Volumes und danach, falls die ExApp fehlt, `bash scripts/bootstrap_exapp.sh --nc35`; braucht das Bootstrap die Registry des 34er Stapels, wird auch dieser mit `up -d --wait` angelegt. Weiterhin nie `down`, nie `down -v`, nie `docker volume rm`, nie `docker rm`. Jeder Schritt steht mit seinem Befehl und seinem Exit-Code in `raw/43-ablauf.txt`.
- **D-43-07** (gesetzt, 22.12.2026, dritte Fassung): **Das Messprogramm der Phase liest die Env-Datei seiner Instanz selbst und kennt ihren Pfad.** Vorgeschichte in zwei Sätzen: die Ausnahmeliste des Hooks `gsd-secret-read-guard` greift für diese Dateien nicht, und den Aufruf mit `--env-file` als Parameter lehnt der Hook ab (`BEFUND 43-01-04`); beides waren Empfehlungen der Hauptsitzung, die nicht trugen. Der Owner hat danach in Kenntnis der Lage entschieden ("Go mit 1"): der Hook bleibt installiert und unverändert, er prüft aber nicht, was ein gestartetes Programm im eigenen Prozess liest, und genau das darf **dieses eine Programm**. Das nutzt eine Lücke, die der Kopfkommentar des Hooks als bekannt nennt; es ist kein vorgesehener Weg des Hooks, sondern eine bewusste Entscheidung des Owners über seine eigene Testinstanz. Der Umfang ist eng und abschließend: (a) nur `<scratch>/p43/messrahmen.py` und Messprogramme, die seinen Lader importieren, kein anderes Skript, kein Einzeiler, kein Ausführer von Hand; (b) nur die vier Dateien `.env.nc35`, `.env.exapp`, `.env.nc32`, `.env.test`, fest einer Instanz zugeordnet, nie ein frei wählbarer Pfad; (c) kein Shell-Befehl nennt eine Env-Datei, auch nicht als Parameter; (d) kein Wert verlässt den Prozess außer als Anmeldung an die Messinstanz selbst: nicht auf stdout, nicht auf stderr, nicht in einem Ausnahmetext, nicht in einer Datei, nicht als Argument eines Unterprozesses; (e) vor dem ersten Lauf mit einer Env-Datei wird der Rahmen von einer unabhängigen Stelle auf genau diese Punkte gelesen. Abschnitt G gilt mit dieser einen Ersetzung weiter. **Ergänzung zu (d) vom 22.12.2026 (Positivliste, nach `raw/43-01-review-3.txt` und `raw/43-01-review-4.txt`):** Kindprozesse startet der Messrahmen nur über eine feste Tabelle von Befehlsformen. Ein Befehl läuft nur, wenn er als Ganzes genau einer Form entspricht: Literal für Literal, und an jedem offenen Platz ein Text in der Gestalt eines eigenen Containernamens (Präfixe aus Abschnitt E), einer Image-Kennung oder des Basisordners des Programms. Jedes Argument legt damit allein der Quelltext fest, kein Teil einer Form stammt aus einer Env-Datei. Was an einem offenen Platz steht, wird gegen jeden Env-Wert geprüft: wörtlich, nach den ersten 12 Zeichen und in den bekannten Formen; die Herkunft eines Platzinhalts und einen umgeformten Wert erkennt die Sperre nicht. Literale werden nicht durchsucht, weil sie Programmtext sind. Folge, bewusst angenommen (Owner 22.12.2026): ein Wert ohne Geheimnisnamen, den auch eine Env-Datei trägt (die App-Kennung im Containernamen), steht als Programmtext in argv; das ist die einzige verbliebene Abweichung vom Wortlaut von (d). Ein Wert unter einem Geheimnisnamen oder unbekannten Namen, der in einem Literal vorkommt, beendet das Laden. Standard-Eingabe bekommt allein die Anmeldeform des Produktionswegs nach bestandener Zielprüfung derselben Instanz. Ein neuer Befehl braucht einen Eintrag in der Tabelle und in den Kontrollen der Testdatei. Vor dem ersten Messprogramm, das den Lader importiert (43-03), werden N16, N17, N19, N21 und N22 aus `raw/43-01-review-4.txt` geschlossen. **Ergänzung zu (d) vom 23.12.2026 (Register, Anfragen, nach `raw/43-01-review-5.txt`):** Ein Prozess ist an genau eine Instanz gebunden. An einem offenen Platz eines Befehls steht nur ein Name aus der Tabelle dieser Instanz, der Basisordner des Programms, oder ein Text, den Docker in diesem Lauf selbst genannt hat und den der Rahmen dabei in sein Register eingetragen hat: ein laufender Container oder ein Mitglied des Netzes der Instanz mit ihrem Präfix, oder die Image-Kennung des ExApp-Containers. Ins Register schreibt nur der Rahmen, an einer Stelle, hinter dem Start eines Kindprozesses. Was Docker antwortet, prüft der Rahmen nicht: wer Docker oder die Containernamen des Wirts beherrscht, bestimmt den Inhalt des Registers. Jeder Platzinhalt wird weiter gegen jeden Env-Wert geprüft, wörtlich, nach den ersten 12 Zeichen und in den bekannten Formen; einen umgeformten Wert erkennt die Sperre nicht. Eine Anfrage geht nur an Loopback und den Port der Instanz des Laufs, ohne Proxy und ohne Weiterleitung. Messprogramme senden nur über `aufruf`. Dort trägt eine Anfrage einen Env-Wert allein in den Anmeldefeldern, die der Rahmen füllt (der Basic-Kopf und die vier Felder einer AppAPI-Anfrage), und die Kennung des Kontos im Pfad, wo der Aufrufer einen Platzhalter schreibt; Pfad, Abfrageteil, eigene Kopfzeilen und Rumpf des Aufrufers werden vorher gegen jeden gehaltenen Wert geprüft. Vor dem Senden prüft jeder Client des Rahmens noch einmal Pfad, Abfrageteil, Rumpf und alle Kopfzeilen außer den Anmeldefeldern und dem Kopf Host. Dabei gelten zwei Ausnahmen: im Pfad und im Abfrageteil die Kennung eines Kontos, im Rumpf, was eine Messung als ihren eigenen Inhalt angemeldet hat; ein Env-Wert wird dadurch nie zu Inhalt. Nicht angesehen wird der Inhalt der Anmeldefelder und des Kopfes Host: wer an `aufruf` vorbei mit einem Client des Rahmens sendet, kann dort einen Wert an die Instanz schicken, an keinen anderen Host. Einen umgeformten Wert erkennt die Prüfung nicht. Ein Strom hält einen Wert zurück, den ein Umbruch teilt, wenn an der Fuge nur Leerraum steht. Der Auftrag an das Programm im Container hat ein festes Schema, ein Geheimnis steht darin nur im Feld des Passworts. Überholt sind damit zwei Aussagen der Ergänzung vom 22.12.2026, die als Stand jenes Tages stehen bleiben: der Halbsatz, an einem offenen Platz stehe ein Text in der Gestalt eines eigenen Containernamens oder einer Image-Kennung und die Herkunft eines Platzinhalts erkenne die Sperre nicht (seit der Fassung `e3e7d4bd` des Messrahmens gilt der Satz zum Register), und der Satz, vor dem ersten Messprogramm, das den Lader importiert, würden N16, N17, N19, N21 und N22 geschlossen (N16, N17, N19 und N21 sind nach `raw/43-01-review-5.txt` geschlossen, N22 nicht ganz, sein Rest ist N24). An die Stelle des zweiten tritt: vor dem ersten Messprogramm, das an `aufruf` vorbei senden oder einen eigenen Kindprozess starten will, werden N23 und N24 aus `raw/43-01-review-5.txt` geschlossen; bis dahin senden Messprogramme nur über `aufruf` und starten Kindprozesse nur über die Tabelle des Rahmens. **Ergänzung zu (d) vom 24.12.2026 (Kopf `Destination`, Owner, `raw/43-freigaben.txt` Zeile `FREIGABE sechs-punkte-umplanung antwort=umsetzen-wie-empfohlen datum=2026-12-24`, Punkt 1):** Der Kopf `Destination` einer Anfrage über `aufruf` darf die Kennung des Kontos und die Basis der Instanz des Laufs tragen, und zwar **nur in diesem Kopf**. Der Rahmen baut ihn selbst aus dem Ziel, das der Aufrufer benennt; ein vom Aufrufer gesetzter Kopf dieses Namens bleibt abgelehnt. Jede andere Prüfung bleibt unverändert: ein Env-Wert in jedem anderen Kopf, im Pfadteil des Ziels, im Abfrageteil oder im Rumpf bricht weiter ab, ebenso jeder andere Env-Wert im Kopf `Destination` als die Kontokennung und die Basis der Instanz des Laufs. Das ist nach der App-Kennung in argv die zweite benannte Abweichung vom Wortlaut von (d). Umgesetzt wird sie im Rahmen-Plan 43-07, mit Negativtests für genau diese zwei Fälle (Env-Wert in einem anderen Kopf, fremder Env-Wert im Kopf `Destination`), mit Mutationskontrollen und einer unabhängigen Prüfung der Fassung vor ihrem ersten Lauf; gemessen wird erst nach der Freigabe genau dieser Fassung (`FREIGABE lauf-mit-fassung-<sha8>`, 43-07 Task 2). Was N23 und N24 für Anfragen an `aufruf` vorbei verlangen, gilt daneben unverändert und schließt 43-23. **Ergänzung vom 24.12.2026 (Antwortkopf `Date`, Owner, `raw/43-freigaben.txt` Zeile `FREIGABE date-kopf-in-den-rahmen antwort=ja datum=2026-12-24`, Anlass Befund 1 aus 43-04):** Der Rahmen behält den Antwortkopf `Date` in seiner Liste der behaltenen Köpfe (`_BEHALTEN`) und prüft ihn gegen Env-Werte wie jeden behaltenen Kopf; umgesetzt in derselben Fassung von 43-07, mit Negativtest, Positivkontrolle und der unabhängigen Prüfung vor dem ersten Lauf. Ab dieser Fassung verändert kein Messprogramm `_BEHALTEN` mehr selbst; der Rahmen vergleicht die Liste bei jedem Aufruf mit seinem Quelltext und bricht bei einer Abweichung ab. Die Ergänzung im Messprogramm von 43-04 (`ABWEICHUNG 43-04 date-kopf-im-messprogramm` in `raw/43-ablauf.txt`) bleibt als Stand jenes Laufs stehen und ist damit eingeordnet.
- **D-43-08** (gesetzt, 23.12.2026, in Vertretung): **Der NC32-Stapel darf einmalig neu angelegt werden.** Anlass: Plan 43-02 hält an, solange die Regel für den Aufbau der NC32-Instanz fehlt; der Weg, den Abschnitt E bis dahin nannte (ein zweites Projekt von `compose.exapp.yml`), kann nicht gelingen, weil die Datei Containernamen und Netznamen festlegt (Berichtigung in `43-02-PLAN.md` vom 23.12.2026, `raw/43-01-review-5.txt` Bedingung 4 zu (a)). Erlaubt ist genau einmal `docker compose -f compose.nc32.yml up -d --wait`. Vorher wird nur lesend belegt, dass nichts belegt ist: kein Container, kein Netz und kein Volume mit den Sollnamen (`nc32-mcp-*`, `nc-mcp-nc32-net`, `nc-mcp-nc32_*`), Port 8083 frei, Subnetz `172.31.42.0/24` frei; trifft eines davon nicht zu, wird nichts angelegt, sondern angehalten und gefragt. Danach nur noch `start` und `stop`. Weiterhin nie `down`, nie `down -v`, nie `docker rm`, nie `docker volume rm`: kein Volume wird entfernt. Der Entscheid stammt von der Hauptsitzung in Vertretung des abwesenden Owners und ist von ihm zu bestätigen (`raw/43-freigaben.txt`, Zeile `FREIGABE nc32-aufbau`). Jeder Schritt steht mit seinem Befehl und seinem Exit-Code in `raw/43-02-instanzen.txt` oder in `raw/43-ablauf.txt`.
- **D-43-09** (gesetzt, 23.12.2026, in Vertretung): **AppAPI kommt auf NC32 über einen Daemon der Art `manual-install`, einmalig, ohne ExApp-Container, und die zwei Bremsen gehen dort aus.** Anlass: F.2 verlangt jede Messung unter AppAPI-Impersonation und unter App-Passwort, F.3 verlangt beides auf 32 und auf 35; auf NC32 ist aber keine ExApp eingetragen (`raw/43-02-instanzen.txt`, `43-02-SUMMARY.md`), und den Containernamen `nc_app_mcp_connector` gibt es nur einmal, er bleibt bei NC35. (a) Das versionierte Programm `raw/43-02-appapi32.py.txt` (Textkopie) trägt auf NC32 genau einmal einen Daemon `manual_install` und die App `mcp_connector` ein, mit frisch erzeugtem Geheimnis, das nie ausgegeben wird, und ergänzt die drei Namen der App in der Verbindungsdatei der Instanz selbst. Während der Eintragung beantwortet dasselbe Programm auf `127.0.0.1:23001` die Rückfragen von AppAPI; der Port ist zu, sobald das Programm endet. Danach nur noch `start` und `stop` der drei Container. (b) Gemessen wird auf NC32 nur auf dem direkten Weg (`--weg direkt`); der Weg aus dem ExApp-Container bleibt dort gesperrt, weil es ihn nicht gibt. (c) `auth.bruteforce.protection.enabled` und `ratelimit.protection.enabled` stehen auf NC32 auf `false`, wie es `scripts/bootstrap_exapp.sh` für NC34 und NC35 setzt: Wegwerfinstanz auf Loopback, und beide Kanten messen unter gleichen Bedingungen (BEFUND 43-02-07). (d) Das Programm legt keinen Container, kein Netz und kein Volume an und entfernt keines. Trifft seine Vorprüfung etwas anderes an als erwartet, oder ist ein Schritt rot, wird angehalten und gefragt, nicht wiederholt. (e) Rückweg, nur nach neuer Freigabe: im Nextcloud-Container `php occ app_api:app:unregister mcp_connector --force`, dann `php occ app_api:daemon:unregister manual_install`, dann `php occ config:system:delete` für die zwei Schalter aus (c); `--force` braucht es, weil AppAPI beim Abmelden einen Prozess fragt, den es dann nicht mehr gibt (AppAPI v32.0.0, `lib/Command/ExApp/Unregister.php`). Die drei Namen in der Verbindungsdatei sind danach ohne Wirkung. Ausgeführt ist der Rückweg nirgends. (f) Der erste Lauf des Programms und die erste Messung mit `--auth appapi` auf NC32 setzen die unabhängige Prüfung und je eine eigene Freigabe voraus. Der Entscheid stammt von der Hauptsitzung in Vertretung des abwesenden Owners und ist von ihm zu bestätigen (`raw/43-freigaben.txt`, Zeilen `FREIGABE appapi-nc32` und `FREIGABE bremse-nc32`).
- **D-43-10** (gesetzt, 24.12.2026, Owner): **Die Files-Pläne werden nach PR 95 umgebaut.** `files_move` ist nicht in dieser Phase gebaut worden, sondern über den gemergten Fremd-PR 95 von jlipworth (Squash `4284eab2`, gleich `origin/main` am 24.12.2026). Beleg: `raw/43-freigaben.txt`, Zeile `FREIGABE umbau-files-move-plaene antwort=ja datum=2026-12-24` (Owner-Ok auf ausdrückliche Frage), Grundlage `raw/43-filesmove-abgleich-pr95.md`. Gesetzt ist: (a) 43-17 und 43-18 entfallen, erledigt durch PR 95; beide tragen `status: superseded` und einen Vermerk und bleiben als Beleg der früheren Planung liegen. (b) 43-07 bis 43-11 sind in **einem** nachträglichen Messplan aufgegangen, dem neuen 43-07; 43-08 bis 43-11 tragen `status: superseded` und einen Vermerk, wohin ihre Messungen gewandert sind. Gemessen wird nur, was der Abgleich als ungemessen nennt, auf NC32 und NC35, unter App-Passwort und AppAPI-Impersonation (D-43-09), mit Statuszahlen und Positivkontrollen; M-F8 entfällt als nicht mehr tragend, M-F9 nach D-43-04. (c) 43-12 schreibt nur noch Teil B der Spike-Doku zu diesem Messplan; seine Owner-Abnahme ist eine Abnahme des Belegs, kein Bau-Tor. (d) 43-19 trägt nur noch die Notes-Hälfte der Oberfläche (Weitergabe des Schalters in der ExApp, Kanarie, Kette, Werkzeugzahl). (e) 43-20 bleibt; sein Files-Teil ist verkleinert auf den Live-Beweis auf NC32 und NC35 samt Erfolgsfall über HaRP, den Abnahmelauf `scripts/acceptance_all_tools.py`, den Eintrag im Bedrohungsmodell und die Übergabe an `/gsd-secure-phase 43`. (f) Die kleinen Restarbeiten aus dem Abgleich (Tests, die den Schalter nicht zurücksetzen, Store-Texte in `appinfo/info.xml` samt Pin, Dank an jlipworth im CHANGELOG) stehen im neuen Plan 43-21, nach 43-19 und vor 43-20. (g) Die Notes-Pläne 43-04 bis 43-06 und 43-13 bis 43-16 bleiben inhaltlich unverändert; angepasst sind nur Wellen und Abhängigkeiten (Reihenfolge 43-06, 43-07, 43-12, 43-13 bis 43-16, 43-19, 43-21, 43-20). Für den Files-Strang heißt das: das Tor aus MEAS-01 "Messung vor Produktcode" ist durch den Merge umgangen und kann nur noch nachträglich als Beleg dienen (Abschnitt F, Ergänzung vom 24.12.2026). Zeigt eine Messung, dass der gemergte Code anders antwortet, als er verspricht, ist das ein Befund mit Halt nach Abschnitt I, kein stilles Nachbessern; kein Plan dieser Phase ändert `src/` für `files_move` ohne eigenen Owner-Entscheid. Gegenüber budachst (issue 52) wird nichts korrigiert, solange kein Befund vorliegt; die Antwort an den Melder bleibt nach dem Store-Release. (h) **Offen**, in 43-07 Task 2 dem Owner vorzulegen: der Messrahmen lässt in einer eigenen Kopfzeile des Aufrufers keinen Env-Wert zu (`pruefe_eigene_teile` und `pruefe_anfrageteile` in `raw/43-02-messrahmen.py.txt`), ein Kopf `Destination` trägt aber in jeder Form die Kontokennung und in der vollen Form die Basis der Instanz. Die dafür nötige Ergänzung zu D-43-07 (d) entscheidet der Owner (Zeile `FREIGABE d-43-07-destination`); eingetragen wird sie hier erst nach seiner Antwort.
  - **Ergänzung vom 24.12.2026, nach der Owner-Antwort "Umsetzen" auf die offenen Punkte** (`raw/43-freigaben.txt`, Zeile `FREIGABE sechs-punkte-umplanung antwort=umsetzen-wie-empfohlen datum=2026-12-24`): Überholt und als Stand des Vormittags stehen geblieben sind (b) im Teil "dem neuen 43-07", (f), (g) und (h). Es gilt: (b') der nachträgliche Messplan ist geteilt: **43-07** erweitert nur den Messrahmen um den Kopf `Destination` und, mit `FREIGABE date-kopf-in-den-rahmen`, um den behaltenen Antwortkopf `Date`, samt unabhängiger Prüfung und Laufreigabe; **43-22** misst. (f') die Restarbeiten stehen in zwei Plänen: **43-21** macht die Tests unabhängig von jedem Schreibschalter (die vier Knoten aus dem Abgleich, Abschnitt 4, und die Vertragstests aus Abschnitt 6 Punkt 11, Ursache zuerst, eine gemeinsame Lösung) und bringt den CI-Pflichtschritt, der sichtbar macht, dass `tests/integration/test_files_move_live.py` läuft und nicht still übersprungen wird; **43-24** nimmt die Store-Texte samt Pin und den Dank an jlipworth. (g') Reihenfolge: 43-06, 43-07, 43-22, 43-12, 43-13 bis 43-16, 43-19, 43-21, 43-24, 43-23, 43-20. Die Notes-Pläne ändern sich weiter nur in Wellen und Abhängigkeiten, mit einer vom Owner freigegebenen Ausnahme (Punkt 2): 43-15 nimmt `tests/contract/test_tool_classes.py` in seine `files_modified` auf und schreibt dort `TOTAL_SWITCHED_ON` auf die gemessene Zahl mit allen Schaltern fort. (h') entschieden: die Ergänzung zu D-43-07 (d) für den Kopf `Destination` steht in D-43-07. (i) N23 und N24 aus `raw/43-01-review-5.txt` schließt der eigene Plan **43-23**, mit unabhängiger Prüfung als Abnahme, vor 43-20 und vor jedem Lauf, der an `aufruf` vorbei sendet oder Produktcode live aufruft; er legt auch fest, wie der Kanarie-Lauf ohne eine aus der Shell geladene Env-Datei läuft.

## A. Eingangs-Gate: Stand 0.10.1, lokaler main auf origin/main

Jeder Plan beginnt mit diesem Gate, vor jeder Änderung.

1. `git -C C:/Users/Student/nextcloud-mcp-connector fetch origin` (nur lesend).
2. Stand belegt, alle drei Prüfungen Exit 0:
   - `git -C C:/Users/Student/nextcloud-mcp-connector rev-parse -q --verify refs/tags/v0.10.1`
   - `test -f C:/Users/Student/nextcloud-mcp-connector/.planning/phases/42-release-0-10-1/42-13-SUMMARY.md`
   - `git -C C:/Users/Student/nextcloud-mcp-connector cat-file -e origin/main:src/mcp_connector/tools/attachment_type.py`
   Positivkontrolle derselben Prüfkette gegen den Tag `v0.10.0`: `git -C C:/Users/Student/nextcloud-mcp-connector cat-file -e v0.10.0:src/mcp_connector/exapp/config_values.py` liefert Exit 0, aber `git -C C:/Users/Student/nextcloud-mcp-connector diff --quiet v0.10.0 v0.10.1 -- src` liefert Exit ungleich 0; die Prüfung kann also einen anderen Stand von diesem unterscheiden.
3. Lokaler `main` enthält `origin/main`: `git -C C:/Users/Student/nextcloud-mcp-connector merge-base --is-ancestor origin/main main`. Ist der Arbeitsbaum für `src tests scripts docs appinfo README*.md CHANGELOG*.md vulture_whitelist.py pyproject.toml uv.lock` sauber und liegt `main` nur zurück, ist `git -C C:/Users/Student/nextcloud-mcp-connector merge --ff-only origin/main` erlaubt und von Plan 43-01 ausdrücklich verlangt (Zeile `MAIN ff=ja von=<sha> auf=<sha>`). Sind beide Seiten auseinandergelaufen: anhalten, die Hauptsitzung fragen, **nichts rebasen und nichts zurücksetzen**.

   **Stand 22.12.2026, bekannt und vorab geklärt:** beide Seiten **sind** auseinandergelaufen, und zwar aus einem harmlosen Grund. `origin/main` (`540e0205`) trägt zwei Dependabot-Merges (PR 91 und 92), der lokale `main` trägt die zwei Planungs-Commits dieser Phase, die auf dem älteren Stand `c5c14413` aufgesetzt haben. Beide Seiten berühren verschiedene Dateien: die Dependabot-Merges liegen unter `.github/` und in den Abhängigkeiten, die Planungs-Commits ausschließlich unter `.planning/`. Ein inhaltlicher Konflikt ist damit nicht zu erwarten, aber die Auflösung ist eine Geschichtsoperation auf `main` und gehört deshalb der Hauptsitzung, nicht einem Plan. Plan 43-01 Task 1 legt die Lage mit beiden Prüfzahlen vor und fragt **einmal**; die Antwort wird als `FREIGABE main-divergenz antwort=<merge|rebase|anders> datum=<YYYY-MM-DD>` in `raw/43-freigaben.txt` festgehalten, danach wird genau dieser Weg gegangen und erst dann weitergearbeitet. Ohne diese Antwort beginnt kein Plan der Phase.
4. Ausgecheckt ist `main` (`git -C C:/Users/Student/nextcloud-mcp-connector branch --show-current` gleich `main`), der Arbeitsbaum ist für die Pfade aus 3 sauber (`git status --porcelain -- <pfade>` leer). Dass `.planning/` geändert ist, ist erlaubt und erwartet.
5. Zeilen in `raw/43-ablauf.txt`, in dieser Reihenfolge: `GATE-EINGANG 43-NN tag=<exit> summary=<exit> attachment=<exit> ancestor=<exit> kontrolle_v0100=<exit>` mit den echten Exit-Codes und `PLAN 43-NN start main=<git rev-parse main> origin_main=<git rev-parse origin/main> stand=0.10.1`. Das `<verify>` von Task 1 jedes Plans führt dieselben Befehle erneut aus und prüft beide Zeilen. Scheitert eine Prüfung: Zeile `PLAN 43-NN halt grund=<pruefung>`, anhalten, nichts ändern.

Zeilennummern in den Plänen stammen vom Stand `c5c14413` (lokaler main zum Zeitpunkt der Planung). Der Ausführer liest vor jeder Änderung die aktuellen Zeilen (Grep auf den genannten Bezeichner, dann Read mit offset/limit) und vertraut keiner Zeilennummer aus einem Plan.

## B. Arbeitsort, Werkzeuge, Commits

- Arbeitsort ist ausschließlich `C:/Users/Student/nextcloud-mcp-connector` auf dem Branch `main`. Kein neuer Branch, kein anderer Worktree wird verändert.
- Python nur über uv: `uv run --no-sync ...` mit `PYTHONPATH=src` und `PYTHONUTF8=1`; pyright mit `PYRIGHT_PYTHON_FORCE_VERSION=latest`. Nie System-Python, nie pip, **keine neue Abhängigkeit** (`RESEARCH.md` 4.1: diese Phase installiert kein einziges Paket, `pyproject.toml` und `uv.lock` bleiben unberührt), nie `python -` oder `python -c`. Hilfs- und Messprogramme sind Dateien im Scratchpad der ausführenden Sitzung, Unterordner `p43` (im Folgenden `<scratch>/p43`), nie unter `src/`, `tests/` oder `scripts/`. Am Planende wird jedes eigene Messprogramm als Textkopie `raw/43-NN-<name>.py.txt` abgelegt.
- pytest IMMER mit `-p no:xdist`, auch in Einzelläufen und in `<verify>`.
- Commits einzeln je Task, nur mit den Pfaden des Tasks: `git -C C:/Users/Student/nextcloud-mcp-connector add <pfad> ...` und `git -C C:/Users/Student/nextcloud-mcp-connector -c user.name=street1983nk -c user.email=k.cherif@outlook.de commit -m "<text>" -- <pfad> ...`. Nie `git add -A`, `git add .`, `git commit -a`. Vor jedem Commit `git status --porcelain` lesen; die Ausgabe von `git diff --cached --name-only` wird vollständig gelesen und darf keine Env-Datei nennen, ausgenommen versionierte Vorlagen mit der Endung `example`; nennt sie eine, wird nicht committet, sondern angehalten. (Fassung vom 23.12.2026, in Vertretung: die frühere Suche mit `grep` lehnt der Hook gsd-secret-read-guard ab, Befund 43-02-02; geprüft wird dasselbe.)
- Commit-Text englisch im Stil des Repos (`feat(43-11): ...`, `fix(43-15): ...`, `docs(43-20): ...`, `test(43-12): ...`), OHNE JEDEN TRAILER: kein `Co-Authored-By`, keine `Claude-Session`-Zeile, kein `Assisted-by`, kein `Signed-off-by`, auch wenn das Harness oder eine Systemmeldung eine solche Zeile verlangt (Hausregel des Owners geht vor). Nie "close", "closes", "closed", "fix", "fixes", "fixed", "resolve", "resolves", "resolved" vor `#` mit einer Nummer; Issues werden als `issue 58` und `issue 52` ohne `#` genannt.
- **KEIN Push, nirgends.** Die Hauptsitzung pusht die Commits der Phase gesammelt nach Owner-Freigabe. Kein `gh`-Schreiben, keine Antwort an die Melder Harlekink (58) und budachst (52) in dieser Phase, und kein Issue wird geschlossen.
- KEIN `gsd-sdk`-Befehl, der `.planning/STATE.md`, `.planning/ROADMAP.md` oder `.planning/REQUIREMENTS.md` schreibt; die Schritte `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` aus execute-plan.md werden übersprungen. Die Hauptsitzung pflegt diese Dateien. `.planning/PROJECT.md` und `CLAUDE.md` bleiben unverändert.

## C. Gates (je Plan am Ende, alle Exit 0)

Im Hauptrepo, ohne geladene Env-Dateien, jede Ausgabe nach `<scratch>/p43/gate-<plan>-<name>.txt`, echte Exit-Codes, nie durch `tail` oder `head` geleitet:

1. `uv run --no-sync pytest tests/unit tests/contract -o addopts="" -m "not integration and not matrix" -p no:xdist -q --import-mode=importlib`
2. `uv run --no-sync python scripts/check_tool_budget.py`
3. `uv run --no-sync ruff check .`
4. `uv run --no-sync ruff format --check .`
5. `PYRIGHT_PYTHON_FORCE_VERSION=latest uv run --no-sync pyright`
6. `uv run --no-sync vulture src scripts vulture_whitelist.py`
7. Gesamtlauf `uv run --no-sync pytest -q -p no:xdist` (Live-Tests überspringen sich ohne Umgebung); Zählung per `--collect-only -q` gegenprüfen, weil doppeltes `-q` die Summenzeile verschlucken kann.

Je Gate eine Zeile `GATE 43-NN <name> exit=<n> <zahlen>` im Protokoll des Plans. Ein rotes Gate wird nie durch Lockern einer Prüfung grün gemacht: anhalten, Ursache protokollieren, Owner fragen.

Diff-Beweis am Planende: `git -C C:/Users/Student/nextcloud-mcp-connector diff --name-only <main aus PLAN-start-Zeile> HEAD` enthält nur Pfade aus `files_modified` des Plans (Zeile `DIFFBEWEIS 43-NN fremd=0`), und `git status --porcelain` ist für `src tests scripts docs` leer.

## D. Werkzeugzahlen, Budget und die Schalterkette

**Gemessen, nie geschätzt** (Hausregel 06.12.). Stand 0.10.1, am Planstart jedes Plans mit `uv run --no-sync python scripts/check_tool_budget.py` neu gemessen und als `BUDGET 43-NN vorher standard_tools=<n> alle_tools=<n> standard_bytes=<n> alle_bytes=<n> groesstes=<name>:<bytes>` protokolliert:

| Größe | Stand 0.10.1 | Erwartung am Phasenende |
|---|---|---|
| Werkzeuge im Standard | 28 | **28, unverändert** (NUPD-01: mit Schalter aus ist die Liste byte-gleich zu 0.10.1) |
| Werkzeuge mit allen Schaltern an | 35 | **37** |
| Bytes im Standard | 19571 | 19571, unverändert |
| Bytes mit allen Schaltern an | 26394 | unter 30000, gemessen |
| Größtes Werkzeug | `files_upload`, 1398 | unter `MAX_TOOL_BYTES` 1400 |
| `tests/integration/test_canary.py` `EXPECTED_TOOLS` | 31 (28 plus die drei Tasks-Werkzeuge) | **33** (43-18 schaltet beide neuen Werkzeuge im Kanarie-Lauf an) |

Die Zahl 31 im Kanarie-Lauf ist **nicht** die Standardzahl: sie ist die Zahl der im Kanarie-Lauf registrierten Werkzeuge mit `NC_MCP_TASKS_UPDATE=on`. Wer sie mit 28 oder 35 verwechselt, zieht die falsche Zahl durch die READMEs.

**Ergänzung vom 24.12.2026 (D-43-10), gemessen am 24.12.2026 auf `main` = `a9c84fd6` (Produktcode gleich `4284eab2`):** PR 95 hat `files_move` hinter `NC_MCP_FILES_MOVE` gebracht. Die Tabelle oben bleibt als Stand vom 22.12.2026 stehen; für alle Pläne ab 43-07 gilt diese:

| Größe | Stand 0.10.1 | Ist nach PR 95, gemessen | Erwartung am Phasenende (nach `notes_update`) | Wer schreibt sie fort |
|---|---|---|---|---|
| Werkzeuge im Standard | 28 | 28 | **28, unverändert** (NUPD-01) | niemand |
| Werkzeuge mit allen Schaltern an | 35 | 36 | **37** | 43-15 misst, 43-19 trägt in die Doku |
| Bytes im Standard | 19571 | 19571 | 19571, unverändert | niemand |
| Bytes mit allen Schaltern an | 26394 | 26975 (Zuwachs 581) | unter 30000, gemessen | 43-15, 43-19 |
| Größtes Werkzeug | `files_upload`, 1398 | `files_upload`, 1398 | unter `MAX_TOOL_BYTES` 1400 | 43-15 |
| `EXPECTED_TOOLS` in `tests/integration/test_canary.py` | 31 | 32 (Zeile 97: 28, drei Aufgabenwerkzeuge, `files_move`) | **33** (43-19 schaltet `NC_MCP_NOTES_UPDATE` im Kanarie-Lauf an) | 43-19 |
| `TOTAL_SWITCHED_ON` in `tests/contract/test_tool_classes.py:31` | 35 | 36 | 37 | 43-15 (seit der Owner-Antwort vom 24.12.2026 in dessen `files_modified`, Zeile `FREIGABE sechs-punkte-umplanung`, Punkt 2) |
| READMEs, Zahl "mit den optionalen Schreibwerkzeugen" (`README.md:26`, `README.de.md:29`, `README.fr.md:29`) | 32 | 33 | 34 | 43-19 |
| `docs/exapp-install.md:87`, Zahl mit allen Werkzeugschaltern | Satz fehlt | 33 ("all three") | 34 ("all four") | 43-19 |
| `docs/n8n-setup.md:36`, Zahl mit allen Schaltern | 35 | 36 | 37 | 43-19 |

Gemessen mit `uv run --no-sync python scripts/check_tool_budget.py` (exit 0: "26975 bytes, 36 tools", Kontrolle "19571 bytes, 28 tools", größtes `files_upload` 1398), mit Grep auf `EXPECTED_TOOLS` und `TOTAL_SWITCHED_ON` und mit `git show v0.10.1:<datei>` für die Spalte 0.10.1; `BUDGET 43-04 vorher` in `raw/43-ablauf.txt` nennt dieselben Werte. Die Erwartung am Phasenende ist hergeleitet (je ein Werkzeug mehr durch `notes_update`) und wird gemessen, nicht übernommen. **Bezugsgröße:** wo ein Plan für die Zahl oder die Prüfsumme **mit allen Schaltern** "um eins höher" oder "gleich wie 0.10.1" sagt, gilt die Messung `BUDGET 43-NN vorher` beziehungsweise der Planstart desselben Plans, nicht 0.10.1, weil PR 95 diese Werte verschoben hat; eine Prüfsumme mit allen Schaltern weicht seit PR 95 ohnehin von 0.10.1 ab, ein `gleich_wie_0101=nein` belegt dort also nichts mehr. Für den **Standard** bleibt 0.10.1 die Bezugsgröße (NUPD-01). Überholt ist die Zuordnung "43-18 schaltet beide neuen Werkzeuge im Kanarie-Lauf an": `files_move` hat PR 95 in den Lauf gebracht (`tests/integration/test_canary.py:97`, CI-Job `canary-nc35` in `.github/workflows/ci.yml:375`), `notes_update` bringt 43-19.

**Die Schalterkette.** Ein neues opt-in-Werkzeug ist erst fertig, wenn es in allen zwölf Fundstellen steht. 43-13 (Notes) und 43-17 (Files) arbeiten diese Liste ab, 43-18 prüft sie als Ganzes:

| # | Datei | Was dort steht |
|---|---|---|
| 1 | `src/mcp_connector/config.py` | `ENV_NOTES_UPDATE` bzw. `ENV_FILES_MOVE` plus `notes_update_enabled()` bzw. `files_move_enabled()` nach dem Muster von `files_update_enabled` |
| 2 | `src/mcp_connector/exapp/config_values.py` | `CONFIG_KEYS`, `KEY_TO_ENV`, `SWITCH_KEYS` |
| 3 | `src/mcp_connector/exapp/admin_settings.py` | Auspacken aus `CONFIG_KEYS` plus Formulareintrag mit `"default": False` |
| 4 | `src/mcp_connector/exapp/ui/strings.py` | `__all__` plus `ADMIN_FIELD_*_LABEL` und `ADMIN_FIELD_*_DESCRIPTION` |
| 5 | `scripts/check_tool_budget.py` | die Schalterliste `SWITCHES` |
| 6 | `tests/contract/optional_surface.py` | `OPTIONAL_TOOLS` |
| 7 | `scripts/acceptance_all_tools.py` | Schalterliste, Werkzeugkonstante, Abnahmeschritt |
| 8 | `tests/contract/test_tool_bundles.py` | `BUNDLE_TOOLS["notes"]` bzw. `["files"]` und die Zusicherung der eingeschalteten Oberfläche |
| 9 | `src/mcp_connector/audit/allowlist.py` | `PARAM_ALLOWLIST`, ohne jeden Inhaltsnamen (`content` steht in `FORBIDDEN_PARAMS`) |
| 10 | `tests/contract/test_no_destructive_calls.py` | nur `files_move`: `MOVE_HOMES` und `EXPECTED_MOVE_CALLS` von 2 auf 3, mit schriftlicher Begründung (FMOV-02) |
| 11 | `tests/integration/test_canary.py` | `EXPECTED_TOOLS` und die Kanarien-Welt |
| 12 | `src/mcp_connector/server/reg_notes.py` bzw. `reg_files.py` | die Registrierung hinter dem Schalter |

Dazu die Werkzeugzahl in jeder Doku-Fundstelle (43-20): `README.md:25,161,191`, `README.de.md:28,180,210`, `README.fr.md:28,183,218`, `docs/exapp-install.md:85`, `docs/n8n-setup.md:36`. Die Zeilennummern sind vom Stand `c5c14413`; vor der Änderung per Grep neu suchen.

**Ergänzung vom 24.12.2026 (D-43-10):** PR 95 belegt für `files_move` zwei weitere Fundstellen, die die Tabelle nicht nennt und ohne die ein Schalter nicht vollständig ist. 43-15 zählt die zwölf der Tabelle wie geplant; 43-19 zählt für `notes_update` alle vierzehn und schreibt 13 und 14, wo sie fehlen. Die Aufteilung "43-13 (Notes) und 43-17 (Files) arbeiten diese Liste ab, 43-18 prüft sie als Ganzes" ist überholt: für `files_move` hat PR 95 alle vierzehn belegt (Abgleich, Zeile 43-19), für `notes_update` arbeiten 43-14 (Fundstelle 9) und 43-15 die Tabelle ab, 43-19 zählt.

| # | Datei | Was dort steht |
|---|---|---|
| 13 | `src/mcp_connector/entry_exapp.py` | Weitergabe des gespeicherten Admin-Schalters in die Prozessumgebung vor `build_exapp_app` (für `files_move` um Zeile 692 bis 697), mit Tests in `tests/unit/test_exapp_entry.py` und einer eigenen Schalterdatei `tests/unit/test_exapp_<werkzeug>_switch.py` |
| 14 | `.github/workflows/ci.yml` | der Schalter im Schritt des Jobs `canary-nc35` (für `files_move` um Zeile 375) |

Die Doku-Fundstellen der Werkzeugzahl stehen mit den Zeilen vom Stand `4284eab2` in der Ergänzung zur Tabelle oben; die Zahlen 29 und 30 in `README.md:165` und `:195` und den Sprachfassungen gelten je einem einzelnen Schalter und ändern sich mit `notes_update` nicht.

## E. Docker, Speicher und die Messinstanzen

38-RULES Abschnitt 5 gilt mit diesen Ersetzungen: **streng seriell, immer nur EINE Nextcloud-Instanz.**

- **NC34** ist der Stapel `nc-mcp-exapp` (`compose.exapp.yml`, Start nur mit `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:34.0.3-apache docker compose -f compose.exapp.yml up -d --wait`, Stopp nur mit `docker compose -f compose.exapp.yml stop`).
- **NC35** ist der Stapel `nc35-*` (nur `docker start` und `docker stop`).
- **NC32** gibt es heute nicht. 43-02 stellt ihn her, und zwar als **eigenes Compose-Projekt mit eigenen Volumes** (`docker compose -p nc32-mcp -f compose.exapp.yml ...` mit `NC_EXAPP_NEXTCLOUD_IMAGE=nextcloud:32.<patch>-apache`), nie durch Umbiegen des Images auf den Volumes von NC34: ein 34er Datenbestand unter einem 32er Image ist kein Messaufbau, sondern ein kaputter Server. Scheitert der Aufbau, greift der Entscheidungspunkt in 43-02 (A12). **Ergänzung vom 23.12.2026 (D-43-08):** Der Weg in der Klammer ist überholt und bleibt als Stand vom 22.12.2026 stehen. Es gilt D-43-08: NC32 entsteht aus der eigenen Datei `compose.nc32.yml`, genau einmal mit `docker compose -f compose.nc32.yml up -d --wait` und erst nach der lesenden Vorprüfung (kein Container, kein Netz, kein Volume mit den Sollnamen, Port 8083 und Subnetz `172.31.42.0/24` frei); danach nur noch `start` und `stop`, Plan 43-02 fährt die drei Container `nc32-mcp-nc`, `nc32-mcp-harp` und `nc32-mcp-caddy` dafür mit `docker start` und `docker stop`, wie NC35. Unverändert gilt: eigene Volumes, nie die Volumes von NC34, und bei gescheitertem Aufbau der Entscheidungspunkt in 43-02 (A12). **Ergänzung vom 23.12.2026 (D-43-09):** AppAPI wird auf NC32 einmalig über das Programm `raw/43-02-appapi32.py.txt` eingetragen (Daemon `manual-install`, kein ExApp-Container, die zwei Bremsen aus); danach auch dafür nur `start` und `stop`. Der Container `nc_app_mcp_connector` gehört zu NC35 und läuft nie, während NC32 läuft.
- Nie `down`, nie `down -v`, nie `docker volume rm`, nie `docker rm`. Vor jedem Docker-Block `docker ps --format '{{.Names}}'`; eigene Namen sind nur `nc-mcp-exapp-*`, `nc32-mcp-*`, `nc35-*`, `nc_app_mcp_connector`. Fremde Container (etwa `avs-*`, Findling, PII) nie anfassen; läuft einer, dreimal je 5 Minuten warten (Monitor, kein Vordergrund-`sleep`), dann anhalten und fragen.
- RAM-Gate mindestens 4194304 KiB frei (`powershell -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"`), Zeile `RAM frei_kib=<n> ergebnis=ok`.
- Am Planende läuft keine eigene Instanz (`DOCKER ende eigene=0`), alle Admin-Schalter stehen aus (`SCHALTER ende alle=aus`), die Admin-Sprache steht auf `en` (`ADMIN-SPRACHE ende=en`).

## F. Der Messrahmen der beiden Spikes (D-43-02)

Verbindlich für 43-01 bis 43-10. Vorbild für Form und Strenge ist `docs/spike-tasks.md` (Abbruchkriterium als Funktion, Positivkontrolle je Messung, Rohzeilen in `raw/`).

1. **Ablageziel:** `docs/spike-notes-move.md` (geschrieben in 43-05 für Teil A, 43-10 für Teil B, abgeschlossen in 43-19), Rohzeilen unter `.planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/`.
2. **Jede Messung läuft zweimal:** unter AppAPI-Impersonation und unter App-Passwort. Die Gleichheit wird wie in Phase 30 als eine Zeile `<MARKER> GLEICH appapi_basic=ja` festgehalten. Weicht sie ab, ist das ein Befund und kein Rundungsfehler.
3. **Jede Messung läuft auf zwei Instanzen:** 32 (Notes 5.0.x oder 4.13.x) und 35 (Notes 6.1.x); für die Kontingentfrage zusätzlich 33 oder 34. Auf NC32 geschieht die Impersonation nach D-43-09 nur auf dem direkten Weg und ohne ExApp-Container; Punkt 2 und dieser Punkt gelten dort ohne Ausnahme.
4. **Jede Messung hat eine Positivkontrolle**, die zeigt, dass der Messaufbau überhaupt greift. Zwei gleich alte Testinstanzen sind keine Kontrolle (Hausregel). Eine Gegenprobe läuft nie über das Muster der Umsetzung: sie liest den Draht, nicht die Konstante im Code.
5. **Die Protokollzeile ist die aus `RESEARCH.md` Abschnitt 10**, wörtlich, mit denselben Schlüsselwörtern. Eine Belegzeile, die nur in der Shell stand, ist kein Beleg (Hausregel 11.12.): sie steht in der Datei.
6. **Die zwei Abbruchkriterien sind Funktionen, nicht Prosa:** `abort_notes_if_match()` und `abort_files_move()` liegen als Python im Messprogramm, werden mit einem gepflanzten Gegenbeispiel einmal ausgelöst (`kontrolle=erkannt`) und am Ende des jeweiligen Teils mit den echten Rohzeilen ausgewertet. Löst eines aus, wird die betroffene Zusage dem Melder gegenüber **korrigiert statt umgebaut** (MEAS-01): anhalten, Rohantwort und Befund an den Owner, keine Zeile Produktcode für diesen Strang.
7. **Testdaten sind Wegwerfdaten** mit dem Präfix `p43-`: eigener Ordner `/p43-<zeit>-<zufall>`, eigene Notizen mit Titelpräfix `p43-`, eigene Kategorie `p43-<zufall>`. Am Ende löscht das Messprogramm nur das eigene Zeug nach Prüfung des Präfixes (Zeile `CLEANUP ordner=<pfad> notizen=<n> geloescht=ja`). Ein Löschen ohne geprüftes Präfix ist verboten.
8. **Keine Zeile Produktcode vor dem Abschluss des jeweiligen Teils.** 43-11 bis 43-14 setzen den Abschluss von Teil A voraus (43-05), 43-15 bis 43-17 den von Teil B (43-10). Das ist MEAS-01 wörtlich.

**Ergänzung vom 24.12.2026 (D-43-10), Files-Strang:** Der Produktcode des Files-Strangs ist mit PR 95 vor der Messung gemergt worden. Für ihn gilt: zu 1., Teil B schreibt 43-12; zu 6., `abort_files_move()` bleibt eine Funktion mit gepflanztem Gegenbeispiel (43-22), ist aber nur noch Plausibilitätsprüfung: löst sie aus, ist das ein Befund am gemergten Code mit Halt nach Abschnitt I (Rohantwort an den Owner, keine Zeile in `src/`), nicht "Zusage korrigieren statt umbauen"; zu 8., das Tor "kein Produktcode vor Teil B" ist für den Files-Strang durch den Merge umgangen, die Messung in 43-22 ist nachträglicher Beleg und kein Tor. Punkte 2, 3, 4, 5 und 7 gelten unverändert, auch für 43-22. (Fassung nach der Owner-Antwort vom 24.12.2026: der Messplan heißt 43-22, 43-07 erweitert nur den Rahmen.) Aus Teil B von RESEARCH Abschnitt 10 entfallen M-F8 (nicht mehr tragend: das Werkzeug lehnt Ordner vor jedem Request ab, `src/mcp_connector/tools/files.py:1408-1412` und `:1440-1444`, und keine Produkt- oder Doku-Aussage stützt sich auf den sabre-Grund) und M-F9 (D-43-04); die sabre-Version beider Kanten ist in 43-02 gemessen (`raw/43-02-instanzen.txt`: `SABRE nc=32 version=4.7.0` und `SABRE nc=35 version=4.7.0`), 43-22 bestätigt sie nur. Der Messrahmen und D-43-07 gelten unverändert; was 43-07 für den Kopf `Destination` am Rahmen ergänzt, geht vor dem ersten Lauf durch unabhängige Prüfung und Owner-Freigabe (D-43-10 h). Für den Notes-Strang bleibt Punkt 8 wörtlich: 43-13 beginnt erst nach `FREIGABE teil-a` aus 43-06.

## G. Geheimnisse

38-RULES Abschnitt 6 gilt wörtlich mit `p43` statt `p38`: Env-Dateien (`.env.exapp`, `.env.nc35`, `.env.nc32`, `.env.test`) nur per `set -a && . <datei> && set +a` laden, nie lesen, zitieren, ausgeben, kopieren; Variablennamen nur aus `*.example`-Dateien oder per `compgen -v | grep '^NC_'`. Umlegen ohne Ausgabe (`export NC_MCP_USER="$NC_MCP_TEST_USER"`). Jede Live-Ausgabe zuerst in `<scratch>/p43`, gegen alle nicht leeren Env-Werte, ihre ersten 12 Zeichen und `AUTHORIZATION-APP-API` prüfen, erst dann ins Rohprotokoll. ETags echter Objekte und signierte URLs nur gekürzt (erste 8 Zeichen). Admin-Zugangsdaten für Playwright nur über die Umgebung ins Skript, nie als Literal in einem Tool-Aufruf.

**Laden der Env-Dateien (D-43-07, dritte Fassung vom 22.12.2026):** Wo dieser Abschnitt `set -a && . <datei> && set +a` nennt, tritt der Lader des Messrahmens an seine Stelle. Er hat eine feste Zuordnung Instanz zu Datei (`nc35` zu `.env.nc35`, `nc34` zu `.env.exapp`, `nc32` zu `.env.nc32`, `test` zu `.env.test`) und nimmt keinen Pfad entgegen. Er liest `NAME=wert`-Zeilen in den eigenen Prozess, protokolliert nie einen Wert und nennt bei einem Fehler nur den Variablennamen. Jede Zeile, die den Prozess verlässt, auf stdout, auf stderr oder in eine Datei, läuft vorher durch die Geheimnisprüfung: gegen jeden nicht leeren Env-Wert, seine ersten 12 Zeichen und jede Form, in der er auf den Draht geht (der Wert des Kopfes `AUTHORIZATION-APP-API` und der Basic-Kopf eingeschlossen). Ein Wert unter einem Geheimnisnamen (`SECRET`, `PASSWORD`, `KEY`, `TOKEN` im Namen) gilt nie als öffentlich, auch wenn er zufällig in einer versionierten Datei steht. Eine unbehandelte Ausnahme endet mit einer geprüften Zeile aus Ausnahmetyp und Ort, nie mit einem rohen Traceback. Der Ausführer lenkt jede Ausgabe eines Messlaufs in eine Datei unter `<scratch>/p43` und liest nur diese geprüfte Fassung.

**scan und veröffentlichte Werte (Owner 22.12.2026):** Ein Env-Wert, der unter keinem Geheimnisnamen steht und wörtlich in einer von git verfolgten Datei vorkommt, zählt im scan als `oeffentlich_im_repo` und nicht als Fund (App-Kennung, Versionsnummer, Instanzadresse, Testkennung); sonst wäre jedes Protokoll rot, das die App beim Namen nennt. Für Werte unter einem Geheimnisnamen oder einem unbekannten Namen gilt die Ausnahme nie.

**scan und benannte Nennungen des AppAPI-Kopfes (23.12.2026, nach `raw/43-01-review-5.txt`):** Der scan ist rot bei jeder Zeile, die den Namen des AppAPI-Kopfes trägt, außer sie ist in `raw/43-scan-ausnahmen.txt` benannt: Datei im Phasenordner, SHA-256 der Zeile nach Faltung des Leerraums, Grund. Die Prüfsumme deckt die ganze Zeile; jede Änderung außer am Leerraum macht den Eintrag verwaist und den scan rot. Rot sind auch ein Eintrag für eine Datei außerhalb des Phasenordners und jede nicht benannte Nennung. Eine benannte Zeile verliert die Ausnahme, wenn hinter der ersten Nennung ein geladener Env-Wert steht, oder wenn unmittelbar hinter einer Nennung, nach Doppelpunkt oder Gleichheitszeichen, mindestens acht Zeichen aus dem Alphabet von base64 folgen. Das zweite ist ein grobes Netz und erkennt ein fremdes Token in anderer Stellung nicht; deshalb wird eine Zeile erst benannt, nachdem ein Mensch sie gelesen hat, und Einträge macht nur die Hauptsitzung nach Freigabe des Owners. Ein Wert unter einem Geheimnisnamen oder unbekannten Namen ist immer rot, mit oder ohne Eintrag.

**Zusätzlich für diese Phase:** der 412-Rumpf von Notes trägt die **vollständige Notiz samt `content`** (`RESEARCH.md` 1.4, Falle 3). Kein Rohprotokoll dieser Phase enthält je einen Notizinhalt. Gemessen wird mit einer Kanarien-Zeichenkette, und protokolliert wird nur `kanarie_im_rumpf=<ja|nein>`, nie der Rumpf.

## H. Protokolle, Freigaben, Texte

- Protokolle unter `raw/43-*` (Unterordner `raw/` legt 43-01 an), Ablauf in `raw/43-ablauf.txt`, Freigaben in `raw/43-freigaben.txt` (erste Zeile `# Freigaben Phase 43`, Zeilen `FREIGABE <schritt> antwort=<...> datum=<YYYY-MM-DD>`).
- `.planning`-Dateien mit CRLF-Zeilenenden. Nie `sed -i` auf `.planning`- oder CRLF-Dateien (MSYS zerstört die Zeilenenden); Ersetzungen per Python-Skript aus `<scratch>/p43` auf Bytes. Vor dem Bearbeiten einer Repo-Datei ihr Zeilenende feststellen (`file <pfad>`) und erhalten.
- Prosa in Protokollen deutsch mit echten Umlauten; Protokoll-Schlüsselwörter (`GATE`, `MESSUNG`, `LIVE`, `BEFUND`, `NOTES-ETAG`, `FILES-MOVE`, ...) sind ASCII-Marker. Code, Kommentare, Docstrings, Tool-Beschreibungen, Hinweise und die englische Doku englisch.
- Nirgends U+2013 oder U+2014, keine Emojis. Dash-Prüfung je geänderter Datei: `LC_ALL=C.UTF-8 grep -nP '[\x{2013}\x{2014}]' <dateien>; test $? -eq 1`, davor die Positivkontrolle `P=$(mktemp) && printf 'x\342\200\224x\n' > "$P" && LC_ALL=C.UTF-8 grep -qP '[\x{2013}\x{2014}]' "$P" && rm -f "$P"`. Altbestand: zwei Em-Dashes in `src/mcp_connector/nextcloud/clients/forms.py:160` und `src/mcp_connector/tools/forms.py:35` gehören nicht dieser Phase und werden nicht angefasst, aber auch nicht vermehrt.
- Umlaut-Audit für jede geänderte DE-Datei (Zeile `UMLAUT <datei> geprueft=<n> fehler=0`): kein ASCII-Ersatz (`ae`, `oe`, `ue`, `ss` für ß) in deutschen Wörtern der geänderten Zeilen; FR-Dateien mit Akzenten und geschütztem Leerzeichen vor `:` und `;` wie im Bestand.
- **Fallgrube 1 dieser Phase:** in Texten unter `src/` keine Großbuchstaben-Teilstrings `MOVE`, `DELETE`, `COPY`, `PROPPATCH` (Vertragstor `tests/contract/test_no_destructive_calls.py`). Der echte `"MOVE"` von `files_move` ist der Aufruf selbst und wird als dritte MOVE-Heimat eingetragen (Schalterkette 10); jede andere Erwähnung in Prosa unter `src/` wird klein geschrieben.

## I. Abbruch und Owner-Frage

Anhalten, nichts committen, was den Befund verdeckt, Zeile `PLAN 43-NN halt grund=<...>`, und fragen, wenn:

- das Eingangs-Gate scheitert oder beide `main`-Seiten auseinandergelaufen sind;
- ein Gate nur durch Lockern grün würde;
- `abort_notes_if_match()` oder `abort_files_move()` auslöst (dann zusätzlich: Rohantwort an den Owner, Strang stoppt, Zusage wird korrigiert statt umgebaut);
- NC32 nicht herstellbar ist (A12, Entscheidungspunkt in 43-02);
- die Werkzeugzahl von der gemessenen Erwartung in Abschnitt D abweicht oder `tools/list` im **Standard** gegenüber dem Planstart auch nur ein Byte wächst (NUPD-01);
- eine Messung zeigt, dass ein PUT mit nur `content` den Pfad der Notiz doch anfasst (A4 falsch, D-43-03 trägt nicht);
- der Entscheidungspunkt D-43-04 ohne Antwort ist und ein Task ihn bräuchte;
- ein fremder Container das Docker-Gate dauerhaft blockiert;
- (Ergänzung vom 24.12.2026, D-43-10) eine Messung oder ein Live-Lauf in 43-22, 43-12, 43-20, 43-21 oder 43-24 zeigt, dass der gemergte `files_move` aus PR 95 anders antwortet, als Code, Doku oder Store-Text versprechen: Zeile `BEFUND 43-NN-<n> art=pr95 ...`, Rohantwort an den Owner, und die Frage, ob der Notes-Strang derweil weiterlaufen darf; kein stilles Nachbessern in `src/`, `tests/` oder `docs/`, eine Änderung am gemergten Code braucht einen eigenen Owner-Entscheid. Eine Abweichung des Servers von RESEARCH, die kein Versprechen von PR 95 berührt, ist `art=server` und kein Halt, sie geht in 43-12.

## J. Sicherheitsabschluss

Jeder Plan trägt ein `<threat_model>` mit Kennungen aus dem Bereich `T-43-01` bis `T-43-47` plus `T-43-SC`. Nach dem letzten Plan läuft `/gsd-secure-phase 43` durch die Hauptsitzung; die SUMMARY von 43-20 nennt das als Übergabe. Offene Threats blockieren den Release (Hausregel "Security hat höchste Prio", 15.11.).

`T-43-SC` (Lieferkette) bleibt in jedem Plan, obwohl diese Phase **kein einziges Paket installiert**: die Gegenmaßnahme ist genau diese Tatsache, belegt durch `git diff --quiet <start> HEAD -- pyproject.toml uv.lock` am Planende. Eine Package-Legitimacy-Tabelle entfällt deshalb (`RESEARCH.md` 4.1).

**Ergänzung vom 24.12.2026 (D-43-10):** Der Bereich reicht jetzt bis `T-43-53`. Neu sind T-43-48 und T-43-49 (43-07: der selbst gebaute Kopf `Destination` im Messrahmen, ein Befund am gemergten Code), T-43-50 (43-19: der Admin-Schalter von `notes_update` in der gestarteten ExApp) und T-43-51 bis T-43-53 (43-21: Store-Aussage, Umgebungsabhängigkeit der Tests, Dankzeile). Die Kennungen der entfallenen Pläne gehen mit gleicher Bedeutung über, statt neu vergeben zu werden: T-43-16 bis T-43-23 an 43-07, T-43-24 und T-43-38 bis T-43-43 an 43-20 (Eintrag im Bedrohungsmodell für den gemergten `files_move`); T-43-25 entfällt mit M-F8. GSD nimmt Pläne mit `status: superseded` aus der Prüfung auf doppelte Kennungen. `/gsd-secure-phase 43` prüft den Files-Strang aus PR 95 mit. **Fassung nach der Owner-Antwort vom 24.12.2026** (Zeile `FREIGABE sechs-punkte-umplanung`): der Bereich reicht bis `T-43-58`. T-43-48 und T-43-58 (die Liste der behaltenen Antwortköpfe, `FREIGABE date-kopf-in-den-rahmen`) gehören zu 43-07 (Rahmen), T-43-16 bis T-43-23 und T-43-49 gehen an den Messplan 43-22; T-43-52 bleibt bei 43-21 (Tests und CI), dazu T-43-57 (ein still übersprungener Live-Test in CI); T-43-51 und T-43-53 gehen an 43-24 (Store-Texte und Dank); neu sind T-43-54 bis T-43-56 für 43-23 (N23, N24 und die Bindung eines Produktcode-Laufs an die Instanz samt Kanarie-Lauf).

## K. Quellen-Abgleich (Coverage Audit)

Jedes Element aus den vier Quellen ist von mindestens einem Plan gedeckt. Keine Lücke, keine stille Auslassung.

### GOAL (ROADMAP Phase 43)

| Element | Plan |
|---|---|
| Notiz nur mit gültigem ETag änderbar | 43-11, 43-12 |
| Datei nur verschiebbar, wenn seit dem Lesen unverändert und Ziel frei | 43-15, 43-16 |
| Beide Werkzeuge opt-in und per Vorgabe aus | 43-13, 43-17 |
| Erfolgskriterium 0 (Messung vor jedem Produktcode) | 43-01 bis 43-10 |
| Erfolgskriterium 1 (Versprechen ersetzt, Bedrohungsmodell) | 43-14 |
| Erfolgskriterium 2 (ETag, gleiche Sekunde, `notes_read` ohne Inhalt im Audit) | 43-11, 43-12 |
| Erfolgskriterium 3 (Overwrite F, nur 201, ein Konfliktsatz, dritte Vertragstor-Ausnahme) | 43-15, 43-16 |
| Erfolgskriterium 4 (Schalter in allen Listen, Werkzeugzahl, Budget, Kanarie) | 43-13, 43-17, 43-18, 43-20 |
| Erfolgskriterium 5 (Live-Beweis je Werkzeug mit Gegenprobe) | 43-19 |
| Offene Owner-Entscheidung (Umbenennen) | 43-10 |

### REQ (REQUIREMENTS.md)

| Requirement | Pläne |
|---|---|
| MEAS-01 | 43-01, 43-02, 43-03, 43-04, 43-05, 43-06, 43-07, 43-08, 43-09, 43-10 |
| NUPD-01 | 43-11, 43-12, 43-13, 43-18, 43-19, 43-20 |
| NUPD-02 | 43-12, 43-14, 43-20 |
| FMOV-01 | 43-15, 43-16, 43-17, 43-18, 43-19, 43-20 |
| FMOV-02 | 43-15, 43-16, 43-20 |

### RESEARCH (43-RESEARCH.md)

| Befund oder Annahme | Plan |
|---|---|
| A1 ETag-Kopf überlebt HaRP | 43-01 |
| A2 Impersonation gleich App-Passwort | jeder Mess-Plan (Abschnitt F.2) |
| A3 ETag wechselt in derselben Sekunde | 43-04 |
| A4 PUT mit nur `content` lässt Pfad unberührt | 43-05 |
| A5 412-Rumpf wird nicht zu Text | 43-03, 43-11 |
| A6 If-Match auf Files-MOVE wie bei CalDAV | 43-06 |
| A7 belegtes Ziel mit Overwrite F gibt 412 | 43-07 |
| A8 fehlender Zielordner gibt 409 | 43-07 |
| A9 Sperre gibt 423, Dauer | 43-05 (Notes, bis vier Sekunden), 43-08 (Files, Quelle und Ziel) |
| A10 507 ab 33, nicht auf 32 | 43-09 |
| A11 ETag und Datei-ID überleben den MOVE | 43-06 |
| A12 NC32 verfügbar oder herstellbar | 43-02 |
| A13 sabre 4.7.0 oder 4.7.1 | 43-09 |
| 412-Lücke in `ocs._status_error` | 43-11 |
| Collections haben kein ETag, Ordner nicht absicherbar | 43-10, 43-16 |
| Kein `Depth`-Kopf senden | 43-15 |
| Gleichheit der Konfliktantwort kommt von unserer Seite | 43-16 |
| Vier Sekunden Sperrzeit, HTTP-Timeout | 43-05, 43-11 |
| Fallen 1 bis 8 | 43-03 (1, 2), 43-11 (3), 43-15 (4, 5), 43-09 (6), 43-19 (7), 43-20 (8) |

### CONTEXT (Owner-Entscheide, Abschnitt 0)

| Entscheid | Plan |
|---|---|
| D-43-01 beide Werkzeuge, eine Phase | der ganze Plansatz |
| D-43-02 Mess-Spikes zuerst, Struktur übernommen | 43-01 bis 43-10 |
| D-43-03 nur `content` | 43-05, 43-11, 43-14 |
| D-43-04 Entscheidungspunkt Umbenennen | 43-10, 43-16 |

**Nicht in dieser Phase** (keine Lücke, sondern Abgrenzung): Antworten an die Melder 58 und 52, das Schließen der Issues, ein Release, `notes_delete`, `files_delete`, Ordner verschieben, Umbenennen als eigenes Werkzeug, Konfliktauflösung per Merge, MKCOL im MOVE-Pfad, Retry bei 423 (`RESEARCH.md` 4.4).

### Ergänzung vom 24.12.2026 (D-43-10): Abgleich für den Plansatz nach dem Umbau

Die Tabellen oben sind der Stand vom 22.12.2026 und tragen zum Teil eine ältere Nummerierung; für den Plansatz ab dem 24.12.2026 gilt diese Zuordnung, in der Fassung nach der Owner-Antwort "Umsetzen" vom selben Tag (Zeile `FREIGABE sechs-punkte-umplanung`; die Fassung des Vormittags steht in `git log` unter `e5b9bc81`). Live sind 43-01 bis 43-07, 43-12 bis 43-16 und 43-19 bis 43-24 (Reihenfolge der Ausführung: 43-06, 43-07, 43-22, 43-12, 43-13 bis 43-16, 43-19, 43-21, 43-24, 43-23, 43-20); `status: superseded` tragen 43-08 bis 43-11 (aufgegangen in 43-07 und 43-22) und 43-17, 43-18 (erledigt durch PR 95). "PR 95" heißt: gemergt in `4284eab2`, belegt im Abgleich `raw/43-filesmove-abgleich-pr95.md`.

| GOAL (ROADMAP Phase 43) | Plan |
|---|---|
| Notiz nur mit gültigem ETag änderbar | 43-13, 43-14, Live-Beweis 43-20 |
| Datei nur verschiebbar, wenn seit dem Lesen unverändert und Ziel frei | PR 95; Beleg auf dem Draht 43-22 (Rahmen dafür 43-07), live 43-20 |
| Beide Werkzeuge opt-in und per Vorgabe aus | `notes_update` 43-15 und 43-19 (Weitergabe in der ExApp); `files_move` PR 95; Schalter aus live in 43-20 |
| Erfolgskriterium 0 (Messung vor jedem Produktcode) | Notes 43-01 bis 43-06; Files nur nachträglich, 43-07, 43-22 und 43-12 (D-43-10, Owner-Entscheid) |
| Erfolgskriterium 1 (Versprechen ersetzt, Bedrohungsmodell) | 43-16; Bedrohungsmodell für `files_move` 43-20 |
| Erfolgskriterium 2 (ETag, gleiche Sekunde, `notes_read` ohne Inhalt im Audit) | 43-04, 43-13, 43-14 |
| Erfolgskriterium 3 (Overwrite F, nur 201, ein Konfliktsatz, dritte Vertragstor-Ausnahme, schreibbarer Zielordner) | PR 95; Statuszahlen 43-22, Abweichung "keine Vorprüfung der Beschreibbarkeit" mit Owner-Entscheid 43-12, ein Satz live 43-20 |
| Erfolgskriterium 4 (Schalter in allen Listen, Werkzeugzahl, Budget, Kanarie) | 43-15, 43-19; `files_move` PR 95; Tests schalterunabhängig 43-21 |
| Erfolgskriterium 5 (Live-Beweis je Werkzeug mit Gegenprobe) | 43-20, vorbereitet durch 43-23 (Bindung des Produktcodes an die Instanz, Kanarie ohne Shell-Env); CI-Sichtbarkeit des Live-Tests von `files_move` 43-21 |
| Offene Owner-Entscheidung (Umbenennen) | D-43-04, gesetzt am 24.12.2026 |

| REQ | Pläne |
|---|---|
| MEAS-01 | 43-01 bis 43-06 (Notes), 43-07, 43-22 und 43-12 (Files, nachträglich) |
| NUPD-01 | 43-13, 43-14, 43-15, 43-19, 43-20, 43-24 (Store-Text) |
| NUPD-02 | 43-14, 43-16, 43-20 |
| FMOV-01 | PR 95; 43-22, 43-20, 43-21 (CI-Sichtbarkeit), 43-24 (Store-Text) |
| FMOV-02 | PR 95; 43-22, 43-20 |

| RESEARCH | Plan |
|---|---|
| A1, A2, A3, A4, A5 | 43-01, jeder Messplan (F.2), 43-04, 43-05, 43-03 |
| A6, A7, A8, A10, A11 | 43-22 |
| A9 | 43-05 (Notes), 43-22 (Files, Quelle und Ziel) |
| A12, A13 | 43-02 (belegt), A13 in 43-22 bestätigt |
| 412-Lücke in `ocs._status_error`, Fallen 1 bis 3 | 43-13 |
| Collections ohne ETag, Ordner nicht absicherbar | PR 95 lehnt Ordner vor jedem Request ab; M-F8 nicht mehr tragend, in 43-12 als "not measured" mit Grund |
| Kein `Depth`-Kopf | PR 95 und sein Tor; Depth-Läufe entfallen (sabre 4.7.0 auf beiden Kanten) |
| Gleichheit der Konfliktantwort kommt von unserer Seite | PR 95; live verglichen 43-20 |
| Vier Sekunden Sperrzeit, HTTP-Timeout | 43-05, 43-13 (Notes), 43-22 (Files) |
| Falle 4 und 5 | PR 95; 43-22 (204 ohne Kopf gemessen) |
| Falle 6 | 43-22 |
| Falle 7 | 43-20 (Rohzeilen statt bedingtem pytest), 43-21 (CI-Pflichtschritt für `tests/integration/test_files_move_live.py`) |
| Falle 8 | 43-19 |

| CONTEXT (Abschnitt 0) | Plan |
|---|---|
| D-43-01 beide Werkzeuge, eine Phase | der ganze Plansatz; der Files-Strang ist mit PR 95 geliefert und hier belegt (D-43-10) |
| D-43-02 Mess-Spikes zuerst, Struktur übernommen | 43-01 bis 43-07, 43-22, 43-12; für Files nachträglich |
| D-43-03 nur `content` | 43-05, 43-13, 43-16 |
| D-43-04 nur verschieben | gesetzt; PR 95, Beleg live 43-20 |
| D-43-05, D-43-06, D-43-08, D-43-09 | Rahmen jedes Plans |
| D-43-07 samt Ergänzungen vom 24.12.2026 (Kopf `Destination`, Antwortkopf `Date`) | Rahmen jedes Plans; beide Ergänzungen setzt 43-07 um, N23 und N24 schließt 43-23 |
| D-43-10 Umbau nach PR 95, samt Ergänzung nach der Owner-Antwort | 43-07, 43-22, 43-08 bis 43-11 und 43-17, 43-18 (Vermerk), 43-12, 43-15 (nur `files_modified` und `TOTAL_SWITCHED_ON`), 43-19, 43-20, 43-21, 43-23, 43-24 |

**Offene Owner-Fragen vom 24.12.2026, beantwortet** (Zeile `FREIGABE sechs-punkte-umplanung antwort=umsetzen-wie-empfohlen`): der CI-Pflichtschritt für `tests/integration/test_files_move_live.py` und die rund zwanzig Vertragstests, die mit **jedem** gesetzten Schreibschalter rot werden, stehen in 43-21 (gemessen am 24.12.2026 mit `NC_MCP_FILES_UPDATE=on` über `tests/contract`: 21 failed, 439 passed, in `tests/contract/test_audit_surface.py`, `tests/contract/test_tool_bundles.py` und `tests/contract/test_tool_classes.py`); `TOTAL_SWITCHED_ON` schreibt 43-15 fort; N23 und N24 schließt 43-23; 43-07 ist in Rahmen (43-07) und Messung (43-22) geteilt.

# 37-08, Runde 2: option-a, die installierte ExApp-Kette

**72 von 72 Zellen gleich, 0 Mehr-Sicht, 0 Sicherheitsbefunde, beide Instanzen zeichengleich.**
Runde 1 hat die 144 Zellen im Prozess gemessen und ausdruecklich offen gelassen, was die
installierte Kette tut. Diese Runde schliesst genau das: jeder Aufruf geht ueber Caddy, HaRP
und den ExApp-Container, per OAuth als das jeweilige Konto.

Protokoll: `raw/37-08-live-option-a.txt`. Probe: `raw/37-07-proben/kette_rollen.txt`.

## Was gemessen wurde

Derselbe Fallsatz wie Runde 1, woertlich uebernommen aus `probe_live_roles.txt`: sechs Rollen
mal eine Liste plus fuenf `submissions`-Zellen, also 36 Zellen je Instanz, verglichen gegen
dieselben Erwartungstabellen. Nur der Weg ist neu. Ergebnis auf nc34 36 von 36, auf nc35
36 von 36, und die 36 Schluessel beider Instanzen sind Zeichen fuer Zeichen gleich.

## Zwei Befunde, die nur die installierte Kette zeigen kann

**Die Schalter sind keine Umgebungsvariablen.** Im Container steht genau eine `NC_MCP_`-Variable,
`NC_MCP_PUBLIC_URL`. `forms`, `files_update`, `profile_fields_read` und `tasks_update` liegen als
ExApp-Config in Nextcloud und werden zur Laufzeit ueber
`/ocs/v2.php/apps/app_api/api/v1/ex-app/config/get-values` geholt. Das war keine Vermutung: ich
habe die Umgebung des Containers gelesen, nachdem die Werkzeugliste trotz gesetztem Schalter
28 Werkzeuge zeigte.

**Ein gesetzter Schalter greift erst nach einem Neustart der App.** Mit `forms=1` blieb die Liste
bei 28 Werkzeugen ohne Forms; nach `docker restart` des ExApp-Containers waren es 30 mit
`forms_browse` und `forms_create`. Auf beiden Instanzen gleich. Fuer einen Administrator heisst
das: den Schalter setzen genuegt nicht. Das gehoert in die Doku, ist aber kein Threat und
deshalb hier nur benannt.

**Gegenprobe zum Schalter**, auf beiden Instanzen: Config entfernt, App neu gestartet, wieder
28 Werkzeuge und kein `forms_*`. Der Schalter ist also das Einzige, was die zwei Werkzeuge
zeigt; fail-closed gilt auch ueber die Kette.

## Der Weg dahin, fuenf Fallen

Die Messung selbst war der kleinere Teil. Die Kette war auf **beiden** Instanzen gar nicht
benutzbar, und das ist der eigentliche Befund dieser Runde.

1. **nc34 war seit dem 06.12. kaputt.** Der Daemon `harp_proxy_docker` haelt noch den
   HaRP-Schluessel von November, der Container laeuft mit dem Schluessel aus `.env.exapp` vom
   06.12.: Nextclouds Image-Pull wird mit 401 beantwortet, also entsteht nie ein
   App-Container. Das ist Falle 1 meiner eigenen Notiz zu dieser Topologie.
2. **Drei Quellen, zwei Aussagen.** `occ app_api:app:list` sagte `[enabled]`, das Nextcloud-Log
   sagte "ExApp with appId mcp_connector is disabled", HaRP sagte "No such ExApp enabled".
   Erst der Pull-Fehler nannte die Ursache. Wieder dieselbe Lehre: zu jeder Aussage die
   Gegenprobe, und die erste plausible Quelle ist nicht die richtige.
3. **Der saubere Weg war versperrt.** Den Daemon neu registrieren haette `findling_backend`
   einer fremden Sitzung getroffen ("daemon contains 1 ExApps"). Nicht angefasst. Stattdessen
   ein zweiter Daemon, aus einer Scratchpad-Kopie des Bootstraps mit genau zwei geaenderten
   Zeilen. Kein Skript des Repos geaendert.
4. **"Ready" ohne Container.** Der Bootstrap ist idempotent und ueberspringt die Registrierung,
   wenn die App schon registriert ist. Er meldet trotzdem Ready samt URL. Erst Abmelden und
   neu registrieren legt den Container an. Das traf auf beiden Instanzen zu.
5. **nc35 brauchte die Registry des 34er-Stapels.** `compose.nc35.yml` sagt das selbst: keine
   eigene Registry, bewusst. Also lief waehrend der nc35-Messung genau ein Container des
   anderen Stapels, die Registry, und keine zweite Nextcloud. Dazu fehlte Greenmail, an dem
   die Mail-Fixtures des Bootstraps haengen.

## Was sich an den Instanzen geaendert hat

Drei Abweichungen, alle im Protokoll mit Rueckweg beschrieben. nc34 traegt die ExApp jetzt auf
dem neuen Daemon; der alte ist unberuehrt. Ich habe das **bewusst nicht** zurueckgebaut, weil
der Zustand vorher kaputt war und Zuruecksetzen heissen wuerde, die Kette absichtlich wieder
zu brechen. Der Rueckweg steht bereit (Image-Tag `0.9.1-vor3708a`, ein Bootstrap-Lauf).
Die `APP_SECRET`-Werte in den Env-Dateien des Hauptrepos sind durch die Neuregistrierungen
veraltet; wer die Instanzen das naechste Mal braucht, frischt sie auf oder bootstrappt neu.
Und der ExApp-Container heisst in beiden Topologien gleich, also kann immer nur eine der
beiden Registrierungen einen Container haben. Das ist Bauart.

## Zustand am Ende

Forms auf beiden Instanzen unveraendert 5.4.5, Grundlinien vorher und nachher gleich, keine
Testkonten und keine Testformulare mehr, Schalter wieder im Auslieferungszustand, `docker ps`
leer. Kennwort- und Tokendateien im Scratchpad geloescht. Geheimnis-Scan ueber das Protokoll:
0 Treffer fuer `APP_SECRET`, `HP_SHARED_KEY` und die beiden Testkennwoerter, mit
Positivkontrolle an den Stellen, wo sie wirklich stehen.

## Vertrag

**T-37-35 wechselt von ENTFALLEN auf CLOSED**: die Taetigkeit hat stattgefunden und ihre
Zusagen sind eingehalten. **FORM-07 ist nicht mehr nur teilbelegt.** Register nachgezaehlt:
74 Eintraege, 65 CLOSED, 9 ENTFALLEN, 0 OPEN.

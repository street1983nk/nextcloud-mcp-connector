---
phase: 42-release-0-10-1
plan: 11
subsystem: Runbook-Schritte 6 und 7 für 0.10.1: Signatur über das heruntergeladene Asset und Store-Einreichung über store-submit.yml im direct mode
tags: [rel-02, release, signatur, openssl, app-store, store-submit, owner-freigabe]
requires:
  - phase: 42-10 (Release v0.10.1 auf 37d32e6d, Asset mcp_connector-0.10.1.tar.gz 82774 Bytes, sha256 7711c760, release-Workflow 50046679984 grün)
provides:
  - Signatur mcp_connector-0.10.1.tar.gz.sig (512 Bytes) am GitHub-Release, geprüft mit "Verified OK" gegen den öffentlichen Schlüssel aus mcp_connector.crt
  - 0.10.1 im Nextcloud App Store, angelegt mit HTTP 201 über den Lauf 50053072160 von store-submit.yml im direct mode
  - ausgetauschtes Store-Hauptbild connections-0101.png, am Store selbst nachgemessen
affects: [42-12 (fünf Nachweise, Runbook-Zeilen, Nachtrag des Sicherheitsvertrags, Push des Nachtrags), 42-13 (Antworten an die Melder, jetzt freigeschaltet, weil das Store-Release steht)]
tech-stack:
  added: []
  patterns:
    - "Signiert wird ausschließlich das heruntergeladene Asset, Größe und sha256 vorher gegen die ASSET-Zeile des Vorplans geprüft; ein lokal gebautes Archiv wäre nicht byte-gleich"
    - "Die Signaturprüfung bekommt eine Positivkontrolle: eine Kopie des Archivs mit einem gepflanzten Byte muss abgelehnt werden, sonst gilt das Prüfmuster als defekt"
    - "Zwei getrennte Owner-Fragen für zwei Außenwirkungen (signatur, submit), keine aus der anderen abgeleitet; der Wortlaut der Antwort bleibt ungeglättet"
    - "Die Eingaben des fremden Workflows werden zur Laufzeit aus seiner YAML gelesen, nicht aus dem Gedächtnis oder aus einem Vorplan übernommen"
    - "Der Schlüssel geht nur als Pfad an openssl; Asset, Signatur, Base64 und pub.pem liegen nur im Scratchpad und werden am Planende mit Beleg gelöscht"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/raw/42-11-store.txt
  modified:
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
key-decisions:
  - "Der Owner hat Signatur und Store-Einreichung einzeln freigegeben, beide Male wörtlich mit Ja; der Unterschied zum Optionswort steht unverändert im Freigabeprotokoll, wie schon bei merge-main und tag"
  - "store-submit.yml war zur Laufzeit unverändert gegenüber 0.10.0 (vier Eingaben, Token nur als Secret, direct mode), deshalb lief der Submit ohne Rückfrage an den Owner über die Abweichungsregel"
  - "Der Workflow-Start aus der Ausführer-Sitzung wurde vom Berechtigungssystem nicht verweigert; ein Ausweichweg wurde weder gesucht noch gebraucht"
  - "Der einzige Treffer des Token-Suchmusters im Phasenordner ist die eigene Beschreibung der Positivkontrolle; dieser Selbsttreffer ist als solcher protokolliert, damit ein späterer Scan ihn nicht für einen Fund hält"
requirements-completed: [REL-02]
duration: ca. 1 h über zwei blockierende Owner-Checkpoints
completed: 2026-12-17
---

# Phase 42 Plan 11: Signatur über das heruntergeladene Asset und 0.10.1 im App Store

**0.10.1 steht im Nextcloud App Store: die Signatur wurde über genau die Bytes gerechnet, die GitHub ausliefert, hängt als .sig am Release und ergibt "Verified OK", und der Store hat die Einreichung über store-submit.yml im direct mode mit HTTP 201 angenommen; beide Außenwirkungen liefen erst nach einer eigenen Owner-Antwort.**

## Ablauf

- Eingangs-Gate 42-RULES A selbst gemessen: `branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1`, Start `main=cbbeaa88`, `origin/main=37d32e6d`, vier ungepushte .planning-Commits aus 42-10 (ihr Push ist 42-12). Auch die Ausgangslage aus dem Vorplan wurde nachgemessen statt übernommen: Tag `v0.10.1` leichtgewichtig auf `37d32e6d`, kein zweiter Tag, Release veröffentlicht, vor dieser Signatur genau ein Asset.
- Task 1: Vorlage an den Owner mit Download- und Größenbeleg. Antwort "Ja", festgehalten als `FREIGABE signatur antwort=signieren` samt Wortlautzeile.
- Task 2: Asset heruntergeladen (82774 Bytes, sha256 7711c760...de3b, beides gleich der ASSET-Zeile aus 42-10 und dem Feld digest der Release-API), mit `openssl dgst -sha512 -sign` über den Pfad des Schlüssels signiert, gegen den öffentlichen Schlüssel aus dem Zertifikat geprüft: genau eine Ausgabezeile, `Verified OK`. Die Positivkontrolle mit einem gepflanzten Byte meldet `Verification failure`. Die .sig liegt seit 12:22:20Z am Release; die von dort zurückgeladene Datei ist byteweise gleich und verifiziert erneut, damit ist der Weg geprüft, den auch der Store geht.
- Task 3: `store-submit.yml` zur Laufzeit gelesen (206 Zeilen, 12:24 UTC). Vier Eingaben, Token nur als Secret, direct mode nur für URLs des eigenen Kontos, Erfolg bei 200 oder 201. Keine Abweichung zu 0.10.0, also `gleich_wie_0.10.0=ja`. Zweite Vorlage an den Owner, Antwort "Ja", festgehalten als `FREIGABE submit antwort=workflow`.
- Task 4: Lauf 50053072160 gestartet, 22 Sekunden, `conclusion=success`. Die Logzeile lautet `direct release: HTTP 201`, also neu angelegt. Unabhängige Gegenprobe am Store statt nur im Lauf: die Store-Seite antwortet 200 und nennt 0.10.1 zwölfmal, und das erste Bild der Seite zeigt über den Proxy die Adresse der Datei `connections-0101.png`. Danach Scratchpad geleert und die Löschung belegt.

## Ergebnisse in Zahlen

| Größe | Wert | Beleg |
| --- | --- | --- |
| Asset | 82774 Bytes, sha256 7711c760...de3b | raw/42-11-store.txt:14 |
| Signatur | 512 Bytes, `Verified OK` | raw/42-11-store.txt:15 |
| Positivkontrolle | `Verification failure`, exit 1, kein "Verified OK" in der Ausgabe | raw/42-11-store.txt:16 |
| Assets am Release | 2 (Archiv und .sig, beide state=uploaded) | raw/42-11-store.txt:17 |
| Workflow-Lauf | 50053072160, success, 12:29:34Z bis 12:29:56Z | raw/42-11-store.txt:26 |
| Store-Antwort | HTTP 201 (neu angelegt) | raw/42-11-store.txt:27 |
| Store-Seite | 200, nennt 0.10.1 zwölfmal | raw/42-11-store.txt:30 |
| Scratchpad | 115 Dateien vorher, 87 danach, 0 Artefakte dieses Plans im ganzen Scratchpad | raw/42-11-store.txt:34 |

## Abweichungen vom Plan

Keine inhaltliche Abweichung, der Plan lief wie geschrieben. Drei Zusätze, alle nach Regel 2 (fehlende Prüfung ergänzt), keine davon ändert ein Ergebnis:

1. **[Regel 2] Gegenprobe mit der zurückgeladenen Signatur.** Der Plan verlangt die Prüfung der lokalen .sig. Zusätzlich wurde die Datei vom Release zurückgeladen und erneut geprüft, weil der Store genau diesen Weg geht. Ergebnis: byteweise gleich, erneut `Verified OK`. Zeile `SIG-GEGENPROBE`, raw/42-11-store.txt:18.
2. **[Regel 2] Unabhängiger Beleg am Store statt nur im Lauf-Log.** Zusätzlich zum HTTP-Code aus dem Workflow wurde die Store-Seite selbst gemessen (200, nennt 0.10.1 zwölfmal) und das erste Bild der Seite über die im Proxy-Pfad kodierte Adresse aufgelöst. Damit ist auch der Bildwechsel aus FREIGABE 42-09-hauptbild belegt und nicht nur angenommen. Zeilen `STORE-GEGENPROBE` und `STORE-HAUPTBILD`, raw/42-11-store.txt:30 und :31.
3. **[Regel 2] Selbsttreffer des Token-Suchmusters benannt.** Der Scan auf Tokenmuster meldete nach dem ersten Commit genau eine Zeile: die eigene Beschreibung der Positivkontrolle in raw/42-ablauf.txt:86. Statt den Scan stillschweigend enger zu fassen, steht der Selbsttreffer als solcher im Protokoll, dazu die Messung ohne diese Zeile (0) und mit dem engeren Muster (0). Zeile `SCAN 42-11 task4`, raw/42-11-store.txt:32.

## Geheimnisse

Der Inhalt von `mcp_connector.key` und `mcp_connector.crt` wurde nie gelesen, nie ausgegeben, nie kopiert; der Schlüssel ging ausschließlich als Pfad an openssl. Das Store-Token blieb im Secret-Store des fremden Repos und taucht in keiner Datei und in keiner Ausgabe auf. Die Base64-Signatur war nur Eingabe des Workflows und lag nur im Scratchpad; im Phasenordner und im ganzen Arbeitsverzeichnis kommen ihre ersten 24 Zeichen null mal vor. Asset, .sig, pub.pem, sig.b64, das Lauf-Protokoll und alle Kontrollkopien sind gelöscht, belegt durch Dateizählung und eine Suche über das ganze Scratchpad der Sitzung.

## Threat Model

| Threat ID | Disposition | Nachweis |
| --- | --- | --- |
| T-42-11-01 Tampering, signiertes Artefakt ungleich dem ausgelieferten | geschlossen | nur das heruntergeladene Asset signiert, Größe und sha256 gegen die ASSET-Zeile geprüft, `Verified OK`, Positivkontrolle lehnt eine veränderte Kopie ab (raw/42-11-store.txt:14 bis :16) |
| T-42-11-02 Information Disclosure, Schlüssel oder Token geleakt | geschlossen | Schlüssel nur als Pfad, Token nur als Secret, Scans mit Positivkontrollen ohne echten Fund, Scratchpad gelöscht (raw/42-11-store.txt:32 und :34) |
| T-42-11-03 Elevation of Privilege, Berechtigungssystem umgangen | geschlossen | der Start wurde nicht verweigert, es gab keinen Umweg und keine Ersatzlösung; der Lauf ist unter seiner Id nachvollziehbar (raw/42-11-store.txt:26) |

Keine neue Angriffsfläche über das Register hinaus: dieser Plan ändert keinen Produktcode, nur Protokolle.

## Offen für 42-12

- Vier .planning-Commits aus 42-10 und die zwei Commits dieses Plans liegen ungepusht über `origin/main`; ihr Push ist der Nachtrag in 42-12 nach eigener Owner-Freigabe `push-nachtrag`.
- Die Schritte `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` wurden nach 42-RULES B übersprungen; STATE, ROADMAP und REQUIREMENTS pflegt die Hauptsitzung.
- Der Katalog-Cache der Store-API wurde nicht eigens nachgemessen, weil die Store-Seite bereits eine Minute nach dem Submit 0.10.1 zeigte; eine spätere Nachprüfung in 42-12 schadet nicht.

## Self-Check: PASSED

- Dateien geprüft: raw/42-11-store.txt, raw/42-ablauf.txt, raw/42-freigaben.txt, 42-11-SUMMARY.md, alle vier gefunden; Positivkontrolle auf eine erfundene Datei meldet FEHLT.
- Commits geprüft: ac84d3a8 und 05b10b89 gefunden; Positivkontrolle auf einen erfundenen Hash meldet FEHLT.
- Außen geprüft: `gh release view v0.10.1` listet mcp_connector-0.10.1.tar.gz.sig genau einmal, der Lauf 50053072160 hat conclusion success.
- DIFFBEWEIS 42-11 fremd=0: `git diff --name-only cbbeaa88 HEAD` ergibt genau die drei Pfade aus files_modified; 42-11-SUMMARY.md kommt mit dem Abschluss-Commit dazu.

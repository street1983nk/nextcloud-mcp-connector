---
phase: 43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz
plan: 07
subsystem: Messrahmen der Phase 43, Erweiterung um Destination, Date, SCHALTER und die drei Wege Freigabe, Sperre, Kontingent
tags: [meas-01, messrahmen, destination, date, schalter, freigabe, files_lock, kontingent, unabhaengige-pruefung, laufreigabe]
status: complete
requires:
  - phase: 43-02
    provides: Messrahmen de03c728 (Ausgangsfassung, freigegeben über erster-appapi32-lauf und erste-messung-appapi-nc32)
  - phase: 43-05
    provides: Befunde 43-05-02 bis 43-05-05 (keine Freigabe auf nc35, keine Sperre, kein Kontingent, files_move fehlt in SCHALTER)
provides:
  - Messrahmen 2671e51e, unabhängig geprüft in drei Runden (review-1 bis review-3), Laufreigabe FREIGABE lauf-mit-fassung-2671e51e
  - Kopf Destination vom Rahmen gebaut (voll, pfad, fremder-host), nur Kennung und Basis der Instanz darin
  - Antwortkopf Date in _BEHALTEN, Abgleich mit dem Quelltext bei jedem aufruf
  - SCHALTER mit files_move und notes_update
  - Platzhalter des zweiten Kontos nur in shareWith einer Freigabe des ersten Kontos
  - Sperre über files_lock in aufruf gebunden, eingetragen und in jedem Ausgang und beim nächsten Start gelöst; transaktionale Sperre als ein begrenzter langsamer Upload
  - Standardkontingent über drei Befehlsformen ohne Kontokennung, strenges Lesen des Vorwerts, Zurücksetzen in jedem Ausgang und beim nächsten Start
  - kontrolle_wege als Positivkontrolle im Lauf mit fassung_sha256
affects: [43-25 (misst den Rest von 43-05 mit dieser Fassung und den Vorgaben), 43-22 (misst Files mit dieser Fassung und den Vorgaben), 43-23 (N23, N24, Klasse von N40, N43), Hauptsitzung (STATE, ROADMAP, REQUIREMENTS)]
tech-stack:
  added: []
  patterns:
    - "Eine Ausnahme der Geheimnisprüfung nur an einer Stelle, gebaut vom Rahmen, geprüft mit Schwärzung, Gesamtprüfung und Herkunft der Treffer"
    - "Jede Regel zweimal: in aufruf auf dem geschriebenen Pfad, vor dem Senden auf dem Pfad auf dem Draht"
    - "Zustandsdatei vor der Änderung an der Instanz, Rücknahme in jedem Ausgang und beim nächsten Start, belegt durch Nachlesen"
    - "Roter Lauf gegen die vorige Fassung, Mutation je neue Prüfung, voller Mutationslauf mit Abdeckung jedes Testfalls"
key-files:
  created:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-07-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-07-test-messrahmen.py.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-07-scan-vorschlag.txt
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/43-07-SUMMARY.md
  modified:
    - .planning/phases/43-notes-update-und-files-move-die-zwei-zugesagten-schreibwerkz/raw/43-ablauf.txt
key-decisions:
  - "Ausgangsfassung ist de03c728 (43-02) statt e3e7d4bd: nur sie kann nc32 unter AppAPI ohne ExApp-Container"
  - "Die transaktionale Sperre ist gebaut: ein langsamer PUT aus eigenem Inhalt, 64 Byte bis 1 MiB, 20 Schritte, höchstens 30 s, nie zwei zugleich; dass Nextcloud dabei sperrt, ist Hypothese bis 43-25 und 43-22"
  - "Destination, Freigabe, fester PROPFIND, Sperre und langsamer Upload nur auf dem direkten Weg; der Produktionsweg bleibt unverändert, das Programm im Container behält Date nicht (N36)"
  - "kontrolle_wege läuft nicht beim Bau jedes Rahmen, sondern wird vom Messprogramm gerufen; das verify von 43-25 und 43-22 verlangt die Zeile (N37)"
  - "Der Parameter für das Ziel heißt nach, weil aufruf den Namen ziel schon für die Adresse braucht"
requirements-completed: []
actuals:
  tokens: 174000  # chars/4 über die hinzugefügten Zeilen von Rahmen, Testdatei, Scan-Vorschlag und Ablauf (695867 Zeichen), ohne Mutationsdatei und Prüfberichte
  tasks: 3
  commits: 4
commits_rev_list_seit_start: 5
plan_head_before: 15a72d036a57aa116f45c696ba58a6b10949333b
plan_head_after: 7cb388c560a0ca557233644f9585aa153dae7329
duration: 24.12.2026 nachmittags bis 25.12.2026, davon drei volle Mutationsläufe je rund 33 Minuten je Fassung und drei Prüfrunden der unabhängigen Stelle
---

# Phase 43 Plan 07: Messrahmen 2671e51e mit Destination, Date, SCHALTER und drei engen Wegen, Zusammenfassung

Der Messrahmen kann jetzt alles senden und herstellen, was die offenen Messungen von 43-05 und des Files-Strangs brauchen: einen vom Rahmen gebauten Kopf Destination, den Antwortkopf Date, beide neuen Schalter, eine Freigabe zum zweiten Messkonto, eine Dateisperre über files_lock oder als langsamen Upload und ein vorübergehendes Standardkontingent. Jede Ausnahme ist so eng wie in D-43-07 beschlossen, in aufruf selbst und noch einmal vor dem Senden geprüft, durch Negativtest, Positivkontrolle und Mutation belegt, in drei Runden unabhängig geprüft und mit ihrer Prüfsumme freigegeben. Gemessen wurde in diesem Plan nichts.

## Fassungen und Prüfungen

| Fassung (sha256 über LF) | Testdatei | Prüfung | Urteil |
|---|---|---|---|
| 70e0b7ba | ee03ab6c | raw/43-07-review-1.txt | nein, nacharbeit N29, N30, N33 |
| 860e3d1c | 2726dbca | raw/43-07-review-2.txt | nein, nacharbeit N38 |
| **2671e51e40165b69a39dfbe99869f03baf9a96b5a0d8f118608d4968ad235912** | **1b9e15f22108ca86d0d96f04c54559d2ad46af58477486eb1b151147c9881625** | raw/43-07-review-3.txt (00a607af) | **ja**, zwei Auflagen |

- Laufreigabe: `FREIGABE lauf-mit-fassung-2671e51e antwort=ja datum=2026-12-25` in raw/43-freigaben.txt, von der Hauptsitzung eingetragen.
- Scan-Ausnahmen: sieben Zeilen der zwei Textkopien, vom Owner gelesen, `FREIGABE scan-ausnahmen-43-07`, Liste raw/43-scan-ausnahmen.txt (53b821b1).
- Mutationen: raw/43-07-mutationen.py.txt (e608236b), `FREIGABE mutationen-43-07-ins-repo`.

## Belege der letzten Fassung

| Beleg | Ergebnis |
|---|---|
| Lücke vor der Änderung | `LUECKE destination heute=abgelehnt grund=anfrage-kopf-traegt-env-wert kontrolle=gepflanzt` |
| Rote Läufe | Teil 1 86 von 86, Teil 2 111 von 125, Nacharbeit 1 52 von 56, Nacharbeit 2 30 von 31 (grün nur Bestands- und Positivkontrollen) |
| Testdatei | 883 bestanden, Exit 0 |
| Mutationen | 484, davon 34 t1, 69 t2, 37 t3, 20 t4; voller Lauf abweichungen=0, 883 von 883 Testfällen mindestens einmal rot |
| Gegenproben mit den Fällen der Prüfstelle | review-1: 8 rot, 17 haltende Grenzen grün; review-2: 12 rot, 48 grün; Fensterversuch N31 0 von 200 |
| Gates | unit 10398 bestanden, budget 28/36 und 19571/26975 unverändert, ruff, format, pyright, vulture, gesamt 10433 Fälle in 210 Dateien, alle Exit 0 |
| Diff | kein Produktcode, pyproject.toml und uv.lock unverändert |

## Vorgaben für 43-25 und 43-22

Stehen als Zeilen `VORGABE 43-25,43-22 ...` in raw/43-ablauf.txt:

1. Gemessen wird nur mit der Fassung 2671e51e.
2. Jedes Messprogramm ruft `kontrolle_wege` gleich nach dem Bau des Rahmen; das verify verlangt im Rohprotokoll jedes Laufs `KONTROLLE wege-43-07 fassung_sha256=2671e51e40165b69a39dfbe99869f03baf9a96b5a0d8f118608d4968ad235912 ... kontrolle=erkannt`.
3. Auflage 1: einmal mit Positivkontrolle messen, dass eine gesetzte Sperre (auch unter AppAPI) mit dem Weg von `raeume_auf` (App-Passwort) gelöst wird und danach gelesen nicht mehr steht; sonst Halt vor der Messung.
4. Auflage 2 (N44): Sperren nur aus einem Faden, nie zwei Sperren derselben Datei-ID für dasselbe Konto zugleich.
5. N42: transaktionale Sperre nur über `transaktionale_sperre`, kein `zur_pruefung` von Hand, keine privaten Felder schreiben.
6. N43: Anfragen nur über `aufruf` mit Rümpfen aus Wörterbüchern.
7. N45: die Zeile der Kontrolle belegt Funktionen; die Verdrahtung belegen Prüfsumme und review-3.
8. 43-25 misst vor dem ersten Setzen eines Kontingents die Antwort von occ auf einen fehlenden und einen gesetzten Schlüssel; 43-25 fährt den ersten scan über die Dateien von 43-07.

## Deviations from Plan

### Auto-fixed Issues

**1. [Regel 1 - Fehler] Drei Nacharbeitsrunden nach unabhängiger Prüfung**
- review-1 fand N29 (Sperre nur im Helfer), N30 (Pfad nicht wie auf dem Draht), N33 (Vorwert bei gescheitertem Lesen als nicht gesetzt), dazu N31, N32, N34; review-2 fand N38 (abgelehntes zweites Setzen trug eine stehende Sperre aus), dazu N39, N40, Rest N31, N41. Alle geschlossen oder benannt, je mit rotem Lauf, Test und Mutation; Commits 198686ca und 3e0b4673.

**2. [Regel 3 - Blocker] Parameter nach statt ziel**
- aufruf nutzt ziel schon für die Adresse der Anfrage; der neue Parameter heißt nach.

### Abweichungen vom Wortlaut des Plans

1. Ausgangsfassung de03c728 statt der letzten Zeile FREIGABE lauf-mit-fassung (e3e7d4bd), Begründung in `VERMERK 43-07 ausgangsfassung`.
2. Die Kontrollen von Teil 2 entstanden nach dem Bau; der rote Lauf lief gegen die neu gebaute Fassung aus Task 1 (`ABWEICHUNG 43-07-01`).
3. Bestehende Strukturkontrollen der Testdatei sind an die neue Fassung angepasst, keine gelockert (`ABWEICHUNG 43-07-02`).
4. Die Mutationsdatei kam erst nach Freigabe des Owners als Textkopie ins Repo (`ABWEICHUNG 43-07-03`, erledigt).
5. Das verify von Task 3 sucht `antwort=ja-m-n7-m-f`; die Owner-Zeile lautet `antwort=ja` mit zwei Auflagen. Die Zeile ist nicht geändert, raw/43-freigaben.txt schreibt dieser Plan nicht; der Befehl ist an genau diesem Teil rot, alle übrigen Teile grün.
6. Der Commit von Task 3 mit dem Text des Plans stammt von der Hauptsitzung (7cb388c5: review-3, Freigaben, Scan-Ausnahmen, Mutationen, files_modified); 43-07-PLAN.md hat dabei die Hauptsitzung geändert, nicht dieser Plan.
7. Zwei Versuche, Ablaufzeilen anzuhängen, hielt der automatische Prüfer an, weil Belegzeilen vor ihren Läufen standen; danach stehen alle Zeilen erst nach den echten Läufen.
8. `state.advance-plan`, `roadmap.update-plan-progress` und `requirements.mark-complete` nach 43-RULES B nicht ausgeführt; STATE, ROADMAP und REQUIREMENTS pflegt die Hauptsitzung. MEAS-01 bleibt bis 43-25, 43-22 und 43-12 offen.

## Offene Funde (keine Freigabehürde)

| Nummer | Stufe | Stand |
|---|---|---|
| N23, N24 | aus 43-01 | offen, 43-23; N40 und N43 gehören in diese Klasse |
| N35 | INFO | teilweise: fassung_sha256 in der Zeile; Umgehung über Namen im selben Prozess bleibt |
| N36 | INFO | Produktionsweg behält Date nicht |
| N37 | INFO | kontrolle_wege ruft das Messprogramm, Vorgabe 2 |
| N42 | NIEDRIG | zweites zur_pruefung, Vorgabe 5 |
| N43 | NIEDRIG | Ganzzahl über 4300 Ziffern an aufruf vorbei, Vorgabe 6 |
| N44 | NIEDRIG | Sperren nicht für Fäden, Auflage 2 |
| N45 | INFO | Kontrolle prüft Funktionen, Vorgabe 7 |

## Threat Model

| Threat | Gegenmaßnahme | Beleg |
|---|---|---|
| T-43-48 | Destination nur vom Rahmen, Schwärzung, Gesamt- und Herkunftsprüfung, nur direkter Weg | d1 bis d9, Mutationen t1-*, review-1 bis review-3 |
| T-43-58 | date im Quelltext von _BEHALTEN, Abgleich bei jedem aufruf | e1 bis e3, t1-liste-* |
| T-43-59 | Platzhalter nur in shareWith, Schwärzung in vier Schreibweisen, doppelte Schlüssel, Escapes | g1 bis g7, r34, q40, t2-*, t3-*, t4-* |
| T-43-60 | Sperre in aufruf gebunden, Zustandsdatei, Anmeldung, Lösen in jedem Ausgang und beim Start; Upload begrenzt | l1 bis l9, r29, q38, q39, u1 bis u6, r31, r32, q31 |
| T-43-61 | drei Formen ohne Kontokennung, enges Muster, strenges Lesen, Zurücksetzen mit Nachlesen | k1 bis k10, r33 |
| T-43-SC | kein Paket installiert | git diff --quiet 15a72d03 HEAD -- pyproject.toml uv.lock Exit 0 |

## Threat Flags

Keine neue Angriffsfläche im Produkt: kein Produktcode geändert. Im Messrahmen sind die neuen Wege die oben benannten.

## Known Stubs

Keine.

## Self-Check: PASSED

Die drei Textkopien, der Scan-Vorschlag und die drei Prüfberichte liegen vor und haben die genannten Prüfsummen; die Commits 879e170c, 198686ca, 3e0b4673 und 7cb388c5 sind Vorfahren von HEAD.

---
phase: 42-release-0-10-1
plan: 09
subsystem: Sicherheitsvertrag der Phase 42, Lauf von /gsd:secure-phase 42, Push des Release-Zweiges, Draft-PR und CI
tags: [rel-02, security, secure-phase, push, pull-request, ci, store-bild]
requires:
  - phase: 42-08 (beide Volltests abgenommen, FREIGABE volltest-nc35 und FREIGABE volltest)
  - phase: 40 und 41 (40-SECURITY.md und 41-SECURITY.md je threats_open 0, LOW-Befunde L-41-01 bis L-41-04)
provides:
  - 42-SECURITY.md mit threats_open 0, status verified, den vier LOW-Befunden der Phase 41 als CLOSED und der Uebersicht der Vertraege 40 und 41
  - Ergebnis von /gsd:secure-phase 42 (SECURED) samt nachgearbeiteten Befunden A-42-01 bis A-42-03 und B-42-09-01
  - Release-Zweig plan/release-0101 auf origin, Draft-PR 90, CI_SHA cdf7875e77abfca9a393eada641a1ea3aaf7ed1a fuer jeden spaeteren Plan
affects: [42-10 (Fast-Forward und Tag, je eigene Owner-Frage), 42-11 (Signatur und Store-Submit), 42-12 (Nachtrag des Vertrags), 42-13 (Antworten an die Melder)]
tech-stack:
  added: []
  patterns:
    - "Belegfuehrung: jedes Zitat woertlich mit Zeilennummer, grep -F findet es wieder"
    - "Gegenprobe je Befund in einem anderen Muster als die Umsetzung, je mit Positivkontrolle; ein stummes Pruefmuster gilt als Fehler des Musters, nicht als Entwarnung"
    - "PNG-Kaestenvergleich zweier Staende: Metadaten entfernt, Pixelstrom byteweise gleich"
key-files:
  created:
    - .planning/phases/42-release-0-10-1/42-SECURITY.md
    - .planning/phases/42-release-0-10-1/raw/42-09-sicherheit.txt
    - .planning/phases/42-release-0-10-1/raw/42-09-push.txt
  modified:
    - .planning/phases/42-release-0-10-1/raw/42-ablauf.txt
    - .planning/phases/42-release-0-10-1/raw/42-freigaben.txt
    - .planning/phases/42-release-0-10-1/raw/42-06-pr-text.md
key-decisions:
  - "Die vier Eintraege von 42-09 standen als offen bis zum Push und zaehlten nicht in threats_open (Muster 39-09); dazu die Auflage des Auditors, dass threats_open 0 allein keine Freigabe ist"
  - "Der rote Integrationsjob auf origin/main wurde als offener Punkt gefuehrt statt wegdiskutiert; der Beleg kam aus der CI des Release-Zweiges"
  - "B-42-09-02 (der Store-Pin deckt die Bilder nicht ab) wird nach Owner-Entscheid erst in 0.10.2 geschlossen"
requirements-completed: [REL-02]
duration: ca. 5 h ueber vier Checkpoints (Vertrag, secure-phase, Owner-Frage, Push und CI)
completed: 2026-12-17
---

# Phase 42 Plan 09: Sicherheitsvertrag, secure-phase, Release-Zweig auf origin mit acht gruenen CI-Jobs

**42-SECURITY.md traegt threats_open 0 und status verified, die vier LOW-Befunde der Phase 41 sind in 0.10.1 wirklich behoben und je in drei Mustern belegt, und der Release-Stand cdf7875e liegt als plan/release-0101 mit Draft-PR 90 auf origin, acht von acht CI-Jobs gruen im ersten Versuch; main selbst steht unveraendert auf 2d3f5564.**

## Ablauf

- Eingangs-Gate: branch=0 ancestor=0 sauber=0 vertrag40=0 vertrag41=0 kontrolle=1; Start main=cc5a7e16, origin/main=2d3f5564, 61 ungepusht.
- Task 1: Vertrag aus den Registern 42-01 bis 42-09 (32 Eintraege, 27 mitigate belegt, 1 accept mit AR-41-03, 4 offen bis zum Push), Uebersicht der Vertraege 40 und 41 mit dem je Datei belegten Code-Delta, Abschnitt "LOW findings of phase 41".
- Eigene Pruefung der vier LOW-Befunde in je einem anderen Muster als die Umsetzung (raw/42-09-audit_low.py.txt): L-41-02 mit socket.inet_aton als Orakel (18 von 18 Schreibweisen verworfen), L-41-03 als Sweep ueber U+0080 bis U+10FFF (genau ein faltendes Zeichen, verworfen), L-41-04 mit Wanduhr und Zaehler samt der alten Schleife als Positivkontrolle (Faktor 2355), L-41-01 lexikalisch statt ueber den Syntaxbaum (0 Treffer, Kontrolle 4/4).
- Task 2: /gsd:secure-phase 42 durch die Hauptsitzung, Ergebnis SECURED, threats_open=0, ASVS 2. Der Auditor bestaetigte alle vier LOW-Befunde in einem dritten Muster und erhob vier eigene Befunde (A-42-01 bis A-42-03 an der Belegfuehrung, B-42-09-01 am neuen Store-Hauptbild); alle vier nachgearbeitet und geschlossen.
- Task 3: Voraussetzungen geprueft (beide Volltests option-a und abgenommen, secure-phase threats_open=0), Vorschau der Pflichtpruefung, Vorlage an den Owner. Antwort "push", dazu "Vorher abhaken" zu den drei erledigten Kaestchen im PR-Entwurf.
- Task 4: PRUEFUNG unmittelbar vor dem Push (69 Commits, autor_committer_fremd=0, trailer=0, closes_woerter=0, claude_zeilen=0, Positivkontrolle der Schliesswortsuche meldet 1), Push von main als plan/release-0101, Draft-PR 90, zwei CI-Laeufe nacheinander beobachtet, acht Jobs gruen auf CI_SHA cdf7875e77abfca9a393eada641a1ea3aaf7ed1a.

## Task-Commits

1. Task 1 Vertrag: `5dec18cf` docs(42-09): security contract before the push
2. Task 2 Ergebnis der secure-phase und Nacharbeiten: `7dacc39f` docs(42-09): result of secure-phase 42
3. Task 3 Voraussetzungen und Vorschau: `bc8320a2` docs(42-09): preconditions and preview before the push question
4. Task 3 Owner-Antwort: `15d625f4` docs(42-09): owner answer on the push
5. Task 3 Textaenderung am PR-Entwurf: `cdf7875e` docs(42-09): tick the three finished boxes in the pull request draft
6. Abschluss nach CI_SHA (dieser Commit, nur .planning): docs(42-09): release branch pushed, draft pr and ci green

Dazu zwei Commits der Hauptsitzung mitten im Plan: `8fc5a840` (neues Store-Hauptbild) und `d1ddf245` (0.10.2-Notiz in STATE.md), sowie `0b160e9a` (Metadaten aus dem Bild entfernt, vom Auditor).

## Ergebnis der CI

| Job | Ergebnis | Lauf |
|-----|----------|------|
| unit, image, exapp, canary-nc35, integration | je success | 50016502659 |
| codeql, reuse, pip-audit | je success | 50016502594 |

Beide Laeufe auf demselben Kopf cdf7875e, beide beim ersten Versuch gruen, keine Wiederholung und damit keine Zeile FREIGABE rerun. Live-Marker aus dem Job integration: 68 passed / 278 skipped / 0 failed in "Integration tests against Nextcloud", 9 passed im Forms-Livebeleg, 10 passed im Profile-Fields-Livebeleg, Client-Matrix mit {"status":"ok","version":"0.10.1"}.

## Der rote Integrationsjob auf origin/main ist erklaert und erledigt

Die Annahme der Hauptsitzung, die ETag-Minderung aus Phase 41 liege in den ungepushten Commits, traf nicht zu: `_changed_this_second` liegt bereits auf origin/main (dreimal, wie auf main). Rot wurde die CI genau deshalb. Ungepusht war die Anpassung der beiden Integrationstests an die Sperre (Commit a70ca9a3, zwei `await asyncio.sleep(1.1)` mit der Begruendung "plan 41-03", tests/integration/test_files_roundtrip.py:305 und :421, vor der Pruefung `match="not a Word"` auf :441). Der Vertrag fuehrte das als offenen Punkt mit gelesener Ursache und ohne Beleg; der Lauf auf dem Release-Zweig hat ihn belegt. Testrueckstand des veroeffentlichten Standes, keine fehlende Minderung.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1] Eigenes Pruefmuster fuer L-41-01 zweimal falsch, nicht das Erzeugnis**
- **Found during:** Task 1
- **Issue:** Der erste Lauf meldete vier Treffer bei stummer Positivkontrolle (Docstrings in oauth/*.py), der zweite drei Kommentarzeilen.
- **Fix:** Muster repariert (Satzanfang nach Anfuehrungszeichen oder Satzzeichen, Docstring-Bloecke und Kommentare lexikalisch ausgenommen), bis die Kontrolle 4 von 4 gepflanzten Saetzen meldet. Beide Zwischenstaende stehen im Protokoll, nicht nur das Endergebnis.

**2. [Rule 1] Zaehlung "dav 8" war ein zu grobes Muster (Auditbefund A-42-02)**
- **Issue:** Das Auditprogramm zaehlte "Ask the user" plus "The user "; die zwei zusaetzlichen Treffer in dav.py:382 und :386 sind Docstring-Prosa ueber das user-Segment der DAV-URL.
- **Fix:** Zeile auf "dav 6+2" aufgeschluesselt, BERICHTIGUNG-Zeile mit dem Grund; massgeblich bleiben die sechs Hinweise aus raw/42-02-hinweise.txt:95.

**3. [Rule 1] Drei Zitate sinngemaess statt woertlich, zwei Fundstellen um eine Zeile versetzt (A-42-01, A-42-03)**
- **Fix:** Zitate woertlich mit Zeilennummer nachgezogen (grep -F findet jedes wieder), vier Fundstellen berichtigt (hardening.md:121-125 und :112-125, threat-model.md:380-387).

### Weitere Abweichungen

1. **Zwei zusaetzliche Commits, die der Plan nicht nennt:** `bc8320a2` (Voraussetzungen und Vorschau vor der Owner-Frage, damit die PRUEFUNG-Vorschau nicht nur in der Shell lief) und `cdf7875e` (Textaenderung am PR-Entwurf nach FREIGABE 42-09-pr-kaestchen, auf Wunsch der Hauptsitzung als eigener Commit mit Messzeile).
2. **Fuenf Pflicht-Textkopien ueber files_modified hinaus:** raw/42-09-audit_low.py.txt, -tocrlf.py.txt, -png_check.py.txt, -patch_sicherheit.py.txt, -patch_prtext.py.txt (42-RULES B).
3. **Zwei Fremdcommits mitten im Plan:** 8fc5a840 und d1ddf245 der Hauptsitzung sowie 0b160e9a des Auditors. Der Bildwechsel brachte den unregistrierten Flag B-42-09-01 hervor; die fehlende Owner-Zeile ist als FREIGABE 42-09-hauptbild nachgetragen.
4. **Bearbeitung von .planning-Dateien nur ueber Byte-Skripte** mit zugesicherter Trefferzahl, nie per sed (42-RULES F).
5. **Verfahrensfehler, selbst gemeldet:** einmal wurde versehentlich `python - <<'PY'` mit leerem Programm abgesetzt (Platzhalter in einem Shell-Aufruf). Kein Programmlauf, keine Wirkung auf Dateien oder Messungen, aber `python -` ist verboten (42-RULES B, Hausregel 14.11.).

## Offene Punkte

- B-42-09-02 (der Store-Pin deckt die `<screenshot>`-Eintraege nicht ab, tests/unit/test_store_texts_frozen.py:49-53) bleibt nach Owner-Entscheid bis 0.10.2 offen. Vorschlag: screenshot-Eintraege in den Pin aufnehmen und zusaetzlich ein Test, der jede PNG unter docs/screenshots auf ausschliesslich IHDR, IDAT und IEND prueft.
- Der 200-Beleg je `<screenshot>` nach docs/store-submission.md:446 gilt auch fuer connections-0101.png und ist erst nach dem Push moeglich; eingeplant fuer 42-10 vor dem Tag.
- STATE.md, ROADMAP.md und REQUIREMENTS.md nicht angefasst (Hauptsitzung, 42-RULES B).
- Kein Merge, kein Fast-Forward, kein Tag, keine Signatur, keine Store-Einreichung, keine Antwort an einen Melder in diesem Plan.

## Known Stubs

Keine.

## Threat Flags

Keine neue Flaeche ueber die im Vertrag benannten hinaus (B-42-09-01 geschlossen, B-42-09-02 offen bis 0.10.2).

## Self-Check: PASSED

Dateien vorhanden: 42-SECURITY.md, 42-09-SUMMARY.md, raw/42-09-sicherheit.txt, raw/42-09-push.txt und die fuenf Pflicht-Textkopien (audit_low, tocrlf, png_check, patch_sicherheit, patch_prtext, dazu insert_block).

Commits im Log: 5dec18cf, 7dacc39f, bc8320a2, 15d625f4, cdf7875e, 3036cd17 (dieser).

Zweig und PR gegengeprueft: origin/plan/release-0101 = cdf7875e77abfca9a393eada641a1ea3aaf7ed1a, origin/main unveraendert auf 2d3f5564, PR 90 draft=ja base=main head=plan/release-0101. CI_SHA gleich dem Zweigkopf, acht von acht Jobs success.

Hinweis zum lokalen Zustand: durch `git push -u` (laut interfaces-Block des Plans) verfolgt der lokale Zweig main jetzt origin/plan/release-0101. Die Gates vergleichen ausdruecklich gegen origin/main; 42-10 setzt die Verfolgung nach dem Fast-Forward zurueck.

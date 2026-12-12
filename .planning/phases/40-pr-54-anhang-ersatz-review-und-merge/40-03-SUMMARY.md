---
phase: 40-pr-54-anhang-ersatz-review-und-merge
plan: 03
subsystem: review
status: blocked
completed: 2026-12-12
tasks: 2
requirements: [FUPD-02]
key-files:
  created:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-03-gegenpruefung.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-03-make_evil.py.txt
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-03-probe_update.py.txt
  modified:
    - .planning/phases/40-pr-54-anhang-ersatz-review-und-merge/raw/40-ablauf.txt
decisions:
  - "Gegenpruefung angehalten: t_lokale_groesse (nur lokaler Kopf usize+1) angenommen, PUT=1; Merge ausgeschlossen bis Nachbesserung"
  - "Speicherspitze der Hauptteil-Inflation ca. 2 x 64 MiB (135504 KiB), ueber der Planschwelle 65536 KiB"
  - "Owner-Entscheid 2026-12-12: Befund 1 (lokaler ZIP-Kopf, mit R-08 Vorsatzdaten) und Befund 2 (Speicherspitze) gehen als Nachbesserung an den Beitragenden; Entwurf raw/40-03-befund-entwurf-en.md; 40-03 laeuft auf dem neuen Kopf erneut"
---

# Phase 40 Plan 03: Unabhaengige Gegenpruefung der Typpruefung, angehalten Summary

Eigene 73 Dateien gingen ueber den ganzen Weg von update_attachment. 46 von 47 Angriffsdateien wurden mit belegtem Grund ohne PUT abgelehnt, 21 von 21 Kontrollen angenommen und byte-gleich geschrieben, die 9 Zusatzfaelle sind gruen. Angehalten wegen einer Datei, deren lokaler ZIP-Kopf vom zentralen Verzeichnis abweicht: sie wird angenommen und geschrieben (CVE-2025-31672-Klasse auf Kopf-Ebene). Dazu eine Speicherspitze von rund 132 MiB bei der Hauptteil-Inflation.

## Befunde

1. BLOCKIEREND: zipfile.ZipFile.open vergleicht im lokalen Kopf nur den Namen; _part_size_mismatch liest Groessen/CRC nur aus dem zentralen Verzeichnis; der Kommentar attachment_type.py:567 ("zipfile checks the local header against the central one") stimmt nicht. t_lokale_groesse (usize im lokalen Kopf +1, sonst byte-gleich zur Positivkontrolle) wird angenommen, put=1. Gleiche Ursache: beob_b_zip64_nur_mitglied (ZIP64-Extra nur lokal), beob_r08_vorsatz_lokaler_eintrag (Eintrag nur lokal vor dem Archiv). Die PR-Tests haben keinen Fall fuer abweichende lokale Koepfe.
2. Speicherspitze: decompress mit max_length 64 MiB + 1 in einem Aufruf (attachment_type.py:591); peak_kib=135504 (Bombe) bzw. 131415 (Grenzkontrolle); Semaphore begrenzt auf eine Pruefung je Prozess.

## Messzahlen

- 73 Erwartungen (SHA-256 + Groesse vor dem Lauf, Commit 84541aa7), 73 EVIL-Zeilen; Ablehnungen 46/47 mit grund_gefunden=ja, put=0, nc_schreibend=0; Annahmen 21/21 mit put_bytes_gleich=ja; harnessfehler=0, Catch-all 0, fremde Hosts 0; Zusatzfaelle 9/9.
- Lesebefund 3 bestaetigt (Klasse s, 4 Dateien, beide Reihenfolgen, Zeile 422); Lesebefund 4 bestaetigt (64 MiB minus 4096 angenommen, +1 und 2-GiB-Bombe abgelehnt, gelogene Groesse ueber reale Inflation abgelehnt).
- Mutationsgeschwister i, j, s(4), t(3), u, v: alle abgelehnt ausser t_lokale_groesse.
- R-05: 384 MiB leere Stored-Bloecke kosten 542 ms Pruefzeit (1451 ms ganzer Weg), kein-handlungsbedarf bestaetigt. R-08: Vorsatzdaten hinter PK-Signatur angenommen (mit Befund 1 einzuordnen), %PDF-Polyglot abgelehnt (Zeile 267).
- PR-Tests am Kopf: 267 passed, Exit 0. Abschluss: GEGENPRUEFUNG abweichungen=1 grenzen=2 beobachtungen=5 extra_ok=9/9 max_peak_kib=135504.

## Abweichungen

1 bis 8 wie im Executor-Bericht (zusaetzliche Klassendateien; R-05/R-08 als Beobachtungszeilen; peak_pruef_kib-Beobachter ohne Verhaltensaenderung; GRENZE-Zeile aus zwei Literalen wegen Plan-Grep; GRUND-Bindung ueber Rueckgabe bzw. raise-Zeile, Klasse s ueber Meldung mit HINWEIS; ein beendeter python-- -Fehlaufruf ohne Wirkung; Diff-Beweis ohne STATE.md (22abb931); p40/evil fuer die Nachpruefung behalten).

## Self-Check: PASSED

Commits: 84541aa7 (Erwartungstabelle + Generator), ff69edf3 (Gegenpruefung, angehalten). Verify Task 1 gruen; Task 2 rot genau in den Befund-Klauseln.

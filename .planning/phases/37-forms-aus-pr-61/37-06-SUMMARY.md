# 37-06: PR-Gate, gegenstandslos geworden

**Dieser Plan ist nie als Plan gelaufen, und das ist sein richtiges Ende.** Er war ein Tor:
er sollte pruefen, ob der Pull Request von Excauboi bis zum Stichtag des Owners eintrifft,
und bei Fehlen die Phase anhalten. Der Pull Request #65 war am **02.12.2026 gemergt**, also
lange vor dem Lauf dieser Sitzung. Ein Tor, das auf etwas wartet, was schon da ist, hat
nichts zu tun.

Diese Datei existiert, weil das Eingangstor von Phase 39 je Plan eine SUMMARY verlangt und
Dateien prueft, nicht Absichten. Sie behauptet keinen Lauf: **es gab keinen.**

## Was an die Stelle trat

Die Pruefungen, die 37-06 am PR-Kopf fahren sollte (Gates wie eingereicht, Budget, Abgleich
mit dem echten PR), sind an dem gemergten Stand gefahren worden, dort wo sie hingehoeren:

- Gates und Budget am ausgelieferten Stand: 37-10 (siehe `37-10-SUMMARY.md`), 25899 von
  26000 Bytes, Exit 0.
- Statische Pruefung des Codes: 37-07 als Differenzrunde gegen `main` 01186995.
- Live-Vergleich: 37-08, in zwei Runden (`option-b` im Prozess, `option-a` ueber die
  installierte ExApp-Kette).

## Beleg

`37-12-SUMMARY.md`, Abschnitt "Was gegenstandslos ist", und `raw/37-12-nachzug.txt`.
Das Vortor dieses Plans verlangte eine Zeile `PR-GATE status=offen` aus
`raw/37-06-pr-gate.txt`; diese Datei existiert nicht und wird es nicht, weil der Lauf nicht
stattfand. Das ist in `37-07-SUMMARY.md` schon benannt.

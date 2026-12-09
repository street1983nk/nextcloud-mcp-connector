---
phase: 37-forms-aus-pr-61
plan: 01
status: complete
date: 2026-12-07
commits: [4a12cbe7, eac11e03]
base: 01186995
---

# 37-01: Arbeitsort und Owner-Entscheide

## Was entstanden ist

- Worktree `C:/Users/Student/nextcloud-mcp-connector-worktrees/forms-37` auf Branch
  `plan/forms-37`, abgezweigt von `main`. `uv sync --frozen` gelaufen, `uv.lock` unverändert
  (`git diff --quiet -- uv.lock`, Exit 0).
- `raw/37-freigaben.txt` mit fünf ENTSCHEID-Zeilen, einer Umfangs-Entscheidung und den zwei
  Messfreigaben.
- `raw/37-01-owner-fragen.md`: nur das, was wirklich offen war, je mit Empfehlung und
  Begründung.
- Teil-A-Diffbeweis: `git diff --stat 01186995 -- src/ docs/ README* CHANGELOG* appinfo/`
  ist leer. Kein Produktcode angefasst.
- Umlaut-Audit beider Dateien: `fehler=0`. Em-Dash-Probe: kein Treffer.

## Abweichung vom Plan, benannt und nicht improvisiert

Der Plan nennt als Basis den Commit "docs(37): create phase plan" (`ff362feb`) und verlangt
die Positivkontrolle `git merge-base --is-ancestor`. Die scheitert: `ff362feb` ist **kein**
Vorfahr von `main`, weil sein Branch gesquasht gemergt wurde; die Planungsdateien kamen über
`20a4b356` auf `main`. Ersatzbasis ist deshalb der aktuelle `main` `01186995`. Das ist
strenger als geplant, nicht schwächer: der Worktree ist daraus angelegt, der Diffbeweis
startet leer, und "Teil A hat nichts am Produktcode angefasst" ist damit genau die Aussage.

## Was der Plan vorsah und was stattdessen galt

37-01 Task 2 sollte Q-37-01, Q-37-03 und Q-37-04 stellen. Die Antworten lagen vor, vom
27.11.2026 in `.planning/OWNER-ENTSCHEIDE-v1.9.md` (Commit b81e9f04), und Q-37-04 ist am
30.11. im Pull Request #65 um `name` an der Frage erweitert worden. Sie sind mit Quelle und
Datum in die Freigabendatei übernommen, nicht erneut gefragt (Hausregel: vor Rückfragen den
ganzen Verlauf lesen). Q-37-02, der Stichtag 11.12. für den PR, ist gegenstandslos: der PR
kam am 30.11., ist gemergt, und der Sicherheitsvertrag dazu liegt seit dem 07.12. auf `main`
(Squash `01186995`).

Damit ist auch Teil B der Phase (37-06 bis 37-12) gegenstandslos, ohne ausgeführt worden zu
sein: geprüft wurde der gemergte Code im Audit vom 06.12. und im Nachzug
`.planning/quick/261206-f37-forms-audit-nachzug/`.

## Owner-Entscheide dieses Plans (07.12.2026)

- **Umfang Teil A: auf den Kern gekürzt.** Gemessen wird je Rolle die Ergebnisseite der
  Forms-Oberfläche gegen die API-Antwort, auf NC 34 und NC 35. Routen, Seiten, Anlegekette,
  Drosselung und Suchanbieter werden nicht erneut durchmessen, die stehen aus der Recherche
  und aus den Livefällen der CI (Lauf 47734969763, je `9 passed` auf 34 und 35.0.1).
  Begründung des Zuschnitts: die Livefälle vergleichen unsere API-Antwort gegen unsere
  eigene Erwartung. Ein Rechtefehler, der in beiden Richtungen gleich falsch ist, fällt
  dabei nicht auf. Der Vergleich gegen die Oberfläche ist der Teil, der fehlt, und genau der
  Kern von T-37-F-04.
- **Messfreigaben für NC 34 und NC 35 erteilt**, Forms bleibt nach der Messung installiert.

## Übergabe an 37-02

Das Messprogramm `scripts/forms_measure.py` wird gegen den gekürzten Umfang geschrieben:
Rollenmatrix, API-Antwort und Oberflächen-Ablesung, ohne die Routen- und Anlegeketten-Messung.
Docker wird erst in 37-03 gebraucht und läuft derzeit nicht.

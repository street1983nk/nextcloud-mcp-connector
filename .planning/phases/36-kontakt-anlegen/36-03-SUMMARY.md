---
phase: 36-kontakt-anlegen
plan: 03
subsystem: contacts
tags: [carddav, vcard, tdd, discovery, sicherheit]
requires: [36-02]
provides:
  - carddav.build_vcard
  - carddav.has_forbidden_char
  - carddav.WriteTarget
  - carddav.build_write_discovery_body
  - carddav.parse_write_targets
  - carddav.discover_write_targets
affects: [36-04, 36-05]
tech-stack:
  added: []
  patterns: [eigener Gegenparser im Test statt vobject (R9), SHA-256-Pin der Leserümpfe, eigener PROPFIND-Rumpf für den Schreibpfad]
key-files:
  created:
    - tests/unit/test_carddav_vcard_builder.py
    - tests/unit/test_carddav_write_discovery.py
  modified:
    - src/mcp_connector/nextcloud/clients/carddav.py
    - vulture_whitelist.py
decisions:
  - "vCard 4.0 wie geplant: 36-02 hat bei VERSION, UID und einem FN keine Reparatur gemessen (A4), das Rücklesen mit Accept 4.0 liefert 4.0"
  - "CR und LF werden im Bauer abgelehnt (erste Sperre); die Maskierung durch vobject ist als zweite Sperre eigens getestet, mit ausgeschalteter Prüffunktion"
  - "own verlangt zusätzlich, dass die URI keinen Freigabe-Marker _shared_by_ trägt (strengere Lesart, T-36-03-03)"
  - "Generierte Bücher bleiben in der Liste von discover_write_targets, markiert; der Fehler _NO_ADDRESSBOOK kommt nur bei einer Liste ganz ohne Adressbuch"
metrics:
  duration: "ca. 45 min"
  completed: 2026-11-27
---

# Phase 36 Plan 03: vCard-Bauer und Schreibziel-Discovery Summary

Der CardDAV-Client baut jetzt mit vobject eine vCard 4.0, die keine Eingabe aufbrechen kann (Steuer- und Zeilentrenner werden abgelehnt, ein eigener Zeilenparser im Test prüft das unabhängig), und liest je Adressbuch eigen, beschreibbar, selbst geteilt und generiert nach den Messwerten aus 36-02. Kein Schreiber, kein Werkzeug, kein Netzaufruf außer dem neuen PROPFIND.

## Commits

| Schritt | Commit | Inhalt |
|---------|--------|--------|
| RED | 6e8204c2 | `test(36-03): vcard builder and write discovery`, beide Testdateien |
| GREEN | 130b161e | `feat(36-03): build a vcard safely and discover writable address books`, carddav.py und vulture_whitelist.py |

RED war rot: 162 Fälle fehlgeschlagen, 15 grün. Die 15 grünen sind die 12 Positivkontrollen des Gegenparsers (sie prüfen den Parser, nicht den Bauer) und die 3 Pin-Tests der unveränderten Leserümpfe. Ein REFACTOR-Schritt war nicht nötig.

## Signaturen

```python
def has_forbidden_char(value: str) -> bool
def build_vcard(*, uid: str, full_name: str, emails: Sequence[str], phones: Sequence[str],
                organization: str | None, prodid: str) -> bytes

@dataclass(frozen=True, slots=True)
class WriteTarget:
    uri: str; display_name: str; own: bool; writable: bool; shared_out: bool; generated: bool

def build_write_discovery_body() -> bytes
def parse_write_targets(body: str | bytes, *, home_path: str, own_account: str) -> list[WriteTarget]
async def discover_write_targets(client: httpx.AsyncClient, creds: Credentials) -> list[WriteTarget]
```

Neue Modulkonstanten: `VCARD_VERSION = "4.0"`, `WRITE_PRIVILEGES = frozenset({"bind", "write", "all"})`, `_NOT_READ_ONLY = ("", "0", "false")`. `build_vcard` wirft `ValueError` mit "An empty value is not allowed in <feld>." oder "A control or line separator character is not allowed in <feld>."; beide Sätze ohne Zusicherungswörter. `discover_write_targets` nutzt `creds.account` (Konto-Id, Lehre aus Issue 60) für URL und Eigentümervergleich; der Test prüft, dass der Login-Name nicht in der URL steht und ein `owner-principal` des Login-Namens nicht als eigen gilt.

## Byte-Pin der Leserümpfe (Stand B 133ef319)

Berechnet vor der ersten Änderung im Worktree mit einem Scratchpad-Programm (`uv run --no-sync python`):

- `build_discovery_body()`: `7b22f3b14ed806b07eb7ab46dca8febbd3c0434b823edbc52b8f429e9cc009fc`
- `build_addressbook_query("meier", 25)`: `33d2c89cb6b21049269343b6cce1fa5e0bcecb7d197b32eb06c5e4cb8cd1bc73`

Beide stehen als Konstanten mit Kommentar "taken at 133ef319 (stand B ...)" in `tests/unit/test_carddav_write_discovery.py` und sind nach GREEN weiter grün.

## Regeln von WriteTarget und ihre Messzeilen aus 36-02

| Regel | Messzeile (raw/36-02-messung-nc34.txt, gleich in -nc35.txt apppw) |
|-------|------------------------------------------------------------------|
| `own`: `oc:owner-principal` fehlt oder nennt das eigene Konto, und die URI trägt kein `_shared_by_` | Z. 40 `fall=buch-eigen ... eigentuemer=fehlt`; Z. 50 und 51 `buch-geteilt-* ... uri=..._shared_by_<eigentuemer-fremd> ... eigentuemer=fremd`; Z. 41 `buch-system ... eigentuemer=fremd` |
| `writable`: eines von `bind`, `write`, `all` und `oc:read-only` fehlt, leer, `0` oder `false` | Z. 40 `read_only=fehlt privilegien=bind,...,write,...`; Z. 51 `buch-geteilt-schreibend read_only=leer privilegien=bind,...,write,...`; Z. 50 `buch-geteilt-lesend read_only=1 privilegien=read,read-acl,read-current-user-privilege-set,write-properties`; Z. 42 `buch-interaktion read_only=1 privilegien=...,unbind` |
| `shared_out`: `oc:invite` hat mindestens einen `oc:user` | Z. 49 `fall=buch-selbst-geteilt ... invite=1`, Z. 40 `invite=0` |
| `generated`: Präfix aus `GENERATED_PREFIXES` | Z. 41 `uri=z-server-generated--system buchart=generiert`, Z. 42 `uri=z-app-generated--contactsinteraction--recent buchart=generiert` |

NC35: `raw/36-02-messung-nc35.txt` Z. 27 bis 29 und 33 bis 35 mit denselben Werten. Jede dieser Bucharten ist ein Fixture-Fall in `test_carddav_write_discovery.py` (Platzhalter-Ids statt der Zufallskonten). Gegen die Messung zusätzlich geprüft: `read-only` mit `true`, `1`, `TRUE`, `yes` schlägt die Rechte; jedes der drei Schreibrechte allein reicht, `write-properties`, `unbind`, `read`, `write-acl` allein reichen nicht.

## Gates (36-RULES.md Abschnitt 3, vor dem GREEN-Commit)

- pytest unit und contract (`-p no:xdist`): 8652 passed, 35 skipped, Exit 0 (318,7 s)
- `check_tool_budget.py`: Exit 0; Standard 18611 Bytes mit 27 Werkzeugen, alle Schalter 22938 Bytes mit 32 Werkzeugen, Budget 26000 (unverändert gegenüber der Referenz, noch kein neues Werkzeug)
- `ruff check .`: All checks passed
- `ruff format --check .`: 424 files already formatted
- pyright (latest): 0 errors, 0 warnings, 0 informations
- vulture `src scripts vulture_whitelist.py`: Exit 0
- Einzellauf der drei CardDAV-Testdateien nach GREEN: 204 passed

Diff-Beweis gegen B 133ef319: `git diff --stat "$B" -- src/` zeigt nur `nextcloud/clients/carddav.py` (Filter leer). `uv.lock` und `pyproject.toml` unverändert. Strich-Prüfung mit Positivkontrolle: 0 Treffer in allen vier Dateien. Grep-Halter T-01-57 (`test_the_module_has_no_write_path_at_all`) grün: kein `PUT`, `DELETE`, `MOVE`, `PROPPATCH`, `.put(`, `.delete(`, `.patch(` in carddav.py, auch nicht in den neuen Docstrings. Der Modul-Docstring ist unverändert (Umschreiben in 36-04).

## Deviations from Plan

**1. [Rule 1 - Widerspruch im Plan] Injektionsfall mit Zeilenumbruch**
- Gefunden in: Task 1
- Problem: Der Plan verlangt, dass `has_forbidden_char` jedes Zeichen unter U+0020 meldet und `build_vcard` dann mit `ValueError` abbricht, beschreibt aber den Injektionsfall (`FN "Eve\r\nEND:VCARD..."`) so, als käme eine Karte zurück. Beides zugleich geht nicht.
- Lösung: Die strengere Regel gilt (36-RULES.md Abschnitt 10, "ablehnen, nie still entfernen"). Der Injektionsfall ist je Feld ein Ablehnungsfall (`test_a_line_break_in_any_field_is_refused`). Die Maskierung durch vobject als zweite Sperre ist trotzdem belegt: `test_the_library_escapes_a_line_break_when_the_first_lock_is_gone` schaltet `has_forbidden_char` per monkeypatch ab und prüft mit dem eigenen Parser genau eine BEGIN- und END-Zeile, genau FN und EMAIL einmal, `\n` maskiert im Wert.
- Dateien: tests/unit/test_carddav_vcard_builder.py

**2. [Rule 2 - strengere Lesart] `own` auch über den Freigabe-Marker**
- Der Plan macht `own` nur am `oc:owner-principal` fest. Zusätzlich gilt eine URI mit `_shared_by_` nie als eigen (wie `tasks.parse_task_home`, wo beide Zeichen ein geteiltes Element markieren). Gemessen trägt jedes geteilte Buch beides, die Regel ändert also kein gemessenes Ergebnis; sie schließt nur den Fall aus, dass ein Server den Eigentümer weglässt. Test `test_the_share_marker_in_the_uri_is_never_own`.

**3. [Rule 3 - Werkzeug] Unicode-Zeilentrenner im Testquelltext**
- Das Schreibwerkzeug hat die Escapes für U+2028 und U+2029 im ersten Entwurf in echte Zeichen verwandelt (ruff RUF001); ein Reparaturskript hat die Datei dabei einmal geleert. Die Datei wurde vor dem RED-Commit neu geschrieben; alle verbotenen Zeichen stehen jetzt als `chr(0x...)`, damit kein Werkzeug sie wieder umwandelt. Kein Einfluss auf Commits.

**4. Generierte Bücher in der Liste**
- `discover_write_targets` gibt generierte Bücher markiert zurück und wirft `_NO_ADDRESSBOOK` nur bei einer Liste ganz ohne Adressbuch. Ein frisches Konto (36-02: nur System- und Interaktions-Buch) bekommt also eine Liste mit zwei `generated=True`-Einträgen; die Meldung "kein eigenes beschreibbares Adressbuch" mit Ausweg ist Sache der Zielwahl in 36-05 (Folgerung a der Auswertung).

## Threat-Abdeckung

| Threat | Umsetzung |
|--------|-----------|
| T-36-03-01 | vobject maskiert und faltet; `has_forbidden_char` lehnt ab; Gegenparser mit zwei Positivkontrollen |
| T-36-03-02 | `ValueError` je Zeichen und Feld (9 Zeichen mal 4 Felder) |
| T-36-03-03 | `own` nur ohne oder mit eigenem Eigentümer und ohne Marker; `read-only` wahr schlägt Rechte |
| T-36-03-04 | eigener Rumpf `build_write_discovery_body`; SHA-256-Pin der zwei Leserümpfe |
| T-36-03-05 | `generated` aus `GENERATED_PREFIXES`, Fixture-Fälle System und Interaktion |

Keine neue Angriffsfläche außerhalb des Registers (ein PROPFIND auf dieselbe Home-URL wie `contacts_search`, mehr Eigenschaften im Rumpf).

## Für 36-04

- Nichts blockiert. Vorübergehende vulture-Einträge `build_vcard`, `discover_write_targets`, `generated` (Kommentar "stay here until 36-04/36-05 use them") fallen weg, sobald Schreiber und Werkzeug sie nutzen.
- `WriteTarget.uri` eines geteilten Buchs trägt die Konto-Id des Eigentümers und darf in keine Meldung (36-RULES.md Abschnitt 9); `display_name` ist der Name für Antworten.
- Der Grep-Halter T-01-57 liest weiter die ganze Datei; 36-04 ersetzt ihn zusammen mit dem Modul-Docstring.

## Self-Check: PASSED

- Dateien vorhanden: carddav.py, beide Testdateien, diese SUMMARY
- Commits vorhanden: 6e8204c2 (RED), 130b161e (GREEN); Autor und Committer `street1983nk <k.cherif@outlook.de>`, ohne Trailer, ohne Schließwort vor einer Nummer
- Keine Löschung in beiden Commits; kein Docker; STATE.md, ROADMAP.md, REQUIREMENTS.md nicht berührt
- UMLAUT 36-03-SUMMARY.md geprueft=37 fehler=0

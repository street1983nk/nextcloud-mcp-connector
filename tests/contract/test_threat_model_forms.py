"""The two statements the Forms paragraph of the threat model has to carry (T-37-F-03).

The audit of phase 37 found three of the five promised points in the Forms paragraph of
``docs/threat-model.md``. Two were missing, and the code did both of them all along:

*   the throttling. Forms throttles every 403 and 404 of its permission check per source IP,
    and ``forms_browse`` sends exactly one request per read level and never repeats it, so a
    guessed form id costs one attempt (T-37-30, T-37-PR-07).
*   ``kein-ki`` on file answers. The answer of a ``file`` question carries the name of the
    uploaded file, it is withheld when that file is tagged, and a check that cannot be
    answered withholds instead of passing (T-37-F-02).

The paragraph is read as a file and cut out by its own first word, never counted with
``grep -c`` over prose. Every needle carries its own positive control over a planted string,
so a needle that could never match anything fails here instead of passing quietly.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
THREAT_MODEL = ROOT / "docs" / "threat-model.md"

SECTION = "### Information disclosure: can the assistant see too much?"

#: The needles of the throttling statement, each with the wording it looks for.
THROTTLE_NEEDLES = {
    "throttling of the refusals": re.compile(r"throttl", re.IGNORECASE),
    "per source IP": re.compile(r"source IP", re.IGNORECASE),
    "one attempt per guess": re.compile(r"one attempt", re.IGNORECASE),
    "one request per read level": re.compile(r"one request per (read )?level", re.IGNORECASE),
    "no repetition": re.compile(r"(does not|never) repeat", re.IGNORECASE),
}

#: The needles of the ``kein-ki`` statement for file answers.
KEIN_KI_NEEDLES = {
    "the tag by name": re.compile(r"kein-ki"),
    "the file question": re.compile(r"`?file`? question", re.IGNORECASE),
    "the withholding": re.compile(r"withh(e|o)ld", re.IGNORECASE),
    "the fail-closed case": re.compile(
        r"cannot be answered|unanswerable|could not be answered", re.IGNORECASE
    ),
    "the degraded entry": re.compile(r"degraded", re.IGNORECASE),
}

#: One planted string per statement: it carries every needle of that statement, so a needle
#: that matches nothing at all turns the positive control red instead of the paragraph green.
PLANTED_THROTTLE = (
    "Forms throttles every 403 and 404 of its permission check per source IP, and "
    "forms_browse sends one request per read level, does not repeat it, so a guessed id "
    "costs one attempt."
)
PLANTED_KEIN_KI = (
    "The answer of a `file` question carries the file name; it is withheld when that file "
    "is tagged kein-ki, and a check that cannot be answered withholds every file answer "
    "and says so in the degraded entry."
)


def _section(text: str, heading: str) -> str:
    """The lines of one ``###`` section, heading excluded."""
    lines = text.splitlines()
    assert heading in lines, f"{heading!r} is not a heading of docs/threat-model.md"
    start = lines.index(heading) + 1
    collected: list[str] = []
    for line in lines[start:]:
        if line.startswith("### "):
            break
        collected.append(line)
    return "\n".join(collected)


def _points(section: str) -> list[str]:
    """The list points of a section, each with its continuation lines joined into one line."""
    points: list[str] = []
    for line in section.splitlines():
        if line.startswith("- "):
            points.append(line[2:].strip())
        elif points and line.startswith("  ") and line.strip():
            points[-1] = f"{points[-1]} {line.strip()}"
    return points


def forms_point() -> str:
    """The one list point of the disclosure section that speaks about Forms."""
    section = _section(THREAT_MODEL.read_text(encoding="utf-8"), SECTION)
    forms = [point for point in _points(section) if point.startswith("Forms:")]
    assert len(forms) == 1, f"expected one Forms point in {SECTION!r}, found {len(forms)}"
    return forms[0]


@pytest.mark.parametrize("name", sorted(THROTTLE_NEEDLES))
def test_every_throttle_needle_matches_the_planted_sentence(name: str) -> None:
    """Positive control: a needle that matches nothing is a broken test, not a green one."""
    assert THROTTLE_NEEDLES[name].search(PLANTED_THROTTLE), name


@pytest.mark.parametrize("name", sorted(KEIN_KI_NEEDLES))
def test_every_kein_ki_needle_matches_the_planted_sentence(name: str) -> None:
    """Positive control for the second statement, same reason."""
    assert KEIN_KI_NEEDLES[name].search(PLANTED_KEIN_KI), name


def test_the_forms_paragraph_names_the_throttling_and_the_single_attempt() -> None:
    """The Forms paragraph says that the refusals are throttled and that one guess costs one try."""
    point = forms_point()
    missing = [name for name, needle in THROTTLE_NEEDLES.items() if not needle.search(point)]
    assert not missing, f"the Forms paragraph of the threat model does not say: {missing}"


def test_the_forms_paragraph_names_kein_ki_on_file_answers() -> None:
    """The Forms paragraph says that a file answer of a tagged file is withheld, fail-closed."""
    point = forms_point()
    missing = [name for name, needle in KEIN_KI_NEEDLES.items() if not needle.search(point)]
    assert not missing, f"the Forms paragraph of the threat model does not say: {missing}"

"""No error hint tells the model to open Nextcloud, an app or a browser (FIXL-01, L-41-01).

The instructions of this server say, since issue 84: "Do not open the Nextcloud web
interface in a browser unless the user explicitly asks for it: opening a file there can
modify it." A hint that said "Open the Calendar app in the Nextcloud web interface" or
"Open the url in a browser" undercut exactly that sentence, because a model with a browser
tool reads a hint as the next step. Every such hint now speaks about the user ("Ask the
user to ...", "The user ...") and keeps its diagnosis; this file keeps it that way.

How the gate reads the source:

*   **Syntax tree, not grep.** Every string constant and the literal parts of every f-string
    under ``src/mcp_connector`` are scanned; an implicitly concatenated literal is one
    constant, so a hint split over three source lines is one sentence here.
*   **Docstrings are out of scope.** They explain the code to a developer and never reach a
    model.
*   **Sentence rules.** A sentence is reported when it starts with the word "Open" (not
    "OpenDocument"), when it starts with "Check" and places the check "in Nextcloud" or "in
    the Nextcloud ...", or when it names the "web interface" or says "in a browser". A check
    of the Nextcloud log or of an enabled app is an administrator's step and is not a place
    to open, so it passes.
*   **Named exceptions only.** :data:`EXEMPT_FILES` and :data:`EXEMPT_SENTENCES` list each
    exception with its reason, and a stale exception fails the gate as well.

Every finding names file and line.
"""

import ast
import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src" / "mcp_connector"

#: Whole files whose strings address a person, never a model.
EXEMPT_FILES = {
    # The text catalogue of the ExApp pages: a human reads these in a browser already.
    "exapp/ui/strings.py": "user facing page copy, read by a person in the browser",
}

#: (file, sentence start) pairs that are allowed to name the web interface.
EXEMPT_SENTENCES = {
    (
        "server/__init__.py",
        "Do not open the Nextcloud web interface in a browser",
    ): "the instructions sentence of issue 84 itself, which forbids opening",
}

_SENTENCE_END = re.compile(r"(?<=[.;:!?])\s+")
_OPEN = re.compile(r"^Open\b")
_CHECK_IN_NEXTCLOUD = re.compile(r"^Check\b.*\bin (the )?Nextcloud\b")


def _docstring_ids(tree: ast.AST) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                ids.add(id(body[0].value))
    return ids


def _strings(tree: ast.AST) -> list[tuple[int, str]]:
    skip = _docstring_ids(tree)
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            parts = []
            for value in node.values:
                skip.add(id(value))
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    parts.append(value.value)
                else:
                    parts.append("{}")
            found.append((node.lineno, "".join(parts)))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in skip:
            found.append((node.lineno, node.value))
    return sorted(found)


def _is_open_hint(sentence: str) -> bool:
    if _OPEN.match(sentence):
        return True
    if _CHECK_IN_NEXTCLOUD.match(sentence):
        return True
    return "web interface" in sentence or "in a browser" in sentence


def open_hints(source: str, rel: str) -> list[str]:
    """Every sentence in ``source`` that tells the model to open something, as ``rel:line``."""
    findings = []
    for line, text in _strings(ast.parse(source)):
        for raw in _SENTENCE_END.split(text.strip()):
            sentence = raw.strip()
            if not _is_open_hint(sentence):
                continue
            if any(rel == f and sentence.startswith(s) for f, s in EXEMPT_SENTENCES):
                continue
            findings.append(f"{rel}:{line}: {sentence[:80]}")
    return findings


def _modules() -> list[tuple[str, str]]:
    return [
        (path.relative_to(SRC).as_posix(), path.read_text(encoding="utf-8"))
        for path in sorted(SRC.rglob("*.py"))
    ]


def test_no_hint_tells_the_model_to_open_nextcloud() -> None:
    findings = []
    for rel, source in _modules():
        if rel in EXEMPT_FILES:
            continue
        findings.extend(open_hints(source, rel))
    assert not findings, "hints that tell the model to open something:\n" + "\n".join(findings)


def test_the_check_reports_a_planted_hint() -> None:
    planted = 'def f():\n    raise E(hint="Open the Files app in Nextcloud.")\n'
    assert open_hints(planted, "planted.py") == ["planted.py:2: Open the Files app in Nextcloud."]
    planted_check = 'X = "Gone. Check the share permissions of the file in Nextcloud."\n'
    assert len(open_hints(planted_check, "planted.py")) == 1
    planted_browser = 'X = f"Read {link} in a browser."\n'
    assert len(open_hints(planted_browser, "planted.py")) == 1


def test_the_check_passes_a_hint_for_the_user() -> None:
    for text in (
        'hint="Ask the user to open the Files app."',
        'hint="Ask the user to check the share permissions of the file in Nextcloud."',
        'hint="Check the Nextcloud log for that request."',
        'label="OpenDocument text (odt)"',
        'hint="Check that the Forms app is enabled and up to date on that instance."',
    ):
        assert open_hints(f"X = dict({text})\n", "planted.py") == [], text


def test_the_check_skips_docstrings() -> None:
    source = 'def f():\n    """Open the Files app in Nextcloud."""\n'
    assert open_hints(source, "planted.py") == []


def test_every_exception_still_exists() -> None:
    sources = dict(_modules())
    for rel in EXEMPT_FILES:
        assert rel in sources, f"stale file exception: {rel}"
    for rel, start in EXEMPT_SENTENCES:
        assert rel in sources, f"stale sentence exception: {rel}"
        sentences = [
            raw.strip()
            for _, text in _strings(ast.parse(sources[rel]))
            for raw in _SENTENCE_END.split(text.strip())
        ]
        assert any(s.startswith(start) for s in sentences), f"stale sentence exception: {start}"

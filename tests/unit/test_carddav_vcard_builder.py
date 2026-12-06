"""Unit tests for the vCard builder of the create path and its character check (CONT-04).

The card is built with vobject, so it is checked here with a small line parser of its own
(rule R9 of phase 36: the counter check never uses the pattern of the implementation). The
parser unfolds per RFC 6350 section 3.2, splits each line at the first colon outside double
quotes and reports every byte below 0x20 that is not part of a CRLF. Two hand written cards
with a smuggled property and a second ``BEGIN:VCARD`` prove that the same parser notices
what it is meant to notice.

This file deliberately has no import of the vCard library.
"""

from collections import Counter
from collections.abc import Sequence

import pytest

from mcp_connector.nextcloud.clients import carddav

PRODID = "-//Nextcloud MCP Connector//test//EN"
UID = "6f1c2a8e-3b7d-4c55-9e0a-1d2f3a4b5c6d"

FIELDS = ("full_name", "emails", "phones", "organization")

#: The characters the builder refuses, written as code points so that no editor or tool
#: turns one of them into a real line break in this file.
FORBIDDEN = {
    "nul": chr(0x00),
    "bel": chr(0x07),
    "tab": chr(0x09),
    "vt": chr(0x0B),
    "del": chr(0x7F),
    "nel": chr(0x85),
    "line-separator": chr(0x2028),
    "paragraph-separator": chr(0x2029),
    "lone-surrogate": chr(0xD800),
}

#: The match of every refusal: the builder names the field it refuses.
REFUSED = "not allowed in"


# --------------------------------------------------------------------------------------
# The independent line parser (no vCard library)
# --------------------------------------------------------------------------------------


class CardError(AssertionError):
    """A card the line parser refuses."""


def _unfold(data: bytes) -> list[bytes]:
    """Physical lines joined into logical lines (RFC 6350 section 3.2).

    Every line ends with CRLF. A line that starts with a space or a TAB continues the line
    before it; that one character is the fold and is dropped. A bare CR or LF and any other
    byte below 0x20 is an error.
    """
    if not data.endswith(b"\r\n"):
        raise CardError("the card does not end with CRLF")
    physical = data[:-2].split(b"\r\n")
    for line in physical:
        for byte in line:
            if byte < 0x20 and byte != 0x09:
                raise CardError(f"control byte 0x{byte:02x} inside a line")
    logical: list[bytes] = []
    for line in physical:
        if line[:1] in (b" ", b"\t"):
            if not logical:
                raise CardError("the card starts with a continuation line")
            logical[-1] += line[1:]
            continue
        logical.append(line)
    for line in logical:
        if b"\t" in line:
            raise CardError("control byte 0x09 inside a line")
    return logical


def _split_at_colon(line: str) -> tuple[str, str]:
    quoted = False
    for index, char in enumerate(line):
        if char == '"':
            quoted = not quoted
        elif char == ":" and not quoted:
            return line[:index], line[index + 1 :]
    raise CardError(f"no colon in line {line!r}")


def _properties(data: bytes) -> list[tuple[str, str, str]]:
    """``(NAME, parameters, raw value)`` of every logical line, in card order."""
    found: list[tuple[str, str, str]] = []
    for raw in _unfold(data):
        line = raw.decode("utf-8")
        left, value = _split_at_colon(line)
        name, _, params = left.partition(";")
        found.append((name.upper(), params, value))
    return found


def _check_card(data: bytes, expected_names: Sequence[str]) -> list[tuple[str, str, str]]:
    """Every rule a card of the create path has to meet; raises :class:`CardError`."""
    props = _properties(data)
    names = [name for name, _params, _value in props]
    if names.count("BEGIN") != 1 or names.count("END") != 1:
        raise CardError(f"expected one BEGIN and one END, got {names}")
    if props[0][0] != "BEGIN" or props[0][2].upper() != "VCARD":
        raise CardError("the card does not start with BEGIN:VCARD")
    if props[-1][0] != "END" or props[-1][2].upper() != "VCARD":
        raise CardError("the card does not end with END:VCARD")
    if Counter(names) != Counter(expected_names):
        raise CardError(f"unexpected properties {sorted(names)}")
    for name, params, _value in props:
        if params:
            raise CardError(f"{name} carries parameters {params!r}")
    for physical in data[:-2].split(b"\r\n"):
        if len(physical) > 75:
            raise CardError(f"a line of {len(physical)} bytes")
    return props


def _unescape(value: str) -> str:
    """RFC 6350 section 3.4 text unescaping, for the comparison only."""
    out: list[str] = []
    chars = iter(value)
    for char in chars:
        if char != "\\":
            out.append(char)
            continue
        following = next(chars, "")
        out.append("\n" if following in ("n", "N") else following)
    return "".join(out)


def _split_components(value: str) -> list[str]:
    """Split a structured value at every ``;`` that is not escaped."""
    parts = [""]
    escaped = False
    for char in value:
        if escaped:
            parts[-1] += "\\" + char
            escaped = False
        elif char == "\\":
            escaped = True
        elif char == ";":
            parts.append("")
        else:
            parts[-1] += char
    return parts


def _values(props: list[tuple[str, str, str]], name: str) -> list[str]:
    return [value for prop, _params, value in props if prop == name]


def _build(
    *,
    full_name: str = "Jürgen Weiß",
    emails: Sequence[str] = (),
    phones: Sequence[str] = (),
    organization: str | None = None,
) -> bytes:
    return carddav.build_vcard(
        uid=UID,
        full_name=full_name,
        emails=emails,
        phones=phones,
        organization=organization,
        prodid=PRODID,
    )


def _build_with(field: str, value: str) -> bytes:
    """Build a card whose one field carries ``value``; lists get it as their second entry."""
    if field == "full_name":
        return _build(full_name=value)
    if field == "emails":
        return _build(emails=["ok@example.org", value])
    if field == "phones":
        return _build(phones=["+49 40 1", value])
    return _build(organization=value)


# --------------------------------------------------------------------------------------
# The parser notices what it has to notice (positive controls)
# --------------------------------------------------------------------------------------

_HAND_WRITTEN = b"BEGIN:VCARD\r\nVERSION:4.0\r\nPRODID:x\r\nUID:1\r\nFN:Eve\r\nEND:VCARD\r\n"
_HAND_WRITTEN_NAMES = ["BEGIN", "VERSION", "PRODID", "UID", "FN", "END"]


def test_the_parser_accepts_a_clean_hand_written_card() -> None:
    _check_card(_HAND_WRITTEN, _HAND_WRITTEN_NAMES)


def test_the_parser_reports_a_smuggled_property() -> None:
    smuggled = _HAND_WRITTEN.replace(b"FN:Eve\r\n", b"FN:Eve\r\nTEL:666\r\n")
    with pytest.raises(CardError, match="unexpected properties"):
        _check_card(smuggled, _HAND_WRITTEN_NAMES)


def test_the_parser_reports_a_second_card() -> None:
    second = _HAND_WRITTEN.replace(
        b"FN:Eve\r\n", b"FN:Eve\r\nEND:VCARD\r\nBEGIN:VCARD\r\nFN:Mallory\r\n"
    )
    with pytest.raises(CardError, match="one BEGIN and one END"):
        _check_card(second, ["BEGIN", "VERSION", "PRODID", "UID", "FN", "FN", "END"])


@pytest.mark.parametrize("byte", [0x00, 0x07, 0x09, 0x0B, 0x1F, 0x0A, 0x0D])
def test_the_parser_reports_a_control_byte(byte: int) -> None:
    damaged = _HAND_WRITTEN.replace(b"FN:Eve", b"FN:E" + bytes([byte]) + b"ve")
    with pytest.raises(CardError, match="control byte"):
        _check_card(damaged, _HAND_WRITTEN_NAMES)


def test_the_parser_unfolds_a_space_and_a_tab_continuation() -> None:
    folded = _HAND_WRITTEN.replace(b"FN:Eve", b"FN:E\r\n v\r\n\te")
    props = _check_card(folded, _HAND_WRITTEN_NAMES)
    assert _values(props, "FN") == ["Eve"]


def test_the_parser_reports_parameters() -> None:
    with_type = _HAND_WRITTEN.replace(b"FN:Eve", b"FN;TYPE=work:Eve")
    with pytest.raises(CardError, match="parameters"):
        _check_card(with_type, _HAND_WRITTEN_NAMES)


# --------------------------------------------------------------------------------------
# The builder
# --------------------------------------------------------------------------------------


def test_the_normal_card_has_exactly_the_expected_properties() -> None:
    data = _build(
        emails=["juergen@example.org", "j.weiss@example.com"],
        phones=["+49 40 123456"],
        organization="Müller & Söhne",
    )

    assert isinstance(data, bytes)
    data.decode("utf-8")
    assert data.endswith(b"\r\n")
    assert b"\n" not in data.replace(b"\r\n", b"")
    props = _check_card(
        data,
        ["BEGIN", "VERSION", "PRODID", "UID", "FN", "EMAIL", "EMAIL", "TEL", "ORG", "END"],
    )
    assert _values(props, "VERSION") == ["4.0"]
    assert _values(props, "UID") == [UID]
    assert _values(props, "PRODID") == [PRODID]
    assert [_unescape(v) for v in _values(props, "FN")] == ["Jürgen Weiß"]
    assert sorted(_unescape(v) for v in _values(props, "EMAIL")) == [
        "j.weiss@example.com",
        "juergen@example.org",
    ]
    assert [_unescape(v) for v in _values(props, "TEL")] == ["+49 40 123456"]
    assert [_unescape(v) for v in _values(props, "ORG")] == ["Müller & Söhne"]


def test_a_card_with_only_a_name_has_no_other_property() -> None:
    props = _check_card(_build(), _HAND_WRITTEN_NAMES)
    assert [_unescape(v) for v in _values(props, "FN")] == ["Jürgen Weiß"]


def test_an_empty_organization_adds_no_org_line() -> None:
    _check_card(_build(organization=""), _HAND_WRITTEN_NAMES)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("full_name", "Eve\r\nEND:VCARD\r\nBEGIN:VCARD\r\nFN:Mallory"),
        ("emails", "a@b.c\r\nTEL:666"),
        ("phones", "1\nTEL:666"),
        ("organization", "Org\rTEL:666"),
    ],
)
def test_a_line_break_in_any_field_is_refused(field: str, value: str) -> None:
    """The first lock: CR and LF are below U+0020 and never reach the card."""
    with pytest.raises(ValueError, match=REFUSED):
        _build_with(field, value)


def test_the_library_escapes_a_line_break_when_the_first_lock_is_gone(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The second lock on its own: with the check switched off the card still holds.

    The injection of the research example: a name that tries to end the card and start a
    second one, and a mail address that tries to add a telephone line. Both stay one value.
    """
    monkeypatch.setattr(carddav, "has_forbidden_char", lambda _value: False)
    data = _build(
        full_name="Eve\r\nEND:VCARD\r\nBEGIN:VCARD\r\nFN:Mallory",
        emails=["a@b.c\r\nTEL:666"],
    )

    props = _check_card(data, ["BEGIN", "VERSION", "PRODID", "UID", "FN", "EMAIL", "END"])
    (name,) = _values(props, "FN")
    assert "\\n" in name
    assert _unescape(name).replace("\r", "") == "Eve\nEND:VCARD\nBEGIN:VCARD\nFN:Mallory"
    (email,) = _values(props, "EMAIL")
    assert "\\n" in email


def test_separators_are_escaped_and_org_keeps_one_component() -> None:
    data = _build(phones=["1;2,3\\4"], organization="Org;Unit,Sub\\x")

    props = _check_card(data, ["BEGIN", "VERSION", "PRODID", "UID", "FN", "TEL", "ORG", "END"])
    assert _values(props, "TEL") == ["1\\;2\\,3\\\\4"]
    assert _values(props, "ORG") == ["Org\\;Unit\\,Sub\\\\x"]
    (org,) = _values(props, "ORG")
    assert len(_split_components(org)) == 1
    assert _unescape(org) == "Org;Unit,Sub\\x"


def test_a_long_name_is_folded_without_splitting_a_character() -> None:
    long_name = "Ä" * 60 + "ß" * 30
    data = _build(full_name=long_name)

    physical = data[:-2].split(b"\r\n")
    assert len(physical) > 6, "a name of 180 bytes has to be folded"
    for line in physical:
        assert len(line) <= 75
        line.decode("utf-8")
    props = _check_card(data, _HAND_WRITTEN_NAMES)
    assert [_unescape(v) for v in _values(props, "FN")] == [long_name]


@pytest.mark.parametrize("field", FIELDS)
@pytest.mark.parametrize("char", list(FORBIDDEN.values()), ids=list(FORBIDDEN))
def test_a_forbidden_character_in_any_field_is_refused(field: str, char: str) -> None:
    result: bytes | None = None
    with pytest.raises(ValueError, match=REFUSED):
        result = _build_with(field, f"Na{char}me@x")
    assert result is None


# --------------------------------------------------------------------------------------
# The character check both layers use
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "code",
    [*range(0x20), 0x7F, *range(0x80, 0xA0), 0x2028, 0x2029, 0xD800, 0xDFFF],
)
def test_every_forbidden_character_is_reported(code: int) -> None:
    assert carddav.has_forbidden_char(f"ab{chr(code)}cd") is True


@pytest.mark.parametrize(
    "value",
    [
        "Jürgen",
        "Weiß",
        "Ärger Öl Übel",
        "José Hélène Ça",
        "中文名字",
        "a;b",
        "a,b",
        "a\\b",
        " ",
        "",
    ],
)
def test_ordinary_text_is_not_reported(value: str) -> None:
    assert carddav.has_forbidden_char(value) is False

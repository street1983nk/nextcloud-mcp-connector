"""The contrast of both schemes, as computed numbers instead of a claim (T-L23-01).

A warning the reader cannot read is a warning that did not happen, and a dark variant is
exactly the place where that happens silently: nobody notices a status line at 2.1 against
its own card until the one person who needed it misses it. So every pair of this surface is
measured here with the WCAG 2.1 relative luminance formula, in BOTH schemes, and the
assertions carry the computed number in their message. A later palette edit that drops a
pair below AA fails with the actual value and not with "contrast too low".

The tokens are not copied into this file, they are parsed out of ``layout.STYLESHEET``.
That is the point: a token that gains a light value without a dark one fails the first test
below, and a colour literal that survived the token refactor fails the structural guard.
"""

import re

import pytest

from mcp_connector.exapp.ui import layout

#: The one decorative border of this surface, exempt from the 3:1 rule of WCAG 1.4.11 in
#: both schemes (1.43 light and 1.53 dark against the card). ``--hairline`` is the card
#: edge, the separator between two rows of the connections list and the edge of a neutral
#: callout. 1.4.11 applies to components and graphical objects that convey meaning, and a
#: neutral hairline sitting next to its own high contrast content conveys none: remove it
#: and the page loses a grouping hint, not a piece of information. Lifting it to 3:1 would
#: turn the card into a boxed table, which is why the shipped light page already runs at
#: 1.43. The exemption is named here so it is a decision in the repository and a border
#: token that is NOT named here cannot slip in unchecked.
DECORATIVE_BORDERS = frozenset({"hairline"})

#: Text pairs: ink against the ground it is actually rendered on. AA body text is 4.5:1.
TEXT_FLOOR = 4.5

#: Meaning carrying borders and the focus ring. WCAG 1.4.11 is 3:1.
BORDER_FLOOR = 3.0

#: (ink, ground) for every pair of text this surface renders.
TEXT_PAIRS = (
    ("fg", "bg"),
    ("fg", "surface"),
    ("fg-muted", "bg"),
    ("fg-muted", "surface"),
    ("accent", "bg"),
    ("accent", "surface"),
    ("accent-ink", "accent-fill"),
    ("ink-error", "surface-error"),
    ("ink-success", "surface-success"),
    ("ink-warning", "surface-warning"),
)

#: (ink, ground) for every border and outline that carries a meaning: the header rule and
#: the button edge (``--accent``), the three callout edges and the focus ring.
BORDER_PAIRS = (
    ("accent", "bg"),
    ("accent", "surface"),
    ("focus", "bg"),
    ("focus", "surface"),
    ("ink-warning", "surface-warning"),
    ("ink-warning", "bg"),
    ("ink-error", "surface-error"),
    ("ink-success", "surface-success"),
)

#: The measured floor of every pair, per scheme, truncated to two decimals from the value
#: this suite computes. These are tighter than the AA thresholds on purpose: a palette edit
#: that stays legal but quietly gives up contrast still fails here, which makes a change of
#: the palette a change of this table and therefore a decision somebody wrote down.
FLOORS = {
    "light": {
        ("fg", "bg"): 16.08,
        ("fg", "surface"): 17.40,
        ("fg-muted", "bg"): 5.68,
        ("fg-muted", "surface"): 6.14,
        ("accent", "bg"): 10.61,
        ("accent", "surface"): 11.48,
        ("accent-ink", "accent-fill"): 11.48,
        ("ink-error", "surface-error"): 6.53,
        ("ink-success", "surface-success"): 6.52,
        ("ink-warning", "surface-warning"): 5.59,
        ("ink-warning", "bg"): 5.47,
        ("focus", "bg"): 10.61,
        ("focus", "surface"): 11.48,
    },
    "dark": {
        ("fg", "bg"): 14.77,
        ("fg", "surface"): 13.10,
        ("fg-muted", "bg"): 7.87,
        ("fg-muted", "surface"): 6.99,
        ("accent", "bg"): 8.20,
        ("accent", "surface"): 7.27,
        ("accent-ink", "accent-fill"): 10.09,
        ("ink-error", "surface-error"): 7.99,
        ("ink-success", "surface-success"): 8.83,
        ("ink-warning", "surface-warning"): 8.51,
        ("ink-warning", "bg"): 9.89,
        ("focus", "bg"): 8.20,
        ("focus", "surface"): 7.27,
    },
}

SCHEMES = ("light", "dark")

_TOKEN = re.compile(r"--([a-z-]+):\s*(#[0-9A-Fa-f]{3,8})\s*;")
_LIGHT_BLOCK = re.compile(r"^:root \{.*?\n\}", re.DOTALL | re.MULTILINE)
_DARK_BLOCK = re.compile(
    r"^@media \(prefers-color-scheme: dark\) \{.*?\n\}", re.DOTALL | re.MULTILINE
)
_HEX = re.compile(r"#[0-9A-Fa-f]{3,8}")
_BORDER_DECLARATION = re.compile(r"(?:border[a-z-]*|outline):[^;}]*")
_VAR_REFERENCE = re.compile(r"var\(--([a-z-]+)\)")


# --- the formula -----------------------------------------------------------------------


def relative_luminance(colour: str) -> float:
    """WCAG 2.1 relative luminance of a ``#RRGGBB`` value."""
    channels = [int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def contrast_ratio(first: str, second: str) -> float:
    """WCAG 2.1 contrast ratio of two ``#RRGGBB`` values, lighter over darker."""
    one, two = relative_luminance(first), relative_luminance(second)
    return (max(one, two) + 0.05) / (min(one, two) + 0.05)


def _block(scheme: str) -> str:
    pattern = _LIGHT_BLOCK if scheme == "light" else _DARK_BLOCK
    found = pattern.search(layout.STYLESHEET)
    assert found is not None, f"the stylesheet carries no {scheme} token block"
    return found.group(0)


def tokens(scheme: str) -> dict[str, str]:
    """The colour tokens of one scheme, parsed out of ``layout.STYLESHEET``."""
    return dict(_TOKEN.findall(_block(scheme)))


# --- the formula answers for the values everybody knows --------------------------------


def test_the_formula_agrees_with_the_two_values_every_reader_can_check() -> None:
    """Black on white is 21:1 and a colour on itself is 1:1, by definition."""
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0, abs=0.001)
    assert contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1.0, abs=0.001)
    assert contrast_ratio("#1F3A5F", "#FFFFFF") == pytest.approx(11.4834, abs=0.001)


# --- the two palettes stay in step -----------------------------------------------------


def test_both_schemes_define_exactly_the_same_token_names() -> None:
    """The guard that keeps the palettes in step: a token needs a value in both schemes.

    Without this, a token added for the light page falls back to inheritance on dark and
    renders as something nobody chose, which is how a dark variant rots.
    """
    light, dark = tokens("light"), tokens("dark")
    assert light, "the light block defines tokens"
    assert set(light) == set(dark), (
        f"only light: {sorted(set(light) - set(dark))}, only dark: {sorted(set(dark) - set(light))}"
    )
    assert len(light) == 15, f"15 colour tokens are expected, found {sorted(light)}"


def test_the_light_palette_is_the_one_that_shipped() -> None:
    """The light rendering may not change: these are the literals of the shipped page."""
    assert tokens("light") == {
        "bg": "#F5F6F7",
        "surface": "#FFFFFF",
        "fg": "#1A1A1A",
        "fg-muted": "#5A6270",
        "hairline": "#D5D8DD",
        "accent": "#1F3A5F",
        "accent-fill": "#1F3A5F",
        "accent-ink": "#FFFFFF",
        "focus": "#1F3A5F",
        "ink-error": "#B3261E",
        "surface-error": "#FFFFFF",
        "ink-success": "#1E6B3A",
        "surface-success": "#FFFFFF",
        "ink-warning": "#8A5A00",
        "surface-warning": "#FFF8E6",
    }


# --- the numbers -----------------------------------------------------------------------


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("ink", "ground"), TEXT_PAIRS)
def test_every_text_pair_clears_aa_in_both_schemes(scheme: str, ink: str, ground: str) -> None:
    palette = tokens(scheme)
    ratio = contrast_ratio(palette[ink], palette[ground])
    assert ratio >= TEXT_FLOOR, (
        f"{scheme}: {ink} ({palette[ink]}) on {ground} ({palette[ground]}) is {ratio:.2f}:1, "
        f"below the AA floor of {TEXT_FLOOR}:1"
    )
    floor = FLOORS[scheme][(ink, ground)]
    assert ratio >= floor, (
        f"{scheme}: {ink} on {ground} dropped from {floor}:1 to {ratio:.2f}:1. "
        "Either keep the contrast or change the floor in FLOORS and say why."
    )


@pytest.mark.parametrize("scheme", SCHEMES)
@pytest.mark.parametrize(("ink", "ground"), BORDER_PAIRS)
def test_every_meaning_carrying_border_clears_three_to_one(
    scheme: str, ink: str, ground: str
) -> None:
    palette = tokens(scheme)
    ratio = contrast_ratio(palette[ink], palette[ground])
    assert ratio >= BORDER_FLOOR, (
        f"{scheme}: border {ink} ({palette[ink]}) on {ground} ({palette[ground]}) is "
        f"{ratio:.2f}:1, below the 1.4.11 floor of {BORDER_FLOOR}:1"
    )
    floor = FLOORS[scheme][(ink, ground)]
    assert ratio >= floor, f"{scheme}: border {ink} on {ground} dropped to {ratio:.2f}:1"


@pytest.mark.parametrize("scheme", SCHEMES)
def test_the_focus_ring_is_visible_on_the_page_and_on_the_card(scheme: str) -> None:
    """T-L23-03: an invisible focus ring on dark leads a keyboard user into a blind grant."""
    palette = tokens(scheme)
    for ground in ("bg", "surface"):
        ratio = contrast_ratio(palette["focus"], palette[ground])
        assert ratio >= BORDER_FLOOR, f"{scheme}: focus ring on {ground} is {ratio:.2f}:1"


@pytest.mark.parametrize("scheme", SCHEMES)
def test_the_only_exempt_border_is_the_decorative_hairline(scheme: str) -> None:
    """Every border token the stylesheet uses is either measured above or named exempt."""
    used = {
        token
        for declaration in _BORDER_DECLARATION.findall(layout.STYLESHEET)
        for token in _VAR_REFERENCE.findall(declaration)
    }
    assert used, "the stylesheet draws borders through tokens"
    measured = {ink for ink, _ in BORDER_PAIRS}
    unchecked = used - measured - DECORATIVE_BORDERS
    assert unchecked == set(), (
        f"border tokens with no measured ratio and no exemption: {sorted(unchecked)}. "
        "Add the pair to BORDER_PAIRS and FLOORS, or name it in DECORATIVE_BORDERS with a "
        "reason."
    )
    assert used >= DECORATIVE_BORDERS, "a named exemption that is not used anymore"


@pytest.mark.parametrize("scheme", SCHEMES)
def test_the_hairline_exemption_is_recorded_with_its_measured_value(scheme: str) -> None:
    """The exemption is a decision, so its number is written down rather than hidden."""
    palette = tokens(scheme)
    ratio = contrast_ratio(palette["hairline"], palette["surface"])
    assert ratio < BORDER_FLOOR, (
        f"{scheme}: the hairline now clears {ratio:.2f}:1. If that is wanted, move it out "
        "of DECORATIVE_BORDERS and into BORDER_PAIRS."
    )


# --- the refactor left nothing behind --------------------------------------------------


def test_no_colour_literal_survives_outside_the_two_token_blocks() -> None:
    """Mechanical proof that every colour of every rule goes through a token."""
    rest = _DARK_BLOCK.sub("", _LIGHT_BLOCK.sub("", layout.STYLESHEET))
    found = _HEX.search(rest)
    assert found is None, (
        f"{found.group(0) if found else ''} stands in a rule instead of in a token block"
    )


def test_the_dark_scheme_is_declared_exactly_once_and_through_a_media_query() -> None:
    assert layout.STYLESHEET.count("@media (prefers-color-scheme: dark)") == 1
    assert "color-scheme: light dark" in layout.STYLESHEET


def test_the_stylesheet_never_borrows_the_nextcloud_palette_in_either_scheme() -> None:
    """T-03-23, widened: our page has to stay visibly ours on dark as well.

    A dark variant is the moment somebody reaches for a known blue, and Nextcloud's blues
    are the ones that would teach the user that a Nextcloud looking page can come from
    somewhere else.
    """
    sheet = layout.STYLESHEET.upper()
    for borrowed in ("0082C9", "00679E", "6AA5CE"):
        assert borrowed not in sheet, f"{borrowed} is a Nextcloud brand blue"


def test_the_dark_variant_costs_no_asset_and_no_script() -> None:
    """T-03-22 and D-38: a media query inside the same nonce bound block, nothing else."""
    assert "://" not in layout.STYLESHEET
    assert "@import" not in layout.STYLESHEET
    assert "url(" not in layout.STYLESHEET
    page = layout.page("Dark", [layout.paragraph("One block.")])
    document = bytes(page.body).decode("utf-8")
    assert document.count("<style nonce=") == 1
    assert "<link" not in document
    assert "<script" not in document

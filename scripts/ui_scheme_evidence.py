"""The evidence run behind the dark variant of our own HTML pages (quick task 261206-l23).

Every page of the browser surface, in both schemes, at three widths: 15 x 2 x 3 = 90
screenshots. The numbers that prove the contrast live in ``tests/unit/test_ui_contrast.py``;
these shots are the visual cross check that nothing became a white box on a dark page, that
the card is still distinguishable from the page ground and that every callout still carries
its icon.

**Why ``file://`` and not the local test topology.** The page builders are pure functions
returning an ``HTMLResponse``, so ``response.body.decode("utf-8")`` already is the complete
document. Rendering them from disk needs no Nextcloud, no HaRP, no container and no
registration, which means there is nothing in this run that can be the reason a shot is
missing. The style block is inline under a nonce, and the policy that binds it lives in a
response HEADER: a ``file://`` document carries no header, so a nonce bound block with no
policy present is applied unconditionally and the page renders exactly as it does over
HTTPS. The one thing this run cannot prove is the CSP itself, and the CSP is pinned by the
unit suite instead (one ``<style nonce=``, no ``<link>``, no script).

Playwright is deliberately NOT in ``pyproject.toml``: it is evidence tooling, not a runtime
or a test dependency, and the shipped dependency surface stays as it is. Run it ad hoc::

    uv run --with playwright python -m playwright install chromium
    uv run --with playwright python scripts/ui_scheme_evidence.py \
        --out docs/evidence/261206-dark-mode

The run exits non zero if a single shot is missing, so a silent gap is not mistaken for a
pass.
"""

import argparse
import sys
from collections.abc import Callable, Iterator
from pathlib import Path

from starlette.responses import Response

from mcp_connector import config
from mcp_connector.exapp.ui import connect, connections, consent, errors, exchange

#: The sender identity of every page comes from the configured public URL and never from a
#: request, so the harness passes an environment exactly like the unit suite does.
ENV = {config.ENV_PUBLIC_URL: "https://cloud.example.com/exapps/mcp_connector"}

#: 360 is a small phone, 600 is the one media query boundary the stylesheet has
#: (``@media (min-width: 600px)``, where the body padding changes), 1280 is a desktop.
WIDTHS = (360, 600, 1280)

SCHEMES = ("light", "dark")

VIEWPORT_HEIGHT = 900

CLIENT_NAME = "Claude Desktop"
CLIENT_ID = "client-of-this-registration"
REDIRECT_URI = "https://claude.ai/api/mcp/auth_callback"
FLOW_ID = "flow-id-of-this-request"
LOGIN_URL = "https://cloud.example.com/index.php/login/v2/flow/abc"
USER = "alice"

#: A fixed timestamp, so two runs of this script differ only where the palette differs.
CREATED_AT = 1764979200

#: The anti forgery values of the fixtures. They stand in hidden fields of a document that
#: is never submitted here, so they are placeholder text and not credentials. They are
#: named as constants rather than written at the call site, because an anti forgery value
#: in a keyword argument reads to a linter like a password being handed over.
ROW_PROOF = "anti-forgery-value-of-this-row"
SWITCH_PROOF = "anti-forgery-value-of-the-switch"
BINDING_PROOF = "anti-forgery-value-of-this-binding"


def _connection(auth_id: str, client_name: str, client_id: str) -> connections.Connection:
    return connections.Connection(
        auth_id=auth_id,
        client_name=client_name,
        client_id=client_id,
        created_at=CREATED_AT,
        token=ROW_PROOF,
    )


def _binding() -> exchange.Binding:
    return exchange.Binding(
        auth_id="binding-handle-1",
        created_at=CREATED_AT,
        acting_party="f13-orchestrator",
        token=BINDING_PROOF,
    )


def _consent_page() -> Response:
    """S3, the page that carries the warning callout and the granting button."""
    return consent.consent_page(
        CLIENT_NAME,
        CLIENT_ID,
        REDIRECT_URI,
        USER,
        FLOW_ID,
        "confirm-token-of-this-flow",
        unverified=True,
        client_host="claude.ai",
        env=ENV,
    )


def _connections_page() -> Response:
    """S5 with two rows and the account paused, so the row hairlines and the warning show.

    Pausing is a property of the account and not of a single row, which is why the second
    row is simply a second connection and the pause is the state of the page.
    """
    return connections.connections_page(
        [
            _connection("handle-1", CLIENT_NAME, CLIENT_ID),
            _connection("handle-2", "Cursor", "client-of-the-second-registration"),
        ],
        user=USER,
        paused=True,
        switch_token=SWITCH_PROOF,
        env=ENV,
    )


def _error_page() -> Response:
    """E1 as the representative of the error template.

    ``errors.CODES`` E2, E3, E4, E5, E6 and E8 render the same template and differ only in
    title and body text, which the unit suite already covers page by page. A second shot of
    the same layout with other words proves nothing about a palette.
    """
    page, _reference = errors.error_page("E1", env=ENV)
    return page


#: The 15 pages of the surface, in the order of the flow they belong to.
PAGES: tuple[tuple[str, Callable[[], Response]], ...] = (
    ("connect_invitation", lambda: connect.invitation_page(env=ENV)),
    (
        "connect_waiting",
        lambda: connect.waiting_page(FLOW_ID, login_url=LOGIN_URL, remaining_s=1190, env=ENV),
    ),
    ("connect_result", lambda: connect.result_page(USER, "app-password-shown-once", env=ENV)),
    ("consent_empty", lambda: consent.empty_page(env=ENV)),
    (
        "consent_waiting",
        lambda: consent.waiting_page(
            FLOW_ID, client_name=CLIENT_NAME, login_url=LOGIN_URL, remaining_s=1190, env=ENV
        ),
    ),
    ("consent_page", _consent_page),
    (
        "consent_connected",
        lambda: consent.connected_page(CLIENT_NAME, USER, target=REDIRECT_URI, env=ENV),
    ),
    ("consent_denied", lambda: consent.denied_page(CLIENT_NAME, target=REDIRECT_URI, env=ENV)),
    ("connections_page", _connections_page),
    (
        "connections_confirm",
        lambda: connections.confirm_page(_connection("handle-1", CLIENT_NAME, CLIENT_ID), env=ENV),
    ),
    ("exchange_invitation", lambda: exchange.invitation_page(env=ENV)),
    (
        "exchange_waiting",
        lambda: exchange.waiting_page(FLOW_ID, login_url=LOGIN_URL, remaining_s=1190, env=ENV),
    ),
    (
        "exchange_identity",
        lambda: exchange.identity_page(
            "/exchange/confirm", {"flow": FLOW_ID, "token": "confirm-token"}, env=ENV
        ),
    ),
    ("exchange_bound", lambda: exchange.bound_page(_binding(), user=USER, env=ENV)),
    ("error_e1", _error_page),
)


def documents(out: Path) -> Iterator[tuple[str, Path]]:
    """Write every page to disk and yield its name together with the file."""
    for name, build in PAGES:
        target = out / f"{name}.html"
        target.write_text(bytes(build().body).decode("utf-8"), encoding="utf-8")
        yield name, target


def shoot(out: Path) -> list[str]:
    """Take the 90 screenshots and return the names of the ones that are missing."""
    # Imported inside the function and ignored by the type checker on purpose: playwright
    # is pulled in ad hoc by `uv run --with playwright` and is deliberately not a project
    # dependency, so it is not installed in the environment the gates run in.
    from playwright.sync_api import sync_playwright  # pyright: ignore[reportMissingImports]

    missing: list[str] = []
    pages = list(documents(out))
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        try:
            for scheme in SCHEMES:
                for width in WIDTHS:
                    context = browser.new_context(
                        color_scheme=scheme,
                        viewport={"width": width, "height": VIEWPORT_HEIGHT},
                    )
                    try:
                        tab = context.new_page()
                        for name, document in pages:
                            shot = out / f"{name}__{scheme}__{width}.png"
                            tab.goto(document.resolve().as_uri())
                            tab.screenshot(path=str(shot), full_page=True)
                            if not shot.is_file() or shot.stat().st_size == 0:
                                missing.append(shot.name)
                    finally:
                        context.close()
                    print(f"{scheme} {width}px: {len(pages)} pages")
        finally:
            browser.close()
    return missing


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("docs/evidence/261206-dark-mode"),
        help="directory the documents and the screenshots are written to",
    )
    arguments = parser.parse_args()
    out = arguments.out
    out.mkdir(parents=True, exist_ok=True)

    missing = shoot(out)
    expected = len(PAGES) * len(SCHEMES) * len(WIDTHS)
    taken = len(list(out.glob("*.png")))
    print(f"expected {expected} screenshots, found {taken}")
    if missing or taken != expected:
        print(f"MISSING: {sorted(missing)}", file=sys.stderr)
        return 1
    print("complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Stellt Connector-Issue #66 ueber die echte Kette nach (Beleg-Skript zum Fix).

Hier abgelegt, weil der Beleg sonst mit dem Sitzungsverzeichnis verschwindet. Aufruf
gegen eine laufende Topologie von ``compose.exapp.yml``; im manual-install-Modus zeigt
``base`` direkt auf den lokalen Prozess, zum Beispiel ``http://127.0.0.1:23001``::

    set -a && . ./.env.exapp && set +a
    uv run --no-sync python .planning/quick/20261206-oauth-signin-stuck/repro_issue66.py         http://127.0.0.1:23001

Vor dem Fix meldet es "BEFUND BESTAETIGT", danach "BEFUND NICHT REPRODUZIERT"; die
zweite Meldung ist also die gewuenschte.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import secrets
import sys
import urllib.parse

import httpx

sys.path.insert(0, "C:/Users/Student/nextcloud-mcp-connector/scripts")

TIMEOUT = 30.0
REDIRECT_URI = "http://127.0.0.1:41999/callback"
SCOPES = "nextcloud offline_access"


def pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return verifier, base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def hat_refresh(html: str) -> bool:
    return 'http-equiv="refresh"' in html.replace("'", '"').lower()


def titel(html: str) -> str:
    treffer = re.search(r"<title>(.*?)</title>", html, re.S | re.I)
    return re.sub(r"\s+", " ", treffer.group(1)).strip() if treffer else "(kein Titel)"


def hat_text(html: str, text: str) -> bool:
    nur_text = re.sub(r"<[^>]+>", " ", html)
    return text.lower() in re.sub(r"\s+", " ", nur_text).lower()


def main() -> int:
    base = sys.argv[1].rstrip("/")
    # Die Ressource muss die OEFFENTLICHE Adresse sein (so stehen es die Metadaten),
    # auch wenn wir den Prozess im Manual-Modus direkt auf seinem Port ansprechen.
    public = (os.environ.get("NC_MCP_PUBLIC_URL") or base).rstrip("/")
    nc = (os.environ.get("NC_MCP_URL") or "http://127.0.0.1:8081").rstrip("/")
    user = os.environ.get("NC_MCP_TEST_USER") or ""
    password = os.environ.get("NC_MCP_TEST_PASSWORD") or ""
    if not user or not password:
        print("ABBRUCH: NC_MCP_TEST_USER/NC_MCP_TEST_PASSWORD fehlen (.env.exapp laden)")
        return 2

    from oauth_flow_check import register_client, sign_in  # type: ignore

    dokument = register_client(base, name="Repro Issue 66")
    client_id = str(dokument["client_id"])
    _verifier, challenge = pkce()

    with httpx.Client(timeout=TIMEOUT, follow_redirects=False) as client:
        authorize = client.get(
            f"{base}/authorize",
            params={
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": REDIRECT_URI,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
                "state": secrets.token_urlsafe(16),
                "scope": SCOPES,
                "resource": f"{public}/mcp",
            },
        )
        print(f"1. GET /authorize -> {authorize.status_code}")
        if authorize.status_code != 302:
            print("   ABBRUCH: 302 erwartet")
            return 1
        ziel = urllib.parse.urlsplit(authorize.headers["location"])
        parameter = urllib.parse.parse_qs(ziel.query)
        flow_id = parameter["flow"][0]
        login_url = parameter["login"][0]
        consent_url = f"{base}/authorize/consent"

        # Fall A ist der echte Browserweg: die Weiterleitung aus /authorize traegt
        # flow UND login, und ein Reload traegt beide wieder mit.
        voll = {k: v[0] for k, v in parameter.items()}
        s1 = client.get(consent_url, params=voll)
        print(
            f"2a. Fall A, Seite wie aus der Weiterleitung (flow + login): "
            f"{s1.status_code}, titel={titel(s1.text)!r}, refresh={hat_refresh(s1.text)}, "
            f"anmeldelink={'login/v2/flow' in s1.text or 'login/flow' in s1.text}"
        )
        s1b = client.get(consent_url, params={"flow": flow_id})
        print(
            f"2b. Fall B, dieselbe Seite ohne den login-Parameter: "
            f"{s1b.status_code}, titel={titel(s1b.text)!r}, refresh={hat_refresh(s1b.text)}"
        )

        with sign_in(nc, user, password, login_url) as browser:
            print("3. Nextcloud-Login abgeschlossen (Login Flow v2 bestaetigt)")

            # Der Punkt des Issues: der Browser laedt dieselbe Adresse neu,
            # ohne dass jemand "Check now" gedrueckt hat.
            nach_a = client.get(consent_url, params=voll)
            print(
                f"4a. Fall A nach dem Login, OHNE Klick: {nach_a.status_code}, "
                f"titel={titel(nach_a.text)!r}, refresh={hat_refresh(nach_a.text)}"
            )
            a_da = hat_text(nach_a.text, "approve")
            print(f"    Zustimmungsseite erreicht? {a_da}")

            # Fall B dreimal, so wie der Meta-Refresh der Warteseite es tut:
            # dieselbe Adresse, ohne step, also ohne Poll.
            for runde in (1, 2, 3):
                nach_b = client.get(consent_url, params={"flow": flow_id})
                print(
                    f"4b.{runde} Fall B nach dem Login, Selbst-Refresh {runde}: "
                    f"titel={titel(nach_b.text)!r}, "
                    f"zustimmung={hat_text(nach_b.text, 'approve')}"
                )
            zustimmung_da = a_da or hat_text(nach_b.text, "approve")

            # Gegenprobe: derselbe Abruf mit dem Parameter, den "Check now" setzt.
            mit_klick = client.get(consent_url, params={"flow": flow_id, "step": "wait"})
            print(
                f"5. Gegenprobe MIT step=wait (was 'Check now' tut): "
                f"{mit_klick.status_code}, titel={titel(mit_klick.text)!r}"
            )
            print(f"   Zustimmungsseite erreicht? {hat_text(mit_klick.text, 'approve')}")
            print(f"   Nutzername auf der Seite? {user in mit_klick.text}")

            print()
            if not zustimmung_da and hat_text(mit_klick.text, "approve"):
                print("BEFUND BESTAETIGT: ohne 'Check now' bleibt der Ablauf stehen,")
                print("mit dem Klick erscheint die Zustimmungsseite sofort.")
                return 0
            print("BEFUND NICHT REPRODUZIERT: Ergebnis weicht von der Erwartung ab.")
            return 1


if __name__ == "__main__":
    raise SystemExit(main())

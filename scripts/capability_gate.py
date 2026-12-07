"""Exit 0 when an OCS capabilities answer advertises an app with an API version.

A CI gate, not product code: the live proofs of an optional app read
``/cloud/capabilities`` through :func:`capabilities.require_app`, and a PHP worker that
started before the app was installed still answers without the section (pitfall 8). This
script is what the workflow polls until the answer has caught up, so a race shows up as a
titled error of its own instead of an ``AppMissingError`` inside pytest that reads like a
product fault.

Usage: ``python scripts/capability_gate.py <file.json> <app> <api version>``
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def advertises(payload: object, app: str, api_version: str) -> bool:
    """Whether ``payload`` carries ``app`` with ``api_version`` in its ``apiVersions``.

    Every shape that is not the expected one answers False rather than raising: the caller
    polls, and a half written file or an HTML error page is just "not yet".
    """
    if not isinstance(payload, dict):
        return False
    ocs = payload.get("ocs")
    data = ocs.get("data") if isinstance(ocs, dict) else None
    caps = data.get("capabilities") if isinstance(data, dict) else None
    section = caps.get(app) if isinstance(caps, dict) else None
    versions = section.get("apiVersions") if isinstance(section, dict) else None
    if not isinstance(versions, list):
        return False
    return api_version in [str(item) for item in versions]


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        print(f"usage: {argv[0]} <file.json> <app> <api version>", file=sys.stderr)
        return 2
    path, app, api_version = Path(argv[1]), argv[2], argv[3]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"capability gate: {path} is not readable json yet ({error})", file=sys.stderr)
        return 1
    if advertises(payload, app, api_version):
        print(f"capability gate: {app} advertises {api_version}")
        return 0
    print(f"capability gate: {app} does not advertise {api_version} yet", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

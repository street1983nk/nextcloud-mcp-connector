"""Forms client: the read side of API v3 of the Forms app.

One app, one API generation, everything below ``/ocs/v2.php/apps/forms/api/v3/forms``. Both
mandatory OCS headers are set by :func:`ocs.ocs_get`, so this module has no header constant.
Reading only: this module contains no write call of any kind.

Three facts measured against Forms 5.4.5 on Nextcloud 34 decide how the answers are read:

*   a missing right answers 403 with an OCS envelope and an **empty** message, so the shared
    status mapping reports "no permission" without a quoted detail;
*   an unknown form id answers 404 with an **empty body** and ``Content-Type: text/html``.
    There is no envelope to parse, and the shared transport check explains such a 4xx by its
    status alone, so the answer is an unknown id and never the login page;
*   the owned list is the route without a ``type`` parameter, the shared list is
    ``type=shared``.
"""

from typing import Any

import httpx

from ...errors import ToolError
from ..credentials import Credentials
from . import ocs

__all__ = ["FORMS_PREFIX", "get_form", "list_forms", "list_submissions"]

#: Forms API generation 3. The version is part of the route, so a change is a deliberate edit.
FORMS_PREFIX = "/apps/forms/api/v3/forms"

_SHAPE_HINT = "Check that the Forms app is enabled and up to date on that instance."


async def list_forms(
    client: httpx.AsyncClient,
    creds: Credentials,
    *,
    shared: bool,
) -> list[dict[str, Any]]:
    """List the forms this account owns, or the ones shared with it.

    ``shared`` is a keyword without a default so the caller decides visibly. The owned list
    sends no ``type`` at all; the shared one sends ``type=shared``.
    """
    params = {"type": "shared"} if shared else None
    response = await ocs.ocs_get(client, creds, FORMS_PREFIX, params=params)
    kind = "shared" if shared else "owned"
    return _as_list(ocs.parse_ocs(response, what=f"the list of {kind} forms"), what=f"{kind} forms")


async def get_form(
    client: httpx.AsyncClient,
    creds: Credentials,
    form_id: int,
) -> dict[str, Any]:
    """Read one form with its questions and options."""
    form = int(form_id)
    response = await ocs.ocs_get(client, creds, f"{FORMS_PREFIX}/{form}")
    return _as_dict(ocs.parse_ocs(response, what=f"the form {form}"), what="a form")


async def list_submissions(
    client: httpx.AsyncClient,
    creds: Credentials,
    form_id: int,
    *,
    limit: int,
    offset: int,
) -> dict[str, Any]:
    """Read one window of the submissions of a form: ``{submissions, questions, ...}``.

    Only ``limit`` and ``offset`` are sent. The export formats and the text filter of the
    app are other routes and other questions.
    """
    form = int(form_id)
    response = await ocs.ocs_get(
        client,
        creds,
        f"{FORMS_PREFIX}/{form}/submissions",
        params={"limit": int(limit), "offset": int(offset)},
    )
    payload = ocs.parse_ocs(response, what=f"the submissions of the form {form}")
    return _as_dict(payload, what="a window of submissions")


def _as_list(payload: Any, what: str) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        raise ToolError(
            message=f"Nextcloud answered with something that is not a list of {what}.",
            hint=_SHAPE_HINT,
        )
    return [item for item in payload if isinstance(item, dict)]


def _as_dict(payload: Any, what: str) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ToolError(
            message=f"Nextcloud answered with something that is not {what}.",
            hint=_SHAPE_HINT,
        )
    return payload

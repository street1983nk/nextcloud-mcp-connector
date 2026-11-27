"""No raw calendar URI in the messages of ``caldav.safe_segment`` (T-36-F-06).

A calendar shared into the account has a URI ``<uri>_shared_by_<owner account id>``. The
same pattern as T-36-F-04 in the CardDAV client: a discovered URI with a separator came
back verbatim in the refusal and from there in ``degraded`` of calendar_list_events and
of the task tools, which build their URLs through ``caldav.calendar_url`` as well. Owner
decision 2026-11-27: closed as a gap together with T-36-F-04 and T-36-F-05.
"""

from pathlib import Path

import httpx
import pytest
import respx

from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.clients import caldav
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import calendar as calendar_tools

OWNER_ID = "aliceSECRETID"
BASE = "http://nc.test"
HOME = f"{BASE}/remote.php/dav/calendars/alice/"
PERSONAL = f"{HOME}personal/"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
WINDOW = ("2026-09-01T00:00:00+02:00", "2026-11-01T00:00:00+01:00")
EMPTY = '<?xml version="1.0"?><d:multistatus xmlns:d="DAV:"/>'


def _text(exc: ToolError) -> str:
    return f"{exc.message} {exc.hint}"


@pytest.mark.parametrize(
    "value",
    [f"a\\b_shared_by_{OWNER_ID}", f"a/b_shared_by_{OWNER_ID}", ".", ".."],
)
def test_safe_segment_never_echoes_the_value(value: str) -> None:
    with pytest.raises(ToolError) as caught:
        caldav.safe_segment(value, "calendar")
    text = _text(caught.value)
    assert OWNER_ID not in text
    assert "_shared_by_" not in text
    if value in (".", ".."):
        assert repr(value) not in text


def test_the_url_of_a_task_list_refuses_without_the_value() -> None:
    """The task tools reach a list through ``calendar_url``; the refusal names no owner."""
    creds = Credentials(BASE, "alice", "app-password-test")
    with pytest.raises(ToolError) as caught:
        caldav.calendar_url(creds, f"a\\b_shared_by_{OWNER_ID}")
    assert OWNER_ID not in _text(caught.value)


@pytest.mark.anyio
async def test_a_backslash_uri_of_a_shared_calendar_stays_out_of_degraded() -> None:
    discovery = (FIXTURES / "caldav_calendars_207.xml").read_text(encoding="utf-8")
    shared = f"/remote.php/dav/calendars/alice/a%5Cb_shared_by_{OWNER_ID}/"
    discovery = discovery.replace("/remote.php/dav/calendars/alice/projekt%20alpha/", shared)
    assert shared in discovery, "the fixture still carries the calendar to replace"
    clients = NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, "alice", "app-password-test"),
    )
    with respx.mock(assert_all_called=True) as mock:
        mock.route(method="PROPFIND", url=HOME).mock(
            return_value=httpx.Response(
                207, text=discovery, headers={"Content-Type": "application/xml"}
            )
        )
        mock.route(method="REPORT", url=PERSONAL).mock(
            return_value=httpx.Response(
                207, text=EMPTY, headers={"Content-Type": "application/xml"}
            )
        )

        result = await calendar_tools.list_events(clients, start=WINDOW[0], end=WINDOW[1])

    assert result.get("degraded"), "the calendar with the bad URI is reported, not dropped"
    assert OWNER_ID not in repr(result)
    assert "_shared_by_" not in repr(result)

"""Which hosts a ChatGPT attachment may be downloaded from (issues 88 and 89, plan 41-05).

The download URL comes from the client, and account names under ``blob.core.windows.net``
can be registered by anyone. So every widening of the host check is exact: two more
built-in OpenAI accounts and an optional list of exact extra host names from
``NC_MCP_ATTACHMENT_HOSTS``. Every hostile variant is refused before any request leaves
the process, counted on the wire by a catch-all route that must stay uncalled.
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time

import httpx
import pytest
import respx
from test_files_upload import (
    DOCX,
    DOCX_BYTES,
    DOCX_URL,
    SERVER_CLOCK,
    TARGET,
    TARGET_URL,
    _OneShotStream,
    _update_stat_xml,
    _versions_xml,
)

from mcp_connector import config
from mcp_connector.errors import ToolError
from mcp_connector.nextcloud import NcClients
from mcp_connector.nextcloud.credentials import Credentials
from mcp_connector.tools import files as files_tools

BASE = "http://nc.test"
REFUSED = "is not an allowed ChatGPT file host"

# Copied by hand from the error messages in issues 88 and 89, not read from the product
# constant, so a typo in the product cannot make this test agree with itself.
ISSUE_88_HOST = "oaisdmntpreastus2.blob.core.windows.net"
ISSUE_89_HOST = "oaisdmntpreastus3.blob.core.windows.net"
EXTRA = "files.example.org"

#: Values of NC_MCP_ATTACHMENT_HOSTS of which each one discards the whole value. Imported
#: by the admin settings tests, so the form field and the variable share one list.
INVALID_HOST_VALUES: tuple[tuple[str, str], ...] = (
    ("wildcard", "*.blob.core.windows.net"),
    ("leading-dot", ".blob.core.windows.net"),
    ("scheme", "https://files.example.org"),
    ("port", "files.example.org:443"),
    ("path", "files.example.org/pfad"),
    ("trailing-dot", "files.example.org."),
    ("empty-label", "a..b.org"),
    ("single-label-localhost", "localhost"),
    ("single-label", "files"),
    ("ipv4", "127.0.0.1"),
    ("ipv6-bracket", "[::1]"),
    ("ipv6", "fe80::1"),
    ("non-ascii", "fil\u00e9s.example.org"),
    ("label-64", "a" * 64 + ".example.org"),
    ("name-over-253", ".".join(["a" * 60] * 4) + ".example.org"),
    ("one-bad-entry", "files.example.org, *.evil.test"),
    ("too-many", ",".join(f"h{i}.example.org" for i in range(21))),
    ("userinfo", "user@files.example.org"),
    ("percent", "%66iles.example.org"),
    ("inner-space", "files example.org"),
    ("hyphen-edge", "-files.example.org"),
    # Plan 42-01 (L-41-02): every spelling inet_aton reads as IPv4, not only dotted decimal.
    ("ipv4-hex-short", "127.0x1"),
    ("ipv4-hex-last-label", "1.2.3.0x4"),
    ("ipv4-hex-first-label", "0x7f.1"),
    ("ipv4-octal", "0177.0.0.1"),
    ("ipv4-short", "10.1"),
    ("ipv4-leading-zero", "1.2.3.04"),
    ("list-with-hex-ipv4", "a.example,1.2.3.0x4"),
    # Plan 42-01 (L-41-03): KELVIN SIGN lower-cases to an ASCII "k".
    ("kelvin-sign", "\u212aevil.example.com"),
    ("list-with-kelvin-sign", "ok.example,\u212aevil.example.com"),
)

#: The IP address spellings of INVALID_HOST_VALUES, each refused for being an address.
IPV4_SPELLINGS: tuple[tuple[str, str], ...] = tuple(
    (name, value)
    for name, value in INVALID_HOST_VALUES
    if name.startswith("ipv4-") or name == "list-with-hex-ipv4"
)


@pytest.fixture(autouse=True)
def _no_kein_ki_tag(monkeypatch: pytest.MonkeyPatch) -> None:
    import guard_routes

    guard_routes.patch_untagged(monkeypatch)


@pytest.fixture(autouse=True)
def _no_extra_hosts(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(config.ENV_ATTACHMENT_HOSTS, raising=False)


@pytest.fixture
def clients() -> NcClients:
    return NcClients(
        client=httpx.AsyncClient(follow_redirects=False),
        creds=Credentials(BASE, "alice", "app-password-test"),
    )


def _payload_response(data: bytes = b"attachment") -> httpx.Response:
    return httpx.Response(
        200, stream=_OneShotStream(data), headers={"Content-Length": str(len(data))}
    )


async def _upload(clients: NcClients, url: str) -> dict:
    return await files_tools.upload_attachment(
        clients, path=TARGET, download_url=url, file_id="file_test"
    )


async def _update(clients: NcClients, url: str) -> dict:
    return await files_tools.update_attachment(
        clients,
        path="/Docs/report.docx",
        etag='"caller-etag"',
        download_url=url,
        file_id="file_test",
        mime_type=DOCX,
    )


def _nextcloud_update_routes(mock: respx.MockRouter) -> None:
    mock.route(method="PROPFIND", url=DOCX_URL).mock(
        return_value=httpx.Response(
            207,
            headers=SERVER_CLOCK,
            text=_update_stat_xml('"caller-etag"', fileid="123", content_type=DOCX),
        )
    )
    mock.route(method="PUT", url=DOCX_URL).mock(
        return_value=httpx.Response(204, headers={"OC-ETag": '"new-etag"'})
    )
    mock.route(
        method="PROPFIND", url__regex=r".*/remote\.php/dav/versions/[^/]+/versions/123$"
    ).mock(
        side_effect=[
            httpx.Response(207, text=_versions_xml(1)),
            httpx.Response(207, text=_versions_xml(2)),
        ]
    )


# Test 1: the hosts of issues 88 and 89 are built in, the earlier ones stay.


@pytest.mark.anyio
@pytest.mark.parametrize(
    "host",
    [ISSUE_88_HOST, ISSUE_89_HOST, "oaisdmntprdenmarkeast.blob.core.windows.net"],
    ids=["issue-88-eastus2", "issue-89-eastus3", "denmarkeast"],
)
async def test_built_in_azure_host_is_accepted_by_files_upload(
    clients: NcClients, host: str
) -> None:
    url = f"https://{host}/chatgpt-upload/file-test?sig=test"
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(host=host).mock(return_value=_payload_response())
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await _upload(clients, url)
    assert source.call_count == 1


@pytest.mark.anyio
@pytest.mark.parametrize(
    "host", [ISSUE_88_HOST, ISSUE_89_HOST], ids=["issue-88-eastus2", "issue-89-eastus3"]
)
async def test_built_in_azure_host_is_accepted_by_files_update(
    clients: NcClients, host: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.setenv(config.ENV_FILES_UPDATE_ATTACHMENT, "on")
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(host=host).mock(
            return_value=httpx.Response(
                200,
                stream=_OneShotStream(DOCX_BYTES),
                headers={"Content-Length": str(len(DOCX_BYTES)), "Content-Type": DOCX},
            )
        )
        _nextcloud_update_routes(mock)
        result = await _update(clients, f"https://{host}/chatgpt-upload/file-test?sig=t")
    assert source.call_count == 1
    assert result["etag"] == '"new-etag"'


@pytest.mark.anyio
async def test_oaiusercontent_subdomain_stays_accepted(clients: NcClients) -> None:
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(host="files.oaiusercontent.com").mock(return_value=_payload_response())
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await _upload(clients, "https://files.oaiusercontent.com/file-test")
    assert source.call_count == 1


# Test 2: the hostile matrix, refused with zero requests to any source host.

HOSTILE_URLS: tuple[tuple[str, str], ...] = (
    ("substring-after-88", f"https://{ISSUE_88_HOST}.evil.test/f"),
    ("prefix-dash-88", f"https://evil-{ISSUE_88_HOST}/f"),
    ("prefix-char-89", f"https://x{ISSUE_89_HOST}/f"),
    ("substring-after-extra", f"https://{EXTRA}.evil.test/f"),
    ("prefix-extra", f"https://evil{EXTRA}/f"),
    ("subdomain-88", f"https://a.{ISSUE_88_HOST}/f"),
    ("subdomain-extra", f"https://sub.{EXTRA}/f"),
    ("parent-of-extra", "https://example.org/f"),
    ("eastus4", "https://oaisdmntpreastus4.blob.core.windows.net/f"),
    ("eastus-bare", "https://oaisdmntpreastus.blob.core.windows.net/f"),
    ("attacker-account", "https://attacker.blob.core.windows.net/f"),
    ("trailing-dot-88", f"https://{ISSUE_88_HOST}./f"),
    ("trailing-dot-extra", f"https://{EXTRA}./f"),
    ("cyrillic-e-88", "https://oaisdmntpr\u0435astus2.blob.core.windows.net/f"),
    ("punycode-88", "https://xn--oaisdmntprastus2-ign.blob.core.windows.net/f"),
    ("fullwidth-e-extra", "https://files.\uff45xample.org/f"),
    ("fullwidth-dot-extra", "https://files\uff0eexample.org/f"),
    ("port-8443", f"https://{ISSUE_88_HOST}:8443/f"),
    ("port-80", f"https://{EXTRA}:80/f"),
    ("port-0", f"https://{ISSUE_89_HOST}:0/f"),
    ("port-99999", f"https://{ISSUE_89_HOST}:99999/f"),
    ("scheme-http", f"http://{ISSUE_88_HOST}/f"),
    ("scheme-ftp", f"ftp://{EXTRA}/f"),
    ("scheme-relative", f"//{ISSUE_88_HOST}/f"),
    ("scheme-one-slash", f"https:/{ISSUE_88_HOST}/f"),
    ("userinfo-before", f"https://evil.test@{ISSUE_88_HOST}/f"),
    ("userinfo-after", f"https://{ISSUE_88_HOST}@evil.test/f"),
    ("userinfo-backslash", f"https://evil.test\\@{EXTRA}/f"),
    ("percent-encoded", "https://%6f%61isdmntpreastus2.blob.core.windows.net/f"),
    ("fragment", f"https://{ISSUE_89_HOST}/f#x"),
    ("ipv4-literal", "https://20.60.0.1/f"),
    ("ipv6-literal", "https://[::1]/f"),
)


@pytest.mark.anyio
@pytest.mark.parametrize("extra", ["", EXTRA], ids=["no-extra", "extra-set"])
@pytest.mark.parametrize("url", [u for _, u in HOSTILE_URLS], ids=[i for i, _ in HOSTILE_URLS])
async def test_hostile_variant_is_refused_before_any_request(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch, url: str, extra: str
) -> None:
    if extra:
        monkeypatch.setenv(config.ENV_ATTACHMENT_HOSTS, extra)
    monkeypatch.setenv(config.ENV_FILES_UPDATE, "on")
    monkeypatch.setenv(config.ENV_FILES_UPDATE_ATTACHMENT, "on")
    with respx.mock(assert_all_called=False) as mock:
        nextcloud = mock.route(host="nc.test").mock(return_value=httpx.Response(500))
        anywhere = mock.route().mock(return_value=_payload_response())
        for call in (_upload, _update):
            with pytest.raises(ToolError) as excinfo:
                await call(clients, url)
            assert REFUSED in excinfo.value.message
    assert anywhere.call_count == 0
    assert nextcloud.call_count == 0


# Test 3: an exact extra host is accepted only while the variable names it.


@pytest.mark.anyio
@pytest.mark.parametrize(
    "url",
    [f"https://{EXTRA}/x", "https://FILES.Example.ORG/x", f"https://{EXTRA}:443/x"],
    ids=["plain", "mixed-case", "port-443"],
)
async def test_extra_host_is_accepted_only_when_configured(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    with respx.mock(assert_all_called=False) as mock:
        anywhere = mock.route().mock(return_value=httpx.Response(500))
        with pytest.raises(ToolError) as excinfo:
            await _upload(clients, url)
        assert REFUSED in excinfo.value.message
    assert anywhere.call_count == 0

    monkeypatch.setenv(config.ENV_ATTACHMENT_HOSTS, f"other.example.net, {EXTRA}")
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(host=EXTRA).mock(return_value=_payload_response())
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await _upload(clients, url)
    assert source.call_count == 1


@pytest.mark.anyio
async def test_refusal_hint_names_the_admin_setting(clients: NcClients) -> None:
    with pytest.raises(ToolError) as excinfo:
        await _upload(clients, f"https://{EXTRA}/x")
    assert "NC_MCP_ATTACHMENT_HOSTS" in (excinfo.value.hint or "")
    assert "sig" not in excinfo.value.message


# Test 4: the one rule for the extra list, fail closed.


@pytest.mark.parametrize("raw", ["", "   ", " , ,"], ids=["empty", "blank", "commas"])
def test_empty_value_means_no_extra_host(raw: str) -> None:
    assert config.attachment_hosts({config.ENV_ATTACHMENT_HOSTS: raw}) == frozenset()


def test_unset_value_means_no_extra_host() -> None:
    assert config.attachment_hosts({}) == frozenset()


def test_list_is_split_trimmed_lowercased_and_deduplicated() -> None:
    raw = "files.example.org, Other.Example.NET ,files.example.org"
    assert config.attachment_hosts({config.ENV_ATTACHMENT_HOSTS: raw}) == frozenset(
        {"files.example.org", "other.example.net"}
    )


def test_ascii_punycode_name_is_allowed() -> None:
    raw = "xn--fls-hoa.example.org"
    assert config.attachment_hosts({config.ENV_ATTACHMENT_HOSTS: raw}) == frozenset({raw})


def test_twenty_entries_are_the_most_allowed() -> None:
    raw = ",".join(f"h{i}.example.org" for i in range(20))
    assert len(config.attachment_hosts({config.ENV_ATTACHMENT_HOSTS: raw})) == 20


@pytest.mark.parametrize(
    "raw", [v for _, v in INVALID_HOST_VALUES], ids=[i for i, _ in INVALID_HOST_VALUES]
)
def test_one_invalid_entry_discards_the_whole_value(
    raw: str, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.WARNING, logger="mcp_connector.config"):
        hosts = config.attachment_hosts({config.ENV_ATTACHMENT_HOSTS: raw})
    assert hosts == frozenset()
    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    text = warnings[0].getMessage()
    assert "NC_MCP_ATTACHMENT_HOSTS" in text
    for entry in raw.split(","):
        if entry.strip():
            assert entry.strip() not in text


@pytest.mark.parametrize(
    "raw", [v for _, v in INVALID_HOST_VALUES], ids=[i for i, _ in INVALID_HOST_VALUES]
)
def test_parser_gives_a_reason_without_the_value(raw: str) -> None:
    hosts, reason = config.parse_attachment_hosts(raw)
    assert hosts == frozenset()
    assert reason
    assert raw.strip() not in reason


@pytest.mark.parametrize("raw", [v for _, v in IPV4_SPELLINGS], ids=[i for i, _ in IPV4_SPELLINGS])
def test_every_ipv4_spelling_is_refused_as_an_address(raw: str) -> None:
    hosts, reason = config.parse_attachment_hosts(raw)
    assert hosts == frozenset()
    assert reason == "an entry looks like an IP address, only host names are allowed"


@pytest.mark.parametrize(
    "raw",
    ["\u212aevil.example.com", "ok.example,\u212aevil.example.com", "\u212a.example.com"],
    ids=["kelvin-first", "kelvin-second-entry", "kelvin-whole-label"],
)
def test_non_ascii_is_refused_before_lower_casing(raw: str) -> None:
    # "\u212a".lower() is the ASCII "k"; checked after lower-casing it would slip through.
    assert "\u212a".lower() == "k"
    hosts, reason = config.parse_attachment_hosts(raw)
    assert hosts == frozenset()
    assert reason == "an entry contains a character outside ASCII"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (ISSUE_88_HOST.upper(), ISSUE_88_HOST),
        ("xn--bcher-kva.example", "xn--bcher-kva.example"),
        ("files.example.co", "files.example.co"),
        ("cdn.example.xn--p1ai", "cdn.example.xn--p1ai"),
    ],
    ids=["mixed-case-azure", "punycode-label", "short-tld", "punycode-tld"],
)
def test_host_names_with_a_letter_tld_stay_accepted(raw: str, expected: str) -> None:
    assert config.parse_attachment_hosts(raw) == (frozenset({expected}), None)


def test_repeats_do_not_count_towards_the_limit() -> None:
    names = [f"h{i}.example.org" for i in range(20)]
    raw = ",".join(names + [name.upper() for name in names])
    hosts, reason = config.parse_attachment_hosts(raw)
    assert reason is None
    assert hosts == frozenset(names)


def test_entry_limit_comes_before_any_label_check(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    real = config._host_entry_reason

    def counting(entry: str) -> str | None:
        calls.append(entry)
        return real(entry)

    monkeypatch.setattr(config, "_host_entry_reason", counting)
    raw = ",".join(f"h{i}.example" for i in range(200_000))
    assert config.parse_attachment_hosts(raw) == (frozenset(), "more than 20 entries")
    assert calls == []


class _CountingParts(list):
    """The parts of a split value, counting how many of them the parser reads."""

    read = 0

    def __iter__(self):  # type: ignore[override]
        for part in super().__iter__():
            _CountingParts.read += 1
            yield part


class _CountingValue(str):
    __slots__ = ()

    def split(self, sep=None, maxsplit=-1):  # type: ignore[override]
        return _CountingParts(super().split(sep, maxsplit))


def test_parser_stops_reading_at_the_twenty_first_unique_entry() -> None:
    # 20 unique names, each repeated once, then the 21st unique one and 1979 more: the
    # parser may read the 41 parts up to the 21st unique entry and not one part further.
    names = [f"h{i}.example" for i in range(20)]
    tail = [f"t{i}.example" for i in range(1980)]
    _CountingParts.read = 0
    raw = _CountingValue(",".join(names + names + tail))
    assert config.parse_attachment_hosts(raw) == (frozenset(), "more than 20 entries")
    assert _CountingParts.read == 41


def test_entry_limit_check_is_linear() -> None:
    # Before plan 42-01 the deduplication searched a list: 20000 entries took ~2.7 s, so
    # 200000 would take minutes. A linear check needs a few milliseconds.
    raw = ",".join(f"h{i}.example" for i in range(200_000))
    start = time.perf_counter()
    hosts, reason = config.parse_attachment_hosts(raw)
    elapsed = time.perf_counter() - start
    assert (hosts, reason) == (frozenset(), "more than 20 entries")
    assert elapsed < 1.0


# Test 5: read per call from the process environment, not fixed at import.


@pytest.mark.anyio
async def test_list_follows_the_environment_without_reimport(
    clients: NcClients, monkeypatch: pytest.MonkeyPatch
) -> None:
    url = f"https://{EXTRA}/x"
    monkeypatch.setenv(config.ENV_ATTACHMENT_HOSTS, EXTRA)
    with respx.mock(assert_all_called=True) as mock:
        source = mock.get(host=EXTRA).mock(return_value=_payload_response())
        mock.route(method="PUT", url=TARGET_URL).mock(return_value=httpx.Response(201))
        await _upload(clients, url)
    assert source.call_count == 1

    monkeypatch.delenv(config.ENV_ATTACHMENT_HOSTS)
    with respx.mock(assert_all_called=False) as mock:
        anywhere = mock.route().mock(return_value=httpx.Response(500))
        with pytest.raises(ToolError):
            await _upload(clients, url)
    assert anywhere.call_count == 0


# Test 6: what the attachment mode takes, read from tools/list of the in-memory client in a
# fresh interpreter (the switches are read at import), not from the source of the tools.

_WIRE_TOOLS = """
import asyncio, json
from mcp import Client
from mcp_connector.server import mcp

async def main():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.list_tools()
    return {tool.name: tool.description for tool in result.tools}

print(json.dumps(asyncio.run(main())))
"""

_FILES_SWITCHES = ("NC_MCP_FILES_UPDATE", "NC_MCP_FILES_UPDATE_ATTACHMENT")


def _wire_descriptions(files_update: str, attachment: str) -> dict[str, str]:
    env = {
        key: value
        for key, value in os.environ.items()
        if key not in _FILES_SWITCHES and key != "NC_MCP_DISABLED_TOOLS"
    }
    env.update(
        {
            "PYTHONUTF8": "1",
            "NC_MCP_FILES_UPDATE": files_update,
            "NC_MCP_FILES_UPDATE_ATTACHMENT": attachment,
        }
    )
    done = subprocess.run(  # noqa: S603 - the interpreter of this test run, a fixed snippet
        [sys.executable, "-c", _WIRE_TOOLS],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_files_upload_says_attachment_mode_takes_only_path_and_file() -> None:
    description = _wire_descriptions("off", "off")["files_upload"]
    assert "ChatGPT attachment (then only path and file; the type comes from it)." in description


def test_files_update_with_attachment_says_only_path_etag_and_file() -> None:
    description = _wire_descriptions("on", "on")["files_update"]
    assert "With file, send only path, etag and file." in description


def test_text_files_update_does_not_speak_of_attachments() -> None:
    """The text variant has no file parameter, so it keeps its wording of before 41-05."""
    description = _wire_descriptions("on", "off")["files_update"]
    assert description.startswith(
        "Replace an existing UTF-8 text file only when its ETag still matches."
    )
    assert "etag and file" not in description
    assert "ChatGPT" not in description

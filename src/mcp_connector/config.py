"""Environment parsing (D-11, D-12), base URL normalisation and mode selection.

Four credential modes exist and they are mutually exclusive, because a server that can
fall back from one identity source to another has no identity source at all:

===================  =========================================  ==================================
Mode                 Selected by                                Nextcloud credentials
===================  =========================================  ==================================
stdio                no transport headers exist at all          environment (D-11)
exapp                ``APP_ID`` and ``APP_SECRET`` are set      the user id in the AppAPI header
http_passthrough     headers present, no static bearer set      Basic credentials of the request
http_static_bearer   ``NC_MCP_STATIC_BEARER`` is set            environment, guarded by the bearer
===================  =========================================  ==================================

The AppAPI variables are the one group here without the ``NC_MCP_`` prefix: ``APP_ID``,
``APP_SECRET``, ``APP_VERSION``, ``AA_VERSION``, ``APP_HOST``, ``APP_PORT``,
``APP_PERSISTENT_STORAGE``, ``HP_SHARED_KEY``, ``HP_EXAPP_SOCK`` and ``NEXTCLOUD_URL``
are dictated by the AppAPI deploy daemon, which injects them into the container. Renaming
them here would mean renaming them in a component we do not own.

``select_mode`` is a pure function of the environment plus the request headers, so every
branch is testable without a server. The remaining helpers here feed the transport
hardening of ``entry_http`` (allowed hosts, DNS rebinding protection).
"""

import logging
import os
import secrets
import stat
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from .errors import ToolError
from .nextcloud.credentials import Credentials

logger = logging.getLogger("mcp_connector.config")

ENV_URL = "NC_MCP_URL"
ENV_USER = "NC_MCP_USER"
ENV_APP_PASSWORD = "NC_MCP_APP_PASSWORD"  # noqa: S105 - the env var name, not a secret

ENV_ALLOWED_HOSTS = "NC_MCP_ALLOWED_HOSTS"
ENV_STATIC_BEARER = "NC_MCP_STATIC_BEARER"
ENV_DISABLE_DNS_REBINDING = "NC_MCP_DISABLE_DNS_REBINDING_PROTECTION"
ENV_PUBLIC_URL = "NC_MCP_PUBLIC_URL"
ENV_TALK_SEND = "NC_MCP_TALK_SEND"
ENV_FILES_ROOT = "NC_MCP_FILES_ROOT"
ENV_FILES_UPDATE = "NC_MCP_FILES_UPDATE"
ENV_FILES_UPDATE_ATTACHMENT = "NC_MCP_FILES_UPDATE_ATTACHMENT"
ENV_FILES_MOVE = "NC_MCP_FILES_MOVE"
ENV_ATTACHMENT_HOSTS = "NC_MCP_ATTACHMENT_HOSTS"
ENV_TASKS_UPDATE = "NC_MCP_TASKS_UPDATE"
ENV_NOTES_UPDATE = "NC_MCP_NOTES_UPDATE"
ENV_PROFILE_FIELDS_READ = "NC_MCP_PROFILE_FIELDS_READ"
ENV_FORMS = "NC_MCP_FORMS"
# Comma separated tool bundle names whose tools are not registered (issue #15).
ENV_DISABLED_TOOLS = "NC_MCP_DISABLED_TOOLS"

# The audit log of phase 18. The first one is the switch the whole feature hangs on (D-14),
# the other two move the two limits of the store (D-09). All three read by the three
# functions at the end of this module.
ENV_AUDIT_LOG = "NC_MCP_AUDIT_LOG"
ENV_AUDIT_RETENTION_DAYS = "NC_MCP_AUDIT_RETENTION_DAYS"
ENV_AUDIT_MAX_BYTES = "NC_MCP_AUDIT_MAX_BYTES"

# The AppAPI deploy environment. The names come from AppAPI, see the module docstring.
ENV_APP_ID = "APP_ID"
ENV_APP_SECRET = "APP_SECRET"  # noqa: S105 - the env var name, not a secret
ENV_APP_VERSION = "APP_VERSION"
ENV_AA_VERSION = "AA_VERSION"
ENV_APP_HOST = "APP_HOST"
ENV_APP_PORT = "APP_PORT"
ENV_APP_PERSISTENT_STORAGE = "APP_PERSISTENT_STORAGE"
ENV_HP_SHARED_KEY = "HP_SHARED_KEY"  # the env var name, not a secret
ENV_HP_EXAPP_SOCK = "HP_EXAPP_SOCK"
ENV_NEXTCLOUD_URL = "NEXTCLOUD_URL"

# Standalone OAuth deployment (``nc-mcp-oauth``): the MCP authorization server of this app
# without AppAPI, with the browser identity of an OIDC single sign-on. Nextcloud is
# ``NC_MCP_URL`` and the public address is ``NC_MCP_PUBLIC_URL``, as in the other modes.
ENV_AUTH_MODE = "NC_MCP_AUTH_MODE"
AUTH_MODE_OAUTH = "oauth"
ENV_OAUTH_STORAGE_DIR = "NC_MCP_OAUTH_STORAGE_DIR"
ENV_OAUTH_DATA_KEY_FILE = "NC_MCP_OAUTH_DATA_KEY_FILE"
ENV_OIDC_ISSUER = "NC_MCP_OIDC_ISSUER"
ENV_OIDC_CLIENT_ID = "NC_MCP_OIDC_CLIENT_ID"
ENV_OIDC_CLIENT_SECRET_FILE = "NC_MCP_OIDC_CLIENT_SECRET_FILE"  # noqa: S105 - a variable name
ENV_OIDC_PROVIDER_ID = "NC_MCP_OIDC_PROVIDER_ID"
ENV_OIDC_MAPPING = "NC_MCP_OIDC_MAPPING"
ENV_OIDC_ALGORITHMS = "NC_MCP_OIDC_ALGORITHMS"
ENV_TRUST_FORWARDED_FOR = "NC_MCP_TRUST_FORWARDED_FOR"
ENV_BIND_HOST = "NC_MCP_BIND_HOST"
ENV_BIND_PORT = "NC_MCP_BIND_PORT"

# The token exchange path of milestone v1.6 (CONF-01, EXCH-*, MAP-01). It gets a namespace
# of its own because it is a second verification path next to the tokens this server issues
# itself, and one prefix has to show which variables arm a foreign issuer. The switch
# stands first and the path is off without it; the other nine are read by
# ``oauth/chain.load_exchange_config`` and by nothing in this module.
ENV_EXCHANGE_ENABLED = "NC_MCP_EXCHANGE_ENABLED"
ENV_EXCHANGE_ISSUER = "NC_MCP_EXCHANGE_ISSUER"
ENV_EXCHANGE_JWKS_URI = "NC_MCP_EXCHANGE_JWKS_URI"
ENV_EXCHANGE_JWKS_ORIGIN = "NC_MCP_EXCHANGE_JWKS_ORIGIN"
ENV_EXCHANGE_AUDIENCE = "NC_MCP_EXCHANGE_AUDIENCE"
ENV_EXCHANGE_AZP = "NC_MCP_EXCHANGE_AZP"
ENV_EXCHANGE_ACCOUNT_CLAIM = "NC_MCP_EXCHANGE_ACCOUNT_CLAIM"
ENV_EXCHANGE_ALGORITHMS = "NC_MCP_EXCHANGE_ALGORITHMS"
#: Which mapping profile of ``oauth/mapping.py`` turns the checked claim set of an exchanged
#: token into the canonical Nextcloud principal (MAP-01). The default is
#: :data:`DEFAULT_EXCHANGE_MAPPING`, documented there with its reasoning.
ENV_EXCHANGE_MAPPING = "NC_MCP_EXCHANGE_MAPPING"
#: The positive numeric id of the ``user_oidc`` provider the sub profile derives account ids
#: with. It belongs to that profile alone and has no default: set next to the account id
#: profile it is refused, because a value nobody reads is a half state.
ENV_EXCHANGE_OIDC_PROVIDER_ID = "NC_MCP_EXCHANGE_OIDC_PROVIDER_ID"

#: Which claim of an exchanged token names the account, unless an operator configures
#: another one. ``sub`` is the only claim Keycloak writes into every exchanged token and the
#: one phase 21 already checks the shape of, so it is the single value that can be defaulted
#: without guessing. Every other candidate, ``preferred_username`` first among them, hangs on
#: one of the four F13 answers that are still open, which is why the claim is configuration
#: here and not a constant in the mapping code of phase 23.
DEFAULT_EXCHANGE_ACCOUNT_CLAIM = "sub"

#: The mapping profile an armed path takes when none is configured: the value of the
#: configured claim is taken unchanged as the canonical account id (``account_id_v1`` in
#: ``oauth/mapping.py``). That is the case in which the provider carries the canonical
#: Nextcloud id itself, and it is the assumption an installation without an answer to the
#: open F13 questions is least wrong with: it invents nothing, derives nothing and is the
#: LDAP-capable profile, in which a login name never occurs. The name stands here as a
#: string and not as an import, because ``config`` imports nothing from ``oauth``; a test
#: holds it against the constant of the mapping module so the two cannot drift apart.
DEFAULT_EXCHANGE_MAPPING = "account_id_v1"

#: Every name of the namespace, the switch included. This is the collection
#: ``oauth/chain.load_exchange_config`` holds a disarmed process against, so a configured but
#: unswitched path refuses to start instead of running half (T-22-02). A list kept by hand in
#: two places falls apart, so it stands here once and nowhere else.
EXCHANGE_VARIABLES: tuple[str, ...] = (
    ENV_EXCHANGE_ENABLED,
    ENV_EXCHANGE_ISSUER,
    ENV_EXCHANGE_JWKS_URI,
    ENV_EXCHANGE_JWKS_ORIGIN,
    ENV_EXCHANGE_AUDIENCE,
    ENV_EXCHANGE_AZP,
    ENV_EXCHANGE_ACCOUNT_CLAIM,
    ENV_EXCHANGE_ALGORITHMS,
    ENV_EXCHANGE_MAPPING,
    ENV_EXCHANGE_OIDC_PROVIDER_ID,
)

Mode = Literal["stdio", "exapp", "oauth", "http_passthrough", "http_static_bearer"]

#: Used as issuer and resource server URL in the static bearer mode. It is only ever a
#: self-reference for the RFC 9728 discovery document, never a place we send secrets to.
DEFAULT_PUBLIC_URL = "http://127.0.0.1:8765"

#: What the SDK allows when no allowlist is configured. Spelled out instead of relying on
#: the SDK default, because a silent default is what produces a 421 nobody can explain.
LOCALHOST_NAMES = ("127.0.0.1", "localhost", "[::1]")

#: The spellings that arm a switch, and the ones that disarm it. Deliberately identical to
#: the two sets of ``exapp/config_values.py`` and of ``oauth/registry.py``, and held equal by
#: a test: a value that arms a switch in the environment has to arm the same switch when it
#: comes out of the admin form, or an administrator debugs a difference nobody wrote down.
#: Spelled here instead of imported, because ``exapp/config_values.py`` imports this module
#: and a shared constant in the other direction would be a circular import.
_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off"})

#: The two limits of the audit store, repeated here instead of imported, and the direction
#: was measured before it was written down rather than assumed. ``audit/store.py`` itself
#: imports nothing but the standard library and never this module, but a submodule cannot be
#: imported without its package, and ``audit/__init__.py`` does import this one. A
#: ``from .audit import store`` here would therefore close a ring that survives today only
#: because ``audit/__init__`` reads ``config`` at call time and because the import system
#: falls back to ``sys.modules`` for a partially initialised submodule. That is a property of
#: two files that nobody would think to keep, so the direction stays clean and the two
#: numbers stand twice. The place they are justified in is ``audit/store.py`` (D-09: 180 days
#: sits exactly on the floor AUDIT-03 asks for, 100 MB generously above it so the window and
#: not the size is what usually bites), and ``tests/unit/test_config.py`` holds both pairs
#: equal so the copy cannot drift away from the original.
AUDIT_RETENTION_DAYS = 180
AUDIT_SIZE_LIMIT_BYTES = 100_000_000

#: The floor under the retention window. AUDIT-03 asks that the window can *reach* 180 days,
#: so a smaller value is not a preference but a configuration that breaks the requirement,
#: and it is refused instead of applied. Larger is allowed: keeping longer than asked is the
#: administrator's decision and no requirement of ours stands against it.
AUDIT_RETENTION_FLOOR = 180

#: The floor under the upper bound. A mistyped size that lands at a few bytes would sweep
#: every row away again the moment it was written, which looks exactly like a log that does
#: not work, so anything below one megabyte keeps the default instead.
AUDIT_SIZE_LIMIT_FLOOR = 1_000_000

#: Where the OAuth store goes when this process was not started by the AppAPI deploy
#: daemon, which is the ``--manual`` development mode and nothing else. Relative to the
#: working directory and git ignored, because the file holds encrypted app passwords.
DEV_STORAGE_DIR = ".nc-mcp-dev-storage"

REDIRECT_HINT = "Your Nextcloud URL redirects; use the final URL, including https and any subpath."

_URL_HINT = (
    f"Set {ENV_URL} to the full base URL of your Nextcloud, for example "
    "https://cloud.example.com or https://example.com/nextcloud."
)

_EXAPP_HINT = (
    f"{ENV_APP_ID}, {ENV_APP_SECRET}, {ENV_APP_VERSION} and {ENV_NEXTCLOUD_URL} are set by the "
    "AppAPI deploy daemon when it starts the container. A missing one means the process was "
    "started by hand: register the ExApp with 'occ app_api:app:register' and take the values "
    "from that registration."
)

_STORAGE_HINT = (
    f"{ENV_APP_PERSISTENT_STORAGE} is the mount point of the volume AppAPI creates for this "
    "app (nc_app_<appid>_data). The deploy daemon sets it and mounts the volume writable for "
    "uid 10001. Check the volume of the container and the value in the deploy environment; "
    "without it every authorization would be lost on the next restart."
)


@dataclass(frozen=True, slots=True, repr=False)
class ExAppSettings:
    """The AppAPI identity of this process: who we are and where Nextcloud lives.

    Masked like :class:`~mcp_connector.nextcloud.credentials.Credentials`: ``app_secret``
    is a bearer equivalent secret whose disclosure allows impersonating every user of the
    instance, so it never appears in a traceback or in the repr of a container (T-02-03).
    """

    app_id: str
    app_secret: str
    app_version: str
    aa_version: str
    base_url: str

    def __repr__(self) -> str:
        return (
            f"ExAppSettings(app_id={self.app_id!r}, app_version={self.app_version!r}, "
            f"aa_version={self.aa_version!r}, base_url={self.base_url!r}, app_secret='***')"
        )


def normalize_base_url(raw: str) -> str:
    """Strip whitespace and trailing slashes, keep a subpath, require http or https."""
    candidate = (raw or "").strip().rstrip("/")
    if not candidate:
        raise ToolError(message=f"{ENV_URL} is empty.", hint=_URL_HINT)

    try:
        parts = urlsplit(candidate)
        # Read once so an out of range or non numeric port is refused here and not on the
        # first request that builds a URL from this value.
        _ = parts.port
    except ValueError:
        raise ToolError(message=f"{ENV_URL} is not a valid URL.", hint=_URL_HINT) from None
    if parts.scheme not in ("http", "https"):
        raise ToolError(
            message=f"{ENV_URL} must start with http:// or https:// (got {candidate!r}).",
            hint=_URL_HINT,
        )
    if not parts.netloc:
        raise ToolError(
            message=f"{ENV_URL} has no host ({candidate!r}).",
            hint=_URL_HINT,
        )
    if parts.username or parts.password:
        # The value neither belongs in a URL nor in this message: base_url is logged with
        # its full value in exapp/status.py, so a password in there would end up in the
        # log of a failed progress push (IN-04). This project takes credentials from
        # NC_MCP_USER and NC_MCP_APP_PASSWORD, or from the AppAPI header, never from here.
        raise ToolError(
            message=f"{ENV_URL} carries credentials in the URL.",
            hint=_URL_HINT,
        )
    return candidate


def load_base_url(env: Mapping[str, str] | None = None) -> str:
    """The configured Nextcloud instance. Needed in every mode, including passthrough."""
    source = os.environ if env is None else env
    return normalize_base_url(_required(source, ENV_URL))


def normalize_files_root(raw: str) -> str:
    """Normalize the optional Nextcloud directory exposed to the file tools."""
    candidate = (raw or "/").strip() or "/"
    if "\\" in candidate or any(ord(char) < 32 or ord(char) == 127 for char in candidate):
        raise ToolError(
            message=f"{ENV_FILES_ROOT} contains an invalid path.",
            hint=(
                "Use a Nextcloud path such as /Documents/AI, without backslashes "
                "or control characters."
            ),
        )
    if not candidate.startswith("/"):
        raise ToolError(
            message=f"{ENV_FILES_ROOT} must start with '/'.",
            hint="Use a Nextcloud path such as /Documents/AI.",
        )
    segments: list[str] = []
    for segment in candidate.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            raise ToolError(
                message=f"{ENV_FILES_ROOT} must stay inside the user's files.",
                hint="Parent references are not allowed; choose an absolute directory path.",
            )
        segments.append(segment)
    return "/" + "/".join(segments)


def files_root(env: Mapping[str, str] | None = None) -> str:
    """Return the configured virtual root for every Nextcloud file operation."""
    source = os.environ if env is None else env
    return normalize_files_root(source.get(ENV_FILES_ROOT, "/"))


def disabled_bundles(known: Iterable[str], env: Mapping[str, str] | None = None) -> frozenset[str]:
    """Return the tool bundles ``NC_MCP_DISABLED_TOOLS`` switches off, empty when unset.

    The switch shrinks the tool surface a model sees, it is not an access control: search,
    fetch and prepare_context still reach the content of a switched off bundle. A name that
    is not a bundle stops the start instead of being ignored, and so does a value that
    switches every bundle off, because a server without tools is a misconfiguration.
    """
    source = os.environ if env is None else env
    valid = sorted(known)
    names = frozenset(
        entry.strip().lower()
        for entry in source.get(ENV_DISABLED_TOOLS, "").split(",")
        if entry.strip()
    )
    unknown = sorted(names - set(valid))
    if unknown:
        raise ToolError(
            message=f"{ENV_DISABLED_TOOLS} names unknown tool bundles: {', '.join(unknown)}.",
            hint=f"Valid bundle names: {', '.join(valid)}. Separate them with commas.",
        )
    if valid and names >= set(valid):
        raise ToolError(
            message=f"{ENV_DISABLED_TOOLS} switches every tool bundle off.",
            hint="Unset the variable or leave at least one bundle on.",
        )
    return names


def load_stdio_credentials(env: Mapping[str, str] | None = None) -> Credentials:
    """Build credentials from the environment, naming any missing variable."""
    source = os.environ if env is None else env
    base_url = load_base_url(source)
    user = _required(source, ENV_USER)
    secret = _required(source, ENV_APP_PASSWORD)
    return Credentials(base_url=base_url, user=user, secret=secret)


def select_mode(
    env: Mapping[str, str] | None = None,
    *,
    headers: Mapping[str, str] | None = None,
) -> Mode:
    """Return the one credential mode that applies to this call.

    ``headers is None`` means the transport has none (stdio, in-memory client), and no
    environment variable can turn such a process into an HTTP mode.
    """
    source = os.environ if env is None else env
    if headers is None:
        return "stdio"
    # The ExApp mode wins over the static bearer on purpose: a process deployed by AppAPI
    # has APP_SECRET from the deploy environment, so a process that carries both is a
    # misconfiguration. entry_exapp rejects that combination at startup with exit code 2
    # instead of resolving it silently per request (D-27, no silent fallbacks).
    if exapp_configured(source):
        return "exapp"
    # The standalone OAuth entry point refuses to start next to a static bearer or an
    # ExApp environment, so this branch never has to choose between them at runtime.
    if oauth_configured(source):
        return "oauth"
    if static_bearer(source):
        return "http_static_bearer"
    return "http_passthrough"


def oauth_configured(env: Mapping[str, str] | None = None) -> bool:
    """Whether this process is the standalone OAuth deployment (``NC_MCP_AUTH_MODE=oauth``).

    An explicit switch and not a guess from the OIDC variables: the credential source of
    every tool call depends on it, so a half-configured environment must not select it.
    """
    source = os.environ if env is None else env
    return (source.get(ENV_AUTH_MODE) or "").strip().lower() == AUTH_MODE_OAUTH


def static_bearer(env: Mapping[str, str] | None = None) -> str | None:
    """The configured static bearer, or ``None`` when the variable is unset or blank."""
    source = os.environ if env is None else env
    return (source.get(ENV_STATIC_BEARER) or "").strip() or None


def exapp_configured(env: Mapping[str, str] | None = None) -> bool:
    """True when this process was deployed as an ExApp, by the same rule as the bearer.

    A blank value counts as unset: an empty ``APP_SECRET`` in a compose file is a typo,
    not a request to authenticate everyone.
    """
    source = os.environ if env is None else env
    app_id = (source.get(ENV_APP_ID) or "").strip()
    app_secret = (source.get(ENV_APP_SECRET) or "").strip()
    return bool(app_id) and bool(app_secret)


def exapp_settings(env: Mapping[str, str] | None = None) -> ExAppSettings:
    """Read the AppAPI deploy environment, naming any variable that is missing.

    ``AA_VERSION`` is the one optional value: HaRP writes a hard coded placeholder into
    that header anyway, and nothing in this project evaluates it (pitfall 8).
    """
    source = os.environ if env is None else env
    raw_url = (source.get(ENV_NEXTCLOUD_URL) or "").strip() or (source.get(ENV_URL) or "").strip()
    if not raw_url:
        raise ToolError(message=f"{ENV_NEXTCLOUD_URL} is not set.", hint=_EXAPP_HINT)
    return ExAppSettings(
        app_id=_required_exapp(source, ENV_APP_ID),
        app_secret=_required_exapp(source, ENV_APP_SECRET),
        app_version=_required_exapp(source, ENV_APP_VERSION),
        aa_version=(source.get(ENV_AA_VERSION) or "").strip(),
        base_url=normalize_base_url(raw_url),
    )


def public_url(env: Mapping[str, str] | None = None) -> str:
    """Public base URL of this MCP server, used for the bearer discovery document."""
    source = os.environ if env is None else env
    return (source.get(ENV_PUBLIC_URL) or "").strip().rstrip("/") or DEFAULT_PUBLIC_URL


def trust_forwarded_for(env: Mapping[str, str] | None = None) -> bool:
    """Whether the throttle may take the client address from ``X-Forwarded-For``.

    Behind HaRP the peer of every request is the proxy, so the forwarded address is the
    only value that tells two callers apart, and the ExApp keeps reading it. A standalone
    deployment may be reachable without a proxy in front, and then the header is whatever
    the caller wrote: reading it would let one source spend the limit of every other. So
    the default flips with the mode, and ``NC_MCP_TRUST_FORWARDED_FOR`` decides it for a
    deployment that does run behind a proxy (or for an ExApp that must not).
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_TRUST_FORWARDED_FOR) or "").strip().lower()
    if not value:
        return not oauth_configured(source)
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is %r, which is neither true nor false. The forwarded address is %s.",
        ENV_TRUST_FORWARDED_FOR,
        value,
        "read" if not oauth_configured(source) else "ignored",
    )
    return not oauth_configured(source)


def sign_in_host(env: Mapping[str, str] | None = None) -> str:
    """The host where a user signs in to Nextcloud, as the browser pages name it.

    In the ExApp the app lives under the Nextcloud domain, so that is the public address of
    this app. The standalone OAuth deployment runs on a host of its own, and there the pages
    have to name the Nextcloud (``NC_MCP_URL``): the sign in, and the password prompt the
    pages warn about, happen there and not here. Never read from a request (T-03-02).
    """
    source = os.environ if env is None else env
    configured = public_url(source)
    if oauth_configured(source):
        nextcloud = (source.get(ENV_URL) or "").strip()
        if nextcloud:
            configured = nextcloud
    return urlsplit(configured).netloc or configured


def persistent_storage(env: Mapping[str, str] | None = None) -> Path:
    """Return the directory the OAuth store writes into, or say what is missing.

    Fail closed in the ExApp mode (pitfall 12, T-03-15): AppAPI creates the volume and
    passes its mount point, so a missing variable, a missing directory or a read only
    mount is a deployment error that must stop the start. It is never a directory this
    process may invent, because a store on the container filesystem answers every
    question correctly until the first restart and then loses every authorization.

    Outside the ExApp mode there is no volume and no daemon: the ``--manual`` development
    mode falls back into a git ignored directory of the working tree. That branch is named
    in the log instead of being a silent default, because a production process that ever
    reaches it is misconfigured.
    """
    source = os.environ if env is None else env
    raw = (source.get(ENV_APP_PERSISTENT_STORAGE) or "").strip()

    if not exapp_configured(source):
        fallback = Path.cwd() / DEV_STORAGE_DIR
        fallback.mkdir(parents=True, exist_ok=True)
        logger.warning(
            "%s is not set and this process is not an ExApp: the OAuth store falls back to "
            "the development directory %s. Encrypted app passwords live there; it is git "
            "ignored and must never be used in a deployment.",
            ENV_APP_PERSISTENT_STORAGE,
            DEV_STORAGE_DIR,
        )
        return fallback

    return _writable_directory(raw, variable=ENV_APP_PERSISTENT_STORAGE, hint=_STORAGE_HINT)


def storage_directory(raw: str, *, variable: str, hint: str) -> Path:
    """Validate a configured store directory without any fallback.

    The strict half of :func:`persistent_storage`, usable by a deployment that is not an
    ExApp: an empty value, a path that is not a directory and a directory this process
    cannot write into are named errors. Nothing is created, and no development directory
    is ever chosen instead, because a store that lands in the wrong place answers correctly
    until the next restart and then has lost every authorization (pitfall 12, T-03-15).
    ``variable`` and ``hint`` name the setting in the deployment's own words.

    On top of that the directory must not be writable by its group or by others. Whoever can
    write there can replace the store file between a check and the next open, or plant a
    link in its place, so the file rules of the store only hold in a directory that belongs
    to the connector. The ExApp volume keeps its current rules (:func:`persistent_storage`).
    """
    path = _writable_directory(raw, variable=variable, hint=hint)
    # POSIX only: Windows models a read-only flag in these bits and nothing else, so there
    # the ACL of the directory is the boundary and the documentation says so.
    if os.name != "nt" and path.stat().st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        raise ToolError(
            message=f"The directory in {variable} is writable by its group or by others.",
            hint=hint,
        )
    return path


def _writable_directory(raw: str, *, variable: str, hint: str) -> Path:
    """An existing directory this process can write into, or a named error."""
    candidate = (raw or "").strip()
    if not candidate:
        raise ToolError(message=f"{variable} is not set.", hint=hint)

    path = Path(candidate)
    if not path.is_dir():
        raise ToolError(message=f"{variable} does not point at a directory.", hint=hint)
    if not _probe_writable(path):
        raise ToolError(message=f"The directory in {variable} is not writable.", hint=hint)
    return path


def _probe_writable(path: Path) -> bool:
    """Write a file and remove it again, because asking is not the same as knowing.

    ``os.access`` reports the permission bits, which say nothing about a read only bind
    mount, a full filesystem or a Windows ACL. The store has to write, so the check
    writes.

    The probe is created exclusively under a random name and never follows a link. The
    name used to be predictable (``.write-probe-<pid>``) and was opened with an ordinary
    write, so a link planted there beforehand made the check truncate whatever file it
    pointed at. ``O_EXCL`` refuses any existing entry, a link included, and ``O_NOFOLLOW``
    says the same where the platform offers it. Only the entry this call created is removed.
    """
    probe = path / f".write-probe-{os.getpid()}-{secrets.token_hex(8)}"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(probe, flags, 0o600)
    except OSError:
        return False
    os.close(descriptor)
    try:
        probe.unlink()
    except OSError:
        return False
    return True


def deployment_hosts(env: Mapping[str, str] | None = None) -> list[str]:
    """The host names this deployment answers to, read out of its own two addresses.

    The answer to issue #4: in Nextcloud AIO the proxy in front of an ExApp forwards the
    ``Host`` header of the public custom domain, the allowlist knew localhost and nothing
    else, and every ``/mcp`` request died as a 421 that an administrator of a one click
    installation had no variable to fix, because ``NC_MCP_ALLOWED_HOSTS`` is a deploy
    variable and a store installation gets none.

    Two variables are read and no third one:

    * ``NC_MCP_PUBLIC_URL`` is the address clients are told to call this server at. It is
      the one value such an installation *does* have, because it is the one field the
      administration form of this app asks for, so deriving from it is what makes the
      allowlist reachable without a deploy variable at all.
    * ``NEXTCLOUD_URL`` is the address of the Nextcloud this container belongs to, set by
      the AppAPI deploy daemon, and in AIO it *is* the public custom domain: that
      deployment passes ``'nextcloud_url' => 'https://' . getenv('NC_DOMAIN')``
      (``AIODockerActions::registerAIOHarpDaemonConfig``). So this is the variable that
      carries the answer before an administrator has filled in any form at all. Only its
      host is read, so the ``https`` to ``http`` rewrite AppAPI does to that value on
      other daemons is irrelevant here.

    ``NC_MCP_URL`` is deliberately not among them: that is the Nextcloud a standalone
    process talks *to*, never an address this server is reached at, and an allowlist entry
    for it would widen the check for nothing.

    This is not a hole in the DNS rebinding protection, it is what the protection is for.
    Both values come from the deploy environment or from the administration form of this
    app, neither is settable from a request, and the check stays armed against every other
    name. The alternative, and the one this replaces, is disabling the protection.
    """
    source = os.environ if env is None else env
    names: list[str] = []
    for variable in (ENV_PUBLIC_URL, ENV_NEXTCLOUD_URL):
        host = _host_of(source.get(variable) or "")
        if host and host not in names:
            names.append(host)
    return names


def allowed_hosts(env: Mapping[str, str] | None = None) -> list[str]:
    """Build the Host allowlist of the transport layer for this deployment.

    Two sources, in this order: the host names of :func:`deployment_hosts`, which this
    server answers to by definition and which are therefore always present, and then
    ``NC_MCP_ALLOWED_HOSTS`` if an operator set one, or the localhost default if she did
    not. The explicit variable still replaces that default rather than extending it, which
    is what it always did: an operator who narrows the list meant to narrow it, and the
    derived names are not a widening she did not ask for but the address of her own
    deployment.

    Two entries per bare hostname (``example.com`` and ``example.com:*``), because the
    Host header carries the port whenever the client was given one, and an allowlist that
    only knows the bare name answers 421 to every real request (pitfall 6). An entry that
    already carries a port or a wildcard is taken verbatim: the operator meant it.
    """
    source = os.environ if env is None else env
    raw = (source.get(ENV_ALLOWED_HOSTS) or "").strip()
    configured = [item.strip() for item in raw.split(",") if item.strip()]
    names = [*deployment_hosts(source), *(configured or list(LOCALHOST_NAMES))]

    hosts: list[str] = []
    for name in names:
        for candidate in (name,) if _has_port(name) else (name, f"{name}:*"):
            if candidate not in hosts:
                hosts.append(candidate)
    return hosts


def dns_rebinding_protection(env: Mapping[str, str] | None = None) -> bool:
    """Whether the Host header check stays armed. Off only behind a trusted proxy."""
    source = os.environ if env is None else env
    value = (source.get(ENV_DISABLE_DNS_REBINDING) or "").strip().lower()
    return value not in _TRUE_VALUES


def talk_send_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether an assistant may send a Talk message through this app at all (TALK-04).

    The one outgoing channel of this connector that an administrator can close for a whole
    instance. Reading is untouched by it: conversations and history stay readable whatever
    this answers, which is why the switch is about sending and not about Talk.

    This is the one line of this module that must not be copied from
    :func:`dns_rebinding_protection`. The return is ``value not in _FALSE_VALUES`` and not
    ``value in _TRUE_VALUES``, because the shipped state of this switch is on (TALK-04): an
    unset value, a blank one and a value nobody understands all have to answer True. A
    membership test in the positive set would turn a typo into the silent removal of a
    capability this server promises, which is the worse of the two failures.
    ``dns_rebinding_protection`` does the opposite for the same reason read the other way
    round: there the variable switches a default-on protection *off*, so an unreadable value
    must not disarm it either.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_TALK_SEND) or "").strip().lower()
    return value not in _FALSE_VALUES


def audit_log_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether this installation records tool calls at all (D-14). Off unless switched on.

    This is the *positive* direction, and it is the one function here that must not be copied
    from :func:`talk_send_enabled`. That one returns ``value not in _FALSE_VALUES``, because
    the shipped state of the Talk switch is on and a typo must not take a promised capability
    away. Here the shipped state is off, and for the opposite reason: a log about named people
    that starts itself because somebody mistyped a variable is the failure this switch exists
    to prevent (D-14). So an unset value, a blank one and a value nobody understands all
    answer False, and copying the membership test of the other function would turn a typo into
    a recording nobody asked for.

    The chain above this line falls the same way: an administrator's value wins over the
    deploy variable, the deploy variable wins over this default, and the 401 every first start
    after an installation gets from AppAPI leaves an empty overlay behind
    (``exapp/config_values.py``), so what is in force on that start is exactly this "off".

    A value that is neither on nor off keeps the default and says so, naming the field and
    never the value: an admin value travels here over HTTP (T-05-03, T-05-21).
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_AUDIT_LOG) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so the audit log stays off (understood are %s and %s).",
        ENV_AUDIT_LOG,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def files_update_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether the files_update tool is available at all (Issue #9).

    The shipped state is off. An unset, blank or unrecognised value therefore keeps
    the capability disabled. Only an explicitly understood true value enables it.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_FILES_UPDATE) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so files_update stays disabled (understood are %s and %s).",
        ENV_FILES_UPDATE,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def files_move_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether the files_move tool is available at all (issue 52).

    The direction of :func:`files_update_enabled`, and independent of that switch: unset,
    blank and unrecognised all keep the tool unregistered.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_FILES_MOVE) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so files_move stays disabled (understood are %s and %s).",
        ENV_FILES_MOVE,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def notes_update_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether the notes_update tool is available at all (issue 58).

    The promise of issue 58 is a change of an existing note that cannot overwrite somebody
    else's edit unnoticed. It ships off: the direction of :func:`files_update_enabled`, and
    independent of every other switch. Unset, blank and unrecognised all keep the tool
    unregistered; only an explicitly understood true value enables it.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_NOTES_UPDATE) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so notes_update stays disabled (understood are %s and %s).",
        ENV_NOTES_UPDATE,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def files_update_attachment_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether files_update may replace a file with a ChatGPT attachment (pull request 54).

    The direction of :func:`files_update_enabled`. It is read when the tool registers, which
    picks the form of the tool, and again on every call, which keeps the attachment path
    closed if the answer changes. The shipped state is off, so an unset, blank or
    unrecognised value keeps the attachment path closed. It has an effect only together with
    ``files_update``: with that switch off the answer is False whatever this variable says,
    because the tool itself is not registered. An administrator can so allow text edits
    without allowing binary replacements.
    """
    source = os.environ if env is None else env
    if not files_update_enabled(source):
        return False
    value = (source.get(ENV_FILES_UPDATE_ATTACHMENT) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so files_update does not accept attachments "
        "(understood are %s and %s).",
        ENV_FILES_UPDATE_ATTACHMENT,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


#: The most extra attachment hosts one value may name. Twenty is far above any real need
#: (OpenAI so far uses one host per storage region) and keeps the list a short, readable
#: allowlist instead of a place to park whole networks.
MAX_ATTACHMENT_HOSTS = 20
_HOST_LETTER = frozenset("abcdefghijklmnopqrstuvwxyz")
_HOST_LABEL = _HOST_LETTER | frozenset("0123456789-")
_NON_ASCII_REASON = "an entry contains a character outside ASCII"


def _host_entry_reason(entry: str) -> str | None:
    """Why one lower-cased entry is not an exact ASCII host name, or None if it is one.

    A plain loop over characters and labels, no regular expression, so a long value costs
    linear time. The last label has to start with a letter, as every top level domain does:
    that refuses each spelling an IPv4 parser accepts, dotted decimal as well as octal, hex
    and short forms such as ``127.0x1`` or ``1.2.3.0x4``. The reason never contains the
    entry itself.
    """
    if not entry.isascii():
        return _NON_ASCII_REASON
    if len(entry) > 253:
        return "an entry is longer than 253 characters"
    labels = entry.split(".")
    if len(labels) < 2:
        return "an entry is not a host name with at least two labels"
    for label in labels:
        if not label:
            return "an entry has an empty label (a leading, double or trailing dot)"
        if len(label) > 63:
            return "an entry has a label longer than 63 characters"
        if any(char not in _HOST_LABEL for char in label):
            return (
                "an entry contains a character other than letters, digits, hyphens and dots "
                "(no wildcard, scheme, port, path, user or percent sign)"
            )
        if label.startswith("-") or label.endswith("-"):
            return "an entry has a label that starts or ends with a hyphen"
    if labels[-1][0] not in _HOST_LETTER:
        return "an entry looks like an IP address, only host names are allowed"
    return None


def parse_attachment_hosts(raw: str) -> tuple[frozenset[str], str | None]:
    """The exact extra hosts of one value, and the reason the value was refused.

    The one rule for ``NC_MCP_ATTACHMENT_HOSTS`` and the ``attachment_hosts`` admin field.
    Entries are separated by commas and trimmed; an entry with a character outside ASCII
    refuses the value before lower-casing, so a sign such as KELVIN SIGN cannot fold into
    an ASCII letter. The rest is lower-cased; empty entries and repeats drop out. Reading
    stops at the first unique entry above the limit, before any label is checked, so the
    cost stays linear in the length of the value. One invalid entry refuses the whole value
    (empty set plus a reason): a typo must never leave a partly applied list the
    administrator does not notice. The reason names the rule that failed and never quotes
    the value.
    """
    seen: set[str] = set()
    entries: list[str] = []
    for part in (raw or "").split(","):
        stripped = part.strip()
        if not stripped:
            continue
        if not stripped.isascii():
            return frozenset(), _NON_ASCII_REASON
        entry = stripped.lower()
        if entry in seen:
            continue
        seen.add(entry)
        entries.append(entry)
        if len(entries) > MAX_ATTACHMENT_HOSTS:
            return frozenset(), f"more than {MAX_ATTACHMENT_HOSTS} entries"
    for entry in entries:
        reason = _host_entry_reason(entry)
        if reason is not None:
            return frozenset(), reason
    return frozenset(entries), None


def attachment_hosts(env: Mapping[str, str] | None = None) -> frozenset[str]:
    """Exact extra hosts ChatGPT attachments may be downloaded from (issues 88 and 89).

    Read from the process environment on every call, never kept in a module constant, so
    the value the ExApp entry point passes on from the admin form takes effect. The shipped
    state is empty: only the built-in OpenAI hosts are trusted. A refused value is named by
    its variable and the reason, never quoted, and leaves the list empty (fail closed).
    """
    source = os.environ if env is None else env
    hosts, reason = parse_attachment_hosts(source.get(ENV_ATTACHMENT_HOSTS) or "")
    if reason is not None:
        logger.warning(
            "%s is ignored as a whole, so no extra attachment host is trusted: %s.",
            ENV_ATTACHMENT_HOSTS,
            reason,
        )
    return hosts


def tasks_update_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether the tools that change existing tasks are available at all (D-33-01).

    The direction of :func:`files_update_enabled`, and read the same way: once, when the
    task tools register. The shipped state is off, so an unset, blank or unrecognised value
    keeps tasks_complete, tasks_update and tasks_move disabled; only an explicitly understood
    true value enables them. A value nobody understands is named by its field, never quoted.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_TASKS_UPDATE) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so tasks_complete, tasks_update and tasks_move stay "
        "disabled (understood are %s and %s).",
        ENV_TASKS_UPDATE,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def profile_fields_read_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Expose the read-only Profile Fields tool only after an explicit opt-in."""
    source = os.environ if env is None else env
    value = (source.get(ENV_PROFILE_FIELDS_READ) or "").strip().lower()
    if value in _TRUE_VALUES:
        return True
    if not value or value in _FALSE_VALUES:
        return False
    logger.warning("%s is invalid; Profile Fields stays disabled.", ENV_PROFILE_FIELDS_READ)
    return False


def forms_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether the Forms tools are available at all (issue 61).

    The direction of :func:`files_update_enabled`, and read the same way: once, when the
    tools register. The shipped state is off, so an unset, blank or unrecognised value keeps
    ``forms_browse`` and ``forms_create`` disabled; only an explicitly understood true value
    enables them. A value nobody understands is named by its field, never quoted.
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_FORMS) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so forms_browse and forms_create stay disabled "
        "(understood are %s and %s).",
        ENV_FORMS,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def exchange_enabled(env: Mapping[str, str] | None = None) -> bool:
    """Whether this installation accepts exchanged tokens of a foreign issuer (CONF-01).

    The direction of :func:`audit_log_enabled`, and deliberately not the one of
    :func:`talk_send_enabled`. The shipped state of this switch is off, so an unset value, a
    blank one and a value nobody understands all answer False. A second verification path
    that arms itself because an operator mistyped a variable is precisely the failure
    CONF-01 was written against, and the membership test of the other function, read the
    other way round, would produce it.

    Off is also what every installation that never heard of this milestone answers, which is
    what makes "the factory state is byte for byte today's behaviour" a measurement: nothing
    below this line is reached unless somebody wrote the variable on purpose.

    A value that is neither on nor off keeps the default and says so, naming the variable and
    the spellings that are understood, never the value: an administrator's value can travel
    into this process over HTTP (T-22-04).
    """
    source = os.environ if env is None else env
    value = (source.get(ENV_EXCHANGE_ENABLED) or "").strip().lower()
    if not value:
        return False
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    logger.warning(
        "%s is neither on nor off, so the token exchange path stays off "
        "(understood are %s and %s).",
        ENV_EXCHANGE_ENABLED,
        ", ".join(sorted(_TRUE_VALUES)),
        ", ".join(sorted(_FALSE_VALUES)),
    )
    return False


def audit_retention_days(env: Mapping[str, str] | None = None) -> int:
    """How long a recorded call is kept, at least :data:`AUDIT_RETENTION_FLOOR` days (D-09)."""
    return _bounded_number(
        env, ENV_AUDIT_RETENTION_DAYS, AUDIT_RETENTION_DAYS, AUDIT_RETENTION_FLOOR
    )


def audit_size_limit(env: Mapping[str, str] | None = None) -> int:
    """How large the audit file may grow, at least :data:`AUDIT_SIZE_LIMIT_FLOOR` bytes."""
    return _bounded_number(env, ENV_AUDIT_MAX_BYTES, AUDIT_SIZE_LIMIT_BYTES, AUDIT_SIZE_LIMIT_FLOOR)


def _bounded_number(env: Mapping[str, str] | None, name: str, default: int, floor: int) -> int:
    """One of the two audit numbers out of the environment, or the default plus a warning.

    Only a plain run of ASCII digits is taken. ``str.isdigit`` alone would accept ``"²"`` and
    the Arabic-Indic digits, of which the first makes :func:`int` raise, and a run of more
    than 4300 digits makes it raise as well since the integer conversion limit of Python 3.11.
    Both are caught rather than argued about: this function is read at startup and a refused
    value must never be able to stop a container from serving.

    No minus sign is accepted either, which is why the floor is a second check and not the
    only one: without the digit test a negative retention would move the retention window
    into the future and sweep every row on the first write.

    The warnings name the field and the bound and never the value, the rule every reader of an
    admin value in this project follows (T-05-03).
    """
    source = os.environ if env is None else env
    raw = (source.get(name) or "").strip()
    if not raw:
        return default
    if not (raw.isascii() and raw.isdigit()):
        logger.warning(
            "%s is not a plain number, so the default of %s stays in force.", name, default
        )
        return default
    try:
        number = int(raw)
    except ValueError:
        logger.warning(
            "%s is not a number this server can read, so the default of %s stays in force.",
            name,
            default,
        )
        return default
    if number < floor:
        logger.warning(
            "%s is below the lowest value this server accepts (%s), so the default of %s "
            "stays in force.",
            name,
            floor,
            default,
        )
        return default
    return number


def _has_port(name: str) -> bool:
    """True for ``example.com:8765`` and ``[::1]:*``, false for ``[::1]``."""
    return ":" in name.rsplit("]", 1)[-1]


def _host_of(raw: str) -> str:
    """The bare host name of an absolute http(s) URL, in the spelling a Host header uses.

    Empty for everything this function cannot read with certainty: a blank value, a value
    without a scheme it knows, a value without an authority, and a value ``urlsplit`` or
    its own port parser refuses. Empty means "contributes no allowlist entry", which is the
    fail closed answer: a name guessed out of a string nobody could parse would be an
    allowlist entry nobody wrote.

    The port is dropped on purpose. :func:`allowed_hosts` expands a bare name into ``name``
    and ``name:*``, so the wildcard covers the port the deployment actually publishes,
    which is not always the one that happens to stand in the configured address.

    IPv6 comes back in brackets, because ``urlsplit`` strips them and a Host header carries
    them (RFC 3986 §3.2.2).
    """
    candidate = raw.strip()
    if not candidate:
        return ""
    try:
        parts = urlsplit(candidate)
        if parts.scheme not in ("http", "https") or not parts.netloc:
            return ""
        hostname = parts.hostname
    except ValueError:
        # A bracket that never closes, a port that is not a number: both raise here rather
        # than answering, and neither is a host name this function may invent one for.
        return ""
    if not hostname:
        return ""
    return f"[{hostname}]" if ":" in hostname else hostname


def _required_exapp(source: Mapping[str, str], name: str) -> str:
    """Like :func:`_required`, but with the hint an ExApp operator can act on."""
    value = (source.get(name) or "").strip()
    if not value:
        raise ToolError(message=f"{name} is not set.", hint=_EXAPP_HINT)
    return value


def _required(source: Mapping[str, str], name: str) -> str:
    value = (source.get(name) or "").strip()
    if not value:
        raise ToolError(
            message=f"{name} is not set.",
            hint=(
                f"Set {ENV_URL}, {ENV_USER} and {ENV_APP_PASSWORD} in the environment of the "
                "MCP server. Create the app password in Nextcloud under "
                "Settings, Security, Devices and sessions."
            ),
        )
    return value

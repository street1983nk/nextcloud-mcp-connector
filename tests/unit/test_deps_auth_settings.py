"""The SDK auth settings of the static bearer mode (FIX-03).

``AuthSettings.validate_token_resource`` left unset with a ``resource_server_url``
raises an ``MCPDeprecationWarning`` in mcp 2.x and turns into ``True`` in 3.0. The
static bearer is a shared secret without an RFC 8707 resource indicator, so ``True``
would refuse every request. ``build_auth`` sets the value explicitly; these tests
pin the value, the absence of the warning and the unchanged accept/refuse behaviour
over the real SDK HTTP stack.
"""

import warnings

from mcp.server.mcpserver import MCPServer
from mcp.shared.exceptions import MCPDeprecationWarning
from starlette.testclient import TestClient

from mcp_connector import config, deps

BEARER = "static-bearer-token"
STATIC_ENV = {config.ENV_STATIC_BEARER: BEARER}

INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "auth-settings-test", "version": "1"},
    },
}


def test_static_bearer_settings_raise_no_deprecation_warning() -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        deps.build_auth(STATIC_ENV)
    deprecations = [w for w in caught if issubclass(w.category, MCPDeprecationWarning)]
    assert deprecations == [], [str(w.message) for w in deprecations]


def test_validate_token_resource_is_set_explicitly_to_false() -> None:
    _, settings = deps.build_auth(STATIC_ENV)
    assert settings is not None
    assert settings.resource_server_url is not None
    assert settings.validate_token_resource is False


def _initialize_status(authorization: str | None) -> int:
    verifier, settings = deps.build_auth(STATIC_ENV)
    server = MCPServer("auth-settings-test", token_verifier=verifier, auth=settings)
    app = server.streamable_http_app(stateless_http=True, json_response=True)
    headers = {"accept": "application/json, text/event-stream"}
    if authorization is not None:
        headers["authorization"] = authorization
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        return client.post("/mcp", json=INITIALIZE, headers=headers).status_code


def test_the_configured_token_passes_the_sdk_bearer_layer() -> None:
    assert _initialize_status(f"Bearer {BEARER}") == 200


def test_a_wrong_or_missing_token_is_refused_by_the_sdk_bearer_layer() -> None:
    assert _initialize_status("Bearer wrong-token") == 401
    assert _initialize_status(f"Bearer {BEARER}x") == 401
    assert _initialize_status(None) == 401


def test_passthrough_mode_still_builds_no_auth_settings() -> None:
    assert deps.build_auth({config.ENV_URL: "http://nc.test"}) == (None, None)

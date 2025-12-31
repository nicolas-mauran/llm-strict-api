from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
import requests

from lsa_client.client import LSAClient


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--endpoint",
        action="store",
        default="http://localhost:8000",
        help="LSA server base URL (default: http://localhost:8000)",
    )
    parser.addoption(
        "--model",
        action="store",
        default=None,
        help="Model id to use for tests (default: first id from GET /v1/models)",
    )
    parser.addoption(
        "--header",
        action="append",
        default=[],
        help='Default request header (repeatable), format: "Name: value"',
    )
    parser.addoption(
        "--connect-timeout",
        action="store",
        type=float,
        default=5.0,
        help="HTTP connect timeout in seconds (default: 5.0)",
    )
    parser.addoption(
        "--read-timeout",
        action="store",
        type=float,
        default=30.0,
        help="HTTP read timeout in seconds (default: 30.0)",
    )
    parser.addoption(
        "--expect-structured-metadata",
        action="store_true",
        default=False,
        help="Require capabilities.extensions['lsa.structured'] when structured module is active.",
    )


@pytest.fixture(scope="session")
def endpoint(pytestconfig: pytest.Config) -> str:
    return str(pytestconfig.getoption("--endpoint")).rstrip("/")


@pytest.fixture(scope="session")
def default_headers(pytestconfig: pytest.Config) -> dict[str, str]:
    headers: dict[str, str] = {}
    for raw in pytestconfig.getoption("--header"):
        if ":" not in raw:
            raise pytest.UsageError(f"Invalid --header value (missing ':'): {raw!r}")
        name, value = raw.split(":", 1)
        name = name.strip()
        value = value.strip()
        if not name:
            raise pytest.UsageError(f"Invalid --header value (empty name): {raw!r}")
        headers[name] = value
    return headers


@pytest.fixture(scope="session")
def timeouts(pytestconfig: pytest.Config) -> tuple[float, float]:
    connect = float(pytestconfig.getoption("--connect-timeout"))
    read = float(pytestconfig.getoption("--read-timeout"))
    return (connect, read)


@pytest.fixture(scope="session")
def lsa_client(endpoint: str, default_headers: dict[str, str], timeouts: tuple[float, float]) -> LSAClient:
    return LSAClient(base_url=endpoint, default_headers=default_headers, timeouts=timeouts)


@pytest.fixture(scope="session", autouse=True)
def ensure_server_reachable(lsa_client: LSAClient) -> None:
    """
    Fail fast with a clear message when the target server is not reachable.
    This avoids noisy per-test connection failures.
    """
    try:
        resp = lsa_client.get_json("/v1/capabilities")
    except requests.exceptions.RequestException as exc:  # pragma: no cover
        pytest.exit(
            f"Unable to connect to LSA server at {lsa_client.base_url!r}: {exc}\n"
            "Start an LSA server and re-run with --endpoint <base_url>.",
            returncode=2,
        )

    # If the server responds, keep going; individual tests will enforce status codes and shapes.
    resp.close()


@pytest.fixture(scope="session")
def capabilities(lsa_client: LSAClient) -> dict[str, Any]:
    try:
        resp = lsa_client.get_json("/v1/capabilities")
    except requests.exceptions.RequestException as exc:  # pragma: no cover
        pytest.exit(
            f"Unable to connect to LSA server at {lsa_client.base_url!r} "
            f"while calling GET /v1/capabilities: {exc}",
            returncode=2,
        )
    assert resp.status_code == 200
    return resp.json()


@pytest.fixture(scope="session")
def models_response(lsa_client: LSAClient):
    try:
        resp = lsa_client.get_json("/v1/models")
    except requests.exceptions.RequestException as exc:  # pragma: no cover
        pytest.exit(
            f"Unable to connect to LSA server at {lsa_client.base_url!r} "
            f"while calling GET /v1/models: {exc}",
            returncode=2,
        )
    assert resp.status_code == 200
    return resp


@pytest.fixture(scope="session")
def model_id(pytestconfig: pytest.Config, models_response) -> str:
    configured = pytestconfig.getoption("--model")
    if configured:
        return str(configured)

    data = models_response.json().get("data")
    if not isinstance(data, list) or not data:
        raise pytest.UsageError(
            "Unable to auto-select a model id from GET /v1/models; "
            "please provide --model <id>."
        )
    first = data[0]
    if not isinstance(first, dict) or "id" not in first:
        raise pytest.UsageError(
            "GET /v1/models returned an unexpected shape; please provide --model <id>."
        )
    return str(first["id"])


@pytest.fixture(scope="session")
def is_module_active(capabilities: dict[str, Any]) -> Callable[[str], bool]:
    def _is_active(module_id: str) -> bool:
        lsa = capabilities.get("lsa", {})
        if not isinstance(lsa, dict):
            return False
        modules = lsa.get("modules", [])
        return isinstance(modules, list) and module_id in modules

    return _is_active


@pytest.fixture(scope="session")
def expect_structured_metadata(pytestconfig: pytest.Config) -> bool:
    return bool(pytestconfig.getoption("--expect-structured-metadata"))


@pytest.fixture
def valid_chat_request(model_id: str) -> dict[str, Any]:
    return {"model": model_id, "messages": [{"role": "user", "content": "Hello"}]}


@pytest.fixture
def valid_completion_request(model_id: str) -> dict[str, Any]:
    return {"model": model_id, "prompt": "Hello"}

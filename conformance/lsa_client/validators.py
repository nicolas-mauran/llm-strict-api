from __future__ import annotations

from typing import Any, Iterable


def assert_content_type_prefix(content_type: str | None, prefix: str) -> None:
    assert content_type is not None, "Missing Content-Type header"
    assert content_type.lower().startswith(prefix.lower()), f"Expected Content-Type starting with {prefix!r}, got {content_type!r}"


def assert_no_unknown_keys(obj: dict[str, Any], allowed_keys: Iterable[str]) -> None:
    allowed = set(allowed_keys)
    extra = set(obj.keys()) - allowed
    assert not extra, f"Unknown fields present: {sorted(extra)}"


def assert_error_object_shape(payload: Any) -> None:
    assert isinstance(payload, dict), "Error payload must be an object"
    assert "error" in payload, "Error payload must include 'error'"
    error = payload["error"]
    assert isinstance(error, dict), "'error' must be an object"

    for key in ("type", "message", "param", "code"):
        assert key in error, f"Missing error.{key}"

    assert isinstance(error["type"], str)
    assert error["type"] in {
        "invalid_request_error",
        "not_found_error",
        "service_unavailable",
        "server_error",
    }

    assert isinstance(error["message"], str)
    assert error["message"] != ""

    param = error["param"]
    assert param is None or isinstance(param, str)
    if isinstance(param, str):
        # RFC 6901 JSON Pointer: empty string is valid; otherwise must start with "/".
        assert param == "" or param.startswith("/")

    code = error["code"]
    assert code is None or isinstance(code, str)


def assert_extensions_object(extensions: Any) -> None:
    assert isinstance(extensions, dict), "`extensions` must be an object"
    for key, value in extensions.items():
        assert isinstance(key, str)
        # LSA Core v0.1 pattern: ^[a-z0-9]+(\.[a-z0-9-]+)+$
        import re

        assert re.match(r"^[a-z0-9]+(\.[a-z0-9-]+)+$", key), f"Invalid extensions key: {key!r}"
        # Values must be valid JSON types
        assert value is None or isinstance(value, (dict, list, str, int, float, bool))


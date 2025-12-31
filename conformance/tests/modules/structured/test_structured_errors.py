import pytest

from lsa_client.validators import assert_error_object_shape


MODULE_ID = "structured:v0.1"


@pytest.mark.modules
@pytest.mark.structured
def test_structured_max_tokens_zero_rejected(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Return a JSON object"}],
        "max_tokens": 0,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "x", "schema": {"type": "object"}, "strict": True},
        },
    }

    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.modules
@pytest.mark.structured
def test_structured_strict_must_be_true(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Return a JSON object"}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "x", "schema": {"type": "object"}, "strict": False},
        },
    }

    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.modules
@pytest.mark.structured
def test_structured_invalid_schema_syntax_rejected(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    # Clearly invalid JSON Schema: `type` must be string or array, not number.
    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Return a JSON object"}],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "x", "schema": {"type": 123}, "strict": True},
        },
    }

    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


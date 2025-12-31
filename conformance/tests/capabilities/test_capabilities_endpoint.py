import pytest

from lsa_client.validators import assert_extensions_object, assert_no_unknown_keys


@pytest.mark.core
@pytest.mark.capabilities
def test_capabilities_shape_and_core_version(lsa_client):
    resp = lsa_client.get_json("/v1/capabilities")
    assert resp.status_code == 200
    payload = resp.json()

    assert_no_unknown_keys(payload, {"object", "lsa", "endpoints", "extensions"})
    assert payload["object"] == "capabilities"

    lsa = payload["lsa"]
    assert isinstance(lsa, dict)
    assert_no_unknown_keys(lsa, {"core", "modules"})
    assert lsa["core"] == "v0.1"
    if "modules" in lsa:
        assert isinstance(lsa["modules"], list)
        assert all(isinstance(x, str) for x in lsa["modules"])

    endpoints = payload["endpoints"]
    assert isinstance(endpoints, dict)
    assert_no_unknown_keys(endpoints, {"chat_completions", "completions", "models", "capabilities"})
    assert endpoints == {
        "chat_completions": True,
        "completions": True,
        "models": True,
        "capabilities": True,
    }

    if "extensions" in payload:
        assert_extensions_object(payload["extensions"])


@pytest.mark.core
@pytest.mark.models
def test_model_id_is_stable_for_same_request(lsa_client, model_id):
    chat_req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 0,
    }
    resp1 = lsa_client.post_json("/v1/chat/completions", chat_req)
    assert resp1.status_code == 200
    model_a = resp1.json().get("model")
    assert isinstance(model_a, str) and model_a != ""

    resp2 = lsa_client.post_json("/v1/chat/completions", chat_req)
    assert resp2.status_code == 200
    model_b = resp2.json().get("model")
    assert isinstance(model_b, str) and model_b != ""

    assert model_a == model_b, "response.model must be stable for identical requests"

    completions_req = {
        "model": model_id,
        "prompt": "Hello",
        "max_tokens": 0,
    }
    resp3 = lsa_client.post_json("/v1/completions", completions_req)
    assert resp3.status_code == 200
    model_c = resp3.json().get("model")
    assert isinstance(model_c, str) and model_c != ""

    resp4 = lsa_client.post_json("/v1/completions", completions_req)
    assert resp4.status_code == 200
    model_d = resp4.json().get("model")
    assert isinstance(model_d, str) and model_d != ""

    assert model_c == model_d, "response.model must be stable for identical requests"

import pytest

from lsa_client.validators import assert_error_object_shape


@pytest.mark.core
@pytest.mark.parametrize("n_value", [0, -1, -100])
def test_n_must_be_ge_1(lsa_client, valid_chat_request, n_value):
    req = {**valid_chat_request, "n": n_value, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.parametrize("max_tokens", [-1, -100])
def test_max_tokens_must_be_ge_0(lsa_client, valid_chat_request, max_tokens):
    req = {**valid_chat_request, "max_tokens": max_tokens}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.parametrize("temperature", ["0.1", None, True])
def test_temperature_must_be_number_when_present(lsa_client, valid_chat_request, temperature):
    req = {**valid_chat_request, "temperature": temperature, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.parametrize("top_p", ["0.9", None, False])
def test_top_p_must_be_number_when_present(lsa_client, valid_chat_request, top_p):
    req = {**valid_chat_request, "top_p": top_p, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.parametrize("stop", [123, {"a": "b"}, [1, 2]])
def test_stop_invalid_type_rejected(lsa_client, valid_chat_request, stop):
    req = {**valid_chat_request, "stop": stop, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
def test_stop_empty_array_is_permitted(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "stop": [], "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200


@pytest.mark.core
def test_invalid_json_body_returns_400(lsa_client):
    # Spec 5.2: invalid JSON MUST return 400.
    raw = '{"model":"x","messages":[{"role":"user","content":"hi"}],"temperature": NaN}'
    resp = lsa_client.post_raw("/v1/chat/completions", raw_body=raw)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


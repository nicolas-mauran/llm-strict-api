import pytest

from lsa_client.validators import assert_error_object_shape


@pytest.mark.core
def test_chat_unknown_top_level_field_rejected(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "unknown_field": "value"}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
def test_chat_request_extensions_field_rejected(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "extensions": {"com.acme.test": True}}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
def test_chat_message_unknown_field_rejected(lsa_client, model_id):
    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Hello", "unknown": "x"}],
    }
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
def test_completions_unknown_field_rejected(lsa_client, valid_completion_request):
    req = {**valid_completion_request, "unknown_param": 123}
    resp = lsa_client.post_json("/v1/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


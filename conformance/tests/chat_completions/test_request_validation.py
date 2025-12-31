import pytest

from lsa_client.validators import assert_error_object_shape


@pytest.mark.core
@pytest.mark.chat
def test_messages_must_be_non_empty_array(lsa_client, model_id):
    req = {"model": model_id, "messages": []}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.chat
def test_message_role_must_be_one_of_system_user_assistant(lsa_client, model_id):
    req = {"model": model_id, "messages": [{"role": "tool", "content": "x"}]}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.chat
def test_message_content_must_be_string(lsa_client, model_id):
    req = {"model": model_id, "messages": [{"role": "user", "content": 123}]}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.chat
def test_empty_string_content_is_permitted(lsa_client, model_id):
    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": ""}],
        "max_tokens": 0,
    }
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.parametrize("name", ["", 123, None, True])
def test_name_when_present_must_be_non_empty_string(lsa_client, model_id, name):
    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Hello", "name": name}],
    }
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


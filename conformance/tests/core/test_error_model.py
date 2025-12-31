import pytest

from lsa_client.validators import assert_content_type_prefix, assert_error_object_shape


@pytest.mark.core
def test_error_object_shape_for_invalid_request(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "unknown_field": "value"}
    resp = lsa_client.post_json("/v1/chat/completions", req)

    assert resp.status_code == 400
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")
    assert_error_object_shape(resp.json())


import pytest

from lsa_client.validators import assert_content_type_prefix, assert_error_object_shape


@pytest.mark.core
def test_unsupported_content_type_returns_415(lsa_client, model_id):
    # Spec 5.1: unsupported request Content-Type MUST return 415.
    resp = lsa_client.post_raw(
        "/v1/chat/completions",
        raw_body='{"model":"x","messages":[{"role":"user","content":"hi"}]}',
        headers={"Content-Type": "text/plain"},
    )
    assert resp.status_code == 415
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")
    assert_error_object_shape(resp.json())


@pytest.mark.core
@pytest.mark.streaming
def test_streaming_content_type_is_event_stream(lsa_client, model_id):
    resp = lsa_client.post_json(
        "/v1/chat/completions",
        {
            "model": model_id,
            "messages": [{"role": "user", "content": "Hello"}],
            "stream": True,
            "max_tokens": 0,
        },
        stream=True,
    )
    assert resp.status_code == 200
    assert_content_type_prefix(resp.headers.get("Content-Type"), "text/event-stream")
    resp.close()


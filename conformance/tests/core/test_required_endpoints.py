import pytest

from lsa_client.validators import assert_content_type_prefix


@pytest.mark.core
def test_required_endpoints_respond(lsa_client, model_id):
    # GET /v1/capabilities
    resp = lsa_client.get_json("/v1/capabilities")
    assert resp.status_code == 200
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")

    # GET /v1/models
    resp = lsa_client.get_json("/v1/models")
    assert resp.status_code == 200
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")

    # POST /v1/chat/completions (use max_tokens=0 to avoid relying on generation quality)
    resp = lsa_client.post_json(
        "/v1/chat/completions",
        {
            "model": model_id,
            "messages": [{"role": "user", "content": "Hello"}],
            "max_tokens": 0,
        },
    )
    assert resp.status_code == 200
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")

    # POST /v1/completions (use max_tokens=0)
    resp = lsa_client.post_json(
        "/v1/completions",
        {"model": model_id, "prompt": "Hello", "max_tokens": 0},
    )
    assert resp.status_code == 200
    assert_content_type_prefix(resp.headers.get("Content-Type"), "application/json")


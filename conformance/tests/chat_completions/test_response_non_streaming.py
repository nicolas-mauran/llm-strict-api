import pytest

from lsa_client.validators import (
    assert_extensions_object,
    assert_no_unknown_keys,
)


@pytest.mark.core
@pytest.mark.chat
def test_chat_non_streaming_shape_and_max_tokens_zero(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200
    payload = resp.json()

    assert_no_unknown_keys(payload, {"id", "object", "created", "model", "choices", "usage", "extensions"})
    assert payload["object"] == "chat.completion"
    assert isinstance(payload["id"], str) and payload["id"] != ""
    assert isinstance(payload["created"], int) and payload["created"] >= 0
    assert isinstance(payload["model"], str) and payload["model"] != ""
    assert isinstance(payload["choices"], list) and len(payload["choices"]) == 1

    choice = payload["choices"][0]
    assert_no_unknown_keys(choice, {"index", "message", "finish_reason"})
    assert choice["index"] == 0
    assert choice["finish_reason"] == "length"

    message = choice["message"]
    assert_no_unknown_keys(message, {"role", "content"})
    assert message["role"] == "assistant"
    assert message["content"] == ""

    if "extensions" in payload:
        assert_extensions_object(payload["extensions"])

    if "usage" in payload:
        usage = payload["usage"]
        assert isinstance(usage, dict)
        assert_no_unknown_keys(usage, {"prompt_tokens", "completion_tokens", "total_tokens"})
        assert isinstance(usage["prompt_tokens"], int)
        assert isinstance(usage["completion_tokens"], int)
        assert isinstance(usage["total_tokens"], int)
        assert usage["total_tokens"] == usage["prompt_tokens"] + usage["completion_tokens"]


@pytest.mark.core
@pytest.mark.chat
def test_chat_non_streaming_n_choices_indices_cover_range(lsa_client, valid_chat_request):
    n = 3
    req = {**valid_chat_request, "n": n, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200
    payload = resp.json()

    assert isinstance(payload.get("choices"), list)
    assert len(payload["choices"]) == n

    indices = [c["index"] for c in payload["choices"]]
    assert set(indices) == set(range(n))
    assert len(indices) == len(set(indices))

    for c in payload["choices"]:
        assert c["finish_reason"] == "length"
        assert c["message"]["content"] == ""


@pytest.mark.core
@pytest.mark.chat
def test_chat_non_streaming_max_tokens_zero_with_stop_prioritizes_length(lsa_client, valid_chat_request):
    req = {
        **valid_chat_request,
        "max_tokens": 0,
        "stop": ["STOP"],
    }
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200
    payload = resp.json()

    for choice in payload["choices"]:
        assert choice["finish_reason"] == "length"
        assert choice["message"]["content"] == ""

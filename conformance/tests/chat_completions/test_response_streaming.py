import json

import pytest

from lsa_client.sse import iter_sse_events_strict
from lsa_client.validators import assert_error_object_shape, assert_extensions_object, assert_no_unknown_keys


def _read_stream_events(response):
    chunks = []
    error = None
    done = False

    for event in iter_sse_events_strict(response):
        if event.data == "[DONE]":
            done = True
            break

        payload = json.loads(event.data)
        assert isinstance(payload, dict), "SSE JSON payload must be an object"

        if "error" in payload:
            error = payload
            break

        chunks.append(payload)

    return {"chunks": chunks, "error": error, "done": done}


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.streaming
def test_chat_streaming_max_tokens_zero_terminates_with_done(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "stream": True, "max_tokens": 0}
    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)

    assert resp.status_code == 200
    parsed = _read_stream_events(resp)
    resp.close()

    assert parsed["error"] is None
    assert parsed["done"] is True
    assert len(parsed["chunks"]) >= 1

    # Validate chunk + choice invariants for max_tokens=0
    seen_ids = set()
    seen_models = set()
    seen_final = False

    for chunk in parsed["chunks"]:
        assert_no_unknown_keys(chunk, {"id", "object", "model", "choices", "extensions"})
        assert chunk["object"] == "chat.completion.chunk"
        assert isinstance(chunk["id"], str) and chunk["id"] != ""
        assert isinstance(chunk["model"], str) and chunk["model"] != ""
        seen_ids.add(chunk["id"])
        seen_models.add(chunk["model"])

        if "extensions" in chunk:
            assert_extensions_object(chunk["extensions"])

        choices = chunk["choices"]
        assert isinstance(choices, list) and len(choices) >= 1

        indices_in_chunk = []
        for choice in choices:
            assert_no_unknown_keys(choice, {"index", "delta", "finish_reason"})
            assert choice["index"] == 0
            indices_in_chunk.append(choice["index"])

            delta = choice["delta"]
            assert isinstance(delta, dict)
            assert_no_unknown_keys(delta, {"role", "content"})
            assert choice["finish_reason"] == "length"
            assert "content" not in delta
            seen_final = True

        assert len(indices_in_chunk) == len(set(indices_in_chunk))

    assert seen_final is True
    assert len(seen_ids) == 1
    assert len(seen_models) == 1


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.streaming
def test_chat_streaming_n_choices_max_tokens_zero_covers_all_indices(lsa_client, valid_chat_request):
    n = 3
    req = {**valid_chat_request, "stream": True, "max_tokens": 0, "n": n}
    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)

    assert resp.status_code == 200
    parsed = _read_stream_events(resp)
    resp.close()

    assert parsed["error"] is None
    assert parsed["done"] is True

    finals = set()
    for chunk in parsed["chunks"]:
        assert chunk["object"] == "chat.completion.chunk"
        assert isinstance(chunk["choices"], list) and 1 <= len(chunk["choices"]) <= n

        indices = [c["index"] for c in chunk["choices"]]
        assert len(indices) == len(set(indices)), "Duplicate indices within a chunk"

        for c in chunk["choices"]:
            idx = c["index"]
            assert idx in range(n)
            assert c["finish_reason"] == "length"
            delta = c["delta"]
            assert isinstance(delta, dict)
            assert "content" not in delta
            finals.add(idx)

    assert finals == set(range(n))


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.streaming
def test_chat_streaming_max_tokens_zero_with_stop_prioritizes_length(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "stream": True, "max_tokens": 0, "stop": ["STOP"]}
    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)

    assert resp.status_code == 200
    parsed = _read_stream_events(resp)
    resp.close()

    assert parsed["error"] is None
    assert parsed["done"] is True

    for chunk in parsed["chunks"]:
        assert chunk["object"] == "chat.completion.chunk"
        for choice in chunk["choices"]:
            assert choice["finish_reason"] == "length"
            assert "content" not in choice["delta"]


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.streaming
def test_chat_streaming_general_invariants(lsa_client, valid_chat_request):
    n = 2
    req = {**valid_chat_request, "stream": True, "max_tokens": 1, "n": n}
    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)

    assert resp.status_code == 200
    parsed = _read_stream_events(resp)
    resp.close()

    assert parsed["error"] is None
    assert parsed["done"] is True
    assert len(parsed["chunks"]) >= 1

    stream_id = None
    stream_model = None
    finals: set[int] = set()
    finalized: set[int] = set()

    for chunk in parsed["chunks"]:
        assert_no_unknown_keys(chunk, {"id", "object", "model", "choices", "extensions"})
        assert chunk["object"] == "chat.completion.chunk"
        assert isinstance(chunk["id"], str) and chunk["id"] != ""
        assert isinstance(chunk["model"], str) and chunk["model"] != ""

        if stream_id is None:
            stream_id = chunk["id"]
        else:
            assert chunk["id"] == stream_id

        if stream_model is None:
            stream_model = chunk["model"]
        else:
            assert chunk["model"] == stream_model

        if "extensions" in chunk:
            assert_extensions_object(chunk["extensions"])

        choices = chunk["choices"]
        assert isinstance(choices, list)
        assert 1 <= len(choices) <= n

        indices = [c["index"] for c in choices]
        assert len(indices) == len(set(indices)), "Duplicate indices within a chunk"

        for choice in choices:
            assert_no_unknown_keys(choice, {"index", "delta", "finish_reason"})
            idx = choice["index"]
            assert isinstance(idx, int)
            assert 0 <= idx < n
            assert idx not in finalized, "Update received after final for the same index"

            delta = choice["delta"]
            assert isinstance(delta, dict)
            assert_no_unknown_keys(delta, {"role", "content"})
            if "role" in delta:
                assert delta["role"] == "assistant"

            finish_reason = choice["finish_reason"]
            if finish_reason is None:
                # Delta update
                assert ("role" in delta) or ("content" in delta)
                if "content" in delta:
                    assert isinstance(delta["content"], str)
                    assert delta["content"] != ""
            else:
                # Final update
                assert isinstance(finish_reason, str) and finish_reason != ""
                finals.add(idx)
                finalized.add(idx)

    assert finals == set(range(n))


@pytest.mark.core
@pytest.mark.chat
@pytest.mark.streaming
def test_chat_streaming_extensions_may_vary_between_chunks(lsa_client, valid_chat_request):
    req = {**valid_chat_request, "stream": True, "max_tokens": 1}
    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)

    assert resp.status_code == 200
    parsed = _read_stream_events(resp)
    resp.close()

    # No strict assertion here: extensions are optional and may vary between chunks.
    # This test documents the allowance and ensures parsing tolerates presence/absence.
    assert parsed["error"] is None
    assert parsed["done"] is True

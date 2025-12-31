import json

import pytest
from jsonschema import validate

from lsa_client.sse import iter_sse_events_strict


MODULE_ID = "structured:v0.1"


@pytest.mark.modules
@pytest.mark.structured
def test_structured_non_streaming_output_is_valid_json_and_matches_schema(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    schema = {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"],
        "additionalProperties": False,
    }

    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Return an object with ok=true."}],
        "max_tokens": 64,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "ok",
                "schema": schema,
                "strict": True,
                "description": "A minimal boolean object",
            },
        },
    }

    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 200
    payload = resp.json()

    content = payload["choices"][0]["message"]["content"]
    parsed = json.loads(content)
    validate(parsed, schema)


@pytest.mark.modules
@pytest.mark.structured
def test_structured_completions_non_streaming_output_is_valid_json_and_matches_schema(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    schema = {
        "type": "object",
        "properties": {"ok": {"type": "boolean"}},
        "required": ["ok"],
        "additionalProperties": False,
    }

    req = {
        "model": model_id,
        "prompt": "Return an object with ok=true.",
        "max_tokens": 64,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "ok", "schema": schema, "strict": True},
        },
    }

    resp = lsa_client.post_json("/v1/completions", req)
    assert resp.status_code == 200
    payload = resp.json()

    text = payload["choices"][0]["text"]
    parsed = json.loads(text)
    validate(parsed, schema)


@pytest.mark.modules
@pytest.mark.structured
@pytest.mark.streaming
def test_structured_streaming_reconstructs_valid_json(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    schema = {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "string"}}},
        "required": ["items"],
        "additionalProperties": False,
    }

    req = {
        "model": model_id,
        "messages": [{"role": "user", "content": "Return items: [\"red\",\"green\"]"}],
        "stream": True,
        "max_tokens": 128,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "items", "schema": schema, "strict": True},
        },
    }

    resp = lsa_client.post_json("/v1/chat/completions", req, stream=True)
    assert resp.status_code == 200

    chunks = []
    done = False
    for event in iter_sse_events_strict(resp):
        if event.data == "[DONE]":
            done = True
            break
        payload = json.loads(event.data)
        if "error" in payload:
            pytest.fail(f"Unexpected error event: {payload!r}")
        chunks.append(payload)
    resp.close()

    assert done is True
    assert chunks

    # Reconstruct content for index 0 according to LSA Core (concat delta.content in received order).
    parts = []
    for chunk in chunks:
        for choice in chunk["choices"]:
            if choice["index"] != 0:
                continue
            delta = choice["delta"]
            parts.append(delta.get("content", ""))
    content = "".join(parts)

    parsed = json.loads(content)
    validate(parsed, schema)


@pytest.mark.modules
@pytest.mark.structured
@pytest.mark.streaming
def test_structured_completions_streaming_reconstructs_valid_json(lsa_client, model_id, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    schema = {
        "type": "object",
        "properties": {"items": {"type": "array", "items": {"type": "string"}}},
        "required": ["items"],
        "additionalProperties": False,
    }

    req = {
        "model": model_id,
        "prompt": "Return items: [\"red\",\"green\"]",
        "stream": True,
        "max_tokens": 128,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "items", "schema": schema, "strict": True},
        },
    }

    resp = lsa_client.post_json("/v1/completions", req, stream=True)
    assert resp.status_code == 200

    chunks = []
    done = False
    for event in iter_sse_events_strict(resp):
        if event.data == "[DONE]":
            done = True
            break
        payload = json.loads(event.data)
        if "error" in payload:
            pytest.fail(f"Unexpected error event: {payload!r}")
        chunks.append(payload)
    resp.close()

    assert done is True
    assert chunks

    # Reconstruct text for index 0 according to LSA Core (concat text in received order).
    parts = []
    for chunk in chunks:
        for choice in chunk["choices"]:
            if choice["index"] != 0:
                continue
            parts.append(choice["text"])
    text = "".join(parts)

    parsed = json.loads(text)
    validate(parsed, schema)

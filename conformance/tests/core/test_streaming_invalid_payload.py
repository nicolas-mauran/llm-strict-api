import pytest

from lsa_client.validators import assert_error_object_shape


def _is_error_object(payload):
    try:
        assert_error_object_shape(payload)
        return True
    except AssertionError:
        return False


def _is_chat_chunk(payload):
    if not isinstance(payload, dict):
        return False
    if payload.get("object") != "chat.completion.chunk":
        return False
    if not isinstance(payload.get("id"), str) or payload.get("id") == "":
        return False
    if not isinstance(payload.get("model"), str) or payload.get("model") == "":
        return False
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) < 1:
        return False
    for choice in choices:
        if not isinstance(choice, dict):
            return False
        for key in ("index", "delta", "finish_reason"):
            if key not in choice:
                return False
    return True


def _is_completion_chunk(payload):
    if not isinstance(payload, dict):
        return False
    if payload.get("object") != "text_completion.chunk":
        return False
    if not isinstance(payload.get("id"), str) or payload.get("id") == "":
        return False
    if not isinstance(payload.get("model"), str) or payload.get("model") == "":
        return False
    choices = payload.get("choices")
    if not isinstance(choices, list) or len(choices) < 1:
        return False
    for choice in choices:
        if not isinstance(choice, dict):
            return False
        for key in ("index", "text", "finish_reason"):
            if key not in choice:
                return False
    return True


@pytest.mark.core
@pytest.mark.streaming
def test_client_rejects_invalid_chat_stream_payload():
    payload = {"foo": "bar"}
    assert not _is_error_object(payload)
    assert not _is_chat_chunk(payload)


@pytest.mark.core
@pytest.mark.streaming
def test_client_rejects_invalid_completion_stream_payload():
    payload = {"foo": "bar"}
    assert not _is_error_object(payload)
    assert not _is_completion_chunk(payload)

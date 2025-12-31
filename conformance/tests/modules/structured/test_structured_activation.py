import pytest

from lsa_client.validators import assert_error_object_shape


MODULE_ID = "structured:v0.1"


@pytest.mark.modules
@pytest.mark.structured
def test_structured_module_gating_when_not_activated(lsa_client, valid_chat_request, is_module_active):
    if is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} is activated")

    req = {
        **valid_chat_request,
        "max_tokens": 0,
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "x", "schema": {"type": "object"}, "strict": True},
        },
    }
    resp = lsa_client.post_json("/v1/chat/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


@pytest.mark.modules
@pytest.mark.structured
def test_structured_module_declared_when_activated(capabilities, is_module_active):
    if not is_module_active(MODULE_ID):
        pytest.skip(f"{MODULE_ID} not activated")

    lsa = capabilities.get("lsa", {})
    assert isinstance(lsa, dict)
    modules = lsa.get("modules", [])
    assert isinstance(modules, list)
    assert MODULE_ID in modules

    # Optional metadata under capabilities.extensions["lsa.structured"]
    extensions = capabilities.get("extensions")
    if extensions is None:
        return

    assert isinstance(extensions, dict)
    if "lsa.structured" in extensions:
        assert isinstance(extensions["lsa.structured"], dict)


@pytest.mark.modules
@pytest.mark.structured
def test_structured_metadata_present_when_expected(capabilities, is_module_active, expect_structured_metadata):
    if not expect_structured_metadata:
        pytest.skip("structured metadata not required")
    if not is_module_active(MODULE_ID):
        pytest.fail("structured metadata expected but module is not active")

    extensions = capabilities.get("extensions")
    assert isinstance(extensions, dict)
    assert "lsa.structured" in extensions
    assert isinstance(extensions["lsa.structured"], dict)

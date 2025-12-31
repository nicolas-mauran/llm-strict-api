import pytest

from lsa_client.validators import assert_extensions_object, assert_no_unknown_keys


@pytest.mark.core
@pytest.mark.models
def test_models_endpoint_shape(lsa_client):
    resp = lsa_client.get_json("/v1/models")
    assert resp.status_code == 200
    payload = resp.json()

    assert_no_unknown_keys(payload, {"object", "data"})
    assert payload["object"] == "list"
    assert isinstance(payload["data"], list)

    for item in payload["data"]:
        assert isinstance(item, dict)
        assert_no_unknown_keys(item, {"id", "object", "created", "owned_by", "extensions"})
        assert item["object"] == "model"
        assert isinstance(item["id"], str) and item["id"] != ""

        if "created" in item:
            assert isinstance(item["created"], int) and item["created"] >= 0
        if "owned_by" in item:
            assert isinstance(item["owned_by"], str)
        if "extensions" in item:
            assert_extensions_object(item["extensions"])


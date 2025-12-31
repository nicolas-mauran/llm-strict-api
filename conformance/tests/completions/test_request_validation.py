import pytest

from lsa_client.validators import assert_error_object_shape


@pytest.mark.core
@pytest.mark.completions
def test_prompt_must_be_string(lsa_client, model_id):
    req = {"model": model_id, "prompt": 123}
    resp = lsa_client.post_json("/v1/completions", req)
    assert resp.status_code == 400
    assert_error_object_shape(resp.json())


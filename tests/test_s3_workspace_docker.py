"""Real product journey; never independent customer-pilot evidence."""
import pytest

pytestmark = pytest.mark.docker


def test_empty_project_to_real_behavior_and_private_regression(tmp_path):
    from scripts.check_s3_product_ui import verify
    result = verify(tmp_path / 'product.json')
    assert result['status'] == 'passed'
    assert result['real_cli_enrollment'] and result['real_docker']
    assert result['manual_hash_entries'] == 0
    assert result['manual_runtime_json_entries'] == 0
    assert result['private_canonical_regression']
    assert result['live_api_calls'] == 0
    assert not result['external_pilot_verified']

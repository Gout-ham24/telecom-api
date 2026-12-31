import pytest

from app.load import to_mb


def test_gb_is_converted_to_mb():
    assert to_mb("1.5", "GB") == 1536
    assert to_mb("500", "mb") == 500


def test_unknown_unit_is_rejected():
    with pytest.raises(ValueError):
        to_mb("1", "KB")
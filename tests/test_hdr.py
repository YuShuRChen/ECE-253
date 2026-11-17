import pytest
from ece253.video import ensure_supported_transfer


def test_hdr_cannot_silently_become_sdr_training_data():
    for transfer in (16, 18):
        with pytest.raises(ValueError, match='tone-mapping'):
            ensure_supported_transfer(transfer)
    ensure_supported_transfer(1)

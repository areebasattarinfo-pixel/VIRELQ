
from unittest.mock import MagicMock, patch

from backend.models import EnergyReading
from backend.worker import process_batch


def test_replaying_same_batch_does_not_insert_duplicates():
    metadata = {
        "batch_id": "replay-test-batch",
        "source": "csv",
        "data_type": "energy",
        "site_id": "FACTORY_01",
    }

    raw_bytes = b"test energy csv data"

    transformed_rows = [
        {
            "batch_id": "replay-test-batch",
            "site_id": "FACTORY_01",
            "meter_id": "METER_01",
            "consumption_kw": 12.5,
        }
    ]

    fake_batch = MagicMock()
    fake_session = MagicMock()
    fake_session.get.return_value = fake_batch

    with (
        patch("backend.worker.read_raw_file", return_value=raw_bytes),
        patch("backend.worker.transform_csv", return_value=transformed_rows),
        patch("backend.worker.save_rows", side_effect=[1, 0]) as mock_save,
        patch("backend.worker.SessionLocal") as mock_session_local,
    ):
        mock_session_local.return_value.__enter__.return_value = fake_session

        first_result = process_batch(metadata)
        second_result = process_batch(metadata)

    assert first_result == 1
    assert second_result == 0

    assert mock_save.call_count == 2
    assert mock_save.call_args_list[0].args[0] is EnergyReading
    assert mock_save.call_args_list[1].args[0] is EnergyReading

    assert fake_batch.status == "done"
    assert fake_batch.record_count == 1
    assert fake_session.commit.call_count == 2

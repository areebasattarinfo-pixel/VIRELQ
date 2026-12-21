
from unittest.mock import MagicMock, patch

from backend.models import EnergyReading
from backend.worker import save_rows


def test_save_rows_uses_duplicate_conflict_protection():
    rows = [
        {
            "batch_id": "test-batch",
            "site_id": "FACTORY_01",
            "timestamp": "2026-12-21T10:00:00+00:00",
            "meter_id": "METER_01",
            "consumption_kw": 12.5,
            "grid_import_kw": 10.0,
            "grid_export_kw": 2.5,
            "status": "normal",
        }
    ]

    fake_result = MagicMock()
    fake_result.rowcount = 1

    fake_session = MagicMock()
    fake_session.execute.return_value = fake_result

    with patch("backend.worker.SessionLocal") as mock_session_local:
        mock_session_local.return_value.__enter__.return_value = fake_session

        inserted_count = save_rows(
            EnergyReading,
            rows,
            ["site_id", "meter_id", "timestamp"],
        )

    statement = fake_session.execute.call_args.args[0]
    sql = str(statement.compile(dialect=__import__(
        "sqlalchemy.dialects.postgresql", fromlist=["dialect"]
    ).dialect()))

    assert "ON CONFLICT (site_id, meter_id, timestamp) DO NOTHING" in sql
    assert inserted_count == 1
    fake_session.commit.assert_called_once()


def test_save_rows_returns_zero_for_empty_rows():
    with patch("backend.worker.SessionLocal") as mock_session_local:
        inserted_count = save_rows(
            EnergyReading,
            [],
            ["site_id", "meter_id", "timestamp"],
        )

    assert inserted_count == 0
    mock_session_local.assert_not_called()

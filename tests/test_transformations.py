import json
from datetime import datetime, timezone

from backend.worker import (
    parse_timestamp,
    transform_csv,
    transform_open_meteo,
    transform_pvgis,
)


def test_parse_iso_timestamp():
    result = parse_timestamp("2026-12-21T10:30:00Z")

    assert result == datetime(
        2026, 12, 21, 10, 30, tzinfo=timezone.utc
    )


def test_parse_pvgis_timestamp():
    result = parse_timestamp("20230101:0010")

    assert result == datetime(
        2023, 1, 1, 0, 10, tzinfo=timezone.utc
    )


def test_transform_energy_csv():
    raw = (
        b"timestamp,meter_id,consumption_kw,grid_import_kw,"
        b"grid_export_kw,status\n"
        b"2026-12-21T10:00:00Z,METER_01,12.5,10.0,2.5,normal\n"
    )

    rows = transform_csv(raw, "energy", "batch-1", "FACTORY_01")

    assert len(rows) == 1
    assert rows[0]["meter_id"] == "METER_01"
    assert rows[0]["consumption_kw"] == 12.5
    assert rows[0]["grid_import_kw"] == 10.0
    assert rows[0]["grid_export_kw"] == 2.5
    assert rows[0]["site_id"] == "FACTORY_01"


def test_transform_solar_csv():
    raw = (
        b"timestamp,inverter_id,power_kw,energy_kwh,"
        b"irradiance_w_m2,inverter_status\n"
        b"2026-12-21T10:00:00Z,INV_01,8.5,20.0,750.0,online\n"
    )

    rows = transform_csv(raw, "solar", "batch-2", "FACTORY_01")

    assert len(rows) == 1
    assert rows[0]["inverter_id"] == "INV_01"
    assert rows[0]["power_kw"] == 8.5
    assert rows[0]["energy_kwh"] == 20.0
    assert rows[0]["irradiance_w_m2"] == 750.0


def test_transform_open_meteo():
    payload = {
        "hourly": {
            "time": ["2026-12-21T10:00"],
            "temperature_2m": [25.5],
            "relative_humidity_2m": [60],
            "cloud_cover": [20],
            "shortwave_radiation": [500],
            "wind_speed_10m": [12.0],
        }
    }

    rows = transform_open_meteo(
        json.dumps(payload).encode(),
        "batch-3",
        "FACTORY_01",
    )

    assert len(rows) == 1
    assert rows[0]["temperature_c"] == 25.5
    assert rows[0]["humidity_pct"] == 60
    assert rows[0]["irradiance_w_m2"] == 500
    assert rows[0]["wind_speed_kmh"] == 12.0


def test_transform_pvgis_converts_power_to_kw():
    payload = {
        "outputs": {
            "hourly": [
                {
                    "time": "20230101:0010",
                    "P": "2500",
                    "G(i)": "450",
                    "T2m": "22.5",
                    "WS10m": "3.2",
                }
            ]
        }
    }

    rows = transform_pvgis(
        json.dumps(payload).encode(),
        "batch-4",
        "FACTORY_01",
    )

    assert len(rows) == 1
    assert rows[0]["power_kw"] == 2.5
    assert rows[0]["irradiance_w_m2"] == 450.0
    assert rows[0]["temperature_c"] == 22.5
    assert rows[0]["wind_speed_ms"] == 3.2

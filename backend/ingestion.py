
import json
import shutil
import uuid

from datetime import datetime, timezone
from pathlib import Path

import httpx
from sqlalchemy import select

from backend.config import settings
from backend.database import SessionLocal
from backend.models import ProcessedBatch
from backend.queue import publish_batch


PROJECT_ROOT = Path(__file__).resolve().parent.parent
INBOX_DIR = PROJECT_ROOT / "data" / "inbox"
RAW_DIR = PROJECT_ROOT / "data" / "raw"

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

PVGIS_URL = "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc"


def register_batch(batch_id, source, data_type, file_name, record_count):
    now = datetime.now(timezone.utc)

    metadata = {
        "batch_id": batch_id,
        "source": source,
        "data_type": data_type,
        "site_id": settings.site_id,
        "file_name": file_name,
        "record_count": record_count,
        "status": "pending",
        "created_at_utc": now.isoformat(),
    }

    metadata_path = RAW_DIR / f"{batch_id}.meta.json"
    temporary_path = RAW_DIR / f"{batch_id}.meta.json.tmp"

    temporary_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8",
    )
    temporary_path.replace(metadata_path)

    with SessionLocal() as db:
        existing = db.get(ProcessedBatch, batch_id)

        if existing is None:
            db.add(
                ProcessedBatch(
                    batch_id=batch_id,
                    site_id=settings.site_id,
                    created_at_utc=now,
                    status="pending",
                    record_count=record_count,
                )
            )
            db.commit()

    return metadata


def save_raw_batch(source, data_type, raw_bytes, extension, record_count):
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    batch_id = str(uuid.uuid4())
    file_name = f"{batch_id}.{extension}"
    raw_path = RAW_DIR / file_name

    raw_path.write_bytes(raw_bytes)

    try:
        metadata = register_batch(
            batch_id=batch_id,
            source=source,
            data_type=data_type,
            file_name=file_name,
            record_count=record_count,
        )
    except Exception:
        raw_path.unlink(missing_ok=True)
        raise

    # Publish batch metadata to RabbitMQ after raw data is saved.
        publish_batch(metadata)

    print(
        f"[INGESTED] {source} | {data_type} | "
        f"{record_count} records | {batch_id}"
    )

    return metadata


def count_csv_records(raw_bytes):
    text = raw_bytes.decode("utf-8-sig")
    lines = [line for line in text.splitlines() if line.strip()]

    return max(len(lines) - 1, 0)


def collect_csv_files():
    INBOX_DIR.mkdir(parents=True, exist_ok=True)

    files = {
        "energy_meter.csv": "energy",
        "inverter.csv": "solar",
    }

    for file_name, data_type in files.items():
        source_path = INBOX_DIR / file_name

        if not source_path.exists():
            print(f"[SKIPPED] Missing CSV: {file_name}")
            continue

        raw_bytes = source_path.read_bytes()

        if not raw_bytes:
            print(f"[SKIPPED] Empty CSV: {file_name}")
            continue

        save_raw_batch(
            source="csv_inbox",
            data_type=data_type,
            raw_bytes=raw_bytes,
            extension="csv",
            record_count=count_csv_records(raw_bytes),
        )

        source_path.unlink()


def collect_open_meteo():
    params = {
        "latitude": settings.open_meteo_latitude,
        "longitude": settings.open_meteo_longitude,
        "hourly": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "cloud_cover,"
            "shortwave_radiation,"
            "wind_speed_10m"
        ),
        "forecast_days": 1,
        "timezone": "UTC",
    }

    response = httpx.get(
        OPEN_METEO_URL,
        params=params,
        timeout=60,
    )
    response.raise_for_status()

    payload = response.json()
    record_count = len(payload.get("hourly", {}).get("time", []))

    save_raw_batch(
        source="open_meteo",
        data_type="weather",
        raw_bytes=response.content,
        extension="json",
        record_count=record_count,
    )


def collect_pvgis():
    params = {
        "lat": settings.open_meteo_latitude,
        "lon": settings.open_meteo_longitude,
        "startyear": 2023,
        "endyear": 2023,
        "pvcalculation": 1,
        "peakpower": 120,
        "loss": 14,
        "outputformat": "json",
    }

    response = httpx.get(
        PVGIS_URL,
        params=params,
        timeout=120,
    )
    response.raise_for_status()

    payload = response.json()
    record_count = len(
        payload.get("outputs", {}).get("hourly", [])
    )

    save_raw_batch(
        source="pvgis",
        data_type="solar_reference",
        raw_bytes=response.content,
        extension="json",
        record_count=record_count,
    )


def run_ingestion():
    print("Starting VIRELQ ingestion...")

    collect_open_meteo()
    collect_pvgis()
    collect_csv_files()

    print("VIRELQ ingestion completed.")


if __name__ == "__main__":
    run_ingestion()


import csv
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pika
from sqlalchemy.dialects.postgresql import insert

from backend.config import settings
from backend.events import publish_batch_event
from backend.database import SessionLocal
from backend.models import (
    EnergyReading,
    SolarReading,
    WeatherReading,
    SolarReference,
    ProcessedBatch,
)
from backend.queue import (
    MAIN_QUEUE,
    RETRY_QUEUE,
    DLQ_QUEUE,
    DLX_EXCHANGE,
    get_connection,
)
from prometheus_client import start_http_server

from backend.metrics import (
    batches_processed_total,
    batches_failed_total,
    batch_processing_seconds,
    rows_written_total,
    worker_busy,
)
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

MAX_RETRIES = 2


def parse_timestamp(value):
    """Convert source timestamps into timezone-aware datetimes."""
    value = str(value).strip()

    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        # PVGIS timestamps commonly look like 20230101:0010
        parsed = datetime.strptime(value, "%Y%m%d:%H%M")

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed


def read_raw_file(metadata):
    raw_path = RAW_DIR / metadata["file_name"]

    if not raw_path.exists():
        raise FileNotFoundError(f"Raw file not found: {raw_path}")

    return raw_path.read_bytes()


def transform_csv(raw_bytes, data_type, batch_id, site_id):
    text = raw_bytes.decode("utf-8-sig")

# Ignore empty lines before reading CSV headers
    lines = [
    line for line in text.splitlines()
    if line.strip()
    ]

    reader = csv.DictReader(lines)

    rows = []

    for item in reader:
        if data_type == "energy":
            rows.append({
                "batch_id": batch_id,
                "site_id": site_id,
                "timestamp": parse_timestamp(item["timestamp"]),
                "meter_id": item["meter_id"],
                "consumption_kw": float(item["consumption_kw"]),
                "grid_import_kw": float(item["grid_import_kw"]),
                "grid_export_kw": float(item["grid_export_kw"]),
                "status": item["status"],
            })

        elif data_type == "solar":
            rows.append({
                "batch_id": batch_id,
                "site_id": site_id,
                "timestamp": parse_timestamp(item["timestamp"]),
                "inverter_id": item["inverter_id"],
                "power_kw": float(item["power_kw"]),
                "energy_kwh": float(item["energy_kwh"]),
                "irradiance_w_m2": float(item["irradiance_w_m2"]),
                "inverter_status": item["inverter_status"],
            })

    return rows


def transform_open_meteo(raw_bytes, batch_id, site_id):
    payload = json.loads(raw_bytes.decode("utf-8"))
    hourly = payload["hourly"]

    rows = []

    for index, timestamp in enumerate(hourly["time"]):
        rows.append({
            "batch_id": batch_id,
            "site_id": site_id,
            "timestamp": parse_timestamp(timestamp),
            "temperature_c": hourly["temperature_2m"][index],
            "humidity_pct": hourly["relative_humidity_2m"][index],
            "cloud_cover_pct": hourly["cloud_cover"][index],
            "irradiance_w_m2": hourly["shortwave_radiation"][index],
            "wind_speed_kmh": hourly["wind_speed_10m"][index],
        })

    return rows


def transform_pvgis(raw_bytes, batch_id, site_id):
    payload = json.loads(raw_bytes.decode("utf-8"))
    hourly = payload["outputs"]["hourly"]

    rows = []

    for item in hourly:
        rows.append({
            "batch_id": batch_id,
            "site_id": site_id,
            "timestamp": parse_timestamp(item["time"]),
            "power_kw": float(item["P"]) / 1000,
            "irradiance_w_m2": float(item["G(i)"]),
            "temperature_c": float(item["T2m"]),
            "wind_speed_ms": float(item["WS10m"]),
        })

    return rows


def save_rows(model, rows, unique_columns):
    if not rows:
        return 0

    statement = (
        insert(model)
        .values(rows)
        .on_conflict_do_nothing(index_elements=unique_columns)
    )

    with SessionLocal() as db:
        result = db.execute(statement)
        db.commit()
        return result.rowcount


def update_batch_status(batch_id, status):
    with SessionLocal() as db:
        batch = db.get(ProcessedBatch, batch_id)

        if batch is not None:
            batch.status = status

            if status == "done":
                batch.processed_at = datetime.now(timezone.utc)

            db.commit()


def process_batch(metadata):
    batch_id = metadata["batch_id"]
    source = metadata["source"]
    data_type = metadata["data_type"]
    site_id = metadata["site_id"]

    raw_bytes = read_raw_file(metadata)

    if source == "open_meteo":
        rows = transform_open_meteo(raw_bytes, batch_id, site_id)
        model = WeatherReading
        unique_columns = ["site_id", "timestamp"]

    elif source == "pvgis":
        rows = transform_pvgis(raw_bytes, batch_id, site_id)
        model = SolarReference
        unique_columns = ["site_id", "timestamp"]

    elif data_type == "energy":
        rows = transform_csv(raw_bytes, data_type, batch_id, site_id)
        model = EnergyReading
        unique_columns = ["site_id", "meter_id", "timestamp"]

    elif data_type == "solar":
        rows = transform_csv(raw_bytes, data_type, batch_id, site_id)
        model = SolarReading
        unique_columns = ["site_id", "inverter_id", "timestamp"]

    else:
        raise ValueError(f"Unsupported batch source: {source}")

    inserted = save_rows(model, rows, unique_columns)

    with SessionLocal() as db:
        batch = db.get(ProcessedBatch, batch_id)

        if batch is not None:
            batch.status = "done"
            batch.record_count = len(rows)
            batch.processed_at = datetime.now(timezone.utc)
            db.commit()

    print(
        f"[DONE] {batch_id} | {data_type} | "
        f"Read: {len(rows)} | Inserted: {inserted}"
    )
    return inserted

def publish_retry(channel, body, properties, retry_count):
    headers = dict(properties.headers or {})
    headers["x-retry-count"] = retry_count

    retry_properties = pika.BasicProperties(
        delivery_mode=2,
        content_type="application/json",
        message_id=properties.message_id,
        headers=headers,
    )

    channel.basic_publish(
        exchange="",
        routing_key=RETRY_QUEUE,
        body=body,
        properties=retry_properties,
        mandatory=True,
    )


def publish_to_dlq(channel, body, properties):
    channel.basic_publish(
        exchange=DLX_EXCHANGE,
        routing_key=MAIN_QUEUE,
        body=body,
        properties=pika.BasicProperties(
            delivery_mode=2,
            content_type="application/json",
            message_id=properties.message_id,
            headers=properties.headers or {},
        ),
        mandatory=True,
    )



def on_message(channel, method, properties, body):
    start_time = time.perf_counter()
    worker_busy.inc()

    try:
        try:
            metadata = json.loads(body.decode("utf-8"))
            batch_id = metadata["batch_id"]

            update_batch_status(batch_id, "processing")
            publish_batch_event("batch.processing", batch_id)
            inserted = process_batch(metadata)

            channel.basic_ack(delivery_tag=method.delivery_tag)

            batches_processed_total.inc()
            rows_written_total.inc(inserted)
            publish_batch_event("batch.done", batch_id, {"rows_inserted": inserted})

        except Exception as error:
            headers = properties.headers or {}
            retry_count = int(headers.get("x-retry-count", 0))
            batch_id = properties.message_id or "unknown"

            print(f"[ERROR] Batch {batch_id}: {error}")

            if retry_count < MAX_RETRIES:
                try:
                    update_batch_status(batch_id, "pending")
                    publish_retry(
                        channel, body, properties, retry_count + 1
                    )
                    channel.basic_ack(delivery_tag=method.delivery_tag)
                    print(f"[RETRY] {batch_id} | Attempt {retry_count + 1}")

                except Exception as retry_error:
                    print(f"[RETRY ERROR] {retry_error}")
                    channel.basic_nack(
                        delivery_tag=method.delivery_tag,
                        requeue=True,
                    )

            else:
                try:
                    update_batch_status(batch_id, "failed")
                    publish_to_dlq(channel, body, properties)
                    channel.basic_ack(delivery_tag=method.delivery_tag)
                    batches_failed_total.inc()
                    print(f"[DLQ] {batch_id} moved to dead letter queue")

                    publish_batch_event("batch.failed", batch_id, {"error": str(error)})

                except Exception as dlq_error:
                    print(f"[DLQ ERROR] {dlq_error}")
                    channel.basic_nack(
                        delivery_tag=method.delivery_tag,
                        requeue=True,
                    )

    finally:
        batch_processing_seconds.observe(
            time.perf_counter() - start_time
        )
        worker_busy.dec()


def start_worker():
    start_http_server(8001)

    while True:
        connection = None

        try:
            print("[WORKER] Connecting to RabbitMQ...")

            connection = get_connection()
            channel = connection.channel()

            channel.confirm_delivery()
            channel.basic_qos(prefetch_count=1)

            channel.basic_consume(
                queue=MAIN_QUEUE,
                on_message_callback=on_message,
            )

            print("[WORKER] VIRELQ worker started.")
            print("[WORKER] Waiting for batches...")

            channel.start_consuming()

        except KeyboardInterrupt:
            print("\n[WORKER] Stopping...")
            break

        except (pika.exceptions.AMQPError, OSError) as error:
            print(f"[WORKER] RabbitMQ connection error: {error}")
            print("[WORKER] Retrying in 5 seconds...")
            time.sleep(5)

        finally:
            if connection is not None and connection.is_open:
                connection.close()


if __name__ == "__main__":
    start_worker()

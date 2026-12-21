
import time

from sqlalchemy import func
from backend.queue import declare_queues

from backend.database import SessionLocal
from backend.models import SolarReference
from backend.ingestion import (
    collect_open_meteo,
    collect_pvgis,
    collect_csv_files,
)
from backend.publisher import publish_pending_batches


CSV_INTERVAL = 5 * 60
WEATHER_INTERVAL = 60 * 60
CHECK_INTERVAL = 10
RECOVERY_INTERVAL = 5 * 60


def run_task(name, task):
    print(f"\n[SCHEDULER] Starting: {name}")

    try:
        task()
        print(f"[SCHEDULER] Completed: {name}")
    except Exception as error:
        print(f"[SCHEDULER ERROR] {name}: {error}")


def solar_reference_exists():
    with SessionLocal() as db:
        count = db.query(func.count(SolarReference.id)).scalar()
        return count > 0


def start_scheduler():
    print("[SCHEDULER] VIRELQ ingestion scheduler started.")

    # Declare RabbitMQ queues before recovering pending batches.
    run_task("RabbitMQ queue declaration", declare_queues)

# Recover previously pending batches.
    run_task("Pending batch recovery", publish_pending_batches)

    if not solar_reference_exists():
        run_task("Initial PVGIS ingestion", collect_pvgis)
    else:
        print("[SCHEDULER] PVGIS reference already exists. Skipping.")

    last_csv = 0
    last_weather = 0
    last_recovery = time.monotonic()

    while True:
        now = time.monotonic()
        if now - last_recovery >= RECOVERY_INTERVAL:
             last_recovery = now
             run_task("Pending batch recovery", publish_pending_batches)
        if now - last_csv >= CSV_INTERVAL:
            last_csv = now
            run_task("CSV inbox collection", collect_csv_files)

        if now - last_weather >= WEATHER_INTERVAL:
            last_weather = now
            run_task("Open-Meteo collection", collect_open_meteo)

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    start_scheduler()


import json

from pathlib import Path
from backend.queue import publish_batch
from backend.database import SessionLocal
from backend.models import ProcessedBatch

RAW_DIR = Path("data/raw")

with SessionLocal() as db:
    batch = (
        db.query(ProcessedBatch)
        .filter(
            ProcessedBatch.status == "done",
            ProcessedBatch.record_count == 5,
        )
        .first()
    )

    if batch is None:
        raise RuntimeError("No completed 5-record batch found.")

    metadata_path = RAW_DIR / f"{batch.batch_id}.meta.json"
    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    print("Replaying completed batch:", batch.batch_id)

    publish_batch(metadata)

    print("Batch published again successfully.")

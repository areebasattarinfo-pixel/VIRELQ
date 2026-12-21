import json
from pathlib import Path

from backend.queue import publish_batch
from backend.database import SessionLocal
from backend.models import ProcessedBatch

RAW_DIR = Path("data/raw")

with SessionLocal() as db:
    batches = (
        db.query(ProcessedBatch)
        .filter(ProcessedBatch.status == "done")
        .all()
    )

    valid_batches = []

    for batch in batches:
        metadata_path = RAW_DIR / f"{batch.batch_id}.meta.json"

        if metadata_path.exists():
            valid_batches.append(metadata_path)

    if len(valid_batches) < 3:
        raise RuntimeError("At least 3 completed batches with metadata are required.")

    for metadata_path in valid_batches:
        metadata = json.loads(
            metadata_path.read_text(encoding="utf-8")
        )

        publish_batch(metadata)
        print("Published:", metadata["batch_id"])

print("\nParallel test batches published successfully.")
import json
from pathlib import Path

from backend.config import settings
from backend.database import SessionLocal
from backend.models import ProcessedBatch
from backend.queue import publish_batch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def publish_pending_batches():
    published = 0

    with SessionLocal() as db:
        pending_batches = (
            db.query(ProcessedBatch)
            .filter(ProcessedBatch.status == "pending")
            .all()
        )

        for batch in pending_batches:
            metadata_path = RAW_DIR / f"{batch.batch_id}.meta.json"

            if not metadata_path.exists():
                print(f"[SKIP] Metadata missing: {batch.batch_id}")
                continue

            metadata = json.loads(
                metadata_path.read_text(encoding="utf-8")
            )

            if publish_batch(metadata):
                published += 1
                print(f"[PUBLISHED] {batch.batch_id}")

    print(f"\nTotal batches published: {published}")


if __name__ == "__main__":
    publish_pending_batches()
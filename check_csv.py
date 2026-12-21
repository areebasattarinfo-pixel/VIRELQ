
import json
import csv
from pathlib import Path

raw_dir = Path("data/raw")

batch_ids = [
    "a54ab269-09b0-4cb1-9bb8-519e0793840d",
    "914cc410-780b-4a41-a70d-a4edebd2451b",
]

for batch_id in batch_ids:
    metadata_path = raw_dir / f"{batch_id}.meta.json"

    metadata = json.loads(
        metadata_path.read_text(encoding="utf-8")
    )

    print("\nBATCH:", batch_id)
    print("TYPE:", metadata.get("data_type"))
    print("FILE:", metadata.get("file_name"))

    raw_path = raw_dir / metadata["file_name"]
    raw_bytes = raw_path.read_bytes()
    content = raw_bytes.decode("utf-8-sig")

    print("\nRAW CONTENT:")
    print(content[:500])

    reader = csv.reader(content.splitlines())
    print("\nCSV HEADERS:")
    print(next(reader))

    print("-" * 50)


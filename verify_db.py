
from sqlalchemy import text
from backend.database import engine

tables = [
    "energy_readings",
    "solar_readings",
    "weather_readings",
    "solar_reference",
    "processed_batches",
]

with engine.connect() as connection:
    print("\nVIRELQ DATABASE VERIFICATION\n")

    for table in tables:
        count = connection.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar_one()

        print(f"{table}: {count}")

    print("\nBATCH STATUS VERIFICATION\n")

    results = connection.execute(
        text("""
            SELECT status, COUNT(*)
            FROM processed_batches
            GROUP BY status
            ORDER BY status
        """)
    ).all()

    for status, count in results:
        print(f"{status}: {count}")


from sqlalchemy import inspect

from backend.database import Base, engine
import backend.models


REQUIRED_TABLES = {
    "energy_readings",
    "solar_readings",
    "weather_readings",
    "solar_reference",
    "processed_batches",
}


def initialize_database():
    Base.metadata.create_all(bind=engine)

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    missing_tables = REQUIRED_TABLES - existing_tables

    if missing_tables:
        raise RuntimeError(
            f"Database initialization failed. Missing: {missing_tables}"
        )

    print("VIRELQ database initialized successfully.")

    for table in sorted(REQUIRED_TABLES):
        print(f"[OK] {table}")


if __name__ == "__main__":
    initialize_database()

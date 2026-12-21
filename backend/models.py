
from datetime import datetime

from sqlalchemy import (
    DateTime,
    Float,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class EnergyReading(Base):
    __tablename__ = "energy_readings"

    __table_args__ = (
        UniqueConstraint(
            "site_id", "meter_id", "timestamp",
            name="uq_energy_meter_timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False)
    site_id: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    meter_id: Mapped[str] = mapped_column(String, nullable=False)
    consumption_kw: Mapped[float | None] = mapped_column(Float)
    grid_import_kw: Mapped[float | None] = mapped_column(Float)
    grid_export_kw: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str | None] = mapped_column(String)


class SolarReading(Base):
    __tablename__ = "solar_readings"

    __table_args__ = (
        UniqueConstraint(
            "site_id", "inverter_id", "timestamp",
            name="uq_solar_inverter_timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False)
    site_id: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    inverter_id: Mapped[str] = mapped_column(String, nullable=False)
    power_kw: Mapped[float | None] = mapped_column(Float)
    energy_kwh: Mapped[float | None] = mapped_column(Float)
    irradiance_w_m2: Mapped[float | None] = mapped_column(Float)
    inverter_status: Mapped[str | None] = mapped_column(String)


class WeatherReading(Base):
    __tablename__ = "weather_readings"

    __table_args__ = (
        UniqueConstraint(
            "site_id", "timestamp",
            name="uq_weather_site_timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False)
    site_id: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    temperature_c: Mapped[float | None] = mapped_column(Float)
    humidity_pct: Mapped[float | None] = mapped_column(Float)
    cloud_cover_pct: Mapped[float | None] = mapped_column(Float)
    irradiance_w_m2: Mapped[float | None] = mapped_column(Float)
    wind_speed_kmh: Mapped[float | None] = mapped_column(Float)


class SolarReference(Base):
    __tablename__ = "solar_reference"

    __table_args__ = (
        UniqueConstraint(
            "site_id", "timestamp",
            name="uq_solar_reference_timestamp",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    batch_id: Mapped[str] = mapped_column(String, nullable=False)
    site_id: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    power_kw: Mapped[float | None] = mapped_column(Float)
    irradiance_w_m2: Mapped[float | None] = mapped_column(Float)
    temperature_c: Mapped[float | None] = mapped_column(Float)
    wind_speed_ms: Mapped[float | None] = mapped_column(Float)


class ProcessedBatch(Base):
    __tablename__ = "processed_batches"

    batch_id: Mapped[str] = mapped_column(String, primary_key=True)
    site_id: Mapped[str] = mapped_column(String, nullable=False)
    created_at_utc: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    status: Mapped[str] = mapped_column(String, nullable=False)
    record_count: Mapped[int | None] = mapped_column(Integer)

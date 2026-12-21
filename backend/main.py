
from contextlib import asynccontextmanager

import redis.asyncio as redis

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, desc

from backend.config import settings
from backend.database import SessionLocal
from backend.models import (
    EnergyReading,
    SolarReading,
    WeatherReading,
    SolarReference,
    ProcessedBatch,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = redis.from_url(
        settings.redis_url,
        decode_responses=True,
    )
    yield
    await app.state.redis.aclose()


app = FastAPI(
    title="VIRELQ Energy Intelligence API",
    description="Energy monitoring and pipeline health API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "application": "VIRELQ",
        "status": "online",
    }


@app.get("/health")
async def health():
    try:
        await app.state.redis.ping()
        return {"status": "healthy", "redis": "connected"}
    except redis.RedisError:
        return {"status": "unhealthy", "redis": "disconnected"}


@app.get("/api/overview")
def overview():
    with SessionLocal() as db:
        energy = db.query(
            func.coalesce(func.sum(EnergyReading.consumption_kw), 0),
            func.coalesce(func.max(EnergyReading.consumption_kw), 0),
        ).one()

        solar = db.query(
            func.coalesce(func.sum(SolarReading.energy_kwh), 0),
        ).scalar()

        batches = db.query(
            ProcessedBatch.status,
            func.count(ProcessedBatch.batch_id),
        ).group_by(ProcessedBatch.status).all()

        total_energy = float(energy[0])
        solar_generation = float(solar or 0)

        renewable_share = (
            solar_generation / total_energy * 100
            if total_energy > 0 else 0
        )

        return {
            "site_id": settings.site_id,
            "energy_consumption_total": round(total_energy, 2),
            "solar_generation_total": round(solar_generation, 2),
            "renewable_share": round(renewable_share, 2),
            "peak_demand": round(float(energy[1]), 2),
            "batch_status": {
                status: count for status, count in batches
            },
        }


@app.get("/api/energy")
def energy_data(limit: int = 100):
    limit = max(1, min(limit, 1000))

    with SessionLocal() as db:
        records = (
            db.query(EnergyReading)
            .order_by(desc(EnergyReading.timestamp))
            .limit(limit)
            .all()
        )

        return [
            {
                "timestamp": row.timestamp.isoformat(),
                "meter_id": row.meter_id,
                "consumption_kw": row.consumption_kw,
                "grid_import_kw": row.grid_import_kw,
                "grid_export_kw": row.grid_export_kw,
                "status": row.status,
            }
            for row in reversed(records)
        ]


@app.get("/api/solar")
def solar_data(limit: int = 100):
    limit = max(1, min(limit, 1000))

    with SessionLocal() as db:
        records = (
            db.query(SolarReading)
            .order_by(desc(SolarReading.timestamp))
            .limit(limit)
            .all()
        )

        return [
            {
                "timestamp": row.timestamp.isoformat(),
                "inverter_id": row.inverter_id,
                "power_kw": row.power_kw,
                "energy_kwh": row.energy_kwh,
                "irradiance_w_m2": row.irradiance_w_m2,
                "inverter_status": row.inverter_status,
            }
            for row in reversed(records)
        ]


@app.get("/api/weather")
def weather_data(limit: int = 100):
    limit = max(1, min(limit, 1000))

    with SessionLocal() as db:
        records = (
            db.query(WeatherReading)
            .order_by(desc(WeatherReading.timestamp))
            .limit(limit)
            .all()
        )

        return [
            {
                "timestamp": row.timestamp.isoformat(),
                "temperature_c": row.temperature_c,
                "humidity_pct": row.humidity_pct,
                "cloud_cover_pct": row.cloud_cover_pct,
                "irradiance_w_m2": row.irradiance_w_m2,
                "wind_speed_kmh": row.wind_speed_kmh,
            }
            for row in reversed(records)
        ]



@app.get("/api/pipeline")
def pipeline_data():
    with SessionLocal() as db:
        statuses = (
            db.query(
                ProcessedBatch.status,
                func.count(ProcessedBatch.batch_id),
            )
            .group_by(ProcessedBatch.status)
            .all()
        )

        total = db.query(ProcessedBatch).count()

        failed_records = (
            db.query(ProcessedBatch)
            .filter(ProcessedBatch.status == "failed")
            .order_by(desc(ProcessedBatch.created_at_utc))
            .limit(100)
            .all()
        )

        return {
            "total_batches": total,
            "statuses": {
                status: count for status, count in statuses
            },
            "workers_expected": 3,
            "failed_batches": [
                {
                    "batch_id": row.batch_id,
                    "site_id": row.site_id,
                    "created_at_utc": (
                        row.created_at_utc.isoformat()
                        if row.created_at_utc else None
                    ),
                    "processed_at": (
                        row.processed_at.isoformat()
                        if row.processed_at else None
                    ),
                    "status": row.status,
                    "record_count": row.record_count,
                }
                for row in failed_records
            ],
        }



@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await websocket.accept()

    pubsub = app.state.redis.pubsub()

    try:
        await pubsub.subscribe("virelq:batch_events")

        async for message in pubsub.listen():
            if message["type"] == "message":
                await websocket.send_text(message["data"])

    except WebSocketDisconnect:
        print("[WEBSOCKET] Client disconnected")

    except Exception as error:
        print(f"[WEBSOCKET ERROR] {error}")

    finally:
        await pubsub.unsubscribe("virelq:batch_events")
        await pubsub.aclose()

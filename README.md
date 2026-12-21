# VIRELQ — Energy Intelligence & Solar Monitoring Platform

**Project Type:** Individual Academic Project  
**Developer:** Areeba Sattar  
**Technology Stack:** Python, FastAPI, React, TypeScript, PostgreSQL, RabbitMQ, Redis, Prometheus and Grafana

## 1. Project Overview

VIRELQ is an energy intelligence and solar monitoring platform designed to collect, process, store and visualize energy-related data through a distributed data processing pipeline.

The platform integrates data from energy meter CSV files, solar PV generation data and weather APIs. It processes incoming batches using RabbitMQ and multiple worker replicas, stores structured records in PostgreSQL and provides real-time event updates through Redis Pub/Sub and FastAPI WebSockets.

## 2. Main Objectives

- Collect energy, solar and weather data from multiple sources.
- Preserve original incoming data in raw staging.
- Process data asynchronously through a message queue.
- Support multiple worker replicas for parallel processing.
- Prevent duplicate database records during replay.
- Handle failed messages using retry and Dead Letter Queue mechanisms.
- Provide real-time monitoring and visualization.
- Monitor pipeline performance through Prometheus and Grafana.

## 3. System Architecture

The platform follows a distributed ingestion and processing architecture.

**Data Sources**
- Energy meter CSV files.
- Solar PV generation data through PVGIS.
- Weather data through Open-Meteo.

**Processing Pipeline**

1. Ingestion service collects data from APIs and CSV inbox files.
2. Original raw data is stored in shared raw staging.
3. Batch metadata is registered in PostgreSQL.
4. RabbitMQ receives batch messages.
5. Three worker replicas independently consume messages.
6. Workers validate, transform and process incoming records.
7. Processed records are stored in PostgreSQL.
8. Redis Pub/Sub broadcasts batch events.
9. FastAPI provides REST APIs and WebSocket connections.
10. React frontend displays energy intelligence and pipeline information.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | React, TypeScript, Vite |
| Database | PostgreSQL |
| Message Broker | RabbitMQ |
| Real-time Events | Redis Pub/Sub |
| API Communication | REST API, WebSockets |
| Metrics | Prometheus |
| Monitoring Dashboard | Grafana |
| Containerization | Docker, Docker Compose |
| Frontend Server | Nginx |

## 5. Database Structure

The platform uses five main PostgreSQL tables:

- `energy_readings` — Energy meter readings.
- `solar_readings` — Solar inverter measurements.
- `weather_readings` — Weather observations.
- `solar_reference` — Solar reference and generation data.
- `processed_batches` — Batch tracking and processing status.

Database uniqueness constraints and conflict-safe inserts support duplicate prevention and replay safety.

## 6. Fault Tolerance and Reliability

The pipeline includes the following mechanisms:

- Durable RabbitMQ queues.
- Persistent message delivery.
- Worker prefetch configuration.
- Three total processing attempts before Dead Letter Queue handling.
- Retry queue with delayed redelivery.
- Database conflict handling for duplicate records.
- Batch status tracking.
- Pending batch recovery.
- Worker restart policies through Docker Compose.
- Shared raw staging for worker access.

## 7. Dashboard and Monitoring

### VIRELQ Web Dashboard

The React dashboard includes:

- Overview
- Energy Intelligence
- Solar Monitoring
- Pipeline Health
- Alerts

The frontend retrieves data from FastAPI and receives live batch events through WebSockets.

### Infrastructure Monitoring

Prometheus collects worker and RabbitMQ metrics. Grafana provides a provisioned pipeline health dashboard.

The monitored metrics include:

- `batches_processed_total`
- `batches_failed_total`
- `batch_processing_seconds`
- `rows_written_total`
- `worker_busy`

## 8. Project Directory Structure

```text
VIRELQ_FINAL/
│
├── backend/
│   ├── config.py
│   ├── database.py
│   ├── events.py
│   ├── ingestion.py
│   ├── init_db.py
│   ├── main.py
│   ├── metrics.py
│   ├── models.py
│   ├── publisher.py
│   ├── queue.py
│   ├── scheduler.py
│   ├── worker.py
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.ts
│
├── data/
│   ├── inbox/
│   └── raw/
│
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│
├── tests/
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## 9. Installation and Execution

### Prerequisites

- Docker Desktop
- Docker Compose
- Git

### Step 1: Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
cd VIRELQ_FINAL
```

### Step 2: Configure Environment Variables

Create the environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Update the local environment credentials before starting the application.

### Step 3: Start the Complete Platform

```bash
docker compose up -d --build
```

This starts the database, message broker, Redis, ingestion service, worker replicas, backend API, frontend and monitoring services.

### Step 4: Check Container Status

```bash
docker compose ps
```

### Step 5: Access the Platform

| Service | Local Address |
|---|---|
| VIRELQ Dashboard | http://localhost:5174 |
| Grafana | http://localhost:3000 |
| Prometheus | http://localhost:9090 |
| RabbitMQ Management | http://localhost:15673 |

### Step 6: Stop the Platform

```bash
docker compose down
```

This stops containers without deleting persistent database and monitoring volumes.

## 10. API Endpoints

| Endpoint | Description |
|---|---|
| `/` | API information |
| `/health` | Service health |
| `/api/overview` | Overview information |
| `/api/energy` | Energy readings |
| `/api/solar` | Solar readings |
| `/api/weather` | Weather readings |
| `/api/pipeline` | Pipeline status |
| `/ws/events` | Real-time batch events |

## 11. Verification and Testing

The project includes helper scripts for:

- Database record and batch-status verification.
- CSV raw-data inspection.
- Parallel batch publishing.
- Batch replay.
- WebSocket event reception.
- Dead Letter Queue replay.

These scripts support manual verification of the pipeline. Replay and publishing scripts can enqueue existing batches again and should be used carefully.

## 12. Project Status

The platform has been implemented with its main distributed processing components, database, dashboard and monitoring infrastructure.

Previously performed verification includes:

- Successful frontend production build.
- Three running worker replicas.
- Database table and record verification.
- Raw-data preservation checks.
- Duplicate-safe batch replay.
- Redis-to-WebSocket event delivery.
- Prometheus worker and RabbitMQ metric collection.
- Grafana dashboard provisioning.

Further automated test coverage and final submission documentation remain part of the project completion process.

---

**VIRELQ — Energy Intelligence & Solar Monitoring Platform**  
*Individual Academic Project*
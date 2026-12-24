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

The pipeline includes the following reliability mechanisms:

- Durable RabbitMQ queues.
- Persistent message delivery.
- Worker prefetch configuration (`prefetch_count=1`).
- Retry queue with delayed redelivery.
- Maximum of three processing attempts.
- Dead Letter Queue handling after retry exhaustion.
- Database conflict handling for duplicate prevention.
- Batch status tracking and pending batch recovery.
- Three worker replicas managed through Docker Compose.
- RabbitMQ connection error handling with a five-second reconnect delay.
- Shared raw staging for worker access.

### Live Worker Reconnection Verification

A controlled RabbitMQ connection-disconnection test was performed on Worker 1.

- The original RabbitMQ connection was closed.
- Worker 1 detected the connection error.
- The worker waited five seconds before retrying.
- A new RabbitMQ connection was established successfully.
- Worker 2 and Worker 3 remained connected.
- The main queue returned to three active consumers.
- Ready and unacknowledged messages remained at zero.

This verifies RabbitMQ connection recovery. It does not establish automatic recovery from every possible worker process crash.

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
git clone https://github.com/areebasattarinfo-pixel/VIRELQ.git
cd VIRELQ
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

The project includes automated unit tests and manual integration checks.

### Automated Unit Tests

Run the test suite from the project root:

```bash
python -m pytest -q
```

Latest verified result: **12 tests passed**.

The test suite covers:

- Timestamp parsing and data transformations.
- Energy, solar and weather data transformations.
- Duplicate-prevention SQL behavior.
- Replay-safety logic using mocked database operations.
- Worker retry and acknowledgement behavior.
- Dead Letter Queue handling using mocked components.

Note: Replay-safety and worker-recovery unit tests use mocked components. Separate live PostgreSQL duplicate-prevention verification has also been completed.

### Live System Verification

The following checks have been performed:

- Three worker replicas running simultaneously.
- Three active RabbitMQ consumers on the main queue.
- Controlled RabbitMQ connection closure and successful worker reconnection.
- Five-second reconnect delay verified through worker logs.
- Live worker process crash-recovery test: Worker 1's actual Python process was terminated from the Docker Desktop WSL host.
- Docker automatically restarted Worker 1 using the `unless-stopped` restart policy.
- Worker 1 restart count increased from 0 to 1.
- Worker 1 returned to running state while Workers 2 and 3 remained running.
- Other two workers remained connected during the reconnect test.
- Zero ready and unacknowledged main-queue messages after reconnection.
- Prometheus reporting all three workers and RabbitMQ exporter as UP.
- Redis Pub/Sub event delivery to the frontend through WebSockets.
- PostgreSQL table, record and batch-status inspection.
- Raw-data staging inspection.
- Successful frontend production build.

### Live PostgreSQL Duplicate-Prevention Verification

A controlled test was performed directly against the running PostgreSQL database using an isolated test record.

The same energy reading was inserted twice using the worker's `save_rows()` function and PostgreSQL conflict handling.

**Test results:**

| Verification | Result |
|---|---:|
| First insertion | 1 |
| Second insertion of the same record | 0 |
| Records remaining after replay | 1 |
| Test record cleanup | Successful |

The test confirmed that the PostgreSQL unique constraint and `ON CONFLICT DO NOTHING` behavior prevent duplicate insertion.

Database record counts were also checked before and after the test:

| Database Table | Before | After |
|---|---:|---:|
| `energy_readings` | 14 | 14 |
| `solar_readings` | 14 | 14 |
| `weather_readings` | 144 | 144 |
| `solar_reference` | 8,760 | 8,760 |
| `processed_batches` | 36 | 36 |

All record counts remained unchanged after test cleanup.

This verifies database-level duplicate prevention using a live PostgreSQL connection. It does not represent a complete end-to-end RabbitMQ-to-worker batch replay test.

### Live RabbitMQ Retry and Dead Letter Queue Verification

A controlled failure test was performed using an isolated test batch with an intentionally missing raw data file.

**Test Batch ID:** `VIRELQ_DLQ_TEST_20261223_01`

The worker attempted to process the batch three times.

**Processing results:**

| Attempt | Worker | Result |
|---|---|---|
| 1 | Worker 1 | Failed and sent to retry queue |
| 2 | Worker 2 | Failed and sent to retry queue |
| 3 | Worker 3 | Failed and moved to DLQ |

The worker logs confirmed:

- The missing raw file was detected.
- The first processing attempt failed and triggered retry.
- The second processing attempt failed and triggered retry.
- The third processing attempt failed and moved the message to the Dead Letter Queue.
- A `batch.failed` event was published.

**RabbitMQ queue verification after the test:**

| Queue | Ready Messages | Unacknowledged |
|---|---:|---:|
| Main Queue | 0 | 0 |
| Retry Queue | 0 | 0 |
| Dead Letter Queue | 2 | 0 |

The Dead Letter Queue contained one previously existing historical message and the newly generated test message.

The historical message was preserved. No queue purge or manual replay was performed.

This test verifies the live retry and Dead Letter Queue flow using RabbitMQ and all three worker replicas.

### Remaining Integration Verification

- End-to-end batch replay through the RabbitMQ worker pipeline.
- Final end-to-end demonstration and submission checks.

Replay and publishing helper scripts can enqueue batches again. Use them only with controlled test data and after checking their effects.

## 12. Project Status

VIRELQ has implemented its main distributed energy monitoring and data processing components.

### Implemented Components

- Multi-source data ingestion pipeline.
- Raw data staging and batch tracking.
- RabbitMQ message processing.
- Three worker replicas.
- PostgreSQL data storage.
- Redis Pub/Sub and FastAPI WebSockets.
- Energy Intelligence and Solar Monitoring dashboard.
- Prometheus metrics and Grafana monitoring.
- Duplicate-prevention logic.
- Retry and Dead Letter Queue mechanisms.
- RabbitMQ connection recovery with a five-second retry delay.

### Verified Results

- 12 automated unit tests passed.
- Three worker replicas running.
- Three active RabbitMQ consumers.
- Successful live RabbitMQ connection recovery test.
- Four Prometheus targets reporting UP.
- Successful frontend production build.
- Live PostgreSQL duplicate-prevention test passed.
- Test record cleanup completed successfully.
- Database record counts remained unchanged after replay testing.
- Live RabbitMQ retry and Dead Letter Queue test passed.
- Three processing attempts verified across three workers.
- Test message successfully moved to the Dead Letter Queue.
- Main and retry queues had zero ready and unacknowledged messages after testing.
- Database and raw-data verification completed.

### Remaining Work

- End-to-end batch replay through the worker pipeline.
- Worker process crash-recovery verification.
- Final end-to-end demonstration.
- Final submission documentation and viva preparation.

The project is an individual academic project. Its remaining work focuses on integration verification and final submission preparation.

---

**VIRELQ — Energy Intelligence & Solar Monitoring Platform**  
*Individual Academic Project*
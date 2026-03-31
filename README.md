# Customer Data Pipeline Assessment

This project implements the requested three-service data pipeline:

- Flask mock API serving customer data from a JSON file
- FastAPI ingestion service that fetches Flask data and upserts into PostgreSQL
- PostgreSQL database for persistent storage

## Architecture

Flow:

`data/customers.json -> Flask API -> FastAPI ingestion -> PostgreSQL -> FastAPI read endpoints`

## Project Structure

```text
.
|-- docker-compose.yml
|-- README.md
|-- requirements-local.txt
|-- mock-server/
|   |-- app.py
|   |-- Dockerfile
|   |-- requirements.txt
|   `-- data/customers.json
`-- pipeline-service/
    |-- main.py
    |-- database.py
    |-- Dockerfile
    |-- requirements.txt
    |-- models/
    |   |-- __init__.py
    |   `-- customer.py
    `-- services/
        |-- __init__.py
        `-- ingestion.py
```

## Prerequisites

- Docker Desktop running
- Python 3.10+
- Git
- Docker Compose

## Run With Docker

```powershell
docker compose up --build
```

Or detached:

```powershell
docker compose up -d --build
```

## Local Virtual Environment

The repo also supports a local virtual environment for running Python commands outside Docker.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-local.txt
```

You can then run the Flask service locally:

```powershell
python .\mock-server\app.py
```

And the FastAPI service locally:

```powershell
$env:DATABASE_URL="postgresql://postgres:password@localhost:5432/customer_db"
$env:MOCK_SERVER_URL="http://localhost:5000"
Set-Location .\pipeline-service
uvicorn main:app --host 0.0.0.0 --port 8000
```

## API Endpoints

### Flask Mock Server

- `GET /api/health`
- `GET /api/customers?page=1&limit=10`
- `GET /api/customers/{customer_id}`

### FastAPI Pipeline Service

- `GET /api/health`
- `POST /api/ingest`
- `GET /api/customers?page=1&limit=10`
- `GET /api/customers/{customer_id}`

FastAPI docs are available at `http://localhost:8000/docs`.

## Test Commands

```powershell
curl "http://localhost:5000/api/health"
curl "http://localhost:5000/api/customers?page=1&limit=5"
curl "http://localhost:5000/api/customers/CUST001"
curl -X POST "http://localhost:8000/api/ingest"
curl "http://localhost:8000/api/customers?page=1&limit=5"
curl "http://localhost:8000/api/customers/CUST001"
```

## Notes

- Flask reads data from `mock-server/data/customers.json`
- Pagination is supported in both APIs
- FastAPI fetches all Flask pages automatically during ingestion
- Upsert logic is keyed by `customer_id`, so re-running ingestion updates rows instead of duplicating them
- A lightweight `dlt` resource is included in the ingestion flow, with a safe fallback to plain pagination
- On local Windows virtual environments, `dlt` is skipped to avoid native build issues; Docker still installs it in the Linux containers

# FX Rates API

A small REST API built with **FastAPI** and **SQLAlchemy**. It pulls exchange rates from the free
[Frankfurter](https://frankfurter.dev) API, stores them in a database, and exposes history and
statistics through clean, documented endpoints.

## Features
- Fetch and store the latest rates for any currency pair (`POST /rates/refresh`)
- List stored rates with filters (base, target, date range) and pagination (`GET /rates`)
- Min / max / average per currency pair (`GET /rates/stats`)
- Input validation, proper HTTP status codes (422, 404, 502) and idempotent refreshes (no duplicates)
- Interactive docs at `/docs` (Swagger UI)
- Tests that run without internet access (the external API is mocked)
- Docker support

## Stack
Python 3.12 · FastAPI · SQLAlchemy 2 · SQLite (swap via `DATABASE_URL`) · httpx · pytest

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs

## Example
```bash
curl -X POST "http://127.0.0.1:8000/rates/refresh?base=EUR&targets=RON,USD"
curl "http://127.0.0.1:8000/rates?target=RON&limit=10"
curl "http://127.0.0.1:8000/rates/stats?base=EUR&target=RON"
```

## Tests
```bash
pytest -q
```

## Docker
```bash
docker build -t fx-rates-api .
docker run -p 8000:8000 fx-rates-api
```

## Configuration
| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./rates.db` | Any SQLAlchemy URL (e.g. PostgreSQL) |
| `FX_API_URL` | `https://api.frankfurter.dev/v1` | Rate provider base URL |

## Project structure
```
app/
  main.py          # app setup, startup, health check
  database.py      # engine, session, dependency
  models.py        # SQLAlchemy models
  schemas.py       # Pydantic response models
  routers/rates.py # endpoints
  services/frankfurter.py  # external API client
tests/
```

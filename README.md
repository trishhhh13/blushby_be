# Blushby Backend

FastAPI backend service for Blushby.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Copy `.env.example` to `.env` if needed:

```bash
cp .env.example .env
```

## Run Locally

```bash
uvicorn app.main:app --reload
```

API docs will be available at:
- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Run Tests

```bash
pytest
```


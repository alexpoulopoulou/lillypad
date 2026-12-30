# Backend

A FastAPI app, managed with [uv](https://docs.astral.sh/uv/).

## Run

Start the [local database](../README.md#local-database) first. Then, from this folder:

```bash
cp .env.example .env  # The first time only.
uv sync
uv run uvicorn --factory backend.main:create_app --reload
```

Then open <http://localhost:8000/api/v1/health>. The API docs are at <http://localhost:8000/api/v1/docs>.

## Configuration

The app reads its configuration from environment variables or from `.env`, which git ignores. [`.env.example`](.env.example) lists every setting. The app doesn't start when a value is missing or not valid.

## Check

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

## Layers

Routes → services → repositories → database. Each layer only calls the one below it.

- **Routes** (`api/routes/`) read the request, call one service and return its result. `api/main.py` collects them under `/api/v1`.
- **Services** (`services/`) hold the logic and own the transaction: only services call `commit()`. They know nothing about HTTP.
- **Repositories** (`repositories/`) hold every query. They call `flush()`, never `commit()`, so one service can use several repositories in one transaction.
- **Models** (`models/`) hold the tables and the request and response schemas.
- **Core** (`core/`) holds the configuration and the database engine.
- **Errors** (`exceptions/`): services raise their own errors, based on `ServiceError`. Each route module maps its errors to HTTP status codes, and `api/main.py` collects the mappings. Every error response has the same body: `detail`, and `errors` with the refused fields.

`api/deps.py` builds the repositories and services, and passes them to the routes. Commands and scheduled jobs call services too, never the database directly.

Folders are added when the first code needs them.

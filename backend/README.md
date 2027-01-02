# Backend

A FastAPI app, managed with [uv](https://docs.astral.sh/uv/).

## Run

Start the [local database](../README.md#local-database) first. Then, from this folder:

```bash
cp .env.example .env  # The first time only. Then fill in the values.
uv sync
uv run alembic upgrade head
uv run uvicorn --factory backend.main:create_app --reload
```

Then open <http://localhost:8000/api/v1/health>. After you sign in, the API docs are at <http://localhost:8000/api/v1/docs>.

## Configuration

The app reads its configuration from environment variables or from `.env`, which git ignores. [`.env.example`](.env.example) lists every setting. The app doesn't start when a value is missing or not valid.

## Frontend

The app also serves the built frontend if `FRONTEND_DIR` is set, such as in the image for production. To try that here, run `pnpm build` in `frontend`, set `FRONTEND_DIR=../frontend/dist` in `.env`, and start the app again. In development, use the [Vite server](../frontend/README.md#run) instead.

## Migrations

[Alembic](https://alembic.sqlalchemy.org/) changes the database schema. Apply every new migration:

```bash
uv run alembic upgrade head
```

To make one, change the tables in `models/`, import a new table in `models/__init__.py`, and run:

```bash
uv run alembic revision --autogenerate -m "add the accounts table"
```

Read the new file in `src/backend/alembic/versions/` before you apply it, because Alembic doesn't see every change. `uv run alembic downgrade -1` undoes the last one.

## Categories

Your own categories and budgets go in `categories.toml`, which git ignores because this repository is public:

```bash
cp categories.example.toml categories.toml  # Then fill in your categories.
uv run python -m backend.commands.seed_categories
```

You can run it again after a change: it updates the categories that exist with the same name. A category that you take out of the file stays in the database.

## Demo data

To try the app without a bank, fill an empty database with made-up data for 12 months:

```bash
uv run python -m backend.commands.create_demo_data
```

The command stops if there are accounts, categories or transactions, because they could be real. To start over, [reset the local database](../README.md#local-database) and apply the migrations again.

## Google sign-in

Sign-in uses [fastgate](https://dpoulopoulos.github.io/fastgate/) with a Google OAuth client. To make the client:

1. In the [Google Cloud console](https://console.cloud.google.com/), create a project and open **Google Auth Platform**.
2. Set up the consent screen with the audience **External**, and add your own account as a test user.
3. Create a client of the type **Web application**, with the redirect URI `http://localhost:8000/api/v1/auth/callback`.
4. Put the client ID and the client secret in `.env`.

To also save transactions to Google Sheets:

1. Enable the **Google Drive API** in the same project.
2. Add a second redirect URI to the client. It is the first one with `/sheets/callback` in place of `/auth/callback`.

The app asks for access when it saves, and only to the files that it makes itself. It doesn't keep that access.

Then open <http://localhost:8000/api/v1/auth/login>. Use `localhost` and not `127.0.0.1`, because the redirect URI must have the same host. A session lasts 8 hours at most.

## Banks

The app reads bank accounts through [Enable Banking](https://enablebanking.com/docs/). It can only read, and never pay. Without these settings, everything else still works.

To try it with the sandbox, which has made-up banks and data:

1. Sign in to the [Enable Banking control panel](https://enablebanking.com/sign-in/) and add an application for the **Sandbox** environment.
2. Use `http://localhost:8000/api/v1/bank/callback` as its redirect URL.
3. The browser downloads a private key, and the name of the file is the ID of the application. Keep the file outside this repository.
4. Fill in the three `ENABLE_BANKING` settings in `.env`. The key is the whole content of the file, between double quotes.
5. Start with a [local database](../README.md#local-database) without demo data, run the app, and sign in.
6. On the [API docs page](http://localhost:8000/api/v1/docs), find the exact name of a bank with `GET /bank/banks`, and send it to `POST /bank/link`.
7. Open the `url` of the answer in the same browser, and sign in at the bank. Some sandbox banks need the credentials from the documentation of Enable Banking.
8. Send `POST /bank/sync` twice. The second time, `added` must be 0 for every account.

A consent lasts 180 days at most. Then link the bank again: the accounts keep their transactions, names and scopes. Many banks allow only four syncs a day.

Only accounts and transactions in euros are read, because every total is in euros.

## API schema

The frontend makes its types from `openapi.json`. After a change of the API, write the file again. A test fails if it is out of date.

```bash
uv run python -m backend.commands.write_openapi
```

## Check

The tests need the [local database](../README.md#local-database) server. They create a database of their own, `lillypad_test`, so they never touch your data. To use another server, set `TEST_DATABASE_URL`.

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

## Layers

Routes → services → repositories → database. Each layer only calls the one below it.

- **Routes** (`api/routes/`) read the request, call one service and return its result. `api/main.py` collects them under `/api/v1`. New routes go in its private router, which only the allowed account can use.
- **Services** (`services/`) hold the logic and own the transaction: only services call `commit()`. They know nothing about HTTP.
- **Repositories** (`repositories/`) hold every query. They call `flush()`, never `commit()`, so one service can use several repositories in one transaction.
- **Models** (`models/`) hold the tables and the request and response schemas.
- **Core** (`core/`) holds the configuration and the database engine.
- **Errors** (`exceptions/`): services raise their own errors, based on `ServiceError`. Each route module maps its errors to HTTP status codes, and `api/main.py` collects the mappings. Every error response has the same body: `detail`, and `errors` with the refused fields.

`api/deps.py` builds the repositories and services, and passes them to the routes. Commands and scheduled jobs call services too, never the database directly.

Folders are added when the first code needs them.

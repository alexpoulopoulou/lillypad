# The app: the backend, which also serves the frontend. Build it from the folder
# above, because it needs both: docker build -f backend/Dockerfile .
FROM node:26-slim AS frontend
WORKDIR /frontend
# The packages change less often than the code, so they have their own layer.
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
# The version of pnpm is the one in package.json.
RUN npm install --global "$(node -p "require('./package.json').packageManager")" \
    && pnpm install --frozen-lockfile
COPY frontend ./
RUN pnpm build

FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.15-slim
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/alembic.ini ./
COPY backend/src ./src
RUN uv sync --locked --no-dev

COPY --from=frontend /frontend/dist ./frontend
ENV FRONTEND_DIR=/app/frontend

ENV PATH="/app/.venv/bin:$PATH"
RUN useradd --system app
USER app

# The access log would show the search texts and the one-time codes in the URLs.
CMD ["sh", "-c", "exec uvicorn --factory backend.main:create_app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]

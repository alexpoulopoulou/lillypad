FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.15-slim
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

# The packages change less often than the code, so they have their own layer.
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY alembic.ini ./
COPY src ./src
RUN uv sync --locked --no-dev

ENV PATH="/app/.venv/bin:$PATH"
RUN useradd --system app
USER app

# The access log would show the search texts and the one-time codes in the URLs.
CMD ["sh", "-c", "exec uvicorn --factory backend.main:create_app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]

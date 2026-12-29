FROM ghcr.io/astral-sh/uv:0.12.15-python3.12-trixie-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-default-groups --no-install-project
COPY src ./src
RUN uv sync --locked --no-default-groups

FROM python:3.12-slim-trixie
RUN useradd --system --uid 10001 app
WORKDIR /app
COPY --from=build /app /app
COPY artifacts ./artifacts
USER app
ENV PATH=/app/.venv/bin:$PATH PORT=8000 PYTHONUNBUFFERED=1
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=4s --start-period=20s CMD ["python", "-c", "import os,urllib.request as r; r.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health', timeout=3)"]
CMD ["sh", "-c", "exec uvicorn predicta.api:app --host 0.0.0.0 --port $PORT"]

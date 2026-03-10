FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Install dependencies first (cached layer)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy application code
COPY meross_exporter/ ./meross_exporter/

# Install the project itself
RUN uv sync --frozen --no-dev

# Run as non-root user
RUN useradd --create-home appuser
USER appuser

CMD ["/app/.venv/bin/meross-exporter"]

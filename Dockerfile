FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim
WORKDIR /usr/src/app
ENV PATH="/usr/src/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache
COPY sunjobs.py .

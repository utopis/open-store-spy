# Stage 1: Build React + Tailwind + TypeScript frontend
FROM node:22-slim AS web-builder
WORKDIR /build/web
COPY web/package*.json ./
RUN npm ci || npm install
COPY web/ ./
RUN npm run build

# Stage 2: Python 3.13 + uv runtime serving FastAPI & web/dist
FROM python:3.13-slim AS runtime
WORKDIR /app

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8103 \
    UV_LINK_MODE=copy

COPY pyproject.toml README.md LICENSE .env.example ./
COPY app/ ./app/
COPY models/ ./models/
COPY --from=web-builder /build/web/dist ./web/dist

RUN uv venv /app/.venv && uv pip install --python /app/.venv/bin/python .
ENV PATH="/app/.venv/bin:$PATH"

RUN mkdir -p /app/data
EXPOSE 8103

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8103}"]

# ---- Front stage ----
FROM node:24-slim AS front
WORKDIR /front
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

# ---- Builder stage ----
FROM python:3.14-slim AS builder
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir uv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# ---- Runtime stage ----
FROM python:3.14-slim AS runtime
WORKDIR /app
# production: cookie Secure e nenhum código de login no terminal.
# Em teste local, o .env.docker pode trocar por development.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production
# create non-root user
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
COPY --from=builder /app/.venv ./.venv
COPY src ./src
COPY alembic.ini gunicorn.conf.py ./
COPY alembic ./alembic
COPY --from=front /front/dist ./frontend/dist
RUN mkdir -p /app/data && chown appuser:appgroup /app/data
ENV PATH="/app/.venv/bin:$PATH"
USER appuser
EXPOSE 8000
CMD ["gunicorn", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "-b", "0.0.0.0:8000", "src.api.app:app"]
# PipelineIQ Backend — FastAPI + PostgreSQL
#
# Multi-stage build: the 'builder' stage compiles any packages that
# need system build tools (e.g. psycopg2, scikit-learn's compiled
# deps), then the final stage copies only the installed packages,
# keeping the runtime image lean.

FROM python:3.12-slim AS builder

WORKDIR /build

# System build dependencies needed to compile psycopg2 and scientific
# packages (scikit-learn, numpy, pandas wheels usually cover most
# platforms, but build-essential is a safe fallback).
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt


FROM python:3.12-slim AS runtime

WORKDIR /app

# Runtime-only system dependency: libpq5 for psycopg2 (not the -dev
# headers, which were only needed to build it in the previous stage).
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from the builder stage.
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

COPY app ./app

# Directory the app writes uploaded files to — declared as a volume
# mount point in docker-compose.yml so uploads survive container restarts.
RUN mkdir -p /app/storage/uploads

EXPOSE 8000

# Basic container health check so `docker compose ps` and orchestrators
# can tell if the API is actually responding, not just that the
# process is alive.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Kilimo-Stream Deployment, Load Testing & Evaluation Guide

## 1. Full-Stack Container Deployment

The containerized stack in [docker-compose.yml](../docker-compose.yml) runs five services:

1. **`postgis`** ([server/db.Dockerfile](../server/db.Dockerfile)) — PostgreSQL 15 with both `postgis` and `pgvector` extensions.
2. **`redpanda`** — Kafka-compatible event broker (`internal://redpanda:9092`, `external://localhost:19092`).
3. **`server`** ([server/Dockerfile](../server/Dockerfile)) — FastAPI API gateway on port `8000`.
4. **`consumer`** — Dedicated stream worker (`python -m app.workers.telemetry_consumer`) consuming `kilimo.telemetry.*` topics.
5. **`client`** ([client/Dockerfile](../client/Dockerfile)) — Production React dashboard served via Nginx on port `3000`.

Start all services:

```bash
docker compose up --build -d
```

Service URLs:
- Web Dashboard: `http://localhost:3000`
- FastAPI Swagger UI: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/health`

---

## 2. Running the Empirical Evaluation Suite (RQ1–RQ3)

Run against an isolated in-memory test instance (no external dependencies required) and generate [evaluation-report.md](evaluation-report.md) + [evaluation-metrics.json](evaluation-metrics.json):

```bash
python server/benchmarks/evaluate_rqs.py --events 40 --write-report
```

Or run against a live Docker Compose / cloud deployment:

```bash
python server/benchmarks/evaluate_rqs.py --base-url http://localhost:8000 --events 100 --write-report
```

---

## 3. Concurrent Load Testing

### Option A: Built-in Async Load Generator
```bash
python scripts/load_test.py --base-url http://localhost:8000 --concurrency 10 --requests 200
```

### Option B: Locust Web UI (requires `pip install locust`)
```bash
locust -f scripts/locustfile.py --host http://localhost:8000
```

---

## 4. Free Cloud Hosting Blueprint (Vercel + Render + Neon/Supabase)

The repository includes [render.yaml](../render.yaml) (for the FastAPI backend) and [client/vercel.json](../client/vercel.json) (for the React dashboard):

1. **Database (Neon or Supabase Free Tier)** — Create a PostgreSQL database and enable `postgis` and `vector` extensions (`CREATE EXTENSION IF NOT EXISTS postgis; CREATE EXTENSION IF NOT EXISTS vector;`). Avoid Render's free Postgres for long-term hosting because it expires after 30 days.
2. **Backend (Render Free Web Service)** — Connect your GitHub repo using [render.yaml](../render.yaml) (`./server/Dockerfile`), set `DATABASE_URL` to your Neon/Supabase connection string, set `BACKEND_CORS_ORIGINS` to your Vercel URL, and keep `KAFKA_ENABLED=false` (uses the built-in local fallback unless you add a managed Kafka broker such as Upstash Kafka).
3. **Frontend (Vercel Free Tier)** — Import the repo with Root Directory set to `client`, Framework Preset `Vite`, and environment variable `VITE_API_BASE_URL` pointing to your Render backend URL.

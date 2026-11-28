# Kilimo-Stream 🌾
### Real-Time Micro-Climate Telemetry & AI-Driven Eco-Credit Scoring Platform for Agri-FinTech

[![CI Pipeline](https://github.com/Elsie-10/kilimosmart/actions/workflows/ci.yml/badge.svg)](https://github.com/Elsie-10/kilimosmart/actions)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg)
![PostgreSQL & PostGIS](https://img.shields.io/badge/PostGIS-15--3.3-336791.svg)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

---

## 📌 Background & Problem Statement
Smallholder farming forms the backbone of Kenya’s agricultural economy. However, smallholder farmers face severe financial exclusion because commercial banks and microfinance institutions rely on static historical bank statements, formal collateral, and outdated metrics.

**Kilimo-Stream** shifts the assessment paradigm from post-hoc financial tracking to **real-time agronomic telemetry**. The platform ingests continuous micro-climate data (soil moisture, temperature, precipitation, humidity, solar radiation) and cross-references it with geospatial farm boundaries and localized agricultural research to dynamically compute an **Eco-Credit Score** (300–850) paired with an automated **AI-Driven Crop Mitigation Advisory**.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    subgraph IoT & Data Sources
        S1["IoT Sensor Probes\n(Soil Moisture, Temp, Rain)"]
        S2["Simulated Telemetry\nEngine"]
        S3["Weather APIs"]
    end

    subgraph Kilimo-Stream Server
        API["FastAPI Ingestion Gateway\n(/api/v1/telemetry)"]
        GEO["Geospatial Boundary Engine\n(Shapely & GeoJSON)"]
        STREAM["Stream Aggregator\n(Rolling Metrics, Heat/Drought Indices)"]
        SCORE["Dynamic Eco-Credit Engine\n(Multi-Pillar 300-850 Scoring)"]
        RAG["AI/RAG Advisory Pipeline\n(Vector Semantic Search)"]
    end

    subgraph Storage & Knowledge
        POSTGIS[("PostgreSQL + PostGIS\nSpatial & Relational DB")]
        KB[("Agricultural Knowledge Base\nKALRO / FAO Publications")]
    end

    subgraph Downstream Consumers
        FIN["Agri-Lenders & MFIs\n(Dynamic Credit Limit in KES)"]
        FARMER["Smallholder Farmers\n(Actionable Mitigation Alerts)"]
    end

    S1 & S2 & S3 --> API
    API --> GEO --> POSTGIS
    API --> STREAM
    STREAM --> SCORE --> FIN
    STREAM -.->|Stress Breach| RAG
    KB --> RAG
    RAG --> FARMER
```

---

## 🌟 Core Modules

### 1. Geospatial Farm Management (`/api/v1/plots`)
- Validates closed GeoJSON coordinate polygon rings.
- Computes geodesic land acreage and plot centroid coordinates for equatorial Kenya.
- Provides point-in-polygon containment checking for IoT probes.

### 2. Micro-Climate Telemetry Processing (`/api/v1/telemetry`)
- High-frequency ingestion of environmental telemetry.
- Real-time calculation of **Heat Stress Index** and **Moisture Deficit %**.
- Computes rolling metrics: moving averages, drought risk categorization (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), and thermal anomaly detection.

### 3. Dynamic Eco-Credit Scoring Engine (`/api/v1/credit-scores`)
- Continuous credit assessment mapped to a **300 to 850** scale:
  - **Moisture Health Score (45% weight)**
  - **Thermal Stability Score (30% weight)**
  - **Precipitation Adequacy Score (20% weight)**
  - **Climate Volatility Penalty (5% weight)**
- Automatically categorizes risk: `LOW`, `MODERATE`, `ELEVATED`, `HIGH`, `SEVERE`.
- Calculates sustainable seasonal **Input Credit Limits (KES)** based on acreage and crop production benchmarks (Maize, Coffee, Tea, Beans).

### 4. AI-Driven RAG Crop Mitigation Advisory (`/api/v1/advisory`)
- Curated vector knowledge base containing extension bulletins from **KALRO**, **CIMMYT**, and the **Ministry of Agriculture Kenya**.
- Employs TF-IDF and dense vector semantic search to match anomalies against domain research.
- Automatically synthesizes crop-specific mitigation plans (e.g. basin mulching, contour tied-ridges, foliar potassium sprays) to prevent crop failure and default.

### 5. Cloud Telemetry Ingestion Simulator (`/api/v1/simulation`)
- Built-in load testing and IoT payload simulation engine.
- Supports 4 weather scenarios: `NORMAL`, `DROUGHT`, `HEATWAVE`, and `FLOOD`.
- Measures ingestion latency and throughput (events/sec) for empirical validation.

---

## 🚀 Quick Start

### Option 1: Run with Docker Compose (Recommended)
Make sure Docker Desktop is running, then run:

```bash
cp .env.example .env
# Set SECRET_KEY in .env to a random value at least 32 bytes long.
docker compose up --build
```

### Authentication and administrator setup

For the full role matrix, setup, and container commands, see [Authentication and Access Control](AUTHENTICATION_AND_ACCESS_CONTROL.md). For the end-to-end farm registration, telemetry, and credit recommendation flow, see [Farm-to-Credit Workflow](FARM_TO_CREDIT_WORKFLOW.md). Public signup creates farmer accounts only. A farmer account can see data only after an operator links it to its farmer record. Provision the first administrator from a terminal after the API container is running:

```powershell
docker compose exec server python -m app.cli create-admin
```

The command prompts for account details and reads the password without echoing it. To link a farmer account to an existing farmer record, use:

```powershell
docker compose exec server python -m app.cli link-farmer
```

Trusted operators can also be provisioned from the terminal with `docker compose exec server python -m app.cli create-loan-officer`.

Current roles are `farmer` (read-only access to linked records), `loan_officer` (farm operations and assessment), and `admin` (full administration). Public signup cannot assign privileged roles. Admin email invitations are not enabled yet; the account provisioning helper is shared so a future invitation flow can use the same creation path.

- **Interactive Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc Documentation:** [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **System Health:** [http://localhost:8000/health](http://localhost:8000/health)

### Option 2: Local Development Setup
```powershell
# 1. Clone repository
git clone https://github.com/Elsie-10/kilimosmart.git
cd kilimosmart

# 2. Activate virtual environment
.\server\venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r server/requirements.txt

# 4. Start the server
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 🧪 Testing & Quality Assurance

The project includes unit and integration tests covering geospatial calculations, stream processing, algorithmic scoring, RAG retrieval, and HTTP endpoints.

Run the test suite:
```bash
pytest -v
```

```
server/tests/test_server.py::test_geospatial_polygon_validation_and_area PASSED [ 11%]
server/tests/test_server.py::test_create_and_get_farmer PASSED           [ 22%]
server/tests/test_server.py::test_create_farm_plot PASSED                [ 33%]
server/tests/test_server.py::test_telemetry_ingestion_and_metrics PASSED [ 44%]
server/tests/test_server.py::test_eco_credit_scoring_and_rag PASSED      [ 55%]
tests/test_health.py::test_root_endpoint PASSED                          [ 66%]
tests/test_health.py::test_health_check_endpoint PASSED                  [ 77%]
tests/test_health.py::test_openapi_schema_generated PASSED               [ 88%]
tests/test_health.py::test_not_found_endpoint PASSED                     [100%]
============================== 9 passed in 0.76s ==============================
```

---

## ⚙️ DevOps & CI/CD Pipeline

The repository includes a complete GitHub Actions workflow (`.github/workflows/ci.yml`):
- **Continuous Integration (CI):**
  - Installs system libraries (`libgeos-dev`, `libpq-dev`).
  - Installs Python dependencies and runs the full test suite on every pull request and push to `main`.
  - Verifies the Docker container build and Docker Compose configuration.

---

## 👥 Project Team (JKUAT)
- Elsie Oscar
- Dan Omondi Okoth
- Winfred Nkatha

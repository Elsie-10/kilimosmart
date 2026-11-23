# Kilimo-Stream Backend Server

> **Real-Time Micro-Climate Telemetry and AI-Driven Eco-Credit Scoring Platform for Agri-FinTech**  
> *Developed for JKUAT (Jomo Kenyatta University of Agriculture and Technology) Project*

---

## 🌾 Overview
**Kilimo-Stream** is an Agri-FinTech platform designed to bridge the gap between Kenyan smallholder farmers and financial institutions. By shifting credit assessment from static historical financial records to continuous, real-time agronomic telemetry and micro-climate indicators, Kilimo-Stream generates a dynamic **Eco-Credit Score** (300–850) paired with an automated **AI/RAG Crop Mitigation Advisory Engine**.

---

## 🏗️ Architecture & Modules

The server is built with **FastAPI**, **SQLAlchemy**, **Shapely** (geospatial geometry), and a built-in **Vector RAG Engine**:

```
server/
├── app/
│   ├── main.py                     # Application entry point, lifespan, OpenAPI metadata
│   ├── config.py                   # Pydantic Settings & agrometeorological thresholds
│   ├── core/
│   │   ├── database.py             # Database engine & session generator (SQLite / PostGIS)
│   │   └── security.py             # Bcrypt hashing & PyJWT token utilities
│   ├── models/
│   │   ├── user.py                 # User authentication & role entity
│   │   ├── farmer.py               # Farmer profile entity
│   │   ├── plot.py                 # Farm plot with GeoJSON boundary polygon & centroid
│   │   ├── telemetry.py            # Micro-climate telemetry streams & indices
│   │   ├── credit_score.py         # Dynamic Eco-Credit Score (300-850) & risk tiers
│   │   └── advisory.py             # Crop mitigation advisory & research citations
│   ├── schemas/                    # Pydantic v2 validation models (User, Farmer, Plot, etc.)
│   ├── services/
│   │   ├── geospatial_service.py   # Polygon validation, geodesic acreage & containment
│   │   ├── stream_processor.py     # Real-time event metrics & rolling aggregations
│   │   ├── eco_credit_engine.py    # Algorithmic credit scoring & KES financing limit
│   │   ├── rag_advisory_service.py # Vector semantic search + mitigation synthesizer
│   │   └── simulator_service.py    # Scalable IoT payload generator & load simulator
│   ├── api/
│   │   ├── deps.py                 # Authentication dependencies (get_current_active_user)
│   │   ├── api_v1.py               # Aggregated API router (/api/v1)
│   │   └── endpoints/              # Modular REST endpoints (auth, farmers, plots, etc.)
│   └── data/
│       └── agricultural_knowledge.py # Agronomic literature base (KALRO, FAO, CIMMYT)
├── tests/
│   └── test_server.py              # Automated unit and integration test suite
├── Dockerfile                      # Production container image
├── requirements.txt                # Python dependencies
└── .env                            # Environment configurations
```

---

## 🚀 Key Capabilities

### 1. User Authentication & Data Security
- **Bcrypt Password Encryption:** Passwords salted and hashed securely using standard bcrypt. No plaintext passwords stored.
- **JWT Bearer Authentication:** RFC 7519 standard JSON Web Tokens signed with HMAC-SHA256, carrying user role and expiration time.
- **Signup & Login Endpoints:**
  - `POST /api/v1/auth/signup`: Register new user accounts with email, username, password, and optional linked farmer profile.
  - `POST /api/v1/auth/login`: Authenticate with either email or username and password to receive a JWT access token.
  - `POST /api/v1/auth/token`: OAuth2 password flow endpoint supporting Swagger UI's "Authorize" modal.
  - `GET /api/v1/auth/me`: Protected endpoint to retrieve the current active user profile.
  - `PUT /api/v1/auth/me`: Protected endpoint to update profile information or change passwords.

### 2. Geospatial Farm Plot Management
- **GeoJSON Boundary Validation:** Verifies linear ring closure, coordinate validity, and calculates geodesic land acreage and centroid coordinates for Kenya's equatorial coordinates.
- **GPS Containment Query:** Fast point-in-polygon checks to verify if field sensor probes are situated within the registered farm plot boundaries.

### 2. Micro-Climate Telemetry Stream Processing
- Ingests streaming telemetry payloads containing:
  - Volumetric Soil Moisture (%)
  - Ambient Temperature (°C)
  - Precipitation / Rainfall Depth (mm)
  - Relative Humidity (%) & Solar Radiation (W/m²)
- Real-time instant index computation:
  - **Heat Stress Index:** Quantifies thermal stress beyond 33°C.
  - **Moisture Deficit %:** Tracks moisture depletion beneath the 40% optimal threshold.
- Rolling window aggregations: moving averages, drought risk categorization (`LOW`, `MODERATE`, `HIGH`, `CRITICAL`), and thermal anomaly detection.

### 3. Dynamic Eco-Credit Scoring Engine
- Replaces static financial records with real-time agronomic resilience scoring (**300 to 850** range):
  - **Moisture Health Score (45% weight)**
  - **Thermal Stability Score (30% weight)**
  - **Precipitation Adequacy Score (20% weight)**
  - **Micro-Climate Volatility Penalty (5% weight)**
- Automatically categorizes risk grades: `LOW`, `MODERATE`, `ELEVATED`, `HIGH`, `SEVERE`.
- Computes **Recommended Input Credit Facility (KES)** tailored to acreage and crop production cost in Kenya (e.g. Maize, Coffee, Tea, Beans).

### 4. AI-Driven RAG Crop Mitigation Advisory
- Vector database indexing localized agricultural research publications from **KALRO**, **CIMMYT**, and the **Ministry of Agriculture Kenya**.
- Triggered automatically when telemetry breaches critical thresholds (e.g. drought or extreme heatwaves).
- Employs TF-IDF & dense semantic vector retrieval to generate context-specific mitigation protocols (e.g. organic basin mulching, contour tied-ridges, foliar potassium sprays) to prevent crop failure and default.

### 5. Cloud Telemetry Ingestion Simulator
- Built-in simulation tool to benchmark throughput and latency.
- Generates high-frequency sensor streams under four simulated weather shock scenarios:
  - `NORMAL`: Optimal agronomic conditions.
  - `DROUGHT`: Low moisture, high temperature, zero precipitation.
  - `HEATWAVE`: Severe temperature spike (34°C - 40°C).
  - `FLOOD`: Heavy precipitation surge (25 - 65 mm), saturated soil.

---

## 🛠️ Setup & Running

### Option A: Local Development (Windows / Linux / macOS)
1. **Activate the Virtual Environment:**
   ```powershell
   # Windows PowerShell
   .\venv\Scripts\Activate.ps1
   ```
2. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Start the FastAPI Server:**
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```
4. **Interactive API Documentation:**
   - Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
   - ReDoc: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

---

### Option B: Docker Compose (with PostGIS)
```bash
docker compose up --build
```
This starts:
- **`kilimo-api-server`**: FastAPI backend on port `8000`.
- **`kilimo-postgis`**: PostgreSQL 15 + PostGIS spatial database on port `5432`.

---

## 🧪 Running Automated Tests
Run the test suite using pytest:
```bash
$env:PYTHONPATH="server"
pytest server/tests/test_server.py -v
```

All 5 core test scenarios are validated:
- `test_geospatial_polygon_validation_and_area`: Validates polygon rings, acreage calculation, and spatial containment.
- `test_create_and_get_farmer`: Validates farmer registration and profile retrieval.
- `test_create_farm_plot`: Validates farm plot onboarding with GeoJSON polygons.
- `test_telemetry_ingestion_and_metrics`: Validates real-time stream processing, heat stress index, and drought risk.
- `test_eco_credit_scoring_and_rag`: Validates end-to-end telemetry simulation, dynamic credit scoring, and RAG advisory generation.

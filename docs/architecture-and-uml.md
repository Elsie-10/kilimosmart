# Kilimo-Stream: OOAD UML & System Architecture

This document captures the Object-Oriented Analysis and Design (OOAD) artifacts for the **Kilimo-Stream** platform as specified in [PROJECT_SPEC.md](../PROJECT_SPEC.md), aligned with the implemented backend in [server/app](../server/app) and frontend in [client/src](../client/src).

---

## 1. Use Case Diagram

```mermaid
flowchart LR
    Farmer(["Smallholder Farmer"])
    Officer(["Loan Officer / MFI"])
    Admin(["System Admin"])
    Sensor(["IoT Sensor / Simulator"])

    subgraph KilimoStream["Kilimo-Stream Platform"]
        UC1["Sign Up / Sign In (JWT)"]
        UC2["Onboard & Manage Farmer Profile"]
        UC3["Register Farm Plot & GeoJSON Boundary"]
        UC4["Check GPS Probe Containment"]
        UC5["Ingest Micro-Climate Telemetry"]
        UC6["View Rolling Climate & Drought Metrics"]
        UC7["Evaluate Dynamic Eco-Credit Score (300-850)"]
        UC8["Generate & Query AI/RAG Crop Advisories"]
        UC9["Run Weather Shock Simulation"]
    end

    Farmer --> UC1
    Farmer --> UC6
    Farmer --> UC8
    Officer --> UC1
    Officer --> UC2
    Officer --> UC3
    Officer --> UC4
    Officer --> UC6
    Officer --> UC7
    Officer --> UC8
    Admin --> UC1
    Admin --> UC9
    Sensor --> UC5
    UC5 --> UC6
    UC6 -.-> UC7
    UC6 -.-> UC8
```

---

## 2. Domain Model & Service Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +string email
        +string username
        +string hashed_password
        +string full_name
        +string role
        +bool is_active
        +int farmer_id
        +datetime created_at
        +datetime updated_at
    }

    class Farmer {
        +int id
        +string national_id
        +string first_name
        +string last_name
        +string phone_number
        +string county
        +string sub_county
        +string ward
        +datetime created_at
        +datetime updated_at
    }

    class FarmPlot {
        +int id
        +int farmer_id
        +string plot_name
        +string crop_type
        +float acreage
        +string soil_type
        +string polygon_geojson
        +Geometry geom
        +float centroid_lat
        +float centroid_lon
        +datetime created_at
        +datetime updated_at
    }

    class MicroClimateTelemetry {
        +int id
        +int plot_id
        +datetime timestamp
        +float soil_moisture
        +float temperature
        +float rainfall_mm
        +float relative_humidity
        +float solar_radiation
        +string source
        +float heat_stress_index
        +float moisture_deficit_pct
    }

    class EcoCreditScore {
        +int id
        +int plot_id
        +int farmer_id
        +int score
        +string risk_grade
        +float moisture_health_score
        +float temperature_stability_score
        +float precipitation_adequacy_score
        +float climate_volatility_penalty
        +float recommended_credit_limit_kes
        +datetime assessed_at
        +string reasoning
    }

    class CropMitigationPlan {
        +int id
        +int plot_id
        +string stress_type
        +string severity
        +string trigger_metrics_json
        +string ai_mitigation_plan
        +string recommended_actions_json
        +string citations_json
        +datetime created_at
    }

    class GeospatialService {
        +validate_and_parse_polygon(coordinates)
        +is_point_in_plot(polygon_geojson, lat, lon)
        +serialize_polygon(poly)
    }

    class StreamProcessorService {
        +calculate_telemetry_indices(soil_moisture, temperature)
        +ingest_telemetry_event(db, payload)
        +calculate_rolling_metrics(db, plot_id, limit)
    }

    class EcoCreditEngineService {
        +calculate_moisture_pillar(avg_moisture, min_moisture)
        +calculate_temperature_pillar(avg_temp, max_temp)
        +calculate_precipitation_pillar(total_rain_mm, avg_moisture)
        +map_score_to_risk_grade(score)
        +compute_credit_limit(score, acreage, crop_type)
        +evaluate_plot_credit_score(db, plot_id)
    }

    class RAGAdvisoryService {
        +search_literature(query, crop, top_k)
        +evaluate_and_generate_advisory(db, plot, metrics)
    }

    Farmer "1" -- "0..1" User : linked account
    Farmer "1" *-- "0..*" FarmPlot : owns
    Farmer "1" -- "0..*" EcoCreditScore : assessed for
    FarmPlot "1" *-- "0..*" MicroClimateTelemetry : records
    FarmPlot "1" *-- "0..*" EcoCreditScore : scored on
    FarmPlot "1" *-- "0..*" CropMitigationPlan : receives
    FarmPlot ..> GeospatialService : validated by
    MicroClimateTelemetry ..> StreamProcessorService : processed by
    EcoCreditScore ..> EcoCreditEngineService : computed by
    CropMitigationPlan ..> RAGAdvisoryService : synthesized by
```

---

## 3. Sequence Diagram: Telemetry Ingestion to Credit Score & Advisory

```mermaid
sequenceDiagram
    autonumber
    actor Client as IoT Probe / Simulator
    participant API as FastAPI Endpoint
    participant Auth as JWT Auth Dependency
    participant Stream as StreamProcessorService
    participant DB as PostgreSQL + PostGIS / SQLite
    participant Credit as EcoCreditEngineService
    participant RAG as RAGAdvisoryService

    Client->>API: POST /api/v1/telemetry/ingest (Bearer JWT)
    API->>Auth: get_current_active_user()
    Auth-->>API: Authenticated User
    API->>Stream: ingest_telemetry_event(db, payload)
    Stream->>DB: Lookup FarmPlot by plot_id
    Stream->>Stream: calculate_telemetry_indices(soil_moisture, temperature)
    Stream->>DB: Insert MicroClimateTelemetry
    DB-->>API: TelemetryOut (201 Created)

    Client->>API: POST /api/v1/credit-scores/evaluate/{plot_id}
    API->>Credit: evaluate_plot_credit_score(db, plot_id)
    Credit->>Stream: calculate_rolling_metrics(db, plot_id, limit=30)
    Stream->>DB: Query recent telemetry records
    Stream-->>Credit: RollingMetricsOut
    Credit->>Credit: Compute weighted pillars & KES limit
    Credit->>DB: Insert EcoCreditScore
    DB-->>API: EcoCreditScoreOut (201 Created)

    Client->>API: POST /api/v1/advisory/evaluate/{plot_id}
    API->>Stream: calculate_rolling_metrics(db, plot_id)
    API->>RAG: evaluate_and_generate_advisory(db, plot, metrics)
    alt Stress threshold breached
        RAG->>RAG: search_literature(prompt, crop_type)
        RAG->>DB: Insert CropMitigationPlan
        RAG-->>API: ADVISORY_ISSUED
    else Conditions optimal
        RAG-->>API: OPTIMAL
    end
```

---

## 4. Activity Diagram: Automated Stress Detection & Eco-Credit Workflow

```mermaid
flowchart TD
    Start([Start: Telemetry Event Arrives]) --> ValidatePlot{Plot Exists?}
    ValidatePlot -- No --> Err404([Return 404 Not Found])
    ValidatePlot -- Yes --> CalcIndices["Compute Heat Stress Index & Moisture Deficit %"]
    CalcIndices --> PersistTelemetry["Persist Telemetry Record"]
    PersistTelemetry --> Rolling["Aggregate Rolling Metrics (Avg/Min/Max, Drought & Heat Risk)"]
    Rolling --> ScorePillars["Compute Moisture (45%), Thermal (30%), Precip (20%), Volatility (-5%)"]
    ScorePillars --> MapScore["Scale to 300-850 & Determine Risk Grade + KES Limit"]
    MapScore --> CheckStress{Stress Threshold Breached?}
    CheckStress -- "No (Optimal)" --> DoneOptimal([Return Score & Optimal Status])
    CheckStress -- "Yes (Drought / Heat / Excess Rain)" --> VectorSearch["Query Agronomic Knowledge Base (TF-IDF / Vector Search)"]
    VectorSearch --> SynthPlan["Synthesize Mitigation Plan & Citations"]
    SynthPlan --> PersistPlan["Save CropMitigationPlan"]
    PersistPlan --> DoneAdvisory([Return Score & Issued Advisory])
```

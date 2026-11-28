# Farm-to-Credit Workflow

This guide follows a farm through KilimoSmart, from starting the services to producing a credit recommendation for a lender to review.

## 1. Start the application

From the project root, configure `.env` with a strong `SECRET_KEY`, then start the services:

```powershell
docker compose up -d --build
```

Compose starts PostgreSQL/PostGIS, Redpanda, the API, the telemetry consumer, and the web client. On API startup, the app ensures database extensions and tables exist, applies the existing plot geometry-column compatibility change, and seeds the agronomy knowledge base if needed.

The web app is at `http://localhost:3000`; the API documentation is at `http://localhost:8000/docs`.

## 2. Set up people and farm records

1. Create the first administrator from a terminal:

   ```powershell
   docker compose exec server python -m app.cli create-admin
   ```

2. Create a loan officer account through the trusted terminal command:

   ```powershell
   docker compose exec server python -m app.cli create-loan-officer
   ```

3. The loan officer signs in and registers a farmer profile, then registers one or more farm plots for that profile. A plot needs a closed boundary polygon. The API validates the polygon and stores its boundary, acreage, and centroid.

4. A farmer can create a login through public signup. Public signup creates a farmer role only. To let that login see the farmer's records, link it to the registered farmer record:

   ```powershell
   docker compose exec server python -m app.cli link-farmer
   ```

   The command prompts for the farmer account email and the farmer record ID. Farmers can then sign in to see their linked plots and read-only farm information.

## 3. Send field readings

An authorized sensor gateway or weather integration submits telemetry for a registered `plot_id` to the authenticated API endpoint:

```text
POST /api/v1/telemetry/ingest
```

The current endpoint accepts authenticated `loan_officer` or `admin` accounts. The app does not yet issue device-specific credentials or service tokens for sensors.

Each accepted reading is stored with the plot ID, timestamp, soil moisture, temperature, rainfall, humidity, solar radiation, and source. The API also calculates heat-stress and moisture-deficit values, then publishes the event to a Redpanda topic grouped by county and crop type. In the Compose setup, the topic prefix is `kilimo.telemetry`.

## 4. Calculate risk, score, and crop advice

The stream consumer subscribes to telemetry topics and processes each event for its plot:

- Calculates rolling climate metrics and drought and heat risk from recent readings.
- Calculates and stores an eco-credit score from the latest telemetry window.
- Calculates a recommended input-credit limit from the score, crop type, and plot acreage.
- Checks current field conditions against the agronomy knowledge base and stores a mitigation advisory when one is warranted.

The dashboard reads these saved results. A loan officer can also run a score assessment or review plot conditions from the relevant dashboard panels. Those actions use the credit-score and advisory evaluation API endpoints.

## 5. Lender reviews the recommendation

The eco-credit record contains a score from 300 to 850, a risk grade, contributing climate indicators, a reason summary, and a **recommended** credit limit in KES. The loan officer or lender can use these details during underwriting.

**KilimoSmart does not award, approve, or disburse a loan.** The recommendation is an input to a lender's decision. Approval, offered amount and terms, disbursement, and repayment tracking happen outside the current app.

## End-to-end diagram

```mermaid
flowchart TD
    Start[Start Docker Compose] --> Services
    subgraph Runtime[KilimoSmart services]
        Services[PostGIS + Redpanda + API + consumer + web client]
        Services --> Init[API checks extensions and tables; seeds agronomy knowledge]
    end

    Init --> Admin[Admin account created in trusted terminal]
    Admin --> Officer[Loan officer signs in]
    Officer --> FarmerRecord[Register farmer profile]
    FarmerRecord --> Plot[Register plot boundary]
    Plot --> FarmDB[(Farmer and plot stored in PostGIS)]

    Signup[Farmer signs up] --> Link[Admin links login to farmer record]
    FarmerRecord --> Link
    Link --> FarmerView[Farmer sees linked farm data read-only]

    Sensor[Field sensor or weather integration] --> Ingest[Authenticated telemetry ingest API]
    Plot --> Ingest
    Ingest --> TelemetryDB[(Telemetry readings stored)]
    Ingest --> Topic[Publish event by county and crop]
    Topic --> Consumer[Redpanda consumer processes plot event]
    TelemetryDB --> Metrics[Rolling climate metrics and risk]
    Consumer --> Metrics
    Metrics --> Score[Eco-credit score and recommended limit]
    Metrics --> Advisory[Crop advisory when conditions warrant]
    Score --> ScoreDB[(Assessment stored)]
    Advisory --> AdvisoryDB[(Advisory stored)]

    ScoreDB --> Lender[Lender reviews score, risk, and recommended limit]
    AdvisoryDB --> FarmerView
    ScoreDB --> FarmerView
    Lender --> Decision{Lender decision outside KilimoSmart}
    Decision -->|Approve and set terms| Disburse[External loan system disburses credit]
    Decision -->|Decline or request review| Followup[External lender workflow]
```

## Main roles in this flow

| Role | What they do in the current app |
|---|---|
| Farmer | Views only their linked farmer profile, plots, climate readings, credit assessments, and advisories. |
| Loan officer | Registers and updates farmer and plot records, reviews portfolio data, ingests readings, and runs credit/advisory assessments. |
| Admin | Performs loan-officer actions, manages knowledge-base content, deletes farm records, runs administrative simulation endpoints, and provisions trusted accounts. |

See [Authentication and Access Control](AUTHENTICATION_AND_ACCESS_CONTROL.md) for account setup and permissions.

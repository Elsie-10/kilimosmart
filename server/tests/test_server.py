import pytest
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.services.geospatial_service import GeospatialService

# In-memory SQLite with StaticPool so all threads/sessions share the same memory database
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    return TestClient(app)

# 1. Test Geospatial Calculations
def test_geospatial_polygon_validation_and_area():
    coords = [[
        [36.060, -0.300],
        [36.065, -0.300],
        [36.065, -0.305],
        [36.060, -0.305],
        [36.060, -0.300]
    ]]
    poly, acreage, lat, lon = GeospatialService.validate_and_parse_polygon(coords)
    assert poly.is_valid
    assert acreage > 0
    assert -0.305 <= lat <= -0.300
    assert 36.060 <= lon <= 36.065

    geo_json = GeospatialService.serialize_polygon(poly)
    assert GeospatialService.is_point_in_plot(geo_json, lat=-0.302, lon=36.062) is True
    assert GeospatialService.is_point_in_plot(geo_json, lat=-0.400, lon=36.062) is False

# 2. Test Farmer Onboarding API
def test_create_and_get_farmer(client):
    response = client.post("/api/v1/farmers/", json={
        "national_id": "12345678",
        "first_name": "Wanjiku",
        "last_name": "Kamau",
        "phone_number": "+254711223344",
        "county": "Kiambu",
        "sub_county": "Githunguri",
        "ward": "Ikinu"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["first_name"] == "Wanjiku"
    assert data["id"] is not None

    get_res = client.get(f"/api/v1/farmers/{data['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["county"] == "Kiambu"

# 3. Test Farm Plot Creation with Geospatial Polygon
def test_create_farm_plot(client):
    f_res = client.post("/api/v1/farmers/", json={
        "national_id": "87654321",
        "first_name": "Kipchoge",
        "last_name": "Kiprono",
        "phone_number": "+254722334455",
        "county": "Uasin Gishu",
        "sub_county": "Moiben"
    })
    farmer_id = f_res.json()["id"]

    plot_res = client.post("/api/v1/plots/", json={
        "farmer_id": farmer_id,
        "plot_name": "Moiben Maize Field A",
        "crop_type": "Maize",
        "soil_type": "Volcanic Loam",
        "polygon": {
            "type": "Polygon",
            "coordinates": [[
                [35.280, 0.520],
                [35.285, 0.520],
                [35.285, 0.525],
                [35.280, 0.525],
                [35.280, 0.520]
            ]]
        }
    })
    assert plot_res.status_code == 201
    plot_data = plot_res.json()
    assert plot_data["crop_type"] == "Maize"
    assert plot_data["acreage"] > 0
    assert plot_data["centroid_lat"] is not None

# 4. Test Telemetry Ingestion and Rolling Metrics
def test_telemetry_ingestion_and_metrics(client):
    f_res = client.post("/api/v1/farmers/", json={
        "national_id": "11223344",
        "first_name": "Ochieng",
        "last_name": "Otieno",
        "phone_number": "+254733445566",
        "county": "Kisumu",
        "sub_county": "Muhoroni"
    })
    farmer_id = f_res.json()["id"]

    plot_res = client.post("/api/v1/plots/", json={
        "farmer_id": farmer_id,
        "plot_name": "Sugarcane & Maize Parcel",
        "crop_type": "Maize",
        "polygon": {
            "type": "Polygon",
            "coordinates": [[
                [35.000, -0.150],
                [35.004, -0.150],
                [35.004, -0.154],
                [35.000, -0.154],
                [35.000, -0.150]
            ]]
        }
    })
    plot_id = plot_res.json()["id"]

    t_res = client.post("/api/v1/telemetry/ingest", json={
        "plot_id": plot_id,
        "soil_moisture": 22.5,
        "temperature": 35.0,
        "rainfall_mm": 0.0
    })
    assert t_res.status_code == 201
    t_data = t_res.json()
    assert t_data["heat_stress_index"] > 0
    assert t_data["moisture_deficit_pct"] > 0

    metrics_res = client.get(f"/api/v1/telemetry/plot/{plot_id}/rolling-metrics")
    assert metrics_res.status_code == 200
    metrics = metrics_res.json()
    assert metrics["drought_risk_level"] in ["CRITICAL", "HIGH"]

# 5. Test Dynamic Eco-Credit Scoring & AI RAG Advisory
def test_eco_credit_scoring_and_rag(client):
    f_res = client.post("/api/v1/farmers/", json={
        "national_id": "99887766",
        "first_name": "Njeri",
        "last_name": "Mwangi",
        "phone_number": "+254744556677",
        "county": "Murang'a",
        "sub_county": "Kandara"
    })
    farmer_id = f_res.json()["id"]

    plot_res = client.post("/api/v1/plots/", json={
        "farmer_id": farmer_id,
        "plot_name": "Kandara Coffee Estate",
        "crop_type": "Coffee",
        "polygon": {
            "type": "Polygon",
            "coordinates": [[
                [37.050, -0.890],
                [37.055, -0.890],
                [37.055, -0.895],
                [37.050, -0.895],
                [37.050, -0.890]
            ]]
        }
    })
    plot_id = plot_res.json()["id"]

    sim_res = client.post(f"/api/v1/simulation/run?plot_id={plot_id}&scenario=DROUGHT&event_count=10")
    assert sim_res.status_code == 200
    sim_data = sim_res.json()
    assert sim_data["events_ingested"] == 10
    assert sim_data["credit_score"] is not None
    assert 300 <= sim_data["credit_score"]["score"] <= 850

    advisory_res = client.get(f"/api/v1/advisory/plot/{plot_id}")
    assert advisory_res.status_code == 200
    advisories = advisory_res.json()
    assert len(advisories) > 0
    assert "DROUGHT" in advisories[0]["stress_type"] or "HEAT" in advisories[0]["stress_type"]
    assert len(advisories[0]["recommended_actions"]) > 0
    assert len(advisories[0]["citations"]) > 0

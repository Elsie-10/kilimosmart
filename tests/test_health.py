def test_root_endpoint(client):
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "platform" in data
    assert "endpoints" in data
    assert "/api/v1/farmers" in data["endpoints"]["farmers"]

def test_health_check_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"

def test_openapi_schema_generated(client):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    assert "paths" in schema
    assert "/api/v1/farmers/" in schema["paths"]
    assert "/api/v1/plots/" in schema["paths"]
    assert "/api/v1/telemetry/ingest" in schema["paths"]
    assert "/api/v1/credit-scores/evaluate/{plot_id}" in schema["paths"]
    assert "/api/v1/advisory/evaluate/{plot_id}" in schema["paths"]
    assert "/api/v1/simulation/run" in schema["paths"]

def test_not_found_endpoint(client):
    response = client.get("/non-existent-route")
    assert response.status_code == 404

import numpy as np

from app.models.credit_score import EcoCreditScore
from app.models.advisory import CropMitigationPlan
from app.services.event_broker import EventBrokerService, build_topic_name
from app.services.rag_advisory_service import chunk_text, embed_text


def _create_farmer_and_plot(auth_client, national_id="55443322", county="Kiambu", crop_type="French Beans"):
    farmer_res = auth_client.post(
        "/api/v1/farmers/",
        json={
            "national_id": national_id,
            "first_name": "Grace",
            "last_name": "Muthoni",
            "phone_number": f"+254700{national_id[-6:]}",
            "county": county,
            "sub_county": "Limuru",
        },
    )
    assert farmer_res.status_code == 201
    farmer_id = farmer_res.json()["id"]

    plot_res = auth_client.post(
        "/api/v1/plots/",
        json={
            "farmer_id": farmer_id,
            "plot_name": f"{county} {crop_type} Plot",
            "crop_type": crop_type,
            "polygon": {
                "type": "Polygon",
                "coordinates": [[
                    [36.640, -1.110],
                    [36.645, -1.110],
                    [36.645, -1.115],
                    [36.640, -1.115],
                    [36.640, -1.110],
                ]],
            },
        },
    )
    assert plot_res.status_code == 201
    return plot_res.json()["id"]


def test_topic_partitioning_by_region_and_crop():
    assert build_topic_name("Kiambu", "French Beans") == "kilimo.telemetry.kiambu.french_beans"
    assert build_topic_name("Uasin Gishu", "Maize") == "kilimo.telemetry.uasin_gishu.maize"


def test_telemetry_ingest_publishes_stream_event_and_consumer_processes_it(auth_client, db):
    EventBrokerService.reset_metrics()
    plot_id = _create_farmer_and_plot(auth_client, national_id="77665544", county="Nakuru", crop_type="Maize")

    ingest_res = auth_client.post(
        "/api/v1/telemetry/ingest",
        json={
            "plot_id": plot_id,
            "soil_moisture": 19.5,
            "temperature": 36.5,
            "rainfall_mm": 0.0,
        },
    )
    assert ingest_res.status_code == 201

    status_res = auth_client.get("/api/v1/telemetry/stream-status")
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["total_events_published"] >= 1
    assert "kilimo.telemetry.nakuru.maize" in status_data["active_topics"]

    consumer_result = EventBrokerService.process_telemetry_event(
        db,
        {"payload": {"plot_id": plot_id}},
    )
    assert consumer_result["plot_id"] == plot_id
    assert consumer_result["drought_risk_level"] == "CRITICAL"
    assert 300 <= consumer_result["eco_credit_score"] <= 850
    assert consumer_result["advisory_id"] is not None

    assert db.query(EcoCreditScore).filter(EcoCreditScore.plot_id == plot_id).count() == 1
    assert db.query(CropMitigationPlan).filter(CropMitigationPlan.plot_id == plot_id).count() == 1


def test_chunking_and_deterministic_embeddings():
    text = " ".join(["Drought mitigation requires organic mulching and contour ridges."] * 15)
    chunks = chunk_text(text, chunk_size=180, overlap=40)
    assert len(chunks) >= 2
    assert all(len(c) <= 180 for c in chunks)

    v1 = np.array(embed_text("Maize drought soil moisture conservation"))
    v2 = np.array(embed_text("Maize drought soil moisture conservation"))
    v3 = np.array(embed_text("Coffee arabica shade agroforestry pruning"))
    assert np.allclose(v1, v2)
    assert float(np.dot(v1, v2)) > float(np.dot(v1, v3))


def test_persistent_vector_store_ingest_stats_and_query(admin_client):
    auth_client = admin_client
    plot_id = _create_farmer_and_plot(auth_client, national_id="33221100", county="Meru", crop_type="Sorghum")

    stats_before = auth_client.get("/api/v1/advisory/knowledge/stats")
    assert stats_before.status_code == 200
    before_data = stats_before.json()
    assert before_data["total_documents"] >= 6
    assert before_data["total_chunks"] >= 6
    assert before_data["embedding_dimension"] == 256

    ingest_res = auth_client.post(
        "/api/v1/advisory/knowledge/ingest",
        json={
            "id": "kalro_sorghum_dryland_07",
            "crop": "Sorghum",
            "topic": "Zai Pit Moisture Harvesting for Arid Sorghum",
            "region": "Meru / Tharaka / Kitui",
            "citation": "KALRO Arid Lands Technical Note (2025) - Zai Pit Sorghum Protocol.",
            "content": (
                "In semi-arid eastern Kenya, sorghum yields drop sharply under prolonged moisture deficits. "
                "Excavate Zai planting pits enriched with farmyard manure prior to onset of rains to concentrate runoff "
                "and improve root-zone water retention during dry spells. Apply tied ridges and mulch between rows."
            ),
            "recommended_actions": [
                "Dig Zai planting pits with composted manure before rains",
                "Apply sorghum stover mulch between rows to reduce evaporation",
            ],
        },
    )
    assert ingest_res.status_code == 201
    assert ingest_res.json()["chunks_indexed"] >= 1

    stats_after = auth_client.get("/api/v1/advisory/knowledge/stats")
    assert stats_after.status_code == 200
    assert stats_after.json()["total_documents"] == before_data["total_documents"] + 1
    assert "Sorghum" in stats_after.json()["crops_indexed"]

    query_res = auth_client.post(
        "/api/v1/advisory/query",
        json={
            "plot_id": plot_id,
            "custom_query": "How do Zai planting pits help sorghum during drought in Meru?",
        },
    )
    assert query_res.status_code == 200
    evidence = query_res.json()["retrieved_evidence"]
    assert len(evidence) >= 1
    assert evidence[0]["id"] == "kalro_sorghum_dryland_07"

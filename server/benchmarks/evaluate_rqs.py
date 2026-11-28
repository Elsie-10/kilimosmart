"""
Empirical Evaluation Harness for Kilimo-Stream Research Questions (RQ1-RQ3).

Usage:
    python server/benchmarks/evaluate_rqs.py
    python server/benchmarks/evaluate_rqs.py --write-report
"""

from __future__ import annotations

import argparse
import json
import math
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT_DIR = Path(__file__).resolve().parents[2]
SERVER_DIR = ROOT_DIR / "server"
if str(SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(SERVER_DIR))

RAG_BENCHMARK_CASES = [
    {
        "name": "Maize Drought (Nakuru)",
        "crop": "Maize",
        "query": "Maize drought soil moisture conservation mulching tied ridges in Nakuru",
        "expected_doc_id": "kalro_maize_drought_01",
    },
    {
        "name": "Maize Heatwave (Kisumu)",
        "crop": "Maize",
        "query": "Maize extreme temperature above 33C tassel pollen desiccation foliar potassium",
        "expected_doc_id": "kalro_maize_heat_02",
    },
    {
        "name": "Coffee Thermal Stress (Murang'a)",
        "crop": "Coffee",
        "query": "Arabica coffee sun scorch shade canopy agroforestry basin mulch",
        "expected_doc_id": "kalro_coffee_heat_03",
    },
    {
        "name": "Tea Moisture & Frost (Kericho)",
        "crop": "Tea",
        "query": "Tea soil moisture depletion night frost pruning mulch maintenance plucking",
        "expected_doc_id": "kalro_tea_frost_moisture_04",
    },
    {
        "name": "Common Beans Terminal Drought (Kitui)",
        "crop": "Beans",
        "query": "Common beans flower abortion dry spell shallow hoeing dust mulch",
        "expected_doc_id": "kalro_beans_drought_05",
    },
    {
        "name": "Excess Rain & Waterlogging (All Crops)",
        "crop": "Maize",
        "query": "Heavy rainfall waterlogging root rot cutoff drains diversion ditches fungicide",
        "expected_doc_id": "kalro_excess_rain_06",
    },
]


def _percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 3)


def _setup_entity(client, headers: Dict[str, str], suffix: str, county: str, crop: str) -> int:
    farmer_res = client.post(
        "/api/v1/farmers/",
        headers=headers,
        json={
            "national_id": f"BM{suffix}",
            "first_name": "Eval",
            "last_name": f"Farmer{suffix}",
            "phone_number": f"+254799{suffix.zfill(6)[-6:]}",
            "county": county,
            "sub_county": "Central",
        },
    )
    farmer_res.raise_for_status()
    farmer_id = farmer_res.json()["id"]

    plot_res = client.post(
        "/api/v1/plots/",
        headers=headers,
        json={
            "farmer_id": farmer_id,
            "plot_name": f"Benchmark {crop} Plot {suffix}",
            "crop_type": crop,
            "polygon": {
                "type": "Polygon",
                "coordinates": [[
                    [36.810, -1.280],
                    [36.815, -1.280],
                    [36.815, -1.285],
                    [36.810, -1.285],
                    [36.810, -1.280],
                ]],
            },
        },
    )
    plot_res.raise_for_status()
    return plot_res.json()["id"]


def run_evaluation(
    client=None,
    headers: Optional[Dict[str, str]] = None,
    stream_events: int = 40,
    batch_size: int = 40,
) -> Dict[str, Any]:
    """
    Execute RQ1, RQ2, and RQ3 experiments against a FastAPI TestClient or live httpx client.
    """
    owns_client = False
    prev_get_db_override = None
    had_get_db_override = False
    fastapi_app = None
    if client is None:
        os.environ["DATABASE_URL"] = "sqlite:///:memory:"
        from fastapi.testclient import TestClient
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from sqlalchemy.pool import StaticPool
        import app.models  # noqa: F401
        from app.core.database import Base, get_db
        from app.main import app as fastapi_app

        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)

        def _override_db():
            db = SessionLocal()
            try:
                yield db
            finally:
                db.close()

        had_get_db_override = get_db in fastapi_app.dependency_overrides
        prev_get_db_override = fastapi_app.dependency_overrides.get(get_db)
        fastapi_app.dependency_overrides[get_db] = _override_db
        client = TestClient(fastapi_app)
        owns_client = True

    try:
        if headers is None:
            if fastapi_app is None:
                from app.main import app as fastapi_app
            from app.core.database import get_db
            from app.services.account_service import create_admin_account

            identity = int(time.time() * 1000)
            email = f"bench_{identity}@kilimo.ke"
            username = f"bench_{identity}"
            password = "BenchmarkPassword123!"
            db_override = fastapi_app.dependency_overrides.get(get_db)
            if db_override is None:
                raise RuntimeError("An overridden test database is required to provision the benchmark admin.")
            db_generator = db_override()
            db = next(db_generator)
            try:
                create_admin_account(db, email, username, password, "RQ Benchmark")
            finally:
                db_generator.close()

            login_res = client.post(
                "/api/v1/auth/login",
                json={"username_or_email": email, "password": password},
            )
            login_res.raise_for_status()
            headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

        # --- RQ1: Real-time single-event streaming vs. batch ingestion ---
        rq1_plot_id = _setup_entity(client, headers, "1001", "Kiambu", "Maize")
        stream_latencies_ms: List[float] = []
        stream_start = time.perf_counter()
        for i in range(stream_events):
            t0 = time.perf_counter()
            res = client.post(
                "/api/v1/telemetry/ingest",
                headers=headers,
                json={
                    "plot_id": rq1_plot_id,
                    "soil_moisture": 52.0 + (i % 5),
                    "temperature": 24.0 + (i % 3),
                    "rainfall_mm": 1.2 if i % 4 == 0 else 0.0,
                },
            )
            res.raise_for_status()
            stream_latencies_ms.append((time.perf_counter() - t0) * 1000.0)
        stream_total_s = time.perf_counter() - stream_start

        batch_payload = [
            {
                "plot_id": rq1_plot_id,
                "soil_moisture": 50.0 + (i % 6),
                "temperature": 23.5 + (i % 4),
                "rainfall_mm": 0.5,
            }
            for i in range(batch_size)
        ]
        b0 = time.perf_counter()
        batch_res = client.post("/api/v1/telemetry/batch", headers=headers, json=batch_payload)
        batch_res.raise_for_status()
        batch_duration_ms = (time.perf_counter() - b0) * 1000.0

        r0 = time.perf_counter()
        roll_res = client.get(f"/api/v1/telemetry/plot/{rq1_plot_id}/rolling-metrics", headers=headers)
        roll_res.raise_for_status()
        rolling_latency_ms = round((time.perf_counter() - r0) * 1000.0, 3)

        rq1 = {
            "stream_events": stream_events,
            "stream_throughput_eps": round(stream_events / stream_total_s, 2) if stream_total_s > 0 else 0.0,
            "stream_latency_ms": {
                "mean": round(statistics.mean(stream_latencies_ms), 3),
                "p50": _percentile(stream_latencies_ms, 50),
                "p95": _percentile(stream_latencies_ms, 95),
                "p99": _percentile(stream_latencies_ms, 99),
            },
            "batch_events": batch_size,
            "batch_duration_ms": round(batch_duration_ms, 3),
            "batch_throughput_eps": round(batch_size / (batch_duration_ms / 1000.0), 2) if batch_duration_ms > 0 else 0.0,
            "rolling_aggregation_latency_ms": rolling_latency_ms,
        }

        # --- RQ2: Eco-Credit Score responsiveness across climate scenarios ---
        rq2_scenarios: Dict[str, Any] = {}
        for idx, scen in enumerate(["NORMAL", "HEATWAVE", "DROUGHT", "FLOOD"], start=1):
            pid = _setup_entity(client, headers, f"200{idx}", "Nakuru", "Maize")
            sim_res = client.post(
                f"/api/v1/simulation/run?plot_id={pid}&scenario={scen}&event_count=15&trigger_evaluation=true",
                headers=headers,
            )
            sim_res.raise_for_status()
            sim_data = sim_res.json()
            rq2_scenarios[scen] = {
                "score": sim_data["credit_score"]["score"],
                "risk_grade": sim_data["credit_score"]["risk_grade"],
                "recommended_credit_limit_kes": sim_data["credit_score"]["recommended_credit_limit_kes"],
                "drought_risk_level": sim_data["rolling_summary"]["drought_risk_level"],
                "heat_stress_level": sim_data["rolling_summary"]["heat_stress_level"],
                "advisory_triggered": sim_data["advisory_triggered"],
            }

        normal_score = rq2_scenarios["NORMAL"]["score"]
        drought_score = rq2_scenarios["DROUGHT"]["score"]
        rq2 = {
            "scenarios": rq2_scenarios,
            "normal_vs_drought_score_delta": normal_score - drought_score,
            "credit_limit_reduction_kes": round(
                rq2_scenarios["NORMAL"]["recommended_credit_limit_kes"]
                - rq2_scenarios["DROUGHT"]["recommended_credit_limit_kes"],
                2,
            ),
            "stress_differentiation_verified": (
                normal_score > drought_score
                and rq2_scenarios["NORMAL"]["advisory_triggered"] is False
                and rq2_scenarios["DROUGHT"]["advisory_triggered"] is True
            ),
        }

        # --- RQ3: RAG Knowledge Retrieval Precision & Trigger Accuracy ---
        top1_hits = 0
        hit_at_2 = 0
        reciprocal_ranks: List[float] = []
        case_results: List[Dict[str, Any]] = []

        for idx, case in enumerate(RAG_BENCHMARK_CASES, start=1):
            pid = _setup_entity(client, headers, f"300{idx}", "Kenya", case["crop"])
            q_res = client.post(
                "/api/v1/advisory/query",
                headers=headers,
                json={"plot_id": pid, "custom_query": case["query"]},
            )
            q_res.raise_for_status()
            evidence = q_res.json()["retrieved_evidence"]
            returned_ids = [doc["id"] for doc in evidence]
            expected = case["expected_doc_id"]

            rank = returned_ids.index(expected) + 1 if expected in returned_ids else 0
            if rank == 1:
                top1_hits += 1
            if 1 <= rank <= 2:
                hit_at_2 += 1
            reciprocal_ranks.append(1.0 / rank if rank > 0 else 0.0)

            case_results.append(
                {
                    "case": case["name"],
                    "expected_doc_id": expected,
                    "top_returned_ids": returned_ids[:3],
                    "rank": rank if rank > 0 else None,
                }
            )

        total_cases = len(RAG_BENCHMARK_CASES)
        rq3 = {
            "total_queries": total_cases,
            "top1_accuracy": round(top1_hits / total_cases, 3),
            "hit_at_2": round(hit_at_2 / total_cases, 3),
            "mrr": round(statistics.mean(reciprocal_ranks), 3),
            "cases": case_results,
        }

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "rq1_streaming_performance": rq1,
            "rq2_credit_risk_sensitivity": rq2,
            "rq3_rag_retrieval_accuracy": rq3,
        }
    finally:
        if owns_client:
            from app.core.database import get_db
            from app.main import app as fastapi_app
            if had_get_db_override:
                fastapi_app.dependency_overrides[get_db] = prev_get_db_override
            else:
                fastapi_app.dependency_overrides.pop(get_db, None)


def format_markdown_report(results: Dict[str, Any]) -> str:
    rq1 = results["rq1_streaming_performance"]
    rq2 = results["rq2_credit_risk_sensitivity"]
    rq3 = results["rq3_rag_retrieval_accuracy"]

    lines = [
        "# Kilimo-Stream Empirical Evaluation Report (RQ1–RQ3)",
        "",
        f"Generated: `{results['generated_at']}`",
        "",
        "## RQ1: Real-Time Event Streaming vs. Batch Ingestion",
        "",
        "| Metric | Single-Event Streaming | Batch Ingestion |",
        "| :--- | ---: | ---: |",
        f"| Events Processed | {rq1['stream_events']} | {rq1['batch_events']} |",
        f"| Throughput (events/sec) | {rq1['stream_throughput_eps']} | {rq1['batch_throughput_eps']} |",
        f"| Mean / Total Latency (ms) | {rq1['stream_latency_ms']['mean']} | {rq1['batch_duration_ms']} |",
        f"| p50 / p95 / p99 Latency (ms) | {rq1['stream_latency_ms']['p50']} / {rq1['stream_latency_ms']['p95']} / {rq1['stream_latency_ms']['p99']} | — |",
        f"| Rolling Aggregation Latency (ms) | {rq1['rolling_aggregation_latency_ms']} | — |",
        "",
        "## RQ2: Eco-Credit Score Sensitivity Under Micro-Climate Stress",
        "",
        "| Scenario | Score (300-850) | Risk Grade | Credit Limit (KES) | Drought Risk | Advisory Triggered |",
        "| :--- | ---: | :--- | ---: | :--- | :--- |",
    ]
    for scen, data in rq2["scenarios"].items():
        lines.append(
            f"| {scen} | {data['score']} | {data['risk_grade']} | {data['recommended_credit_limit_kes']:,.0f} | "
            f"{data['drought_risk_level']} | {data['advisory_triggered']} |"
        )
    lines.extend([
        "",
        f"- **Score Drop (NORMAL vs. DROUGHT)**: `{rq2['normal_vs_drought_score_delta']}` points",
        f"- **Credit Limit Adjustment (KES)**: `{rq2['credit_limit_reduction_kes']:,.2f}` KES",
        f"- **Stress Differentiation Verified**: `{rq2['stress_differentiation_verified']}`",
        "",
        "## RQ3: AI / Vector RAG Retrieval Accuracy",
        "",
        f"- **Top-1 Accuracy**: `{rq3['top1_accuracy'] * 100:.1f}%`",
        f"- **Hit@2**: `{rq3['hit_at_2'] * 100:.1f}%`",
        f"- **Mean Reciprocal Rank (MRR)**: `{rq3['mrr']}`",
        "",
        "| Benchmark Scenario | Expected Document | Top Returned IDs | Rank |",
        "| :--- | :--- | :--- | ---: |",
    ])
    for c in rq3["cases"]:
        lines.append(
            f"| {c['case']} | `{c['expected_doc_id']}` | `{', '.join(c['top_returned_ids'])}` | {c['rank'] or 'Miss'} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Kilimo-Stream RQ1-RQ3 evaluation suite.")
    parser.add_argument("--base-url", default="", help="Optional live API base URL (e.g. http://localhost:8000)")
    parser.add_argument("--events", type=int, default=40, help="Number of streaming/batch events for RQ1")
    parser.add_argument("--write-report", action="store_true", help="Write docs/evaluation-report.md and docs/evaluation-metrics.json")
    args = parser.parse_args()

    if args.base_url:
        import httpx

        with httpx.Client(base_url=args.base_url.rstrip("/"), timeout=30.0) as http_client:
            results = run_evaluation(client=http_client, stream_events=args.events, batch_size=args.events)
    else:
        results = run_evaluation(stream_events=args.events, batch_size=args.events)

    markdown = format_markdown_report(results)
    print(markdown)

    if args.write_report:
        docs_dir = ROOT_DIR / "docs"
        docs_dir.mkdir(parents=True, exist_ok=True)
        (docs_dir / "evaluation-metrics.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        (docs_dir / "evaluation-report.md").write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()

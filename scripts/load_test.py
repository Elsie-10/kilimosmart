"""
Concurrent IoT Telemetry Load Generator for Kilimo-Stream.

Simulates multiple concurrent field probes sending telemetry payloads to evaluate
API throughput (events/sec) and tail latency (p50/p95/p99) against a running server.

Usage:
    python scripts/load_test.py --base-url http://localhost:8000 --concurrency 10 --requests 200
"""

from __future__ import annotations

import argparse
import asyncio
import math
import random
import statistics
import time
from typing import List

import httpx


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 2)


async def setup_test_plot(client: httpx.AsyncClient) -> tuple[dict, int]:
    suffix = str(int(time.time() * 1000))[-8:]
    signup = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": f"load_{suffix}@kilimo.ke",
            "username": f"load_{suffix}",
            "password": "LoadTestPassword123!",
            "role": "admin",
        },
    )
    signup.raise_for_status()
    headers = {"Authorization": f"Bearer {signup.json()['access_token']}"}

    farmer = await client.post(
        "/api/v1/farmers/",
        headers=headers,
        json={
            "national_id": f"LT{suffix}",
            "first_name": "Load",
            "last_name": "Tester",
            "phone_number": f"+254788{suffix[-6:]}",
            "county": "Uasin Gishu",
            "sub_county": "Moiben",
        },
    )
    farmer.raise_for_status()
    farmer_id = farmer.json()["id"]

    plot = await client.post(
        "/api/v1/plots/",
        headers=headers,
        json={
            "farmer_id": farmer_id,
            "plot_name": "Load Benchmark Maize Plot",
            "crop_type": "Maize",
            "polygon": {
                "type": "Polygon",
                "coordinates": [[
                    [35.280, 0.520],
                    [35.285, 0.520],
                    [35.285, 0.525],
                    [35.280, 0.525],
                    [35.280, 0.520],
                ]],
            },
        },
    )
    plot.raise_for_status()
    return headers, plot.json()["id"]


async def run_load_test(base_url: str, concurrency: int, total_requests: int) -> None:
    async with httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=15.0) as client:
        headers, plot_id = await setup_test_plot(client)
        semaphore = asyncio.Semaphore(concurrency)
        latencies_ms: List[float] = []
        errors = 0

        async def send_one(idx: int) -> None:
            nonlocal errors
            async with semaphore:
                payload = {
                    "plot_id": plot_id,
                    "soil_moisture": round(random.uniform(20.0, 68.0), 1),
                    "temperature": round(random.uniform(21.0, 37.5), 1),
                    "rainfall_mm": round(random.uniform(0.0, 8.0), 1) if idx % 3 == 0 else 0.0,
                    "source": "load_generator",
                }
                t0 = time.perf_counter()
                try:
                    res = await client.post("/api/v1/telemetry/ingest", headers=headers, json=payload)
                    if res.status_code != 201:
                        errors += 1
                except Exception:
                    errors += 1
                finally:
                    latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        t_start = time.perf_counter()
        await asyncio.gather(*(send_one(i) for i in range(total_requests)))
        elapsed = time.perf_counter() - t_start

        print(f"Target: {base_url}")
        print(f"Requests: {total_requests} | Concurrency: {concurrency} | Errors: {errors}")
        print(f"Duration: {elapsed:.2f}s | Throughput: {total_requests / elapsed:.2f} req/s")
        print(
            f"Latency (ms) -> Mean: {statistics.mean(latencies_ms):.2f} | "
            f"p50: {percentile(latencies_ms, 50)} | p95: {percentile(latencies_ms, 95)} | p99: {percentile(latencies_ms, 99)}"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Async concurrent load test for Kilimo-Stream telemetry ingestion.")
    parser.add_argument("--base-url", default="http://localhost:8000", help="API base URL")
    parser.add_argument("--concurrency", type=int, default=10, help="Concurrent simulated sensors")
    parser.add_argument("--requests", type=int, default=200, help="Total telemetry requests")
    args = parser.parse_args()
    asyncio.run(run_load_test(args.base_url, args.concurrency, args.requests))


if __name__ == "__main__":
    main()

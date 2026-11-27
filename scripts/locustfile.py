"""
Locust Load Testing Profile for Kilimo-Stream (optional UI runner).

Run with:
    locust -f scripts/locustfile.py --host http://localhost:8000
"""

import random
import time
from locust import HttpUser, between, task


class IoTSensorUser(HttpUser):
    wait_time = between(0.2, 1.0)
    headers = {}
    plot_id = None

    def on_start(self):
        suffix = str(int(time.time() * 1000000))[-8:]
        signup = self.client.post(
            "/api/v1/auth/signup",
            json={
                "email": f"locust_{suffix}@kilimo.ke",
                "username": f"locust_{suffix}",
                "password": "LocustPassword123!",
                "role": "admin",
            },
        )
        if signup.status_code == 201:
            token = signup.json()["access_token"]
            self.headers = {"Authorization": f"Bearer {token}"}
            farmer = self.client.post(
                "/api/v1/farmers/",
                headers=self.headers,
                json={
                    "national_id": f"LC{suffix}",
                    "first_name": "Locust",
                    "last_name": "Probe",
                    "phone_number": f"+254777{suffix[-6:]}",
                    "county": "Kiambu",
                    "sub_county": "Thika",
                },
            )
            if farmer.status_code == 201:
                plot = self.client.post(
                    "/api/v1/plots/",
                    headers=self.headers,
                    json={
                        "farmer_id": farmer.json()["id"],
                        "plot_name": f"Locust Plot {suffix}",
                        "crop_type": "Coffee",
                        "polygon": {
                            "type": "Polygon",
                            "coordinates": [[
                                [37.050, -0.890],
                                [37.055, -0.890],
                                [37.055, -0.895],
                                [37.050, -0.895],
                                [37.050, -0.890],
                            ]],
                        },
                    },
                )
                if plot.status_code == 201:
                    self.plot_id = plot.json()["id"]

    @task(6)
    def ingest_telemetry(self):
        if not self.plot_id:
            return
        self.client.post(
            "/api/v1/telemetry/ingest",
            headers=self.headers,
            json={
                "plot_id": self.plot_id,
                "soil_moisture": round(random.uniform(18.0, 70.0), 1),
                "temperature": round(random.uniform(20.0, 38.0), 1),
                "rainfall_mm": round(random.uniform(0.0, 12.0), 1),
            },
        )

    @task(2)
    def fetch_rolling_metrics(self):
        if not self.plot_id:
            return
        self.client.get(f"/api/v1/telemetry/plot/{self.plot_id}/rolling-metrics", headers=self.headers)

    @task(1)
    def evaluate_credit_score(self):
        if not self.plot_id:
            return
        self.client.post(f"/api/v1/credit-scores/evaluate/{self.plot_id}", headers=self.headers)

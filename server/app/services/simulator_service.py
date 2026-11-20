import time
import random
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.models.plot import FarmPlot
from app.schemas.telemetry import TelemetryPayload
from app.services.stream_processor import StreamProcessorService
from app.services.eco_credit_engine import EcoCreditEngineService
from app.services.rag_advisory_service import rag_service

def utc_now():
    return datetime.now(timezone.utc)

class SimulatorService:
    @staticmethod
    def generate_simulated_payload(plot_id: int, scenario: str = "NORMAL", step_hour: int = 0) -> TelemetryPayload:
        """
        Generates realistic IoT sensor values according to simulated weather scenario.
        """
        timestamp = utc_now() - timedelta(hours=step_hour)

        if scenario.upper() == "DROUGHT":
            soil_moisture = round(random.uniform(15.0, 27.0), 1)
            temperature = round(random.uniform(28.0, 36.0), 1)
            rainfall_mm = 0.0
            humidity = round(random.uniform(25.0, 45.0), 1)
            solar_rad = round(random.uniform(650.0, 950.0), 1)

        elif scenario.upper() == "HEATWAVE":
            soil_moisture = round(random.uniform(30.0, 42.0), 1)
            temperature = round(random.uniform(34.0, 39.5), 1)
            rainfall_mm = 0.0
            humidity = round(random.uniform(30.0, 50.0), 1)
            solar_rad = round(random.uniform(800.0, 1050.0), 1)

        elif scenario.upper() == "FLOOD":
            soil_moisture = round(random.uniform(82.0, 96.0), 1)
            temperature = round(random.uniform(18.0, 23.0), 1)
            rainfall_mm = round(random.uniform(25.0, 65.0), 1)
            humidity = round(random.uniform(85.0, 98.0), 1)
            solar_rad = round(random.uniform(200.0, 450.0), 1)

        else: # NORMAL / OPTIMAL
            soil_moisture = round(random.uniform(50.0, 72.0), 1)
            temperature = round(random.uniform(20.0, 27.5), 1)
            rainfall_mm = round(random.uniform(0.0, 8.0), 1) if random.random() > 0.6 else 0.0
            humidity = round(random.uniform(60.0, 80.0), 1)
            solar_rad = round(random.uniform(450.0, 750.0), 1)

        return TelemetryPayload(
            plot_id=plot_id,
            soil_moisture=soil_moisture,
            temperature=temperature,
            rainfall_mm=rainfall_mm,
            relative_humidity=humidity,
            solar_radiation=solar_rad,
            source=f"simulated_{scenario.lower()}",
            timestamp=timestamp
        )

    @staticmethod
    def run_simulation(
        db: Session,
        plot_id: int,
        scenario: str = "DROUGHT",
        event_count: int = 15,
        trigger_evaluation: bool = True
    ) -> Dict[str, Any]:
        """
        Runs an end-to-end simulated sensor stream ingestion and records throughput,
        evaluating credit scoring and RAG mitigation advisory speed.
        """
        plot = db.query(FarmPlot).filter(FarmPlot.id == plot_id).first()
        if not plot:
            raise ValueError(f"Farm plot {plot_id} not found.")

        start_time = time.perf_counter()
        ingested_ids = []

        for i in range(event_count):
            payload = SimulatorService.generate_simulated_payload(plot_id, scenario=scenario, step_hour=(event_count - i))
            record = StreamProcessorService.ingest_telemetry_event(db, payload)
            ingested_ids.append(record.id)

        ingestion_duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # Trigger streaming metrics aggregation
        rolling_metrics = StreamProcessorService.calculate_rolling_metrics(db, plot_id)

        credit_score_result = None
        advisory_result = None

        if trigger_evaluation:
            eval_start = time.perf_counter()
            credit_score_result = EcoCreditEngineService.evaluate_plot_credit_score(db, plot_id)
            advisory_result = rag_service.evaluate_and_generate_advisory(db, plot, rolling_metrics)
            eval_duration_ms = round((time.perf_counter() - eval_start) * 1000, 2)
        else:
            eval_duration_ms = 0.0

        total_duration_ms = round((time.perf_counter() - start_time) * 1000, 2)

        return {
            "plot_id": plot_id,
            "scenario": scenario.upper(),
            "events_ingested": len(ingested_ids),
            "ingestion_duration_ms": ingestion_duration_ms,
            "evaluation_duration_ms": eval_duration_ms,
            "total_duration_ms": total_duration_ms,
            "events_per_second": round(len(ingested_ids) / (total_duration_ms / 1000.0), 2) if total_duration_ms > 0 else 0,
            "rolling_summary": {
                "avg_soil_moisture": rolling_metrics.avg_soil_moisture,
                "avg_temperature": rolling_metrics.avg_temperature,
                "drought_risk_level": rolling_metrics.drought_risk_level,
                "heat_stress_level": rolling_metrics.heat_stress_level
            },
            "credit_score": {
                "score": credit_score_result.score if credit_score_result else None,
                "risk_grade": credit_score_result.risk_grade if credit_score_result else None,
                "recommended_credit_limit_kes": credit_score_result.recommended_credit_limit_kes if credit_score_result else None
            } if credit_score_result else None,
            "advisory_triggered": advisory_result is not None,
            "advisory_id": advisory_result.id if advisory_result else None
        }

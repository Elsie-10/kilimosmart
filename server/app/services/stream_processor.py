from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional
from app.models.telemetry import MicroClimateTelemetry
from app.models.plot import FarmPlot
from app.schemas.telemetry import TelemetryPayload, RollingMetricsOut
from app.services.event_broker import EventBrokerService
from app.config import settings

def utc_now():
    return datetime.now(timezone.utc)

class StreamProcessorService:
    @staticmethod
    def calculate_telemetry_indices(soil_moisture: float, temperature: float) -> tuple[float, float]:
        """
        Calculates real-time streaming indices:
        - heat_stress_index (0.0 to 1.0)
        - moisture_deficit_pct (% below optimal threshold)
        """
        # Heat stress index
        if temperature <= settings.MAX_HEAT_STRESS_TEMP:
            heat_stress = 0.0
        elif temperature >= settings.CRITICAL_HEAT_STRESS_TEMP:
            heat_stress = 1.0
        else:
            heat_stress = round(
                (temperature - settings.MAX_HEAT_STRESS_TEMP) / 
                (settings.CRITICAL_HEAT_STRESS_TEMP - settings.MAX_HEAT_STRESS_TEMP),
                2
            )

        # Soil moisture deficit
        if soil_moisture >= settings.OPTIMAL_SOIL_MOISTURE_MIN:
            moisture_deficit = 0.0
        else:
            moisture_deficit = round(
                ((settings.OPTIMAL_SOIL_MOISTURE_MIN - soil_moisture) / settings.OPTIMAL_SOIL_MOISTURE_MIN) * 100.0,
                2
            )

        return heat_stress, moisture_deficit

    @staticmethod
    def ingest_telemetry_event(db: Session, payload: TelemetryPayload) -> MicroClimateTelemetry:
        """
        Ingests a raw micro-climate event into the stream/db with computed streaming metrics.
        """
        plot = db.query(FarmPlot).filter(FarmPlot.id == payload.plot_id).first()
        if not plot:
            raise ValueError(f"Farm plot with ID {payload.plot_id} does not exist.")

        heat_stress, moisture_deficit = StreamProcessorService.calculate_telemetry_indices(
            payload.soil_moisture, payload.temperature
        )

        record = MicroClimateTelemetry(
            plot_id=payload.plot_id,
            timestamp=payload.timestamp or utc_now(),
            soil_moisture=payload.soil_moisture,
            temperature=payload.temperature,
            rainfall_mm=payload.rainfall_mm,
            relative_humidity=payload.relative_humidity,
            solar_radiation=payload.solar_radiation,
            source=payload.source or "iot_sensor",
            heat_stress_index=heat_stress,
            moisture_deficit_pct=moisture_deficit
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        county = plot.farmer.county if getattr(plot, "farmer", None) else None
        EventBrokerService.publish_telemetry_event(
            {
                "telemetry_id": record.id,
                "plot_id": record.plot_id,
                "soil_moisture": record.soil_moisture,
                "temperature": record.temperature,
                "rainfall_mm": record.rainfall_mm,
                "heat_stress_index": record.heat_stress_index,
                "moisture_deficit_pct": record.moisture_deficit_pct,
                "timestamp": record.timestamp.isoformat() if record.timestamp else None,
            },
            county=county,
            crop_type=plot.crop_type,
        )
        return record

    @staticmethod
    def calculate_rolling_metrics(db: Session, plot_id: int, limit: int = 50) -> RollingMetricsOut:
        """
        Calculates rolling window metrics from the most recent telemetry events for a plot.
        """
        records = (
            db.query(MicroClimateTelemetry)
            .filter(MicroClimateTelemetry.plot_id == plot_id)
            .order_by(MicroClimateTelemetry.timestamp.desc())
            .limit(limit)
            .all()
        )

        if not records:
            # Return baseline/default if no records exist yet
            return RollingMetricsOut(
                plot_id=plot_id,
                record_count=0,
                avg_soil_moisture=55.0,
                min_soil_moisture=55.0,
                max_soil_moisture=55.0,
                avg_temperature=24.0,
                max_temperature=24.0,
                total_rainfall_mm=0.0,
                avg_heat_stress_index=0.0,
                drought_risk_level="LOW",
                heat_stress_level="NORMAL",
                last_updated=utc_now()
            )

        moistures = [r.soil_moisture for r in records]
        temps = [r.temperature for r in records]
        rainfalls = [r.rainfall_mm for r in records]
        heat_indices = [r.heat_stress_index or 0.0 for r in records]

        avg_moisture = round(sum(moistures) / len(moistures), 2)
        min_moisture = round(min(moistures), 2)
        max_moisture = round(max(moistures), 2)
        
        avg_temp = round(sum(temps) / len(temps), 2)
        max_temp = round(max(temps), 2)
        total_rain = round(sum(rainfalls), 2)
        avg_heat = round(sum(heat_indices) / len(heat_indices), 2)

        # Determine drought risk
        if min_moisture < settings.CRITICAL_SOIL_MOISTURE_MIN or avg_moisture < 25.0:
            drought_risk = "CRITICAL"
        elif avg_moisture < 35.0:
            drought_risk = "HIGH"
        elif avg_moisture < settings.OPTIMAL_SOIL_MOISTURE_MIN:
            drought_risk = "MODERATE"
        else:
            drought_risk = "LOW"

        # Determine heat stress level
        if max_temp >= settings.CRITICAL_HEAT_STRESS_TEMP or avg_heat >= 0.5:
            heat_risk = "SEVERE"
        elif max_temp >= settings.MAX_HEAT_STRESS_TEMP or avg_heat >= 0.2:
            heat_risk = "ELEVATED"
        else:
            heat_risk = "NORMAL"

        return RollingMetricsOut(
            plot_id=plot_id,
            record_count=len(records),
            avg_soil_moisture=avg_moisture,
            min_soil_moisture=min_moisture,
            max_soil_moisture=max_moisture,
            avg_temperature=avg_temp,
            max_temperature=max_temp,
            total_rainfall_mm=total_rain,
            avg_heat_stress_index=avg_heat,
            drought_risk_level=drought_risk,
            heat_stress_level=heat_risk,
            last_updated=records[0].timestamp
        )

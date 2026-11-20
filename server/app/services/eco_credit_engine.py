import math
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from app.models.plot import FarmPlot
from app.models.credit_score import EcoCreditScore
from app.models.telemetry import MicroClimateTelemetry
from app.services.stream_processor import StreamProcessorService
from app.config import settings

def utc_now():
    return datetime.now(timezone.utc)

class EcoCreditEngineService:
    @staticmethod
    def calculate_moisture_pillar(avg_moisture: float, min_moisture: float) -> float:
        """
        Moisture health score (0 - 100).
        Optimal range: 45% - 70%.
        """
        if 45.0 <= avg_moisture <= 70.0:
            base = 100.0
        elif avg_moisture < 45.0:
            # Drops to 0 at 15% moisture
            deficit = 45.0 - avg_moisture
            base = max(0.0, 100.0 - (deficit / 30.0) * 100.0)
        else:
            # Waterlogging (> 70%)
            excess = avg_moisture - 70.0
            base = max(40.0, 100.0 - (excess / 30.0) * 60.0)
        
        # Penalize if minimum dipped severely
        if min_moisture < settings.CRITICAL_SOIL_MOISTURE_MIN:
            base = max(0.0, base - 15.0)

        return round(base, 2)

    @staticmethod
    def calculate_temperature_pillar(avg_temp: float, max_temp: float) -> float:
        """
        Temperature stability score (0 - 100).
        Optimal range: 18°C - 28°C.
        """
        if 18.0 <= avg_temp <= 28.0:
            score = 100.0
        elif avg_temp > 28.0:
            # High heat stress drops to 0 at 40°C
            excess = avg_temp - 28.0
            score = max(0.0, 100.0 - (excess / 12.0) * 100.0)
        else:
            # Cold stress
            deficit = 18.0 - avg_temp
            score = max(20.0, 100.0 - (deficit / 10.0) * 80.0)

        # Extreme spikes penalty
        if max_temp >= settings.CRITICAL_HEAT_STRESS_TEMP:
            score = max(0.0, score - 20.0)

        return round(score, 2)

    @staticmethod
    def calculate_precipitation_pillar(total_rain_mm: float, avg_moisture: float) -> float:
        """
        Precipitation adequacy score (0 - 100).
        Evaluates cumulative rainfall relative to soil retention.
        """
        if total_rain_mm >= 15.0 or (avg_moisture >= 50.0):
            return 95.0
        elif total_rain_mm >= 5.0 or (avg_moisture >= 40.0):
            return 80.0
        elif total_rain_mm > 0.0 or (avg_moisture >= 30.0):
            return 60.0
        else:
            return 30.0

    @staticmethod
    def map_score_to_risk_grade(score: int) -> str:
        if score >= 750:
            return "LOW"
        elif score >= 670:
            return "MODERATE"
        elif score >= 580:
            return "ELEVATED"
        elif score >= 480:
            return "HIGH"
        else:
            return "SEVERE"

    @staticmethod
    def compute_credit_limit(score: int, acreage: float, crop_type: str) -> float:
        """
        Estimates sustainable input credit facility in KES based on land area,
        crop cost of production in Kenya, and eco-credit risk multiplier.
        """
        # Baseline production cost / seasonal capital requirement per acre (KES)
        crop_base_cost = {
            "maize": 40000.0,
            "coffee": 65000.0,
            "tea": 70000.0,
            "beans": 35000.0,
            "french beans": 55000.0,
            "sorghum": 30000.0,
            "potatoes": 60000.0
        }
        base_per_acre = crop_base_cost.get(crop_type.lower(), 45000.0)

        # Score multiplier: 850 score -> 1.35x, 650 score -> 1.0x, 300 score -> 0.15x
        norm_score = max(300, min(850, score))
        multiplier = ((norm_score - 300) / 550.0) * 1.3 + 0.1
        
        limit = acreage * base_per_acre * multiplier
        return round(limit, -2) # Round to nearest 100 KES

    @staticmethod
    def evaluate_plot_credit_score(db: Session, plot_id: int) -> EcoCreditScore:
        """
        Evaluates and stores a real-time Eco-Credit Score for a farm plot based on streaming telemetry.
        """
        plot = db.query(FarmPlot).filter(FarmPlot.id == plot_id).first()
        if not plot:
            raise ValueError(f"Farm plot with ID {plot_id} not found.")

        rolling = StreamProcessorService.calculate_rolling_metrics(db, plot_id, limit=30)
        
        # Calculate individual pillar health
        s_moist = EcoCreditEngineService.calculate_moisture_pillar(
            rolling.avg_soil_moisture, rolling.min_soil_moisture
        )
        s_temp = EcoCreditEngineService.calculate_temperature_pillar(
            rolling.avg_temperature, rolling.max_temperature
        )
        s_rain = EcoCreditEngineService.calculate_precipitation_pillar(
            rolling.total_rainfall_mm, rolling.avg_soil_moisture
        )
        
        # Volatility penalty if wide gap between min and max
        volatility_penalty = round(max(0.0, (rolling.max_soil_moisture - rolling.min_soil_moisture) * 0.3), 2)
        
        # Weighted composite (0 to 100)
        composite = (0.45 * s_moist) + (0.30 * s_temp) + (0.20 * s_rain) - (0.05 * volatility_penalty)
        composite = max(0.0, min(100.0, composite))
        
        # Scale to 300 - 850
        scaled_score = int(settings.CREDIT_SCORE_MIN + round((composite / 100.0) * (settings.CREDIT_SCORE_MAX - settings.CREDIT_SCORE_MIN)))
        risk_grade = EcoCreditEngineService.map_score_to_risk_grade(scaled_score)
        
        credit_limit = EcoCreditEngineService.compute_credit_limit(scaled_score, plot.acreage, plot.crop_type)

        reasoning = (
            f"Evaluated across {rolling.record_count} telemetry snapshots. "
            f"Moisture index: {s_moist}/100, Thermal index: {s_temp}/100, "
            f"Precipitation index: {s_rain}/100. Volatility penalty: {volatility_penalty} pts. "
            f"Risk category assessed as {risk_grade}."
        )

        eco_record = EcoCreditScore(
            plot_id=plot.id,
            farmer_id=plot.farmer_id,
            score=scaled_score,
            risk_grade=risk_grade,
            moisture_health_score=s_moist,
            temperature_stability_score=s_temp,
            precipitation_adequacy_score=s_rain,
            climate_volatility_penalty=volatility_penalty,
            recommended_credit_limit_kes=credit_limit,
            assessed_at=utc_now(),
            reasoning=reasoning
        )
        
        db.add(eco_record)
        db.commit()
        db.refresh(eco_record)
        return eco_record

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

class TelemetryPayload(BaseModel):
    plot_id: int
    soil_moisture: float = Field(..., ge=0, le=100, description="Volumetric soil moisture percentage (0-100%)")
    temperature: float = Field(..., description="Ambient temperature in degrees Celsius")
    rainfall_mm: float = Field(0.0, ge=0, description="Rainfall depth in mm")
    relative_humidity: Optional[float] = Field(None, ge=0, le=100, description="Relative humidity %")
    solar_radiation: Optional[float] = Field(None, ge=0, description="Solar radiation in W/m^2")
    source: Optional[str] = Field("iot_sensor", description="Data source: iot_sensor, weather_api, or simulated")
    timestamp: Optional[datetime] = None

class TelemetryOut(BaseModel):
    id: int
    plot_id: int
    timestamp: datetime
    soil_moisture: float
    temperature: float
    rainfall_mm: float
    relative_humidity: Optional[float] = None
    solar_radiation: Optional[float] = None
    source: str
    heat_stress_index: Optional[float] = None
    moisture_deficit_pct: Optional[float] = None

    model_config = ConfigDict(from_attributes=True)

class RollingMetricsOut(BaseModel):
    plot_id: int
    record_count: int
    avg_soil_moisture: float
    min_soil_moisture: float
    max_soil_moisture: float
    avg_temperature: float
    max_temperature: float
    total_rainfall_mm: float
    avg_heat_stress_index: float
    drought_risk_level: str
    heat_stress_level: str
    last_updated: datetime

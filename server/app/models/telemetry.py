from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class MicroClimateTelemetry(Base):
    __tablename__ = "micro_climate_telemetry"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("farm_plots.id"), nullable=False, index=True)
    timestamp = Column(DateTime, default=utc_now, index=True)
    
    soil_moisture = Column(Float, nullable=False)        # % (volumetric)
    temperature = Column(Float, nullable=False)          # °C
    rainfall_mm = Column(Float, default=0.0)             # mm
    relative_humidity = Column(Float, nullable=True)     # %
    solar_radiation = Column(Float, nullable=True)       # W/m^2
    source = Column(String(30), default="iot_sensor")    # iot_sensor, weather_api, simulated
    
    # Calculated streaming metrics
    heat_stress_index = Column(Float, nullable=True)     # 0.0 - 1.0 (or normalized penalty)
    moisture_deficit_pct = Column(Float, nullable=True)  # % below optimal threshold

    plot = relationship("FarmPlot", back_populates="telemetry_records")

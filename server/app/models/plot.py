from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.config import settings
from app.core.database import Base

IS_POSTGRES = settings.DATABASE_URL.startswith("postgresql")
if IS_POSTGRES:
    from geoalchemy2 import Geometry


def utc_now():
    return datetime.now(timezone.utc)


class FarmPlot(Base):
    __tablename__ = "farm_plots"

    id = Column(Integer, primary_key=True, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False, index=True)
    plot_name = Column(String(100), nullable=False)
    crop_type = Column(String(50), nullable=False, index=True)
    acreage = Column(Float, nullable=False)
    soil_type = Column(String(50), nullable=True)

    # Stored as GeoJSON Polygon string: {"type": "Polygon", "coordinates": [[[lon, lat], ...]]}
    polygon_geojson = Column(Text, nullable=False)

    # Native PostGIS spatial column on PostgreSQL (with GiST index); WKT text fallback on SQLite
    geom = Column(Geometry("POLYGON", srid=4326, spatial_index=True), nullable=True) if IS_POSTGRES else Column(Text, nullable=True)

    # Calculated centroid for spatial reference
    centroid_lat = Column(Float, nullable=True)
    centroid_lon = Column(Float, nullable=True)

    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    farmer = relationship("Farmer", back_populates="plots")
    telemetry_records = relationship("MicroClimateTelemetry", back_populates="plot", cascade="all, delete-orphan")
    credit_scores = relationship("EcoCreditScore", back_populates="plot", cascade="all, delete-orphan")
    mitigation_plans = relationship("CropMitigationPlan", back_populates="plot", cascade="all, delete-orphan")

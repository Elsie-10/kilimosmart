from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class EcoCreditScore(Base):
    __tablename__ = "eco_credit_scores"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("farm_plots.id"), nullable=False, index=True)
    farmer_id = Column(Integer, ForeignKey("farmers.id"), nullable=False, index=True)
    
    score = Column(Integer, nullable=False, index=True)  # Range: 300 to 850
    risk_grade = Column(String(20), nullable=False)       # LOW, MODERATE, ELEVATED, HIGH, SEVERE
    
    # Pillar breakdowns (0.0 to 100.0)
    moisture_health_score = Column(Float, nullable=False)
    temperature_stability_score = Column(Float, nullable=False)
    precipitation_adequacy_score = Column(Float, nullable=False)
    climate_volatility_penalty = Column(Float, default=0.0)
    
    # Financial indicators
    recommended_credit_limit_kes = Column(Float, nullable=False)
    
    assessed_at = Column(DateTime, default=utc_now, index=True)
    reasoning = Column(Text, nullable=True)

    plot = relationship("FarmPlot", back_populates="credit_scores")
    farmer = relationship("Farmer", back_populates="credit_scores")

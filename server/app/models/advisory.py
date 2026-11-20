from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class CropMitigationPlan(Base):
    __tablename__ = "crop_mitigation_plans"

    id = Column(Integer, primary_key=True, index=True)
    plot_id = Column(Integer, ForeignKey("farm_plots.id"), nullable=False, index=True)
    
    stress_type = Column(String(50), nullable=False)     # DROUGHT_STRESS, HEAT_STRESS, EXCESS_PRECIPITATION, OPTIMAL
    severity = Column(String(20), nullable=False)        # INFO, WARNING, CRITICAL
    trigger_metrics_json = Column(Text, nullable=False)  # JSON string of snapshot values
    
    ai_mitigation_plan = Column(Text, nullable=False)    # Detailed generative/retrieval mitigation response
    recommended_actions_json = Column(Text, nullable=False) # JSON list of specific steps
    citations_json = Column(Text, nullable=True)         # JSON list of agricultural research publications
    
    created_at = Column(DateTime, default=utc_now, index=True)

    plot = relationship("FarmPlot", back_populates="mitigation_plans")

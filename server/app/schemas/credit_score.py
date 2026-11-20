from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class EcoCreditScoreOut(BaseModel):
    id: int
    plot_id: int
    farmer_id: int
    score: int = Field(..., ge=300, le=850, description="Eco-Credit Score (300 to 850)")
    risk_grade: str = Field(..., description="Risk category: LOW, MODERATE, ELEVATED, HIGH, SEVERE")
    moisture_health_score: float
    temperature_stability_score: float
    precipitation_adequacy_score: float
    climate_volatility_penalty: float
    recommended_credit_limit_kes: float
    assessed_at: datetime
    reasoning: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class ScoreHistorySummary(BaseModel):
    farmer_id: int
    plot_id: int
    current_score: int
    current_risk_grade: str
    recommended_credit_limit_kes: float
    score_trend: str
    historical_scores: List[EcoCreditScoreOut]

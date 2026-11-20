from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class MitigationPlanOut(BaseModel):
    id: int
    plot_id: int
    stress_type: str
    severity: str
    trigger_metrics: Dict[str, Any]
    ai_mitigation_plan: str
    recommended_actions: List[str]
    citations: List[str]
    created_at: datetime

class AdvisoryQueryRequest(BaseModel):
    plot_id: int
    custom_query: Optional[str] = Field(None, description="Optional agronomic inquiry e.g. 'How to mitigate prolonged drought for maize in Nakuru?'")

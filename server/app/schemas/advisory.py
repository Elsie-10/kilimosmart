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
    custom_query: Optional[str] = Field(
        None,
        description="Optional agronomic inquiry e.g. 'How to mitigate prolonged drought for maize in Nakuru?'",
    )


class KnowledgeDocumentIn(BaseModel):
    id: str = Field(..., min_length=2, max_length=100, description="Unique document identifier")
    crop: str = Field(..., description="Target crop, e.g. Maize, Coffee, Tea, Beans, or All Crops")
    topic: str = Field(..., description="Agronomic topic title")
    region: str = Field("Kenya", description="Target Kenyan agro-ecological region")
    citation: str = Field(..., description="Publication source citation")
    content: str = Field(..., min_length=20, description="Full extension text to chunk, embed, and index")
    recommended_actions: List[str] = Field(default_factory=list)


class KnowledgeStatsOut(BaseModel):
    vector_backend: str
    embedding_dimension: int
    total_documents: int
    total_chunks: int
    crops_indexed: List[str]

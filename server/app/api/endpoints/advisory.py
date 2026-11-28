import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from app.core.database import get_db
from app.api.deps import get_current_active_user, ensure_plot_access, require_roles
from app.models.user import User
from app.models.plot import FarmPlot
from app.models.advisory import CropMitigationPlan
from app.schemas.advisory import (
    MitigationPlanOut,
    AdvisoryQueryRequest,
    KnowledgeDocumentIn,
    KnowledgeStatsOut,
)
from app.services.stream_processor import StreamProcessorService
from app.services.rag_advisory_service import rag_service

router = APIRouter(
    prefix="/advisory",
    tags=["AI & RAG Crop Mitigation Advisory"],
    dependencies=[Depends(get_current_active_user)],
)

def _format_plan(plan: CropMitigationPlan) -> MitigationPlanOut:
    return MitigationPlanOut(
        id=plan.id,
        plot_id=plan.plot_id,
        stress_type=plan.stress_type,
        severity=plan.severity,
        trigger_metrics=json.loads(plan.trigger_metrics_json),
        ai_mitigation_plan=plan.ai_mitigation_plan,
        recommended_actions=json.loads(plan.recommended_actions_json),
        citations=json.loads(plan.citations_json or "[]"),
        created_at=plan.created_at
    )

@router.get("/plot/{plot_id}", response_model=List[MitigationPlanOut])
def get_plot_advisory_history(plot_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    """
    Retrieve all mitigation advisories generated for a farm plot.
    """
    ensure_plot_access(db, plot_id, current_user)
    plans = (
        db.query(CropMitigationPlan)
        .filter(CropMitigationPlan.plot_id == plot_id)
        .order_by(CropMitigationPlan.created_at.desc())
        .all()
    )
    return [_format_plan(p) for p in plans]

@router.post("/evaluate/{plot_id}", response_model=Dict[str, Any], dependencies=[Depends(require_roles("loan_officer", "admin"))])
def trigger_advisory_evaluation(plot_id: int, db: Session = Depends(get_db)):
    """
    Examines current rolling telemetry for a farm plot and triggers RAG semantic retrieval
    if a weather anomaly or stress threshold is breached.
    """
    plot = db.query(FarmPlot).filter(FarmPlot.id == plot_id).first()
    if not plot:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farm plot not found.")

    metrics = StreamProcessorService.calculate_rolling_metrics(db, plot_id)
    plan = rag_service.evaluate_and_generate_advisory(db, plot, metrics)

    if not plan:
        return {
            "plot_id": plot_id,
            "status": "OPTIMAL",
            "message": "Micro-climate conditions are optimal. No stress mitigation intervention required.",
            "metrics": {
                "avg_soil_moisture": metrics.avg_soil_moisture,
                "avg_temperature": metrics.avg_temperature,
                "drought_risk_level": metrics.drought_risk_level
            }
        }

    return {
        "plot_id": plot_id,
        "status": "ADVISORY_ISSUED",
        "advisory": _format_plan(plan)
    }

@router.post("/query")
def query_knowledge_base(query_in: AdvisoryQueryRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    """
    Interactive semantic query to the agronomic knowledge base.
    """
    plot = ensure_plot_access(db, query_in.plot_id, current_user)

    prompt = query_in.custom_query or f"Drought and heat mitigation protocols for {plot.crop_type} in Kenya"
    matched = rag_service.search_literature(prompt, crop=plot.crop_type, top_k=3, db=db)

    return {
        "plot_id": plot.id,
        "crop_type": plot.crop_type,
        "query": prompt,
        "retrieved_evidence": matched
    }

@router.post("/knowledge/ingest", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("admin"))])
def ingest_knowledge_document(doc: KnowledgeDocumentIn, db: Session = Depends(get_db)):
    """
    Chunks, embeds, and indexes a localized agricultural extension document
    into the persistent vector store.
    """
    rag_service.ensure_seeded(db)
    chunks_indexed = rag_service.index_document(db, doc)
    return {
        "doc_id": doc.id,
        "crop": doc.crop,
        "chunks_indexed": chunks_indexed,
        "status": "INDEXED"
    }

@router.get("/knowledge/stats", response_model=KnowledgeStatsOut, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def get_knowledge_stats(db: Session = Depends(get_db)):
    """
    Returns vector store backend details, indexed document count, and chunk statistics.
    """
    return rag_service.get_knowledge_stats(db)

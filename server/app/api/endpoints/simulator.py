from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any

from app.core.database import get_db
from app.api.deps import get_current_active_user, require_roles
from app.services.simulator_service import SimulatorService

router = APIRouter(
    prefix="/simulation",
    tags=["Cloud Ingestion & Telemetry Simulator"],
    dependencies=[Depends(get_current_active_user)],
)

@router.post("/run", response_model=Dict[str, Any], dependencies=[Depends(require_roles("admin"))])
def run_telemetry_simulation(
    plot_id: int = Query(..., description="Target farm plot ID"),
    scenario: str = Query("DROUGHT", description="Scenario type: NORMAL, DROUGHT, HEATWAVE, or FLOOD"),
    event_count: int = Query(15, ge=1, le=200, description="Number of sensor events to simulate"),
    trigger_evaluation: bool = Query(True, description="Whether to trigger dynamic scoring and advisory evaluation"),
    db: Session = Depends(get_db)
):
    """
    Simulates high-throughput micro-climate telemetry ingestion under diverse weather conditions.
    Measures end-to-end ingestion latency, throughput (events/sec), and auto-triggers credit scoring and RAG advisories.
    """
    try:
        results = SimulatorService.run_simulation(
            db=db,
            plot_id=plot_id,
            scenario=scenario,
            event_count=event_count,
            trigger_evaluation=trigger_evaluation
        )
        return results
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

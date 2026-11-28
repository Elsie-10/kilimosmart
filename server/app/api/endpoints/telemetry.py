from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List

from app.core.database import get_db
from app.api.deps import get_current_active_user, ensure_plot_access, require_roles
from app.models.user import User
from app.models.plot import FarmPlot
from app.models.telemetry import MicroClimateTelemetry
from app.schemas.telemetry import TelemetryPayload, TelemetryOut, RollingMetricsOut
from app.services.stream_processor import StreamProcessorService
from app.services.event_broker import EventBrokerService

router = APIRouter(
    prefix="/telemetry",
    tags=["Real-Time Micro-Climate Telemetry"],
    dependencies=[Depends(get_current_active_user)],
)

@router.post("/ingest", response_model=TelemetryOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def ingest_telemetry_event(payload: TelemetryPayload, db: Session = Depends(get_db)):
    """
    Ingest a real-time micro-climate telemetry payload (soil moisture, temperature, precipitation).
    Streaming indices (heat stress and moisture deficit) are computed immediately.
    """
    try:
        record = StreamProcessorService.ingest_telemetry_event(db, payload)
        return record
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.post("/batch", response_model=List[TelemetryOut], status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles("loan_officer", "admin"))])
def ingest_telemetry_batch(batch: List[TelemetryPayload], db: Session = Depends(get_db)):
    """
    High-throughput bulk ingestion endpoint for IoT sensor payloads and weather streams.
    """
    records = []
    for payload in batch:
        try:
            rec = StreamProcessorService.ingest_telemetry_event(db, payload)
            records.append(rec)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    return records

@router.get("/plot/{plot_id}", response_model=List[TelemetryOut])
def get_plot_telemetry(
    plot_id: int,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Retrieve recent chronological micro-climate telemetry records for a plot.
    """
    ensure_plot_access(db, plot_id, current_user)

    return (
        db.query(MicroClimateTelemetry)
        .filter(MicroClimateTelemetry.plot_id == plot_id)
        .order_by(MicroClimateTelemetry.timestamp.desc())
        .limit(limit)
        .all()
    )

@router.get("/plot/{plot_id}/rolling-metrics", response_model=RollingMetricsOut)
def get_rolling_metrics(
    plot_id: int,
    limit: int = Query(30, ge=5, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """
    Computes real-time rolling metrics (precipitation deficits, thermal indices, drought risk level).
    """
    ensure_plot_access(db, plot_id, current_user)

    return StreamProcessorService.calculate_rolling_metrics(db, plot_id=plot_id, limit=limit)

@router.get("/stream-status", response_model=Dict[str, Any], dependencies=[Depends(require_roles("loan_officer", "admin"))])
def get_stream_broker_status():
    """
    Returns event-broker configuration, active regional/crop topic counters,
    and recently published telemetry stream events.
    """
    return EventBrokerService.get_status()

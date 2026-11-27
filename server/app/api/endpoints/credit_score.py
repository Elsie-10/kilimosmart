from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.api.deps import get_current_active_user
from app.models.plot import FarmPlot
from app.models.farmer import Farmer
from app.models.credit_score import EcoCreditScore
from app.schemas.credit_score import EcoCreditScoreOut, ScoreHistorySummary
from app.services.eco_credit_engine import EcoCreditEngineService

router = APIRouter(
    prefix="/credit-scores",
    tags=["Dynamic Eco-Credit Scoring"],
    dependencies=[Depends(get_current_active_user)],
)

@router.post("/evaluate/{plot_id}", response_model=EcoCreditScoreOut, status_code=status.HTTP_201_CREATED)
def evaluate_plot_score(plot_id: int, db: Session = Depends(get_db)):
    """
    Dynamically assesses micro-climate telemetry risk and generates an updated Eco-Credit Score (300-850)
    with component breakdowns and recommended credit facility in KES.
    """
    try:
        score_record = EcoCreditEngineService.evaluate_plot_credit_score(db, plot_id)
        return score_record
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.get("/plot/{plot_id}/latest", response_model=EcoCreditScoreOut)
def get_latest_plot_score(plot_id: int, db: Session = Depends(get_db)):
    """
    Retrieve the most recent Eco-Credit Score evaluation for a farm plot.
    """
    latest = (
        db.query(EcoCreditScore)
        .filter(EcoCreditScore.plot_id == plot_id)
        .order_by(EcoCreditScore.assessed_at.desc())
        .first()
    )
    if not latest:
        # If no score exists yet, auto-evaluate one on the fly
        try:
            return EcoCreditEngineService.evaluate_plot_credit_score(db, plot_id)
        except ValueError as e:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    return latest

@router.get("/plot/{plot_id}/history", response_model=List[EcoCreditScoreOut])
def get_plot_score_history(plot_id: int, db: Session = Depends(get_db)):
    """
    Retrieve chronological score history for a farm plot.
    """
    return (
        db.query(EcoCreditScore)
        .filter(EcoCreditScore.plot_id == plot_id)
        .order_by(EcoCreditScore.assessed_at.desc())
        .limit(100)
        .all()
    )

@router.get("/farmer/{farmer_id}/summary", response_model=ScoreHistorySummary)
def get_farmer_credit_summary(farmer_id: int, db: Session = Depends(get_db)):
    """
    Aggregated credit overview for a farmer across their plots.
    """
    farmer = db.query(Farmer).filter(Farmer.id == farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Farmer not found.")

    scores = (
        db.query(EcoCreditScore)
        .filter(EcoCreditScore.farmer_id == farmer_id)
        .order_by(EcoCreditScore.assessed_at.desc())
        .all()
    )

    if not scores:
        # Check if farmer has plots to evaluate
        plot = db.query(FarmPlot).filter(FarmPlot.farmer_id == farmer_id).first()
        if plot:
            initial_score = EcoCreditEngineService.evaluate_plot_credit_score(db, plot.id)
            scores = [initial_score]
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Farmer has no registered farm plots to evaluate credit score."
            )

    current = scores[0]
    trend = "STABLE"
    if len(scores) >= 2:
        diff = current.score - scores[1].score
        if diff > 15:
            trend = "IMPROVING"
        elif diff < -15:
            trend = "DECLINING"

    return ScoreHistorySummary(
        farmer_id=farmer_id,
        plot_id=current.plot_id,
        current_score=current.score,
        current_risk_grade=current.risk_grade,
        recommended_credit_limit_kes=current.recommended_credit_limit_kes,
        score_trend=trend,
        historical_scores=scores
    )

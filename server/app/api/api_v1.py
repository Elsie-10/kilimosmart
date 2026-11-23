from fastapi import APIRouter
from app.api.endpoints import auth, farmers, plots, telemetry, credit_score, advisory, simulator

api_router = APIRouter()

api_router.include_router(auth.router)
api_router.include_router(farmers.router)
api_router.include_router(plots.router)
api_router.include_router(telemetry.router)
api_router.include_router(credit_score.router)
api_router.include_router(advisory.router)
api_router.include_router(simulator.router)

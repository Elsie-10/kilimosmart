from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

from app.config import settings
from app.core.database import engine, Base
import app.models # ensure all models are imported so tables are created
from app.api.api_v1 import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database tables
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description=(
        "Kilimo-Stream Agri-FinTech Platform: Real-Time Micro-Climate Telemetry "
        "and AI-Driven Eco-Credit Scoring Platform for Smallholder Farmers in Kenya."
    ),
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Router
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/", tags=["System Information"])
def root():
    return {
        "platform": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION,
        "status": "online",
        "timestamp": datetime.utcnow().isoformat(),
        "documentation": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "auth": f"{settings.API_V1_STR}/auth",
            "farmers": f"{settings.API_V1_STR}/farmers",
            "plots": f"{settings.API_V1_STR}/plots",
            "telemetry": f"{settings.API_V1_STR}/telemetry",
            "credit_scores": f"{settings.API_V1_STR}/credit-scores",
            "advisory": f"{settings.API_V1_STR}/advisory",
            "simulation": f"{settings.API_V1_STR}/simulation"
        }
    }

@app.get("/health", tags=["System Information"])
def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.utcnow().isoformat()
    }

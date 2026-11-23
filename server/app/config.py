from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import os

class Settings(BaseSettings):
    PROJECT_NAME: str = "Kilimo-Stream Agri-FinTech Platform"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./kilimo_stream.db")
    
    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]
    
    # Authentication & Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "kilimo-stream-production-secure-jwt-secret-key-32chars")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    
    # Agrometeorological Thresholds
    OPTIMAL_SOIL_MOISTURE_MIN: float = 40.0   # % volumetric water content
    OPTIMAL_SOIL_MOISTURE_MAX: float = 75.0   # %
    CRITICAL_SOIL_MOISTURE_MIN: float = 25.0  # % (Drought trigger)
    MAX_HEAT_STRESS_TEMP: float = 33.0        # Celsius
    CRITICAL_HEAT_STRESS_TEMP: float = 38.0   # Celsius
    MIN_DAILY_RAINFALL_DEFICIT_MM: float = 2.0
    
    # Eco-Credit Scoring Parameters
    CREDIT_SCORE_MIN: int = 300
    CREDIT_SCORE_MAX: int = 850
    CREDIT_SCORE_BASELINE: int = 650
    
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")

settings = Settings()

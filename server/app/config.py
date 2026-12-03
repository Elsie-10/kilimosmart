from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Any, List
import os


class Settings(BaseSettings):
    PROJECT_NAME: str = "Kilimo-Stream Agri-FinTech Platform"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite:///./kilimo_stream.db"

    # CORS (accepts comma-separated string or JSON list via env)
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: Any) -> List[str]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json
                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    # Authentication & Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Event Streaming (Kafka / Redpanda)
    KAFKA_ENABLED: bool = os.getenv("KAFKA_ENABLED", "false").lower() in ("1", "true", "yes")
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_TOPIC_PREFIX: str = os.getenv("KAFKA_TOPIC_PREFIX", "kilimo.telemetry")
    KAFKA_CONSUMER_GROUP: str = os.getenv("KAFKA_CONSUMER_GROUP", "kilimo-risk-aggregator")

    # Vector DB & AI/RAG Pipeline
    VECTOR_EMBEDDING_DIM: int = 256
    RAG_CHUNK_SIZE: int = 350
    RAG_CHUNK_OVERLAP: int = 60
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    LLM_API_BASE: str = os.getenv("LLM_API_BASE", "https://api.openai.com/v1")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gpt-4o-mini")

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

    @field_validator("SECRET_KEY")
    @classmethod
    def require_strong_secret_key(cls, value: str) -> str:
        if len(value.encode("utf-8")) < 32:
            raise ValueError("SECRET_KEY must be configured with at least 32 bytes.")
        return value

    model_config = SettingsConfigDict(env_file=".env", case_sensitive=True, extra="ignore")


settings = Settings()

from sqlalchemy import Column, Integer, String, DateTime, Text
from datetime import datetime, timezone
from app.config import settings
from app.core.database import Base

IS_POSTGRES = settings.DATABASE_URL.startswith("postgresql")
if IS_POSTGRES:
    from pgvector.sqlalchemy import Vector


def utc_now():
    return datetime.now(timezone.utc)


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id = Column(Integer, primary_key=True, index=True)
    doc_id = Column(String(100), nullable=False, index=True)
    chunk_index = Column(Integer, nullable=False, default=0)
    crop = Column(String(80), nullable=False, index=True)
    topic = Column(String(200), nullable=False)
    region = Column(String(150), nullable=False)
    citation = Column(String(300), nullable=False)
    content = Column(Text, nullable=False)
    recommended_actions_json = Column(Text, nullable=False, default="[]")

    # Native pgvector column on PostgreSQL; JSON float array string fallback on SQLite
    embedding = (
        Column(Vector(settings.VECTOR_EMBEDDING_DIM), nullable=True)
        if IS_POSTGRES
        else Column(Text, nullable=True)
    )

    created_at = Column(DateTime, default=utc_now)

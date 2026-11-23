from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base

def utc_now():
    return datetime.now(timezone.utc)

class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    national_id = Column(String(20), unique=True, index=True, nullable=False)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    phone_number = Column(String(20), unique=True, nullable=False)
    county = Column(String(50), nullable=False, index=True)
    sub_county = Column(String(50), nullable=False)
    ward = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    plots = relationship("FarmPlot", back_populates="farmer", cascade="all, delete-orphan")
    credit_scores = relationship("EcoCreditScore", back_populates="farmer", cascade="all, delete-orphan")
    user = relationship("User", back_populates="farmer", uselist=False)

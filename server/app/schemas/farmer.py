from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime

class FarmerBase(BaseModel):
    national_id: str = Field(..., description="Kenyan National ID Number")
    first_name: str
    last_name: str
    phone_number: str = Field(..., description="Phone number e.g. +254712345678")
    county: str
    sub_county: str
    ward: Optional[str] = None

class FarmerCreate(FarmerBase):
    pass

class FarmerUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    phone_number: Optional[str] = None
    county: Optional[str] = None
    sub_county: Optional[str] = None
    ward: Optional[str] = None

class FarmerOut(FarmerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

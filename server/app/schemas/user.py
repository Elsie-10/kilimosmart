from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr = Field(..., description="User email address")
    username: str = Field(..., min_length=3, max_length=50, description="Unique username")
    full_name: Optional[str] = Field(None, max_length=150, description="Full name of user")
    role: Optional[str] = Field("farmer", description="Role: farmer, loan_officer, admin")
    farmer_id: Optional[int] = Field(None, description="Optional linked Farmer profile ID")

class UserCreate(UserBase):
    password: str = Field(..., min_length=6, description="Password with minimum 6 characters")

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)
    farmer_id: Optional[int] = None

class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserLogin(BaseModel):
    username_or_email: str = Field(..., description="Registered email address or username")
    password: str = Field(..., description="Account password")

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut

class OAuth2TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None
    username: Optional[str] = None
    role: Optional[str] = None

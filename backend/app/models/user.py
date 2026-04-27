from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    business_name: str = Field(..., min_length=2)
    business_type: str
    business_type_other: Optional[str] = None

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: str
    email: str
    business_name: str
    business_type: str
    business_type_other: Optional[str] = None
    plan: str
    onboarding_complete: bool
    created_at: datetime

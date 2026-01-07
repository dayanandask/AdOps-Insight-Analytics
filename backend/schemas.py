from pydantic import BaseModel, EmailStr
from typing import Optional, List
from datetime import datetime

# For creating a new user
class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role_id: int

# For reading user info (response)
class UserRead(BaseModel):
    id: int
    username: str
    email: EmailStr
    role_id: int

    class Config:
        orm_mode = True  # allows SQLAlchemy models to be returned as response

# For login request
class UserLogin(BaseModel):
    email: EmailStr
    password: str

# For JWT token response
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    role_id: int


# ------------------------------
# Brand Schemas
# ------------------------------
class BrandBase(BaseModel):
    name: str
    description: Optional[str] = None

class BrandCreate(BrandBase):
    pass  # For creating a brand

class BrandRead(BrandBase):
    id: int

    class Config:
        orm_mode = True  # Allows SQLAlchemy models to be returned as response


# ------------------------------
# Campaign Schemas
# ------------------------------
class CampaignBase(BaseModel):
    name: str
    platform: str
    brand_id: Optional[int]
    budget: Optional[float] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class CampaignCreate(CampaignBase):
    brand_id: int  # required to link to a Brand

class CampaignUpdate(CampaignBase):
    pass  # For partial updates

class CampaignRead(CampaignBase):
    id: int
    brand_id: int
    created_at: datetime

    class Config:
        orm_mode = True  # Allows SQLAlchemy model to be returned



# ------------------------------
# AdData Schemas
# ------------------------------

class AdDataBase(BaseModel):
    campaign_id: int
    platform: str
    date: datetime
    impressions: int = 0
    clicks: int = 0
    spend: float = 0.0
    conversions: int = 0


class AdDataCreate(AdDataBase):
    pass


class AdDataRead(AdDataBase):
    id: int
    created_at: datetime

    class Config:
        orm_mode = True
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class UserBase(BaseModel):
    email: EmailStr
    phone: Optional[str] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

class UserCreate(UserBase):
    has_provider_profile: bool = False
    has_seeker_profile: bool = False
    primary_mode: str = 'seeker'

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    home_city: Optional[str] = None
    home_region: Optional[str] = None
    home_country: Optional[str] = None
    timezone: Optional[str] = None
    preferred_currency: Optional[str] = None
    social_links: Optional[Dict[str, Any]] = None
    notification_preferences: Optional[Dict[str, Any]] = None

class UserResponse(UserBase):
    id: uuid.UUID
    has_provider_profile: bool
    has_seeker_profile: bool
    primary_mode: str
    email_verified: bool
    phone_verified: bool
    identity_verified: bool
    account_status: str
    subscription_tier: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
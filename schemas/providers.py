from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class ProviderProfileBase(BaseModel):
    business_name: Optional[str] = None
    tagline: Optional[str] = None
    bio: Optional[str] = None
    years_experience: Optional[int] = None

class ProviderProfileCreate(ProviderProfileBase):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    service_radius_km: int = 10
    offers_remote: bool = False
    offers_in_person: bool = True
    business_type: Optional[str] = None

class ProviderProfileUpdate(BaseModel):
    business_name: Optional[str] = None
    tagline: Optional[str] = None
    bio: Optional[str] = None
    years_experience: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    service_radius_km: Optional[int] = None
    offers_remote: Optional[bool] = None
    offers_in_person: Optional[bool] = None
    business_type: Optional[str] = None
    accepting_new_clients: Optional[bool] = None

class ProviderProfileResponse(ProviderProfileBase):
    id: uuid.UUID
    user_id: uuid.UUID
    profile_status: str
    profile_completeness: float
    accepting_new_clients: bool
    latitude: Optional[float]
    longitude: Optional[float]
    service_radius_km: int
    offers_remote: bool
    offers_in_person: bool
    average_rating: Optional[float]
    total_reviews: int
    total_completed_bookings: int
    created_at: datetime

    class Config:
        from_attributes = True
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class SeekerProfileBase(BaseModel):
    preferred_categories: Optional[List[str]] = []
    preferred_budget_range: Optional[Dict[str, Any]] = None
    preferred_distance_km: int = 25
    preferred_service_mode: Optional[str] = None

class SeekerProfileCreate(SeekerProfileBase):
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    preferred_booking_notice: Optional[str] = None
    preferred_communication: Optional[str] = None
    language_preferences: Optional[List[str]] = []
    accessibility_needs: Optional[str] = None

class SeekerProfileUpdate(BaseModel):
    preferred_categories: Optional[List[str]] = None
    preferred_budget_range: Optional[Dict[str, Any]] = None
    preferred_distance_km: Optional[int] = None
    preferred_service_mode: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    city: Optional[str] = None
    region: Optional[str] = None
    country_code: Optional[str] = None
    preferred_booking_notice: Optional[str] = None
    preferred_communication: Optional[str] = None
    language_preferences: Optional[List[str]] = None
    accessibility_needs: Optional[str] = None

class SeekerProfileResponse(SeekerProfileBase):
    id: uuid.UUID
    user_id: uuid.UUID
    latitude: Optional[float]
    longitude: Optional[float]
    city: Optional[str]
    region: Optional[str]
    country_code: Optional[str]
    preferred_booking_notice: Optional[str]
    preferred_communication: Optional[str]
    language_preferences: Optional[List[str]]
    accessibility_needs: Optional[str]
    learned_preferences: Optional[Dict[str, Any]]
    quality_vs_price_weight: float
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class SavedProviderBase(BaseModel):
    list_name: str = "favorites"
    notes: Optional[str] = None

class SavedProviderResponse(SavedProviderBase):
    id: uuid.UUID
    seeker_user_id: uuid.UUID
    provider_user_id: uuid.UUID
    saved_at: datetime

    class Config:
        from_attributes = True
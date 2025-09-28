from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class ServiceBase(BaseModel):
    service_name: str
    service_description: Optional[str] = None
    pricing_type: str  # 'hourly', 'fixed', 'package', 'quote'
    price_amount: Optional[float] = None
    price_currency: str = 'GBP'
    delivery_method: str = 'in_person'  # 'in_person', 'remote', 'hybrid'

class ServiceCreate(ServiceBase):
    category_id: Optional[uuid.UUID] = None
    duration_minutes: Optional[int] = None
    max_distance_km: Optional[int] = None
    instant_book: bool = False
    cancellation_policy: str = 'moderate'

class ServiceUpdate(BaseModel):
    service_name: Optional[str] = None
    service_description: Optional[str] = None
    pricing_type: Optional[str] = None
    price_amount: Optional[float] = None
    delivery_method: Optional[str] = None
    duration_minutes: Optional[int] = None
    max_distance_km: Optional[int] = None
    instant_book: Optional[bool] = None
    is_active: Optional[bool] = None

class ServiceResponse(ServiceBase):
    id: uuid.UUID
    provider_user_id: uuid.UUID
    category_id: Optional[uuid.UUID]
    is_active: bool
    instant_book: bool
    cancellation_policy: str
    created_at: datetime

    class Config:
        from_attributes = True
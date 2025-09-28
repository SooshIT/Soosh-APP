from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class BookingBase(BaseModel):
    service_id: Optional[uuid.UUID] = None
    scheduled_start: Optional[datetime] = None
    scheduled_end: Optional[datetime] = None
    location_type: Optional[str] = None  # 'provider_location', 'seeker_location', 'remote', 'other'
    location_details: Optional[Dict[str, Any]] = None
    seeker_notes: Optional[str] = None

class BookingCreate(BookingBase):
    provider_user_id: uuid.UUID
    agreed_price: Optional[float] = None
    currency: str = 'GBP'

class BookingResponse(BookingBase):
    id: uuid.UUID
    booking_reference: str
    seeker_user_id: uuid.UUID
    provider_user_id: uuid.UUID
    status: str
    agreed_price: Optional[float]
    currency: str
    payment_status: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
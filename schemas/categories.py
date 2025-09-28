from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime
import uuid

class CategoryBase(BaseModel):
    category_name: str
    category_slug: str
    icon_name: Optional[str] = None
    typical_price_range: Optional[Dict[str, Any]] = None
    required_certifications: Optional[Dict[str, Any]] = None
    typical_duration_minutes: Optional[int] = None
    keywords: Optional[List[str]] = []

class CategoryCreate(CategoryBase):
    parent_id: Optional[uuid.UUID] = None
    level: int = 0

class CategoryResponse(CategoryBase):
    id: uuid.UUID
    parent_id: Optional[uuid.UUID]
    level: int
    is_active: bool
    display_order: int
    created_at: datetime

    class Config:
        from_attributes = True
from fastapi import APIRouter, HTTPException
from database.connection import database
from schemas.categories import CategoryCreate, CategoryResponse
from typing import List, Optional
import uuid

router = APIRouter()

@router.post("/", response_model=CategoryResponse)
async def create_category(category: CategoryCreate):
    category_id = uuid.uuid4()
    query = """
        INSERT INTO categories (id, parent_id, category_name, category_slug, level, icon_name,
                               typical_price_range, required_certifications, typical_duration_minutes, keywords)
        VALUES (:id, :parent_id, :category_name, :category_slug, :level, :icon_name,
                :typical_price_range, :required_certifications, :typical_duration_minutes, :keywords)
        RETURNING id, parent_id, category_name, category_slug, level, icon_name,
                 typical_price_range, required_certifications, typical_duration_minutes,
                 keywords, is_active, display_order, created_at
    """

    result = await database.fetch_one(query, {
        "id": category_id,
        **category.dict()
    })

    return CategoryResponse(**result)

@router.get("/", response_model=List[CategoryResponse])
async def list_categories(parent_id: Optional[str] = None, level: Optional[int] = None):
    conditions = ["is_active = true"]
    params = {}

    if parent_id:
        conditions.append("parent_id = :parent_id")
        params["parent_id"] = parent_id
    elif parent_id is None and level is not None:
        conditions.append("level = :level")
        params["level"] = level

    query = f"""
        SELECT id, parent_id, category_name, category_slug, level, icon_name,
               typical_price_range, required_certifications, typical_duration_minutes,
               keywords, is_active, display_order, created_at
        FROM categories
        WHERE {' AND '.join(conditions)}
        ORDER BY display_order, category_name
    """

    categories = await database.fetch_all(query, params)
    return [CategoryResponse(**category) for category in categories]

@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(category_id: uuid.UUID):
    query = """
        SELECT id, parent_id, category_name, category_slug, level, icon_name,
               typical_price_range, required_certifications, typical_duration_minutes,
               keywords, is_active, display_order, created_at
        FROM categories WHERE id = :category_id
    """
    category = await database.fetch_one(query, {"category_id": str(category_id)})

    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    return CategoryResponse(**category)
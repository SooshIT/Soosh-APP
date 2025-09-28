from fastapi import APIRouter, HTTPException
from database.connection import database
from schemas.services import ServiceCreate, ServiceResponse, ServiceUpdate
from typing import List, Optional
import uuid

router = APIRouter()

@router.post("/", response_model=ServiceResponse)
async def create_service(service: ServiceCreate, provider_user_id: uuid.UUID):
    # Verify provider exists
    provider_check = await database.fetch_one("SELECT id FROM provider_profiles WHERE user_id = :user_id",
                                             {"user_id": str(provider_user_id)})
    if not provider_check:
        raise HTTPException(status_code=404, detail="Provider profile not found")

    service_id = uuid.uuid4()
    query = """
        INSERT INTO services (id, provider_user_id, category_id, service_name, service_description,
                             pricing_type, price_amount, price_currency, delivery_method,
                             duration_minutes, max_distance_km, instant_book, cancellation_policy)
        VALUES (:id, :provider_user_id, :category_id, :service_name, :service_description,
                :pricing_type, :price_amount, :price_currency, :delivery_method,
                :duration_minutes, :max_distance_km, :instant_book, :cancellation_policy)
        RETURNING id, provider_user_id, category_id, service_name, service_description,
                 pricing_type, price_amount, price_currency, delivery_method,
                 is_active, instant_book, cancellation_policy, created_at
    """

    result = await database.fetch_one(query, {
        "id": service_id,
        "provider_user_id": str(provider_user_id),
        **service.dict()
    })

    return ServiceResponse(**result)

@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(service_id: uuid.UUID):
    query = """
        SELECT id, provider_user_id, category_id, service_name, service_description,
               pricing_type, price_amount, price_currency, delivery_method,
               is_active, instant_book, cancellation_policy, created_at
        FROM services WHERE id = :service_id
    """
    service = await database.fetch_one(query, {"service_id": str(service_id)})

    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    return ServiceResponse(**service)

@router.get("/provider/{provider_user_id}", response_model=List[ServiceResponse])
async def get_provider_services(provider_user_id: uuid.UUID, active_only: bool = True):
    conditions = ["provider_user_id = :provider_user_id"]
    params = {"provider_user_id": str(provider_user_id)}

    if active_only:
        conditions.append("is_active = true")

    query = f"""
        SELECT id, provider_user_id, category_id, service_name, service_description,
               pricing_type, price_amount, price_currency, delivery_method,
               is_active, instant_book, cancellation_policy, created_at
        FROM services
        WHERE {' AND '.join(conditions)}
        ORDER BY created_at DESC
    """

    services = await database.fetch_all(query, params)
    return [ServiceResponse(**service) for service in services]

@router.put("/{service_id}", response_model=ServiceResponse)
async def update_service(service_id: uuid.UUID, service_update: ServiceUpdate):
    # Build dynamic update query
    updates = []
    values = {"service_id": str(service_id)}

    for field, value in service_update.dict(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = :{field}")
            values[field] = value

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    query = f"""
        UPDATE services SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
        WHERE id = :service_id
        RETURNING id, provider_user_id, category_id, service_name, service_description,
                 pricing_type, price_amount, price_currency, delivery_method,
                 is_active, instant_book, cancellation_policy, created_at
    """

    service = await database.fetch_one(query, values)
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")

    return ServiceResponse(**service)
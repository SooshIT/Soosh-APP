from fastapi import APIRouter, HTTPException
from database.connection import database
from typing import List, Optional
import uuid

router = APIRouter()

@router.get("/{user_id}/saved-providers")
async def get_saved_providers(user_id: uuid.UUID, list_name: Optional[str] = None):
    conditions = ["sp.seeker_user_id = :user_id"]
    params = {"user_id": str(user_id)}

    if list_name:
        conditions.append("sp.list_name = :list_name")
        params["list_name"] = list_name

    query = f"""
        SELECT sp.*, u.full_name, u.avatar_url, pp.business_name, pp.average_rating
        FROM seeker_saved_providers sp
        JOIN users u ON sp.provider_user_id = u.id
        LEFT JOIN provider_profiles pp ON sp.provider_user_id = pp.user_id
        WHERE {' AND '.join(conditions)}
        ORDER BY sp.saved_at DESC
    """
    saved = await database.fetch_all(query, params)
    return saved

@router.post("/{user_id}/saved-providers/{provider_id}")
async def save_provider(user_id: uuid.UUID, provider_id: uuid.UUID, list_name: str = "favorites"):
    # Check if already saved
    existing = await database.fetch_one(
        "SELECT id FROM seeker_saved_providers WHERE seeker_user_id = :seeker_id AND provider_user_id = :provider_id AND list_name = :list_name",
        {"seeker_id": str(user_id), "provider_id": str(provider_id), "list_name": list_name}
    )

    if existing:
        raise HTTPException(status_code=400, detail="Provider already saved in this list")

    # Verify provider exists
    provider_check = await database.fetch_one("SELECT id FROM users WHERE id = :provider_id",
                                             {"provider_id": str(provider_id)})
    if not provider_check:
        raise HTTPException(status_code=404, detail="Provider not found")

    save_id = uuid.uuid4()
    query = """
        INSERT INTO seeker_saved_providers (id, seeker_user_id, provider_user_id, list_name)
        VALUES (:id, :seeker_user_id, :provider_user_id, :list_name)
        RETURNING *
    """

    result = await database.fetch_one(query, {
        "id": save_id,
        "seeker_user_id": str(user_id),
        "provider_user_id": str(provider_id),
        "list_name": list_name
    })

    return {"message": "Provider saved successfully", "data": result}

@router.delete("/{user_id}/saved-providers/{provider_id}")
async def remove_saved_provider(user_id: uuid.UUID, provider_id: uuid.UUID, list_name: str = "favorites"):
    query = """
        DELETE FROM seeker_saved_providers
        WHERE seeker_user_id = :seeker_user_id AND provider_user_id = :provider_user_id AND list_name = :list_name
        RETURNING id
    """

    result = await database.fetch_one(query, {
        "seeker_user_id": str(user_id),
        "provider_user_id": str(provider_id),
        "list_name": list_name
    })

    if not result:
        raise HTTPException(status_code=404, detail="Saved provider not found")

    return {"message": "Provider removed from saved list successfully"}
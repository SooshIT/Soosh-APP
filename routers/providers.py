from fastapi import APIRouter, HTTPException
from database.connection import database
from schemas.providers import ProviderProfileCreate, ProviderProfileResponse, ProviderProfileUpdate
from typing import List, Optional
import uuid

router = APIRouter()

@router.post("/{user_id}/profile", response_model=ProviderProfileResponse)
async def create_provider_profile(user_id: uuid.UUID, profile: ProviderProfileCreate):
    # Check if user exists and doesn't already have a profile
    user_check = await database.fetch_one("SELECT has_provider_profile FROM users WHERE id = :user_id",
                                          {"user_id": str(user_id)})
    if not user_check:
        raise HTTPException(status_code=404, detail="User not found")

    existing_profile = await database.fetch_one("SELECT id FROM provider_profiles WHERE user_id = :user_id",
                                                {"user_id": str(user_id)})
    if existing_profile:
        raise HTTPException(status_code=400, detail="Provider profile already exists")

    # Insert provider profile
    profile_id = uuid.uuid4()
    query = """
        INSERT INTO provider_profiles (id, user_id, business_name, tagline, bio, years_experience,
                                     latitude, longitude, service_radius_km, offers_remote,
                                     offers_in_person, business_type)
        VALUES (:id, :user_id, :business_name, :tagline, :bio, :years_experience,
                :latitude, :longitude, :service_radius_km, :offers_remote,
                :offers_in_person, :business_type)
        RETURNING id, user_id, business_name, tagline, bio, years_experience, profile_status,
                 profile_completeness, accepting_new_clients, latitude, longitude,
                 service_radius_km, offers_remote, offers_in_person, average_rating,
                 total_reviews, total_completed_bookings, created_at
    """

    result = await database.fetch_one(query, {
        "id": profile_id,
        "user_id": str(user_id),
        **profile.dict()
    })

    # Update user to mark as having provider profile
    await database.execute("UPDATE users SET has_provider_profile = true WHERE id = :user_id",
                           {"user_id": str(user_id)})

    return ProviderProfileResponse(**result)

@router.get("/{user_id}/profile", response_model=ProviderProfileResponse)
async def get_provider_profile(user_id: uuid.UUID):
    query = """
        SELECT id, user_id, business_name, tagline, bio, years_experience, profile_status,
               profile_completeness, accepting_new_clients, latitude, longitude,
               service_radius_km, offers_remote, offers_in_person, average_rating,
               total_reviews, total_completed_bookings, created_at
        FROM provider_profiles WHERE user_id = :user_id
    """
    profile = await database.fetch_one(query, {"user_id": str(user_id)})

    if not profile:
        raise HTTPException(status_code=404, detail="Provider profile not found")

    return ProviderProfileResponse(**profile)

@router.put("/{user_id}/profile", response_model=ProviderProfileResponse)
async def update_provider_profile(user_id: uuid.UUID, profile_update: ProviderProfileUpdate):
    # Build dynamic update query
    updates = []
    values = {"user_id": str(user_id)}

    for field, value in profile_update.dict(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = :{field}")
            values[field] = value

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    query = f"""
        UPDATE provider_profiles SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
        WHERE user_id = :user_id
        RETURNING id, user_id, business_name, tagline, bio, years_experience, profile_status,
                 profile_completeness, accepting_new_clients, latitude, longitude,
                 service_radius_km, offers_remote, offers_in_person, average_rating,
                 total_reviews, total_completed_bookings, created_at
    """

    profile = await database.fetch_one(query, values)
    if not profile:
        raise HTTPException(status_code=404, detail="Provider profile not found")

    return ProviderProfileResponse(**profile)

@router.get("/", response_model=List[ProviderProfileResponse])
async def search_providers(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    radius_km: int = 25,
    category_id: Optional[str] = None,
    limit: int = 20,
    skip: int = 0
):
    base_query = """
        SELECT pp.id, pp.user_id, pp.business_name, pp.tagline, pp.bio, pp.years_experience,
               pp.profile_status, pp.profile_completeness, pp.accepting_new_clients,
               pp.latitude, pp.longitude, pp.service_radius_km, pp.offers_remote,
               pp.offers_in_person, pp.average_rating, pp.total_reviews,
               pp.total_completed_bookings, pp.created_at
        FROM provider_profiles pp
        WHERE pp.profile_status = 'active' AND pp.accepting_new_clients = true
    """

    conditions = []
    params = {"limit": limit, "skip": skip}

    # Add location-based filtering if coordinates provided
    if latitude is not None and longitude is not None:
        conditions.append("""
            (6371 * acos(cos(radians(:latitude)) * cos(radians(pp.latitude)) *
             cos(radians(pp.longitude) - radians(:longitude)) +
             sin(radians(:latitude)) * sin(radians(pp.latitude)))) <= :radius_km
        """)
        params.update({"latitude": latitude, "longitude": longitude, "radius_km": radius_km})

    if conditions:
        base_query += " AND " + " AND ".join(conditions)

    base_query += " ORDER BY pp.average_rating DESC NULLS LAST, pp.total_completed_bookings DESC LIMIT :limit OFFSET :skip"

    providers = await database.fetch_all(base_query, params)
    return [ProviderProfileResponse(**provider) for provider in providers]
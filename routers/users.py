from fastapi import APIRouter, HTTPException, status
from database.connection import database
from schemas.users import UserResponse, UserCreate, UserUpdate
from typing import List
import uuid

router = APIRouter()

@router.post("/", response_model=UserResponse)
async def create_user(user: UserCreate):
    # Check if user exists
    query = "SELECT id FROM users WHERE email = :email"
    existing_user = await database.fetch_one(query, {"email": user.email})

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    # Insert user
    user_id = uuid.uuid4()
    query = """
        INSERT INTO users (id, email, phone, full_name, has_provider_profile,
                          has_seeker_profile, primary_mode)
        VALUES (:id, :email, :phone, :full_name, :has_provider_profile,
                :has_seeker_profile, :primary_mode)
        RETURNING id, email, phone, full_name, has_provider_profile, has_seeker_profile,
                 primary_mode, email_verified, phone_verified, identity_verified,
                 account_status, subscription_tier, created_at, updated_at
    """

    new_user = await database.fetch_one(query, {
        "id": user_id,
        "email": user.email,
        "phone": user.phone,
        "full_name": user.full_name,
        "has_provider_profile": user.has_provider_profile,
        "has_seeker_profile": user.has_seeker_profile,
        "primary_mode": user.primary_mode
    })

    return UserResponse(**new_user)

@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: uuid.UUID):
    query = """
        SELECT id, email, phone, full_name, avatar_url, has_provider_profile,
               has_seeker_profile, primary_mode, email_verified, phone_verified,
               identity_verified, account_status, subscription_tier, created_at, updated_at
        FROM users WHERE id = :user_id
    """
    user = await database.fetch_one(query, {"user_id": str(user_id)})

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse(**user)

@router.put("/{user_id}", response_model=UserResponse)
async def update_user(user_id: uuid.UUID, user_update: UserUpdate):
    # Build dynamic update query
    updates = []
    values = {"user_id": str(user_id)}

    for field, value in user_update.dict(exclude_unset=True).items():
        if value is not None:
            updates.append(f"{field} = :{field}")
            values[field] = value

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    query = f"""
        UPDATE users SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP
        WHERE id = :user_id
        RETURNING id, email, phone, full_name, avatar_url, has_provider_profile,
                 has_seeker_profile, primary_mode, email_verified, phone_verified,
                 identity_verified, account_status, subscription_tier, created_at, updated_at
    """

    user = await database.fetch_one(query, values)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return UserResponse(**user)

@router.get("/", response_model=List[UserResponse])
async def list_users(skip: int = 0, limit: int = 100):
    query = """
        SELECT id, email, phone, full_name, avatar_url, has_provider_profile,
               has_seeker_profile, primary_mode, email_verified, phone_verified,
               identity_verified, account_status, subscription_tier, created_at, updated_at
        FROM users
        WHERE account_status = 'active'
        ORDER BY created_at DESC
        LIMIT :limit OFFSET :skip
    """
    users = await database.fetch_all(query, {"skip": skip, "limit": limit})
    return [UserResponse(**user) for user in users]
from fastapi import APIRouter, HTTPException
from database.connection import database
from schemas.bookings import BookingCreate, BookingResponse
from typing import List, Optional
import uuid
import random
import string

router = APIRouter()

def generate_booking_reference() -> str:
    """Generate a unique booking reference"""
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

@router.post("/", response_model=BookingResponse)
async def create_booking(booking: BookingCreate, seeker_user_id: uuid.UUID):
    # Generate unique booking reference
    booking_reference = generate_booking_reference()
    booking_id = uuid.uuid4()

    query = """
        INSERT INTO bookings (id, booking_reference, seeker_user_id, provider_user_id, service_id,
                             scheduled_start, scheduled_end, location_type, location_details,
                             agreed_price, currency, seeker_notes)
        VALUES (:id, :booking_reference, :seeker_user_id, :provider_user_id, :service_id,
                :scheduled_start, :scheduled_end, :location_type, :location_details,
                :agreed_price, :currency, :seeker_notes)
        RETURNING id, booking_reference, seeker_user_id, provider_user_id, service_id,
                 status, scheduled_start, scheduled_end, location_type, location_details,
                 agreed_price, currency, payment_status, seeker_notes, created_at
    """

    result = await database.fetch_one(query, {
        "id": booking_id,
        "booking_reference": booking_reference,
        "seeker_user_id": str(seeker_user_id),
        **booking.dict()
    })

    return BookingResponse(**result)

@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(booking_id: uuid.UUID):
    query = """
        SELECT id, booking_reference, seeker_user_id, provider_user_id, service_id,
               status, scheduled_start, scheduled_end, location_type, location_details,
               agreed_price, currency, payment_status, seeker_notes, created_at
        FROM bookings WHERE id = :booking_id
    """
    booking = await database.fetch_one(query, {"booking_id": str(booking_id)})

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    return BookingResponse(**booking)

@router.get("/user/{user_id}", response_model=List[BookingResponse])
async def get_user_bookings(user_id: uuid.UUID, role: str = "seeker"):  # role: 'seeker' or 'provider'
    if role not in ["seeker", "provider"]:
        raise HTTPException(status_code=400, detail="Role must be 'seeker' or 'provider'")

    user_field = "seeker_user_id" if role == "seeker" else "provider_user_id"

    query = f"""
        SELECT id, booking_reference, seeker_user_id, provider_user_id, service_id,
               status, scheduled_start, scheduled_end, location_type, location_details,
               agreed_price, currency, payment_status, seeker_notes, created_at
        FROM bookings
        WHERE {user_field} = :user_id
        ORDER BY created_at DESC
    """

    bookings = await database.fetch_all(query, {"user_id": str(user_id)})
    return [BookingResponse(**booking) for booking in bookings]
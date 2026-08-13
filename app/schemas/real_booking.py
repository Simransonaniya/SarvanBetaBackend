"""
API contract for the real booking flow (POST /api/v1/bookings). Distinct
from schemas/booking.py's BookingHandoffRequest/Response, which stays
untouched and serves the handoff-only flow (spec section 19).
"""

from typing import Optional

from pydantic import BaseModel

from app.schemas.chat import LocationIn
from app.utils.enums import BookingStatus


class BookingCreateRequest(BaseModel):
    user_id: Optional[str] = None
    provider_id: str
    service: str
    problem_description: str
    location: Optional[LocationIn] = None
    scheduled_date: str   # "YYYY-MM-DD"
    scheduled_time: str    # "10:00"
    conversation_id: Optional[str] = None


class BookingCreateResponse(BaseModel):
    booking_id: str
    status: BookingStatus
    provider_id: str
    service: str
    scheduled_date: str
    scheduled_time: str


class RealBookingStatusResponse(BaseModel):
    booking_id: str
    user_id: Optional[str] = None
    provider_id: str
    service: str
    problem_description: str
    scheduled_date: str
    scheduled_time: str
    status: BookingStatus
    created_at: str
    updated_at: str
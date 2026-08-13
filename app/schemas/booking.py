from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.chat import LocationIn
from app.utils.enums import BookingStatus


class BookingHandoffRequest(BaseModel):
    conversation_id: str
    selected_service: str
    problem_description: str = Field(..., min_length=1)
    user_id: Optional[str] = None
    location: Optional[LocationIn] = None
    preferred_time: Optional[str] = None


class BookingHandoffResponse(BaseModel):
    booking_id: str
    conversation_id: str
    selected_service: str
    problem_description: str
    location: Optional[LocationIn] = None
    preferred_time: Optional[str] = None
    status: BookingStatus
    note: str = (
        "This is a handoff payload for the frontend's booking flow. "
        "No real marketplace booking has been created yet - integrate "
        "with the company's booking API when available."
    )


class BookingStatusResponse(BaseModel):
    booking_id: str
    conversation_id: str
    selected_service: str
    status: BookingStatus
    created_at: str
    updated_at: str

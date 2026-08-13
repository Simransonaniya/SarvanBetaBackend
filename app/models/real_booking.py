"""
Real booking model - an actual confirmed booking with a provider, date,
and time slot. Distinct from app/models/booking.py's BookingRecord, which
is the lightweight handoff-only record (spec section 19) and is left
untouched. This model backs the real booking flow: POST /api/v1/bookings.
"""

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.utils.enums import BookingStatus


class Booking(BaseModel):
    booking_id: str
    user_id: Optional[str] = None
    provider_id: str
    service: str
    problem_description: str
    conversation_id: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    scheduled_date: str       # "YYYY-MM-DD"
    scheduled_time: str        # "10:00"
    status: BookingStatus = BookingStatus.CONFIRMED
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")
    
"""
Booking handoff, per spec section 19: we do NOT implement a fake real
booking/marketplace system. This creates a clean handoff record the
frontend can use to open its own booking flow, and a clean interface for
future marketplace integration.
"""

import uuid
from typing import Optional

from app.models.booking import BookingRecord
from app.repositories.booking_repository import BookingRepository
from app.schemas.chat import LocationIn
from app.utils.enums import BookingStatus


class BookingService:
    def __init__(self, repository: Optional[BookingRepository] = None):
        self.repository = repository or BookingRepository()

    async def create_handoff(
        self,
        conversation_id: str,
        selected_service: str,
        problem_description: str,
        user_id: Optional[str] = None,
        location: Optional[LocationIn] = None,
        preferred_time: Optional[str] = None,
    ) -> BookingRecord:
        booking_id = f"bk_{uuid.uuid4().hex[:12]}"
        record = BookingRecord(
            booking_id=booking_id,
            conversation_id=conversation_id,
            user_id=user_id,
            selected_service=selected_service,
            problem_description=problem_description,
            location=location.model_dump() if location else None,
            preferred_time=preferred_time,
            status=BookingStatus.PENDING,
        )
        return await self.repository.create(record)

    async def get_status(self, booking_id: str) -> Optional[BookingRecord]:
        return await self.repository.get(booking_id)

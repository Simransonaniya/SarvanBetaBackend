"""
Real booking repository - stores CONFIRMED bookings created through the
real booking flow (POST /api/v1/bookings). Uses a separate collection
("real_bookings") from the handoff-only BookingRecord's "bookings"
collection, so the two systems never collide.
"""

from datetime import datetime, timezone
from typing import Optional

from app.db.database import get_collection
from app.models.real_booking import Booking
from app.utils.enums import BookingStatus

COLLECTION_NAME = "real_bookings"


class RealBookingRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def create(self, booking: Booking) -> Booking:
        await self._collection.insert_one(booking.to_document())
        return booking

    async def get(self, booking_id: str) -> Optional[Booking]:
        doc = await self._collection.find_one({"booking_id": booking_id})
        if doc is None:
            return None
        return Booking.model_validate(doc)

    async def update_status(self, booking_id: str, status: BookingStatus) -> Optional[Booking]:
        booking = await self.get(booking_id)
        if booking is None:
            return None
        booking.status = status
        booking.updated_at = datetime.now(timezone.utc)
        await self._collection.update_one(
            {"booking_id": booking_id}, {"$set": booking.to_document()}
        )
        return booking
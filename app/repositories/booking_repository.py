from datetime import datetime, timezone
from typing import Optional

from app.db.database import get_collection
from app.models.booking import BookingRecord
from app.utils.enums import BookingStatus

COLLECTION_NAME = "bookings"


class BookingRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def create(self, record: BookingRecord) -> BookingRecord:
        await self._collection.insert_one(record.to_document())
        return record

    async def get(self, booking_id: str) -> Optional[BookingRecord]:
        doc = await self._collection.find_one({"booking_id": booking_id})
        if doc is None:
            return None
        return BookingRecord.model_validate(doc)

    async def update_status(self, booking_id: str, status: BookingStatus) -> Optional[BookingRecord]:
        record = await self.get(booking_id)
        if record is None:
            return None
        record.status = status
        record.updated_at = datetime.now(timezone.utc)
        await self._collection.update_one(
            {"booking_id": booking_id}, {"$set": record.to_document()}
        )
        return record

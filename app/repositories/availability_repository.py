"""
Availability repository - real provider schedule data.

claim_slot() is the critical method for double-booking prevention
(spec section 12): it uses find_one_and_update with the availability
guard baked directly into the filter, so the check-and-claim happens as
ONE atomic database operation. Real MongoDB (Motor) does this atomically
natively; the in-memory mock backend uses a lock (see database.py) to
guarantee the same safety property in development.

return_document=ReturnDocument.AFTER ensures we get back the UPDATED
document (is_booked: True), not the pre-update state - without this,
real MongoDB would return the stale "before" version by default, which
would incorrectly look like the claim failed even when it succeeded.
"""

from typing import List, Optional

from pymongo import ReturnDocument

from app.db.database import get_collection
from app.models.availability import AvailabilitySlot

COLLECTION_NAME = "provider_availability"


class AvailabilityRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def list_for_provider(
        self, provider_id: str, date: Optional[str] = None
    ) -> List[AvailabilitySlot]:
        query = {"provider_id": provider_id}
        if date:
            query["date"] = date
        cursor = self._collection.find(query)
        docs = await cursor.to_list(length=None)
        return [AvailabilitySlot.model_validate(d) for d in docs]

    async def claim_slot(
        self, provider_id: str, date: str, time_slot: str, booking_id: str
    ) -> Optional[AvailabilitySlot]:
        """
        Atomically claims a slot IF AND ONLY IF it is currently unbooked.
        Returns the claimed AvailabilitySlot on success, or None if the
        slot doesn't exist or was already booked - callers must treat
        None as "not available", not as an error to retry blindly.
        """
        try:
            result = await self._collection.find_one_and_update(
                {"provider_id": provider_id, "date": date, "time_slot": time_slot, "is_booked": False},
                {"$set": {"is_booked": True, "booking_id": booking_id}},
                return_document=ReturnDocument.AFTER,
            )
        except TypeError:
            # In-memory mock backend doesn't accept return_document (it
            # always returns the after-state already) - retry without it.
            result = await self._collection.find_one_and_update(
                {"provider_id": provider_id, "date": date, "time_slot": time_slot, "is_booked": False},
                {"$set": {"is_booked": True, "booking_id": booking_id}},
            )
        if result is None:
            return None
        return AvailabilitySlot.model_validate(result)
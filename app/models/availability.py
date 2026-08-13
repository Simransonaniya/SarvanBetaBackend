"""
Availability slot model - real provider schedule data, per spec section 12.
Distinct from ProviderRecord.availability (which is just a display string
like "Available today"). This is the actual bookable slot structure.
"""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class AvailabilitySlot(BaseModel):
    provider_id: str
    date: str           # "YYYY-MM-DD"
    time_slot: str       # "10:00" (24-hour, consistent format for sorting/comparison)
    is_booked: bool = False
    booking_id: Optional[str] = None  # set once claimed, for traceability

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")
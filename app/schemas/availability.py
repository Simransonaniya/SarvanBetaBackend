"""
API contract for provider availability - real slot data only, per spec
section 12. Never fabricated; comes straight from AvailabilityRepository.
"""

from typing import List

from pydantic import BaseModel


class AvailabilitySlotOut(BaseModel):
    date: str
    time_slot: str
    is_booked: bool


class ProviderAvailabilityResponse(BaseModel):
    provider_id: str
    slots: List[AvailabilitySlotOut]
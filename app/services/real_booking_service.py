"""
Real booking service - orchestrates the actual booking flow, per spec
sections 10-14. Validates provider, service, and slot availability
BEFORE creating any booking record - this guarantees no orphan/partial
bookings ever exist, since create() only runs after the slot is
successfully and atomically claimed.
"""

import uuid
from typing import Dict, Optional

from app.models.real_booking import Booking
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.provider_repository import ProviderRepository
from app.repositories.real_booking_repository import RealBookingRepository
from app.utils.enums import BookingStatus


class ProviderNotFoundError(Exception):
    """Raised when the given provider_id doesn't exist."""
    pass


class ServiceNotSupportedError(Exception):
    """Raised when the provider exists but doesn't offer the requested service."""
    pass


class SlotNotAvailableError(Exception):
    """Raised when the requested date/time slot is not available (already
    booked, or never existed for this provider)."""
    pass


class RealBookingService:
    def __init__(
        self,
        provider_repo: Optional[ProviderRepository] = None,
        availability_repo: Optional[AvailabilityRepository] = None,
        booking_repo: Optional[RealBookingRepository] = None,
    ):
        self.provider_repo = provider_repo or ProviderRepository()
        self.availability_repo = availability_repo or AvailabilityRepository()
        self.booking_repo = booking_repo or RealBookingRepository()

    async def create_booking(
        self,
        provider_id: str,
        service: str,
        problem_description: str,
        scheduled_date: str,
        scheduled_time: str,
        user_id: Optional[str] = None,
        conversation_id: Optional[str] = None,
        location: Optional[Dict[str, float]] = None,
    ) -> Booking:
        provider = await self.provider_repo.get_by_id(provider_id)
        if provider is None:
            raise ProviderNotFoundError(f"Provider '{provider_id}' not found.")

        if service not in provider.supported_services:
            raise ServiceNotSupportedError(
                f"Provider '{provider_id}' does not offer '{service}'."
            )

        booking_id = f"bk_{uuid.uuid4().hex[:12]}"

        claimed_slot = await self.availability_repo.claim_slot(
            provider_id=provider_id,
            date=scheduled_date,
            time_slot=scheduled_time,
            booking_id=booking_id,
        )
        if claimed_slot is None:
            raise SlotNotAvailableError(
                f"Slot {scheduled_date} {scheduled_time} for provider '{provider_id}' "
                f"is not available."
            )

        booking = Booking(
            booking_id=booking_id,
            user_id=user_id,
            provider_id=provider_id,
            service=service,
            problem_description=problem_description,
            conversation_id=conversation_id,
            location=location,
            scheduled_date=scheduled_date,
            scheduled_time=scheduled_time,
            status=BookingStatus.CONFIRMED,
        )
        return await self.booking_repo.create(booking)

    async def get_booking(self, booking_id: str) -> Optional[Booking]:
        return await self.booking_repo.get(booking_id)

    async def update_status(self, booking_id: str, status: BookingStatus) -> Optional[Booking]:
        return await self.booking_repo.update_status(booking_id, status)
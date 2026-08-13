"""
Real booking routes (plural "bookings" - distinct from the existing
singular "booking" handoff routes, no path collision). This is the
actual marketplace booking flow: create with provider + date + time,
validated against real availability, with double-booking prevention.
"""

from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.schemas.real_booking import (
    BookingCreateRequest,
    BookingCreateResponse,
    RealBookingStatusResponse,
)
from app.services.real_booking_service import (
    RealBookingService,
    ProviderNotFoundError,
    ServiceNotSupportedError,
    SlotNotAvailableError,
)

router = APIRouter(prefix="/api/v1", tags=["Bookings"])


def get_real_booking_service() -> RealBookingService:
    return RealBookingService()


@router.post("/bookings", response_model=BookingCreateResponse, summary="Create a real booking")
async def create_booking(
    request: BookingCreateRequest,
    service: RealBookingService = Depends(get_real_booking_service),
    _current_user=Depends(get_current_user),
) -> BookingCreateResponse:
    """
    Creates a REAL booking: validates the provider exists and offers the
    requested service, then atomically claims the requested date/time
    slot. Only on success is a booking record created - if the slot was
    already taken, no booking is created and a 409 is returned.
    """
    try:
        booking = await service.create_booking(
            provider_id=request.provider_id,
            service=request.service,
            problem_description=request.problem_description,
            scheduled_date=request.scheduled_date,
            scheduled_time=request.scheduled_time,
            user_id=request.user_id,
            conversation_id=request.conversation_id,
            location=request.location.model_dump() if request.location else None,
        )
    except ProviderNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except ServiceNotSupportedError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except SlotNotAvailableError as e:
        raise HTTPException(status_code=409, detail=str(e))

    return BookingCreateResponse(
        booking_id=booking.booking_id,
        status=booking.status,
        provider_id=booking.provider_id,
        service=booking.service,
        scheduled_date=booking.scheduled_date,
        scheduled_time=booking.scheduled_time,
    )


@router.get(
    "/bookings/{booking_id}",
    response_model=RealBookingStatusResponse,
    summary="Get real booking status",
)
async def get_booking(
    booking_id: str,
    service: RealBookingService = Depends(get_real_booking_service),
    _current_user=Depends(get_current_user),
) -> RealBookingStatusResponse:
    booking = await service.get_booking(booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")

    return RealBookingStatusResponse(
        booking_id=booking.booking_id,
        user_id=booking.user_id,
        provider_id=booking.provider_id,
        service=booking.service,
        problem_description=booking.problem_description,
        scheduled_date=booking.scheduled_date,
        scheduled_time=booking.scheduled_time,
        status=booking.status,
        created_at=booking.created_at.isoformat(),
        updated_at=booking.updated_at.isoformat(),
    )
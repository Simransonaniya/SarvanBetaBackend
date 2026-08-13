from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user
from app.schemas.provider import NearbyProvidersResponse, ProviderOut
from app.schemas.availability import AvailabilitySlotOut, ProviderAvailabilityResponse
from app.services.provider_service import ProviderService
from app.repositories.availability_repository import AvailabilityRepository
from app.utils.validators import validate_lat_lng

router = APIRouter(prefix="/api/v1", tags=["Providers"])


def get_provider_service() -> ProviderService:
    return ProviderService()


def get_availability_repository() -> AvailabilityRepository:
    return AvailabilityRepository()


@router.get(
    "/providers/nearby",
    response_model=NearbyProvidersResponse,
    summary="Find nearby verified providers",
)
async def get_nearby_providers(
    latitude: float = Query(...),
    longitude: float = Query(...),
    service: str | None = Query(default=None, description="ServiceCategory value, e.g. AC_SERVICE"),
    radius_km: float = Query(default=15.0, ge=0.1, le=100.0),
    provider_service: ProviderService = Depends(get_provider_service),
    _current_user=Depends(get_current_user),
) -> NearbyProvidersResponse:
    """Real backend/platform provider data only - never fabricated by the AI."""
    validate_lat_lng(latitude, longitude)

    ranked = await provider_service.find_nearby(
        latitude=latitude, longitude=longitude, service=service, radius_km=radius_km
    )

    providers = [
        ProviderOut(
            provider_id=r.provider.provider_id,
            business_name=r.provider.business_name,
            role=r.provider.role,
            verified=r.provider.verified,
            rating=r.provider.rating,
            distance_km=r.distance_km,
            starting_price=r.provider.starting_price,
            availability=r.provider.availability,
            service_area=r.provider.service_area,
            completed_jobs=r.provider.completed_jobs,
            supported_services=r.provider.supported_services,
        )
        for r in ranked
    ]

    return NearbyProvidersResponse(count=len(providers), providers=providers)


@router.get(
    "/providers/{provider_id}/availability",
    response_model=ProviderAvailabilityResponse,
    summary="Get real availability slots for a provider",
)
async def get_provider_availability(
    provider_id: str,
    date: str | None = Query(default=None, description="YYYY-MM-DD, optional filter"),
    availability_repo: AvailabilityRepository = Depends(get_availability_repository),
    _current_user=Depends(get_current_user),
) -> ProviderAvailabilityResponse:
    """
    Real availability data only, per spec section 12 - never fabricated
    by the AI. Returns all slots (booked and unbooked) for the provider,
    optionally filtered to a single date; the frontend decides how to
    display taken vs. open slots.
    """
    slots = await availability_repo.list_for_provider(provider_id, date)

    return ProviderAvailabilityResponse(
        provider_id=provider_id,
        slots=[
            AvailabilitySlotOut(date=s.date, time_slot=s.time_slot, is_booked=s.is_booked)
            for s in slots
        ],
    )
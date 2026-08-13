from typing import List, Optional

from pydantic import BaseModel, Field


class NearbyProvidersQuery(BaseModel):
    latitude: float
    longitude: float
    service: Optional[str] = Field(default=None, description="ServiceCategory value, e.g. AC_SERVICE")
    radius_km: float = Field(default=15.0, ge=0.1, le=100.0)


class ProviderOut(BaseModel):
    provider_id: str
    business_name: str
    role: str
    verified: bool
    rating: float
    distance_km: Optional[float] = None
    starting_price: float
    availability: str
    service_area: str
    completed_jobs: int
    supported_services: List[str]


class NearbyProvidersResponse(BaseModel):
    count: int
    providers: List[ProviderOut]

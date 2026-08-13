from typing import Any, Dict, List

from pydantic import BaseModel


class ProviderRecord(BaseModel):
    provider_id: str
    business_name: str
    role: str
    verified: bool
    rating: float
    starting_price: float
    availability: str
    service_area: str
    completed_jobs: int
    supported_services: List[str]
    latitude: float
    longitude: float

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")

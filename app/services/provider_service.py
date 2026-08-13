"""
Provider discovery + ranking. Data always comes from ProviderRepository
(backend/platform data) - the LLM never sees or generates provider info.

RANKING LOGIC (explained per spec section 17):
We compute a weighted score per provider:

    score = (rating_weight * normalized_rating)
          + (distance_weight * normalized_closeness)
          + (verified_weight * verified_bonus)
          + (jobs_weight * normalized_completed_jobs)

- normalized_rating: rating / 5.0
- normalized_closeness: 1 - (distance_km / radius_km), clamped to [0, 1]
  so closer providers score higher.
- verified_bonus: 1.0 if verified else 0.0
- normalized_completed_jobs: min(completed_jobs / 1000, 1.0) - a simple
  cap so one provider with 10,000 jobs doesn't completely dominate.

Weights are tunable constants below. This is intentionally a simple,
transparent formula - not a black box - so a fresher (or a reviewer) can
predict the ranking by hand.
"""

from dataclasses import dataclass
from typing import List, Optional

from app.models.provider import ProviderRecord
from app.repositories.provider_repository import ProviderRepository
from app.utils.location import haversine_km

RATING_WEIGHT = 0.35
DISTANCE_WEIGHT = 0.35
VERIFIED_WEIGHT = 0.20
JOBS_WEIGHT = 0.10


@dataclass
class RankedProvider:
    provider: ProviderRecord
    distance_km: float
    score: float


class ProviderService:
    def __init__(self, repository: Optional[ProviderRepository] = None):
        self.repository = repository or ProviderRepository()

    async def find_nearby(
        self,
        latitude: float,
        longitude: float,
        service: Optional[str] = None,
        radius_km: float = 15.0,
    ) -> List[RankedProvider]:
        candidates = await self.repository.find_by_service(service)

        ranked: List[RankedProvider] = []
        for provider in candidates:
            distance = haversine_km(latitude, longitude, provider.latitude, provider.longitude)
            if distance > radius_km:
                continue

            normalized_rating = provider.rating / 5.0
            normalized_closeness = max(0.0, 1.0 - (distance / radius_km))
            verified_bonus = 1.0 if provider.verified else 0.0
            normalized_jobs = min(provider.completed_jobs / 1000.0, 1.0)

            score = (
                RATING_WEIGHT * normalized_rating
                + DISTANCE_WEIGHT * normalized_closeness
                + VERIFIED_WEIGHT * verified_bonus
                + JOBS_WEIGHT * normalized_jobs
            )

            ranked.append(RankedProvider(provider=provider, distance_km=round(distance, 2), score=score))

        ranked.sort(key=lambda r: r.score, reverse=True)
        return ranked

from typing import List, Optional

from app.db.database import get_collection
from app.models.provider import ProviderRecord

COLLECTION_NAME = "providers"


class ProviderRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def find_by_service(self, service: Optional[str] = None) -> List[ProviderRecord]:
        query = {}
        cursor = self._collection.find(query)
        docs = await cursor.to_list(length=None)
        providers = [ProviderRecord.model_validate(d) for d in docs]
        if service:
            providers = [p for p in providers if service in p.supported_services]
        return providers

    async def get_by_id(self, provider_id: str) -> Optional[ProviderRecord]:
        doc = await self._collection.find_one({"provider_id": provider_id})
        if doc is None:
            return None
        return ProviderRecord.model_validate(doc)
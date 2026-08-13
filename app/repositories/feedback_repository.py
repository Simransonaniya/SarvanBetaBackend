from app.db.database import get_collection
from app.models.feedback import FeedbackRecord

COLLECTION_NAME = "feedback"


class FeedbackRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def create(self, record: FeedbackRecord) -> FeedbackRecord:
        await self._collection.insert_one(record.to_document())
        return record

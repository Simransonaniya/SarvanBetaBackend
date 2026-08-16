"""
Repository pattern: services never touch the database directly. They call
these methods. This is what makes swapping MongoDB for something else (or
plugging in the in-memory mock) painless - only this file would change.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.db.database import get_collection
from app.models.conversation import ConversationRecord, MessageRecord

COLLECTION_NAME = "conversations"


class ConversationRepository:
    def __init__(self):
        self._collection = get_collection(COLLECTION_NAME)

    async def get(self, conversation_id: str) -> Optional[ConversationRecord]:
        doc = await self._collection.find_one({"conversation_id": conversation_id})
        if doc is None:
            return None
        return ConversationRecord.model_validate(doc)

    async def create(self, record: ConversationRecord) -> ConversationRecord:
        await self._collection.insert_one(record.to_document())
        return record

    async def append_message_and_update(
        self,
        conversation_id: str,
        user_text: str,
        assistant_text: str,
        intent: Optional[str],
        category: Optional[str],
        language: Optional[str],
        context: Dict[str, Any],
        user_id: Optional[str] = None,
        clarification_count: int = 0,
    ) -> ConversationRecord:
        record = await self.get(conversation_id)
        now = datetime.now(timezone.utc)

        if record is None:
            record = ConversationRecord(conversation_id=conversation_id, user_id=user_id)
            record.messages.append(MessageRecord(role="user", text=user_text))
            record.messages.append(MessageRecord(role="assistant", text=assistant_text))
            record.intent = intent
            record.category = category
            record.language = language
            record.context = context
            record.clarification_count = clarification_count
            record.created_at = now
            record.updated_at = now
            await self.create(record)
            return record

        record.messages.append(MessageRecord(role="user", text=user_text))
        record.messages.append(MessageRecord(role="assistant", text=assistant_text))
        record.user_id = record.user_id or user_id
        record.intent = intent or record.intent
        record.category = category or record.category
        record.language = language or record.language
        record.context = {**record.context, **context}
        record.clarification_count = clarification_count
        record.updated_at = now

        await self._collection.update_one(
            {"conversation_id": conversation_id},
            {"$set": record.to_document()},
        )
        return record

    async def list_by_user(self, user_id: str, limit: int = 10) -> List[ConversationRecord]:
        """
        Returns the user's most recent conversations, newest first.
        Sorting/limiting happens in Python (not a DB-level sort/limit)
        so this works identically against real MongoDB and the in-memory
        mock backend without needing extra cursor methods on either.
        """
        cursor = self._collection.find({"user_id": user_id})
        docs = await cursor.to_list(length=None)
        records = [ConversationRecord.model_validate(d) for d in docs]
        records.sort(key=lambda r: r.updated_at, reverse=True)
        return records[:limit]
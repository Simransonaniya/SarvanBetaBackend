"""
`models` = how data looks when stored in the database.
`schemas` (a different folder) = how data looks over the API.
They often overlap but are kept separate on purpose: the DB shape can
evolve independently of the public API contract.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.utils.enums import Language, ServiceCategory, TopLevelIntent


class MessageRecord(BaseModel):
    role: str  # "user" | "assistant"
    text: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ConversationRecord(BaseModel):
    conversation_id: str
    user_id: Optional[str] = None
    messages: List[MessageRecord] = Field(default_factory=list)
    intent: Optional[TopLevelIntent] = None
    category: Optional[ServiceCategory] = None
    language: Optional[Language] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    clarification_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def get_recent_messages(self, limit: int = 10) -> List[MessageRecord]:
        """Returns the most recent messages up to the limit for context/LLM sliding window."""
        if not self.messages:
            return []
        return self.messages[-limit:]

    def get_memory_slots(self) -> Dict[str, Any]:
        """Returns extracted conversational memory slots from context."""
        return self.context.get("memory_slots", {})

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")


from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.utils.enums import FeedbackRating


class FeedbackRecord(BaseModel):
    feedback_id: str
    conversation_id: str
    message_id: Optional[str] = None
    rating: FeedbackRating
    feedback_text: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")

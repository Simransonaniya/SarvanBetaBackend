from datetime import datetime, timezone
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.utils.enums import BookingStatus


class BookingRecord(BaseModel):
    booking_id: str
    conversation_id: str
    user_id: Optional[str] = None
    selected_service: str
    problem_description: str
    location: Optional[Dict[str, float]] = None
    preferred_time: Optional[str] = None
    status: BookingStatus = BookingStatus.PENDING
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def to_document(self) -> Dict[str, Any]:
        return self.model_dump(mode="json")
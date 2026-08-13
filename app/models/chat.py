"""
Internal representation of a single processed chat turn, distinct from
the API request/response schemas in app/schemas/chat.py. Useful later if
you want to store analytics (latency, intent, confidence) per turn
without bloating the conversation document itself.

Not wired into a repository yet - kept intentionally minimal. Extend this
when you actually need per-turn analytics persisted.
"""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

from app.utils.enums import ServiceCategory, TopLevelIntent


class ChatTurnRecord(BaseModel):
    conversation_id: str
    user_message: str
    detected_intent: TopLevelIntent
    detected_category: Optional[ServiceCategory] = None
    confidence: float
    latency_ms: Optional[int] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

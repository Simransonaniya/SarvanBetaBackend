from typing import Optional

from pydantic import BaseModel, Field

from app.utils.enums import FeedbackRating


class FeedbackRequest(BaseModel):
    conversation_id: str
    message_id: Optional[str] = None
    rating: FeedbackRating
    feedback_text: Optional[str] = Field(default=None, max_length=1000)


class FeedbackResponse(BaseModel):
    feedback_id: str
    status: str = "recorded"

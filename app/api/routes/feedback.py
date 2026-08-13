import uuid

from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.models.feedback import FeedbackRecord
from app.repositories.feedback_repository import FeedbackRepository
from app.schemas.feedback import FeedbackRequest, FeedbackResponse

router = APIRouter(prefix="/api/v1", tags=["Feedback"])


def get_feedback_repository() -> FeedbackRepository:
    return FeedbackRepository()


@router.post("/feedback", response_model=FeedbackResponse, summary="Submit feedback on an AI response")
async def submit_feedback(
    request: FeedbackRequest,
    repository: FeedbackRepository = Depends(get_feedback_repository),
    _current_user=Depends(get_current_user),
) -> FeedbackResponse:
    feedback_id = f"fb_{uuid.uuid4().hex[:12]}"
    record = FeedbackRecord(
        feedback_id=feedback_id,
        conversation_id=request.conversation_id,
        message_id=request.message_id,
        rating=request.rating,
        feedback_text=request.feedback_text,
    )
    await repository.create(record)
    return FeedbackResponse(feedback_id=feedback_id)

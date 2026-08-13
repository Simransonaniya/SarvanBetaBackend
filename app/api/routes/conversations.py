from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.chat import ConversationMessageOut, ConversationOut

router = APIRouter(prefix="/api/v1", tags=["Conversations"])


def get_conversation_repository() -> ConversationRepository:
    return ConversationRepository()


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationOut,
    summary="Get full conversation history",
)
async def get_conversation(
    conversation_id: str,
    repository: ConversationRepository = Depends(get_conversation_repository),
    _current_user=Depends(get_current_user),
) -> ConversationOut:
    record = await repository.get(conversation_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return ConversationOut(
        conversation_id=record.conversation_id,
        user_id=record.user_id,
        messages=[
            ConversationMessageOut(role=m.role, text=m.text, created_at=m.created_at.isoformat())
            for m in record.messages
        ],
        intent=record.intent,
        category=record.category,
        language=record.language.value if record.language else None,
        context=record.context,
        created_at=record.created_at.isoformat(),
        updated_at=record.updated_at.isoformat(),
    )

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query

from app.core.security import get_current_user
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.chat import (
    ConversationMessageOut,
    ConversationOut,
    ConversationSummaryOut,
    RecentConversationsResponse,
)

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


@router.get(
    "/conversations",
    response_model=RecentConversationsResponse,
    summary="List a user's recent conversations",
)
async def list_recent_conversations(
    user_id: str = Query(..., description="The user whose conversations to list"),
    limit: int = Query(default=10, ge=1, le=50),
    repository: ConversationRepository = Depends(get_conversation_repository),
    _current_user=Depends(get_current_user),
) -> RecentConversationsResponse:
    """
    Powers the app's home-screen "Recent AI conversations" section
    (spec section 3). Returns lightweight summaries, not full message
    history - use GET /conversations/{conversation_id} for the full
    transcript of a specific one.
    """
    records = await repository.list_by_user(user_id, limit=limit)

    summaries: List[ConversationSummaryOut] = []
    for record in records:
        last_message = record.messages[-1].text if record.messages else ""
        preview = last_message[:120] + ("..." if len(last_message) > 120 else "")
        summaries.append(
            ConversationSummaryOut(
                conversation_id=record.conversation_id,
                intent=record.intent,
                category=record.category,
                language=record.language.value if record.language else None,
                last_message_preview=preview,
                updated_at=record.updated_at.isoformat(),
            )
        )

    return RecentConversationsResponse(count=len(summaries), conversations=summaries)
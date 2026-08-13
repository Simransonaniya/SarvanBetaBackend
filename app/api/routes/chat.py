from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/api/v1", tags=["Chat"])


def get_chat_service() -> ChatService:
    return ChatService()


@router.post("/chat", response_model=ChatResponse, summary="Send a chat message")
async def chat(
    request: ChatRequest,
    chat_service: ChatService = Depends(get_chat_service),
    _current_user=Depends(get_current_user),
) -> ChatResponse:
    """
    Main AI assistance endpoint. Send a user message (Hindi/Hinglish/
    English) and get back a fully structured response - the frontend
    never needs to parse free text to know what to render.
    """
    return await chat_service.handle_chat(request)

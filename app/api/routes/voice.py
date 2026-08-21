"""
Voice endpoints.
/transcribe   - audio in, transcribed text out (standalone, tested alone).
/speak        - text in, synthesized audio out (standalone, tested alone).
/chat         - Step C: audio in -> transcribed -> real chat pipeline ->
                full ChatResponse JSON + audio_url pointing to the spoken reply.
/audio/{id}   - serves the cached spoken reply audio for a given audio_url.
"""

import uuid
from typing import Dict

from fastapi import APIRouter, UploadFile, File, HTTPException, Response

from app.ai.stt import get_stt_client, STTUnavailableError
from app.ai.tts import get_tts_client, TTSUnavailableError
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/voice", tags=["voice"])

# In-memory cache of generated audio replies, keyed by a random audio_id.
_audio_cache: Dict[str, bytes] = {}


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)):
    logger.info("=== /transcribe endpoint HIT === filename=%s content_type=%s", file.filename, file.content_type)
    audio_bytes = await file.read()
    logger.info("=== /transcribe read %d bytes ===", len(audio_bytes))
    stt_client = get_stt_client()

    try:
        text = await stt_client.transcribe(audio_bytes, content_type=file.content_type)
        logger.info("=== /transcribe SUCCESS: %s ===", text[:100])
    except STTUnavailableError as exc:
        logger.error("=== /transcribe FAILED: %s ===", exc)
        raise HTTPException(status_code=503, detail=f"Transcription unavailable: {exc}")

    return {"text": text}


@router.post("/speak")
async def speak_text(text: str):
    tts_client = get_tts_client()

    try:
        audio_bytes = await tts_client.synthesize(text)
    except TTSUnavailableError as exc:
        raise HTTPException(status_code=503, detail=f"Speech synthesis unavailable: {exc}")

    return Response(content=audio_bytes, media_type="audio/wav")


import re


def _clean_for_speech(text: str) -> str:
    """
    Cleans markdown formatting, emojis, bullets, and technical tokens
    before passing text to the TTS speech synthesis engine for smooth audio.
    """
    if not text:
        return ""
    cleaned = re.sub(r"[*_~`#]", "", text)
    cleaned = re.sub(r"^\s*[•\-\+]\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


@router.post("/chat", response_model=ChatResponse)
async def voice_chat(
    file: UploadFile = File(...),
    conversation_id: str | None = None,
    user_id: str | None = None,
):
    """
    Full voice-to-voice turn:
    1. Transcribe the uploaded audio.
    2. Run the transcript through the real ChatService pipeline.
    3. Synthesize speech for the reply message and cache it.
    4. Return the full ChatResponse JSON, with audio_url pointing to the
       spoken reply - fetch it via GET /api/v1/voice/audio/{audio_id}.
    """
    logger.info("=== /chat (voice) endpoint HIT === filename=%s content_type=%s", file.filename, file.content_type)
    audio_bytes_in = await file.read()
    logger.info("=== /chat (voice) read %d bytes ===", len(audio_bytes_in))
    stt_client = get_stt_client()

    try:
        transcript = await stt_client.transcribe(audio_bytes_in, content_type=file.content_type)
        logger.info("=== /chat (voice) transcript: %s ===", transcript[:100])
    except STTUnavailableError as exc:
        logger.error("=== /chat (voice) STT FAILED: %s ===", exc)
        raise HTTPException(status_code=503, detail=f"Transcription unavailable: {exc}")

    chat_request = ChatRequest(
        conversation_id=conversation_id,
        user_id=user_id,
        message=transcript,
    )
    chat_service = ChatService()
    chat_response = await chat_service.handle_chat(chat_request)

    tts_client = get_tts_client()
    try:
        speech_text = _clean_for_speech(chat_response.message)
        audio_bytes_out = await tts_client.synthesize(speech_text)
    except TTSUnavailableError as exc:
        logger.warning("=== /chat (voice) TTS failed, continuing text-only: %s ===", exc)
        audio_bytes_out = b""

    audio_url = None
    if audio_bytes_out:
        audio_id = uuid.uuid4().hex[:16]
        _audio_cache[audio_id] = audio_bytes_out
        audio_url = f"/api/v1/voice/audio/{audio_id}"

    response_dict = chat_response.model_dump()
    response_dict["audio_url"] = audio_url
    response_dict["transcript"] = transcript
    return response_dict


@router.get("/audio/{audio_id}")
async def get_audio(audio_id: str):
    audio_bytes = _audio_cache.get(audio_id)
    if audio_bytes is None:
        raise HTTPException(status_code=404, detail="Audio not found or expired")
    return Response(content=audio_bytes, media_type="audio/wav")
"""
Speech-to-text client abstraction, same pattern as app/ai/llm.py.

Uses huggingface_hub's official AsyncInferenceClient instead of raw HTTP
calls. This matters specifically for audio tasks: which provider actually
serves a given model changes over time, and the official client picks a
working provider automatically (provider="auto") instead of us hardcoding
one that may no longer serve that model.
"""

from typing import Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class STTClient:
    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        raise NotImplementedError


class MockSTTClient(STTClient):
    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        return "[MOCK TRANSCRIPTION - set STT_PROVIDER=huggingface in .env for real transcription]"


class HuggingFaceWhisperClient(STTClient):
    def __init__(self):
        settings = get_settings()
        self.model = getattr(settings, "STT_MODEL", "openai/whisper-large-v3")
        self.token = settings.HF_TOKEN

    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        from huggingface_hub import AsyncInferenceClient

        client = AsyncInferenceClient(token=self.token, provider="auto")

        try:
            result = await client.automatic_speech_recognition(audio_bytes, model=self.model)
        except Exception as exc:  # noqa: BLE001
            logger.error("Hugging Face STT call failed: %s", exc)
            raise STTUnavailableError(str(exc)) from exc

        text = getattr(result, "text", None) or (result.get("text") if isinstance(result, dict) else None)
        if not text:
            logger.warning("Unexpected Hugging Face STT response shape: %s", result)
            raise STTUnavailableError("Unexpected response shape from Hugging Face STT API")

        return text.strip()


class STTUnavailableError(Exception):
    pass


_stt_client_instance: Optional[STTClient] = None


def get_stt_client() -> STTClient:
    global _stt_client_instance
    if _stt_client_instance is not None:
        return _stt_client_instance

    settings = get_settings()
    provider = getattr(settings, "STT_PROVIDER", "mock")
    if provider == "huggingface" and settings.HF_TOKEN.strip():
        _stt_client_instance = HuggingFaceWhisperClient()
    else:
        _stt_client_instance = MockSTTClient()
    return _stt_client_instance
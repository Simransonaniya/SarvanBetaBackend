"""
Text-to-speech client abstraction, same pattern as app/ai/stt.py.

Uses huggingface_hub's official AsyncInferenceClient with provider="auto"
so it picks whichever provider currently serves the chosen model (fal, in
the case of hexgrad/Kokoro-82M) instead of us hardcoding one that may
change.
"""

from typing import Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class TTSClient:
    async def synthesize(self, text: str) -> bytes:
        raise NotImplementedError


class MockTTSClient(TTSClient):
    async def synthesize(self, text: str) -> bytes:
        return b""  # no audio in mock mode - lets the pipeline run without a real model


class HuggingFaceTTSClient(TTSClient):
    def __init__(self):
        settings = get_settings()
        self.model = settings.TTS_MODEL
        self.token = settings.HF_TOKEN

    async def synthesize(self, text: str) -> bytes:
        from huggingface_hub import AsyncInferenceClient

        client = AsyncInferenceClient(token=self.token, provider="auto")

        try:
            audio_bytes = await client.text_to_speech(text, model=self.model)
        except Exception as exc:  # noqa: BLE001
            logger.error("Hugging Face TTS call failed: %s", exc)
            raise TTSUnavailableError(str(exc)) from exc

        return audio_bytes


class TTSUnavailableError(Exception):
    pass


_tts_client_instance: Optional[TTSClient] = None


def get_tts_client() -> TTSClient:
    global _tts_client_instance
    if _tts_client_instance is not None:
        return _tts_client_instance

    settings = get_settings()
    if settings.TTS_PROVIDER == "huggingface" and settings.HF_TOKEN.strip():
        _tts_client_instance = HuggingFaceTTSClient()
    else:
        _tts_client_instance = MockTTSClient()
    return _tts_client_instance
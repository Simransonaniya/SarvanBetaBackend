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
        self.timeout = 30

    async def synthesize(self, text: str) -> bytes:
        import httpx

        url = f"https://router.huggingface.co/hf-inference/models/{self.model}"
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
            "Accept": "audio/wav",
        }

        for attempt in range(3):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.post(url, headers=headers, json={"inputs": text})

                if response.status_code == 503:
                    logger.warning("HF TTS 503 (cold start), attempt %s/3", attempt + 1)
                    if attempt < 2:
                        import asyncio
                        await asyncio.sleep(5)
                        continue
                    raise TTSUnavailableError("TTS model still starting up – try again in a moment.")

                if response.status_code >= 400:
                    logger.error("HF TTS returned %s: %s", response.status_code, response.text)
                    raise TTSUnavailableError(f"TTS API error {response.status_code}")

                return response.content

            except TTSUnavailableError:
                raise
            except Exception as exc:
                logger.error("HF TTS call failed (attempt %s): %s", attempt + 1, exc)
                if attempt < 2:
                    import asyncio
                    await asyncio.sleep(5)
                    continue
                raise TTSUnavailableError(str(exc)) from exc

        raise TTSUnavailableError("TTS failed after all retries")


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
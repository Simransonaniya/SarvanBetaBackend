"""
Speech-to-text client abstraction, same pattern as app/ai/llm.py.

Uses huggingface_hub's official AsyncInferenceClient with provider="auto"
instead of a hardcoded REST URL. This matters specifically for audio
tasks: not every model is served by every provider (e.g. "hf-inference"
may not serve a given Whisper checkpoint at all, which produces a
permanent 503 that looks identical to a cold start but never resolves
no matter how many times you retry). Letting the client pick the
provider avoids hitting a route that simply doesn't serve the model.

FORMAT CONVERSION: Hugging Face's Whisper endpoint decodes audio with
`soundfile`, which doesn't reliably support the M4A/AAC format phones
record in - this produces a 400 "Soundfile is either not in the correct
format or is malformed" error. We convert to WAV first using pydub before
uploading, pointing pydub directly at ffmpeg's known location since
Windows PATH has proven unreliable in this environment.

RETRY BEHAVIOR: a 503 can still happen on a genuine cold start even with
the correct provider - the first request after a gap often fails this
way, and a short retry resolves it. We retry up to 2 times with an 8s
wait before giving up - kept deliberately short so the total backend
wait (~24s max) stays under the client's request timeout, otherwise the
client times out and never even sees the eventual real result.
"""

import asyncio
import os
from io import BytesIO
from typing import Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_MAX_RETRIES = 2
_RETRY_DELAY_SECONDS = 8

# Add ffmpeg's folder directly to THIS Python process's PATH, since
# Windows system PATH changes haven't been picking up reliably here.
_FFMPEG_BIN_DIR = (
    r"C:\Users\ASUS\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-essentials_build\bin"
)
os.environ["PATH"] = _FFMPEG_BIN_DIR + os.pathsep + os.environ.get("PATH", "")

from pydub import AudioSegment


class STTClient:
    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        raise NotImplementedError


class STTUnavailableError(Exception):
    pass


class MockSTTClient(STTClient):
    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        return "[MOCK TRANSCRIPTION - set STT_PROVIDER=huggingface in .env for real transcription]"


class HuggingFaceWhisperClient(STTClient):
    def __init__(self):
        settings = get_settings()
        self.model = getattr(settings, "STT_MODEL", "openai/whisper-large-v3")
        self.token = settings.HF_TOKEN

    def _convert_to_wav(self, audio_bytes: bytes) -> bytes:
        try:
            audio = AudioSegment.from_file(BytesIO(audio_bytes), format="m4a")
            wav_buffer = BytesIO()
            audio.export(wav_buffer, format="wav")
            return wav_buffer.getvalue()
        except Exception as exc:
            logger.error("Audio conversion to WAV failed: %s", exc)
            raise STTUnavailableError(f"Could not process audio format: {exc}") from exc

    async def transcribe(self, audio_bytes: bytes, content_type: str) -> str:
        from huggingface_hub import AsyncInferenceClient
        from huggingface_hub.errors import HfHubHTTPError

        audio_bytes = self._convert_to_wav(audio_bytes)

        client = AsyncInferenceClient(token=self.token, provider="auto")

        last_error: Optional[Exception] = None

        for attempt in range(_MAX_RETRIES + 1):
            try:
                result = await client.automatic_speech_recognition(audio_bytes, model=self.model)

                text = getattr(result, "text", None) or (
                    result.get("text") if isinstance(result, dict) else None
                )
                if not text:
                    logger.warning("Unexpected Hugging Face STT response shape: %s", result)
                    raise STTUnavailableError("Unexpected response shape from Hugging Face STT API")

                return text.strip()

            except STTUnavailableError:
                raise
            except HfHubHTTPError as exc:
                status = getattr(exc.response, "status_code", None)
                body = getattr(exc.response, "text", str(exc))

                if status == 503:
                    logger.warning(
                        "Hugging Face STT returned 503 (model likely cold-starting), "
                        "attempt %s/%s: %s",
                        attempt + 1, _MAX_RETRIES + 1, body,
                    )
                    if attempt < _MAX_RETRIES:
                        await asyncio.sleep(_RETRY_DELAY_SECONDS)
                        continue
                    raise STTUnavailableError(
                        "Model is still starting up after retries - please try again in a moment."
                    ) from exc

                # Non-503 HTTP errors (401, 402, 404, etc.) won't be fixed by
                # retrying, so fail immediately with the real reason logged.
                logger.error("Hugging Face STT call failed (status %s): %s", status, body)
                raise STTUnavailableError(f"HF STT error {status}: {body}") from exc

            except Exception as exc:  # noqa: BLE001
                last_error = exc
                logger.error("Hugging Face STT call failed (attempt %s): %s", attempt + 1, exc)
                if attempt < _MAX_RETRIES:
                    await asyncio.sleep(_RETRY_DELAY_SECONDS)
                    continue
                raise STTUnavailableError(str(exc)) from exc

        raise STTUnavailableError(str(last_error) if last_error else "Unknown STT failure")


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
"""
Central configuration for the SarvanBeta backend.

Everything that can change between your laptop, a teammate's laptop, and
production (Render) lives here and is read from environment variables /
the .env file. Nothing here is hard-coded.

How it works:
- pydantic-settings reads variables from the OS environment first, and
  falls back to whatever is in `.env` in the project root.
- `get_settings()` is cached (see functools.lru_cache) so the .env file is
  only parsed once per process, not on every request.

IMPORTANT: extra="ignore" below means any .env variable NOT explicitly
declared as a field on this class is silently dropped - it will never be
read anywhere in the app, and no error will tell you it's missing. If you
add a new .env variable, you MUST add a matching field here too.
"""

from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- App identity ---
    APP_NAME: str = "SarvanBeta"
    ENVIRONMENT: str = "development"  # development | staging | production
    LOG_LEVEL: str = "INFO"

    # --- Server ---
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    RELOAD: bool = True

    # --- CORS ---
    # Comma-separated list of allowed origins, e.g.
    # "http://localhost:3000,https://app.sarvanbeta.com"
    CORS_ORIGINS: str = "*"

    # --- LLM ---
    LLM_PROVIDER: str = "huggingface"  # huggingface | mock
    HF_TOKEN: str = ""
    PRIMARY_MODEL: str = "Qwen/Qwen2.5-7B-Instruct"
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    LLM_TIMEOUT_SECONDS: int = 4

    # --- Speech-to-text (voice input) ---
    STT_PROVIDER: str = "huggingface"  # huggingface | mock
    STT_MODEL: str = "openai/whisper-small"   # whisper-small: reliable on HF free tier
    STT_TIMEOUT_SECONDS: int = 60  # audio upload + Whisper inference, with cold-start buffer

    # --- Text-to-speech (voice output) ---
    TTS_PROVIDER: str = "huggingface"  # huggingface | mock
    TTS_MODEL: str = "facebook/mms-tts-eng"

    # --- Database ---
    # Leave MONGODB_URI empty during early development: repositories will
    # automatically use an in-memory store instead (see app/db/database.py).
    MONGODB_URI: str = ""
    DATABASE_NAME: str = "sarvanbeta"

    # --- RAG ---
    RAG_ENABLED: bool = True
    KNOWLEDGE_BASE_DIR: str = "data/knowledge"

    # --- Security ---
    MAX_MESSAGE_LENGTH: int = 2000
    REQUEST_TIMEOUT_SECONDS: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        if self.CORS_ORIGINS.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_mongo_configured(self) -> bool:
        return bool(self.MONGODB_URI.strip())

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance. Import and call this everywhere
    instead of instantiating Settings() directly, so we don't re-parse
    the .env file repeatedly."""
    return Settings()
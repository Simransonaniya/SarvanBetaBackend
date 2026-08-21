"""
LLM client abstraction.

Two providers, chosen via LLM_PROVIDER in .env:

  - "huggingface": calls the Hugging Face Inference API using PRIMARY_MODEL
    and HF_TOKEN. This is a real network call - needs a valid token and
    internet access.
  - "mock": returns a deterministic, clearly-labeled canned response.
    Used automatically if LLM_PROVIDER=mock, OR if LLM_PROVIDER=huggingface
    but HF_TOKEN is empty (so the whole pipeline still runs end-to-end
    before you've obtained real credentials).

Every other part of the codebase calls `get_llm_client().generate(...)`
and never needs to know which provider is actually active.
"""

import asyncio
from typing import Optional

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        return await self.generate_chat(messages)

    async def generate_chat(self, messages: list[dict[str, str]]) -> str:
        raise NotImplementedError


class MockLLMClient(LLMClient):
    """Deterministic, clearly-labeled mock. Never fabricates provider
    data, pricing, or medical claims - it just echoes back a template so
    you can verify the pipeline end-to-end without a real model."""

    async def generate_chat(self, messages: list[dict[str, str]]) -> str:
        await asyncio.sleep(0)  # keep this genuinely async
        return (
            "[MOCK LLM RESPONSE - set LLM_PROVIDER=huggingface and HF_TOKEN "
            "in .env to get real answers] "
            "I understand your message. Based on what you've told me, here is "
            "some general guidance. If this doesn't resolve it, I can help you "
            "find a verified professional nearby."
        )


class HuggingFaceLLMClient(LLMClient):
    def __init__(self):
        settings = get_settings()
        self.model = settings.PRIMARY_MODEL
        self.token = settings.HF_TOKEN
        self.timeout = settings.LLM_TIMEOUT_SECONDS

    async def generate_chat(self, messages: list[dict[str, str]]) -> str:
        import httpx

        url = "https://router.huggingface.co/v1/chat/completions"
        headers = {"Authorization": f"Bearer {self.token}"}

        # Fallback candidate models tried in order until one succeeds.
        # All of these run on HF serverless (free tier) via the /v1 router.
        candidates = [
            self.model,
            "mistralai/Mistral-7B-Instruct-v0.3:together",
            "meta-llama/Llama-3.2-3B-Instruct:featherless-ai",
            "HuggingFaceH4/zephyr-7b-beta:together",
        ]
        seen = set()
        model_list = [m for m in candidates if not (m in seen or seen.add(m))]

        last_error = None
        call_timeout = min(self.timeout, 5)
        for model_name in model_list:
            payload = {
                "model": model_name,
                "messages": messages,
                "max_tokens": 400,
                "temperature": 0.3,
            }

            try:
                async with httpx.AsyncClient(timeout=call_timeout) as client:
                    response = await client.post(url, headers=headers, json=payload)
                    if response.status_code >= 400:
                        logger.warning(
                            "Hugging Face model %s returned %s: %s",
                            model_name, response.status_code, response.text,
                        )
                        last_error = response.text
                        continue
                    response.raise_for_status()
                    data = response.json()

                content = data["choices"][0]["message"]["content"].strip()
                if content:
                    return content
            except Exception as exc:  # noqa: BLE001
                logger.warning("Hugging Face call for model %s failed: %s", model_name, exc)
                last_error = exc
                break

        raise LLMUnavailableError(str(last_error) if last_error else "HF call failed")



class LLMUnavailableError(Exception):
    pass


_client_instance: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    global _client_instance
    if _client_instance is not None:
        return _client_instance

    settings = get_settings()
    if settings.LLM_PROVIDER == "huggingface" and settings.HF_TOKEN.strip():
        _client_instance = HuggingFaceLLMClient()
    else:
        if settings.LLM_PROVIDER == "huggingface":
            logger.warning("LLM_PROVIDER=huggingface but HF_TOKEN is empty - using MockLLMClient")
        _client_instance = MockLLMClient()
    return _client_instance
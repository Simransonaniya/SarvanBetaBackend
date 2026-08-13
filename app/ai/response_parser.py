"""
Cleans up raw LLM text before it goes into the structured API response.
We deliberately do NOT ask the LLM to output JSON for the whole
response (structure like intent/category/providers is decided by our own
deterministic services, not the LLM) - this file just trims/sanitizes the
natural-language `message` field.
"""

_MAX_MESSAGE_CHARS = 1500


def clean_llm_text(raw_text: str) -> str:
    text = raw_text.strip()
    # Strip common LLM instruction leakage artifacts.
    for marker in ("Respond directly to the user now:", "Assistant:", "AI:"):
        if text.startswith(marker):
            text = text[len(marker):].strip()
    if len(text) > _MAX_MESSAGE_CHARS:
        text = text[:_MAX_MESSAGE_CHARS].rsplit(" ", 1)[0] + "..."
    return text

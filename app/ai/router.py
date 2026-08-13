"""
Decides, per message, which strategy to use:
  - "deterministic": no LLM/RAG call at all (e.g. simple greetings) -
    fastest and cheapest.
  - "rag": retrieve knowledge base content first, then generate.
  - "llm_only": generate directly, no retrieval needed.

This keeps the expensive stuff (RAG, LLM calls) off the hot path for
trivial messages, per spec section 25 (Performance).
"""

from app.utils.enums import TopLevelIntent

_GREETING_WORDS = {
    "hi", "hello", "hey", "namaste", "namaskar", "hii", "helo",
}

# Intents where checking the knowledge base first genuinely helps quality.
_RAG_INTENTS = {
    TopLevelIntent.HOME_REPAIR,
    TopLevelIntent.HEALTHCARE,
    TopLevelIntent.AGRICULTURE,
    TopLevelIntent.POOJA,
    TopLevelIntent.SKINCARE_BEAUTY,
}


def is_simple_greeting(message: str) -> bool:
    normalized = message.strip().lower().strip("!.? ")
    return normalized in _GREETING_WORDS


def choose_strategy(intent: TopLevelIntent, message: str) -> str:
    if is_simple_greeting(message):
        return "deterministic"
    if intent in _RAG_INTENTS:
        return "rag"
    return "llm_only"

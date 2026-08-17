"""
Context understanding - pipeline step 4 per the spec (section 8, section
21). This step is documented in chat_service.py's own docstring but was
never actually implemented - intent detection jumped straight to
clarification. This fills that gap.

Only activates when the base classification is ambiguous (no category,
or low confidence) - a confident classification from intent_service is
never second-guessed just because context is present.
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional

from app.utils.enums import ServiceCategory, TopLevelIntent

_STATUS_CHECK_KEYWORDS = [
    "status", "kya status", "ho gaya", "hua kya", "kab aayega",
    "kab tak", "confirm hua", "book hua kya", "kya hua mera", "update do",
]

# For each category, the literal words that would answer that category's
# pending clarifying question (see clarification_service._CATEGORY_QUESTIONS).
# Used by Rule 0 below to recognize "window" as ANSWERING the AC split/window
# question, rather than reading it as an unrelated new topic.
_PENDING_ANSWER_KEYWORDS: Dict[ServiceCategory, set] = {
    ServiceCategory.AC_SERVICE: {"split", "window"},
}


@dataclass
class ContextAdjustment:
    intent: TopLevelIntent
    category: Optional[ServiceCategory]
    confidence: float
    note: Optional[str] = None  # for debug logging only, never shown to the user


def apply_context(
    intent: TopLevelIntent,
    category: Optional[ServiceCategory],
    confidence: float,
    user_message: str,
    context: Dict[str, Any],
) -> ContextAdjustment:
    """
    Adjusts intent/category using context the user's app state already
    provides, so the AI doesn't ask them to repeat information it should
    already know. Rules, checked in order:

    0. This message directly answers a pending category question (e.g.
       "window" answering "split ya window?") -> resolve as that category
       immediately, high confidence. Checked FIRST so a bare answer word
       never gets misread as an unrelated new topic by the LLM/RAG path.
    1. Active booking + status-like phrasing -> BOOKING_STATUS
    2. On a service-detail screen with an ambiguous/low-confidence
       classification -> trust the screen's selected_service
    3. Short follow-up reply with no clear intent of its own, but a
       previous_intent exists from the last turn -> carry it forward
       (spec section 20's example: AC type follow-up)
    """
    booking_id = context.get("booking_id")
    selected_service = context.get("selected_service")
    screen = context.get("screen")
    previous_intent = context.get("previous_intent")
    previous_category = context.get("previous_category")

    resolved_category = _resolve_pending_category_answer(user_message, previous_category)
    if resolved_category is not None:
        resolved_intent = _safe_intent(previous_intent) if previous_intent else None
        return ContextAdjustment(
            intent=resolved_intent or TopLevelIntent.HOME_REPAIR,
            category=resolved_category,
            confidence=0.9,
            note=(
                f"context: resolved pending answer '{user_message}' for "
                f"category={resolved_category.value}"
            ),
        )

    if booking_id and _looks_like_status_check(user_message):
        return ContextAdjustment(
            intent=TopLevelIntent.BOOKING_STATUS,
            category=category,
            confidence=max(confidence, 0.9),
            note="context: active booking_id + status-like phrasing -> BOOKING_STATUS",
        )

    if selected_service and (category is None or confidence < 0.5):
        service_category = _safe_category(selected_service) or category
        if service_category is not None:
            service_intent = (
                intent
                if intent not in (TopLevelIntent.UNKNOWN, TopLevelIntent.GENERAL_QUERY)
                else TopLevelIntent.HOME_REPAIR
            )
            return ContextAdjustment(
                intent=service_intent,
                category=service_category,
                confidence=max(confidence, 0.6),
                note=(
                    f"context: screen={screen} selected_service={selected_service} "
                    f"overrode low-confidence classification"
                ),
            )
    if (
        previous_intent
        and _looks_like_short_followup(user_message)
        and category is None
        and intent in (TopLevelIntent.GENERAL_QUERY, TopLevelIntent.UNKNOWN)
    ):
        carried_intent = _safe_intent(previous_intent) or intent
        return ContextAdjustment(
            intent=carried_intent,
            category=category,
            confidence=confidence,
            note=f"context: short follow-up, carried previous_intent={previous_intent}",
        )

    return ContextAdjustment(intent=intent, category=category, confidence=confidence, note=None)


def _resolve_pending_category_answer(
    user_message: str, previous_category: Optional[str]
) -> Optional[ServiceCategory]:
    """
    If the previous turn's category has known expected answer-words (e.g.
    AC_SERVICE expects "split" or "window"), and this message IS one of
    those words, resolve it - rather than letting a bare one-word reply
    get misclassified as a brand-new, unrelated topic.
    """
    if not previous_category:
        return None
    category = _safe_category(previous_category)
    if category is None:
        return None

    answer_words = _PENDING_ANSWER_KEYWORDS.get(category)
    if not answer_words:
        return None

    lowered = user_message.strip().lower()
    if lowered in answer_words:
        return category
    return None


def _looks_like_status_check(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _STATUS_CHECK_KEYWORDS)


def _looks_like_short_followup(message: str) -> bool:
    return len(message.strip().split()) <= 3


def _safe_category(value: str) -> Optional[ServiceCategory]:
    try:
        return ServiceCategory(value)
    except ValueError:
        return None


def _safe_intent(value: str) -> Optional[TopLevelIntent]:
    try:
        return TopLevelIntent(value)
    except ValueError:
        return None
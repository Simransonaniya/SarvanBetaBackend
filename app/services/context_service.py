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
    already know. Three rules, checked in order:

    1. Active booking + status-like phrasing -> BOOKING_STATUS
       ("kya status hai" shouldn't need re-classification from scratch)
    2. On a service-detail screen with an ambiguous/low-confidence
       classification -> trust the screen's selected_service
    3. Short follow-up reply (e.g. "Split") with no clear intent of its
       own, but a previous_intent exists from the last turn -> carry it
       forward (spec section 20's exact example: AC type follow-up)
    """
    booking_id = context.get("booking_id")
    selected_service = context.get("selected_service")
    screen = context.get("screen")
    previous_intent = context.get("previous_intent")

    if booking_id and _looks_like_status_check(user_message):
        return ContextAdjustment(
            intent=TopLevelIntent.BOOKING_STATUS,
            category=category,
            confidence=max(confidence, 0.9),
            note="context: active booking_id + status-like phrasing -> BOOKING_STATUS",
        )

    if selected_service and (category is None or confidence < 0.5):
        resolved_category = _safe_category(selected_service) or category
        if resolved_category is not None:
            resolved_intent = (
                intent
                if intent not in (TopLevelIntent.UNKNOWN, TopLevelIntent.GENERAL_QUERY)
                else TopLevelIntent.HOME_REPAIR
            )
            return ContextAdjustment(
                intent=resolved_intent,
                category=resolved_category,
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
        and confidence < 0.4
    ):
        carried_intent = _safe_intent(previous_intent) or intent
        return ContextAdjustment(
            intent=carried_intent,
            category=category,
            confidence=confidence,
            note=f"context: short follow-up, carried previous_intent={previous_intent}",
        )

    return ContextAdjustment(intent=intent, category=category, confidence=confidence, note=None)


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
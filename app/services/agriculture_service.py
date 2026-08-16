"""
Agriculture specialized handling, per spec section 12.

Never claims a definitive crop disease diagnosis from text or a single
image - always frames things as "possible causes" and routes to an
agriculture expert for anything complex. Also never recommends specific
fertilizer types/quantities without real soil data, since incorrect
amounts can genuinely harm a farmer's yield - similar caution to how
healthcare_service avoids specific dosages.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

POSSIBLE_LEAF_SPOT_CAUSES = [
    "Fungal infection",
    "Bacterial infection",
    "Nutrient deficiency",
    "Pest damage",
    "Environmental/weather stress",
]

POSSIBLE_PEST_CAUSES = [
    "Common crop pests (aphids, borers, mites)",
    "Improper spacing/ventilation",
    "Nearby infected plants",
]

CLARIFYING_FIELDS = ["crop name", "growth stage", "when symptoms were first noticed", "recent weather"]

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "leaf_spot": [
        "leaf spot", "patto pe daag", "patti pe daag", "spots on leaves",
        "daag aa rahe", "patto par daag",
    ],
    "pest": ["keeda", "pest", "keede lag", "keede", "insect"],
    "irrigation": ["irrigation", "sinchai", "paani kitna", "watering"],
    "soil_testing": ["soil test", "mitti test", "mitti ki jaanch", "soil testing"],
    "fertilizer": ["fertilizer", "khaad", "urvarak"],
}


@dataclass
class AgricultureGuidance:
    message: str
    possible_causes: List[str] = field(default_factory=list)
    recommend_expert: bool = True
    needs_crop_info: bool = False


def _detect_topic(message: str) -> Optional[str]:
    lowered = message.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return topic
    return None


def get_agriculture_guidance(user_message: str) -> AgricultureGuidance:
    """
    Main entry point - detects the topic from the user's message (leaf
    spot, pest, irrigation, soil testing, fertilizer) and returns
    appropriately cautious guidance. Falls back to asking for crop/
    growth-stage/location when the topic isn't recognized, per spec
    section 12's "ask location, crop and growth stage when relevant."
    """
    topic = _detect_topic(user_message)

    if topic == "leaf_spot":
        return AgricultureGuidance(
            message=(
                "Leaf spots can have several possible causes, and I can't give a "
                "definitive diagnosis from text alone. Knowing your crop, its growth "
                "stage, and when you first noticed this would help narrow it down. "
                "If you share a clear photo, I can list informational possibilities, "
                "but that still isn't a confirmed diagnosis - for anything serious, "
                "an agriculture expert or soil/plant testing service is the safest "
                "next step."
            ),
            possible_causes=POSSIBLE_LEAF_SPOT_CAUSES,
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "pest":
        return AgricultureGuidance(
            message=(
                "Pest issues vary a lot by crop and region, so I can only give "
                "general possibilities without seeing the plant. An agriculture "
                "expert can confirm the exact pest and recommend a safe treatment."
            ),
            possible_causes=POSSIBLE_PEST_CAUSES,
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "irrigation":
        return AgricultureGuidance(
            message=(
                "Irrigation needs depend heavily on your crop, soil type, and local "
                "weather - there's no single right answer I can give generically. "
                "For a plan specific to your field, a soil testing service or "
                "agriculture expert can give tailored guidance."
            ),
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "soil_testing":
        return AgricultureGuidance(
            message=(
                "Soil testing checks nutrient levels, pH, and composition, which "
                "helps decide the right fertilizer and crop plan. I can connect you "
                "with a soil testing service near you."
            ),
            recommend_expert=True,
        )

    if topic == "fertilizer":
        return AgricultureGuidance(
            message=(
                "I can't recommend specific fertilizer types or exact quantities "
                "without knowing your soil and crop details - using the wrong amount "
                "can genuinely harm your yield. A soil test or agriculture expert can "
                "give you a precise, safe recommendation."
            ),
            recommend_expert=True,
            needs_crop_info=True,
        )

    return AgricultureGuidance(
        message=(
            "Aap apni crop, uska growth stage, aur location bata sakte hain? Isse "
            "main better guidance de sakta hoon - ya main aapko seedha ek "
            "agriculture expert se connect kar sakta hoon."
        ),
        recommend_expert=True,
        needs_crop_info=True,
    )


def get_leaf_spot_guidance() -> AgricultureGuidance:
    """Kept for backward compatibility with any existing direct callers."""
    return AgricultureGuidance(
        message=(
            "Leaf spots can have several possible causes, and I can't give a "
            "definitive diagnosis from text alone. If you share a clear photo, "
            "I can list informational possibilities, but that still isn't a "
            "confirmed diagnosis - for anything serious, an agriculture expert "
            "or soil/plant testing service is the safest next step."
        ),
        possible_causes=POSSIBLE_LEAF_SPOT_CAUSES,
        recommend_expert=True,
    )
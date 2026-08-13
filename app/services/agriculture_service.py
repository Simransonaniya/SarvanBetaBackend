"""
Agriculture specialized handling, per spec section 12.

Never claims a definitive crop disease diagnosis from text or a single
image - always frames things as "possible causes" and routes to an
agriculture expert for anything complex.
"""

from dataclasses import dataclass
from typing import List

POSSIBLE_LEAF_SPOT_CAUSES = [
    "Fungal infection",
    "Bacterial infection",
    "Nutrient deficiency",
    "Pest damage",
    "Environmental/weather stress",
]

CLARIFYING_FIELDS = ["crop name", "growth stage", "when symptoms were first noticed", "recent weather"]


@dataclass
class AgricultureGuidance:
    message: str
    possible_causes: List[str]
    recommend_expert: bool = True


def get_leaf_spot_guidance() -> AgricultureGuidance:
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

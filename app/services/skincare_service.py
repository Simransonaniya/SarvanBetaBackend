"""
Skincare/beauty specialized handling, per spec section 14.

Provides general, low-risk guidance only - never diagnoses a skin
condition, never suggests unsafe DIY mixtures, and always recommends a
dermatologist for anything that sounds severe or persistent. Routes to
the real SALON service category for actual booking (facial, cleanup,
etc.) - never invents specific products, brands, or prices.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

_SEVERE_SIGNAL_KEYWORDS = [
    "infection", "pus", "swelling", "soojan", "bahut jyada dard",
    "rapidly", "tezi se badh raha", "bleeding", "khoon aa raha",
    "fever ke saath", "allergic reaction",
]

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "dryness": ["dryness", "sukhi skin", "skin dry", "khichaav", "rukhi skin"],
    "acne": ["pimple", "acne", "daane", "muhase", "chehre pe daane"],
    "oily": ["oily skin", "chikni skin", "tel jaisa"],
    "sunburn": ["sunburn", "dhoop se jal", "tan ho gaya", "suntan"],
    "general_routine": ["skin care routine", "skincare routine", "routine batao", "kaise rakhu skin"],
}


@dataclass
class SkincareGuidance:
    message: str
    routine_tips: List[str] = field(default_factory=list)
    recommend_dermatologist: bool = False
    patch_test_reminder: bool = True


def _has_severe_signal(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _SEVERE_SIGNAL_KEYWORDS)


def _detect_topic(message: str) -> Optional[str]:
    lowered = message.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return topic
    return None


def get_skincare_guidance(user_message: str) -> SkincareGuidance:
    """
    Checks for severe symptoms FIRST, before any topic matching - a
    message mentioning infection/swelling/bleeding always routes to a
    dermatologist recommendation, regardless of what else it says.
    """
    if _has_severe_signal(user_message):
        return SkincareGuidance(
            message=(
                "Ye symptoms sunke lagta hai ki ye general skincare se zyada "
                "serious ho sakta hai. Aisi cheezein (infection, swelling, "
                "bleeding) ke liye ek qualified dermatologist ko dikhana "
                "safest hai - main general advice nahi de sakta jo isse cover kare."
            ),
            recommend_dermatologist=True,
            patch_test_reminder=False,
        )

    topic = _detect_topic(user_message)

    if topic == "dryness":
        return SkincareGuidance(
            message=(
                "Dryness ke liye general tips: gentle, fragrance-free cleanser "
                "use karein, aur washing ke turant baad moisturizer lagayein jab "
                "tak skin thodi damp ho. Naye product try karne se pehle chhote "
                "patch pe test kar lein."
            ),
            routine_tips=[
                "Gentle cleanser (avoid harsh soaps)",
                "Moisturize within minutes of washing",
                "Use SPF during the day",
            ],
            recommend_dermatologist=False,
        )

    if topic == "acne":
        return SkincareGuidance(
            message=(
                "Pimples/acne ke bahut causes ho sakte hain, aur main isse "
                "diagnose nahi kar sakta. General tips: din mein do baar gentle "
                "cleansing, oil-free moisturizer, aur pimples ko chhedne/fodne se "
                "bachein - isse scarring ho sakti hai. Agar persistent ya severe "
                "hai, ek dermatologist best guide karenge."
            ),
            routine_tips=[
                "Gentle cleansing twice daily",
                "Oil-free, non-comedogenic moisturizer",
                "Avoid picking/popping",
            ],
            recommend_dermatologist=True,
        )

    if topic == "oily":
        return SkincareGuidance(
            message=(
                "Oily skin ke liye general tips: oil-free/gel-based cleanser "
                "aur lightweight, non-comedogenic moisturizer use karein - "
                "moisturizer skip mat karein, isse skin aur zyada oil bana sakti hai. "
                "SPF bhi zaroori hai."
            ),
            routine_tips=[
                "Oil-free or gel-based cleanser",
                "Lightweight, non-comedogenic moisturizer",
                "Daily SPF",
            ],
            recommend_dermatologist=False,
        )

    if topic == "sunburn":
        return SkincareGuidance(
            message=(
                "Sunburn ke liye: thandi (not ice-cold) compress, hydrating aur "
                "fragrance-free moisturizer, aur aage dhoop se bachna jab tak heal "
                "na ho jaye. Agar blistering ya bahut pain hai, ek doctor/"
                "dermatologist ko dikhayein."
            ),
            routine_tips=[
                "Cool compress",
                "Gentle, fragrance-free moisturizer",
                "Avoid further sun exposure",
            ],
            recommend_dermatologist=False,
        )

    return SkincareGuidance(
        message=(
            "General skincare routine: gentle cleansing, moisturizing, aur "
            "daily SPF - ye teen basics zyada tar skin types ke liye kaam "
            "karte hain. Naya product try karne se pehle hamesha patch test "
            "kar lein. Aapki specific concern kya hai?"
        ),
        routine_tips=[
            "Gentle cleanser",
            "Moisturizer suited to your skin type",
            "Daily sunscreen (SPF)",
        ],
        recommend_dermatologist=False,
    )
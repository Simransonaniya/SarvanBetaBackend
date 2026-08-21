"""
Home-care and Beauty specialized guidance, per spec capability #6.

Provides:
- General, safe skincare routines (dry, oily, acne, sunburn, daily care)
- Haircare guidance (dandruff, frizz, seasonal care)
- Household-safe cleaning & home maintenance tips (non-toxic stain removal, vinegar/baking soda cleaning)
- Strict safety boundaries: patch test reminders, dermatologist escalation for severe issues, and no harsh chemical mixing.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

_SEVERE_SIGNAL_KEYWORDS = [
    "infection", "pus", "swelling", "soojan", "bahut jyada dard",
    "rapidly", "tezi se badh raha", "bleeding", "khoon aa raha",
    "fever ke saath", "allergic reaction", "chhaale", "blisters",
]

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "household_care": [
        "stain", "daag saaf", "household tip", "home care", "cleaning tip", "baking soda",
        "vinegar se safai", "kitchen sink saaf", "tile saaf", "badbu aa rahi", "deodorize",
        "kapde par daag", "sofa saaf", "carpet cleaning tip",
    ],
    "haircare": [
        "hair fall", "baal jhad", "dandruff", "roosi", "frizzy hair", "baal dry",
        "hair care", "shampoo", "hair routine", "hair oil",
    ],
    "dryness": ["dryness", "dry", "sukhi", "sukhi skin", "skin dry", "khichaav", "rukhi skin", "winter dry"],
    "acne": ["pimple", "acne", "daane", "muhase", "chehre pe daane", "blackheads"],
    "oily": ["oily skin", "chikni skin", "tel jaisa", "greasy skin", "pores"],
    "sunburn": ["sunburn", "dhoop se jal", "tan ho gaya", "suntan", "tanning"],
    "general_routine": ["skin care routine", "skincare routine", "routine batao", "kaise rakhu skin", "glow kaise", "facial tip"],
}


@dataclass
class SkincareGuidance:
    message: str
    topic: Optional[str] = None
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
    Checks for severe clinical symptoms FIRST (routes to dermatologist),
    otherwise returns structured home-care and beauty guidance.
    """
    if _has_severe_signal(user_message):
        return SkincareGuidance(
            topic="severe_clinical",
            message=(
                "Ye symptoms (infection, swelling, bleeding, ya severe pain) sunke lagta hai ki ye "
                "general home care se zyada serious hain. Aise mamlo mein ek qualified dermatologist ya "
                "doctor ko dikhana sabse surakshit hai."
            ),
            recommend_dermatologist=True,
            patch_test_reminder=False,
        )

    topic = _detect_topic(user_message)

    if topic == "household_care":
        return SkincareGuidance(
            topic="household_care",
            message=(
                "Ghar ki safai aur maintenance ke liye safe, non-toxic tips:\n\n"
                "• **Kitchen/Sink Cleaning:** Baking soda aur white vinegar ka paste lagakar 10 minute chhod dein, fir gungune paani se dhoyein.\n"
                "• **Ziddi Daag (Stains):** Kapde ya sofa par lage daag par halka dish soap aur thanda paani lagakar dab karein (ragdein nahi).\n"
                "• **Tiles/Grout:** Baking soda aur nimbu ka ras natural bleach ka kaam karta hai.\n"
                "• **Caution:** Bleach aur Ammonia/Acid ko kabhi aapas mein mix na karein."
            ),
            routine_tips=[
                "Baking soda + White vinegar for safe kitchen degreasing",
                "Cold water blotting for fabric and upholstery stains",
                "Lemon juice paste for hard water tile stains",
                "Never mix chemical cleaners or bleach with acids",
            ],
            recommend_dermatologist=False,
            patch_test_reminder=False,
        )

    if topic == "haircare":
        return SkincareGuidance(
            topic="haircare",
            message=(
                "Haircare ke liye general safe tips: Sulphate-free mild shampoo use karein, "
                "halke gungune tel se scalp massage karein aur geeli baalon mein kangi na karein. "
                "Dandruff ke liye mild anti-dandruff cleanser use karein. Agar hair fall bahut zyada hai, "
                "toh dermatologist se consult karein."
            ),
            routine_tips=[
                "Wash with mild, sulphate-free shampoo 2-3 times a week",
                "Condition the lengths of the hair, not the scalp",
                "Avoid washing hair with very hot water",
                "Detangle with a wide-tooth comb once hair is dry",
            ],
            recommend_dermatologist=False,
            patch_test_reminder=True,
        )

    if topic == "dryness":
        return SkincareGuidance(
            topic="dryness",
            message=(
                "Dry skin ke liye: gentle, fragrance-free hydrating cleanser use karein. "
                "Face wash karne ke 2 minute ke andar damp skin par ceramide/hyaluronic acid "
                "moisturizer lagayein. Naye product se pehle patch test zaroor karein."
            ),
            routine_tips=[
                "Gentle cream-based cleanser (avoid foaming soaps)",
                "Moisturize immediately after washing while skin is damp",
                "Use broad-spectrum SPF 30+ during the day",
            ],
            recommend_dermatologist=False,
            patch_test_reminder=True,
        )

    if topic == "acne":
        return SkincareGuidance(
            topic="acne",
            message=(
                "Pimples/acne ke liye safe basic care: din mein 2 baar salicylic acid ya gentle cleanser "
                "se face wash karein, oil-free (non-comedogenic) moisturizer lagayein, aur pimples ko "
                "fodne se bachein taaki nishaan na banein. Persistent acne ke liye dermatologist se consult karein."
            ),
            routine_tips=[
                "Cleanse gently twice daily with non-comedogenic face wash",
                "Lightweight oil-free gel moisturizer",
                "Strictly avoid picking, touching, or popping pimples",
            ],
            recommend_dermatologist=True,
            patch_test_reminder=True,
        )

    if topic == "oily":
        return SkincareGuidance(
            topic="oily",
            message=(
                "Oily skin ke liye: gel-based ya foaming cleanser use karein. Moisturizer skip na karein, "
                "halka water-based moisturizer lagayein taaki skin over-produce oil na kare. Daily matte SPF zaroori hai."
            ),
            routine_tips=[
                "Oil-free foaming or gel cleanser",
                "Hydrating lightweight gel moisturizer",
                "Matte-finish daily sunscreen",
            ],
            recommend_dermatologist=False,
            patch_test_reminder=True,
        )

    if topic == "sunburn":
        return SkincareGuidance(
            topic="sunburn",
            message=(
                "Sunburn aur tanning ke liye: thanda compress lagayein, pure aloe vera gel ya fragrance-free "
                "moisturizer lagayein, aur direct dhoop se bachein. Agar skin par chhaale (blisters) hain toh doctor ko dikhayein."
            ),
            routine_tips=[
                "Apply cool damp compress on affected areas",
                "Soothing pure aloe vera gel or light moisturizer",
                "Stay hydrated and avoid direct sun exposure until healed",
            ],
            recommend_dermatologist=False,
            patch_test_reminder=True,
        )

    return SkincareGuidance(
        topic="general",
        message=(
            "Basic daily skincare routine: **1. Gentle Cleanse -> 2. Moisturize -> 3. Sunscreen (SPF 30+)**.\n"
            "Ye 3 steps har skin type ke liye foundation hain. Naya product try karne se pehle hamesha kalai (wrist) par "
            "patch test karein. Aap salon services (Facial, Cleanup, Haircut) bhi Sarvan se book kar sakte hain."
        ),
        routine_tips=[
            "Morning: Gentle Cleanse + Moisturizer + Sunscreen (SPF 30+)",
            "Night: Gentle Cleanse + Nourishing Moisturizer",
            "Perform a 24-hour patch test before new cosmetic products",
        ],
        recommend_dermatologist=False,
        patch_test_reminder=True,
    )
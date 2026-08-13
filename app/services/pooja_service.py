"""
Pooja/ritual specialized handling, per spec section 13.

Never claims one tradition is universally mandatory, and never calculates
an exact muhurat itself (that depends on date/location/kundli and should
go through the Pandit booking service). Samagri lists are general,
traditional informational guidance - not real inventory or pricing;
users are routed to the real POOJA_SAMAGRI/PANDIT service categories
to actually buy or book something.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class PoojaInfo:
    key: str
    display_name: str
    deity: str
    samagri: List[str]
    timing_note: str


@dataclass
class PoojaGuidance:
    message: str
    samagri: List[str]
    route_to_pandit_for_muhurat: bool = True
    needs_occasion_clarification: bool = False
    suggested_occasions: List[str] = field(default_factory=list)


POOJA_CATALOG: Dict[str, PoojaInfo] = {
    "griha_pravesh": PoojaInfo(
        key="griha_pravesh",
        display_name="Griha Pravesh (housewarming)",
        deity="Lord Ganesha and Vastu Purusha (traditions vary by region)",
        samagri=[
            "Kalash (with mango leaves and coconut)",
            "Diya and ghee/oil",
            "Turmeric, kumkum, rice (akshat)",
            "Havan samagri (as per your pandit's instructions)",
        ],
        timing_note=(
            "Many families prefer an auspicious muhurat for entering a new "
            "home; this depends on your date, location, and sometimes kundli."
        ),
    ),
    "satyanarayan": PoojaInfo(
        key="satyanarayan",
        display_name="Satyanarayan Pooja",
        deity="Lord Vishnu (as Satyanarayan)",
        samagri=[
            "Panchamrit (milk, curd, ghee, honey, sugar)",
            "Banana leaves",
            "Tulsi leaves",
            "Fruits and sweets (prasad)",
            "Kalash",
            "Incense and diya",
        ],
        timing_note=(
            "Commonly performed on full moon (Purnima) or for special "
            "occasions, though families vary in timing."
        ),
    ),
    "ganesh_puja": PoojaInfo(
        key="ganesh_puja",
        display_name="Ganesh Pooja",
        deity="Lord Ganesha",
        samagri=[
            "Modak or sweets",
            "Durva grass",
            "Red flowers",
            "Turmeric and kumkum",
            "Diya and incense",
        ],
        timing_note="Often performed before starting new ventures, or during Ganesh Chaturthi.",
    ),
    "navratri": PoojaInfo(
        key="navratri",
        display_name="Navratri Pooja",
        deity="Goddess Durga (in her nine forms)",
        samagri=[
            "Kalash with water and mango leaves",
            "Red chunri and bangles",
            "Coconut",
            "Flowers and incense",
            "Akhand jyot (continuous diya) if observed",
        ],
        timing_note="Observed over nine nights; exact dates follow the lunar calendar and vary by year.",
    ),
    "lakshmi_puja": PoojaInfo(
        key="lakshmi_puja",
        display_name="Lakshmi Puja (Diwali)",
        deity="Goddess Lakshmi and Lord Ganesha",
        samagri=[
            "Diyas and oil/ghee",
            "Rangoli materials",
            "Flowers, especially lotus if available",
            "Sweets (prasad)",
            "Coins or a small amount of money",
        ],
        timing_note="Traditionally performed in the evening on Diwali; exact muhurat timing varies by year and location.",
    ),
}

OCCASION_KEYWORDS: Dict[str, List[str]] = {
    "griha_pravesh": ["griha pravesh", "grah pravesh", "housewarming", "naya ghar", "new home"],
    "satyanarayan": ["satyanarayan", "satyanarayana", "satya narayan"],
    "ganesh_puja": ["ganesh puja", "ganesh pooja", "ganpati puja", "ganpati pooja"],
    "navratri": ["navratri", "navratra"],
    "lakshmi_puja": ["lakshmi puja", "lakshmi pooja", "diwali puja", "diwali pooja"],
}


def _detect_occasion(message: str) -> Optional[str]:
    lowered = message.lower()
    for occasion, keywords in OCCASION_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return occasion
    return None


def get_pooja_guidance(user_message: str) -> PoojaGuidance:
    """
    Main entry point - detects the occasion from the user's message and
    returns general traditional guidance + a samagri checklist. If no
    occasion is recognized, asks the user which pooja they mean, offering
    common options, matching the spec's "Kaunsi pooja karni chahiye?" row.
    """
    occasion_key = _detect_occasion(user_message)

    if occasion_key is None:
        occasion_list = ", ".join(info.display_name for info in POOJA_CATALOG.values())
        return PoojaGuidance(
            message=(
                f"Kaunsi pooja ke baare mein jaanna chahte hain? Kuch common poojas: "
                f"{occasion_list}. Aap occasion bata sakte hain, main samagri aur "
                f"general guidance de sakta hoon."
            ),
            samagri=[],
            route_to_pandit_for_muhurat=True,
            needs_occasion_clarification=True,
            suggested_occasions=list(POOJA_CATALOG.keys()),
        )

    info = POOJA_CATALOG[occasion_key]
    return PoojaGuidance(
        message=(
            f"{info.display_name} mein traditionally {info.deity} ki pooja hoti hai. "
            f"{info.timing_note} Yeh general information hai - exact muhurat aapke "
            f"pandit se confirm karna best rahega, kyunki yeh date, location aur "
            f"kabhi-kabhi kundli par depend karta hai."
        ),
        samagri=info.samagri,
        route_to_pandit_for_muhurat=True,
        needs_occasion_clarification=False,
    )


def get_griha_pravesh_guidance() -> PoojaGuidance:
    """
    Kept for backward compatibility with any existing direct callers.
    Delegates to the general catalog - Griha Pravesh is just one entry
    in POOJA_CATALOG now, not a special case.
    """
    info = POOJA_CATALOG["griha_pravesh"]
    return PoojaGuidance(
        message=(
            "Griha Pravesh traditions vary by region and family - this is "
            "general information, not a universal rule. Many families perform "
            "a havan/puja and bring a kalash, coconut, and diya into the home "
            "first. The exact muhurat depends on date, location, and sometimes "
            "your kundli, so that's best confirmed with a pandit rather than "
            "guessed here."
        ),
        samagri=info.samagri,
        route_to_pandit_for_muhurat=True,
    )
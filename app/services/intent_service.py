"""
Intent classification.

This is a keyword/rule-based classifier - explainable, fast (no network
call), and testable, which matters a lot for a fresher-owned project.
It's a genuinely reasonable v1: most real chatbot products start with
rules and add an ML/LLM classifier later once they have labeled traffic
to train on.

Design goal: match the user's PROBLEM DESCRIPTION, not just the exact
service name. Someone who types "ghar bahut garam ho gaya hai" should
still map to AC_SERVICE, even though they never wrote "AC".

Swap-in point for later: replace `classify()`'s body with a call to
`app/ai/llm.py` (few-shot prompt asking the LLM to pick an intent) once
you have enough real conversations to validate accuracy against. Keep the
function signature the same so nothing else needs to change.

Rules are checked top-to-bottom; the FIRST match wins. More specific
phrases are placed before broader/more generic ones on purpose, so a
specific problem description doesn't get swallowed by an unrelated
generic rule below it.
"""

import difflib
from dataclasses import dataclass
from typing import List, Optional, Tuple
from app.utils.enums import ServiceCategory, TopLevelIntent

# Each entry: (keywords, TopLevelIntent, Optional[ServiceCategory])
_RULES: List[Tuple[List[str], TopLevelIntent, Optional[ServiceCategory]]] = [
    # --- HOME REPAIR ---
    (
        [
            "ac ", "ac me", "ac ki", "cooling nahi", "air conditioner",
            "room thanda nahi", "garmi lag rahi", "garam ho gaya", "bahut garmi",  
            "ac se paani tapak", "ac awaaz kar raha", "ac chal nahi raha",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.AC_SERVICE,
    ),
    (
        [
            "fan chal", "fan nahi", "fan kharab", "pankha", "fan slow",
            "fan awaaz kar raha", "washing machine", "kapde dhone wali machine",
            "machine spin nahi", "fridge kharab", "fridge thanda nahi",
            "geyser kharab", "geyser garam nahi", "microwave kaam nahi",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.APPLIANCE_REPAIR,
    ),
    (
        [
            "tap leak", "nal se pani", "tap se pani tapak", "pipe fat gaya",
            "pipe leak", "paani nahi aa raha nal", "bathroom me pani bhar",
            "flush kaam nahi kar raha", "drainage block", "sink block",
            "naali block", "nal kharab",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.PLUMBER,
    ),
    (
        [
            "ro chal", "ro kharab", "ro water", "water purifier",
            "paani ka taste kharab", "purifier light nahi jal",
            "ro se smell aa rahi", "ro se ajeeb",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.RO_SERVICE,
    ),
    (
        [
            "wall dampness", "diwar me seelan", "seelan", "chhat se paani tapak",
            "roof leak", "monsoon me paani andar", "diwar geeli",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.WATERPROOFING,
    ),
    (["cooler"], TopLevelIntent.HOME_REPAIR, ServiceCategory.APPLIANCE_REPAIR),
    (
        [
            "switch", "wire", "electrician", "bijli", "light nahi jal",
            "bulb fused", "mcb trip", "fuse ud gaya", "current nahi aa raha",
            "socket kaam nahi", "power nahi aa raha",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.ELECTRICIAN,
    ),

    # --- HEALTHCARE ---
    (
        [
            "bukhar", "fever", "medicine lu", "kaunsi medicine", "dawai",
            "sar dard", "khansi ho rahi", "pet dard", "ulti ho rahi",
            "weakness lag rahi", "badan dard", "gala kharab",
        ],
        TopLevelIntent.HEALTHCARE, ServiceCategory.MEDICINE_INFORMATION,
    ),
    (
        [
            "doctor", "clinic", "checkup", "tabiyat kharab",
            "consult karna hai", "dikhana hai doctor ko",
        ],
        TopLevelIntent.HEALTHCARE, ServiceCategory.DOCTOR,
    ),
    (
        ["nurse", "injection ghar pe", "ghar pe dressing", "iv lagwana"],
        TopLevelIntent.HEALTHCARE, ServiceCategory.NURSE,
    ),
    (
        ["blood test", "lab test", "pathology", "sugar test", "report chahiye"],
        TopLevelIntent.HEALTHCARE, ServiceCategory.LAB,
    ),

    # --- AGRICULTURE ---
    (
        [
            "fasal", "crop", "patte pe daag", "kheti", "fasal sookh rahi",
            "keede lag gaye", "paudhe murjha", "fasal ka rang badal",
            "patti peeli ho rahi", "fasal kharab ho rahi",
        ],
        TopLevelIntent.AGRICULTURE, ServiceCategory.AGRI_EXPERT,
    ),
    (
        ["mitti test", "soil test", "soil testing", "zameen ki upjaau", "mitti kharab lag rahi"],
        TopLevelIntent.AGRICULTURE, ServiceCategory.SOIL_TESTING,
    ),
    (
        ["tractor", "khet jotwana"],
        TopLevelIntent.AGRICULTURE, ServiceCategory.TRACTOR,
    ),

    # --- POOJA ---
    (
        [
            "pooja", "puja", "griha pravesh", "muhurat", "havan",
            "naya ghar liya", "satyanarayan katha", "mundan karwana",
        ],
        TopLevelIntent.POOJA, ServiceCategory.PANDIT,
    ),
    (["samagri", "pooja ka saman"], TopLevelIntent.POOJA, ServiceCategory.POOJA_SAMAGRI),
    (["pandit"], TopLevelIntent.POOJA, ServiceCategory.PANDIT),

    # --- SKINCARE / BEAUTY ---
    (
        [
            "face pe", "skin", "pimple", "acne", "dryness", "rashes",
            "chehre pe daane", "skin oily lag rahi", "sunburn ho gaya",
            "khujli ho rahi skin",
        ],
        TopLevelIntent.SKINCARE_BEAUTY, ServiceCategory.SALON,
    ),
    (
        ["parlour", "salon", "facial", "haircut karwana", "makeup chahiye"],
        TopLevelIntent.SKINCARE_BEAUTY, ServiceCategory.SALON,
    ),

    # --- DAILY ASSISTANCE ---
    (["grocery", "kirana", "raashan mangwana"], TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.GROCERY),
    (["delivery", "cheez bhijwani hai"], TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.DELIVERY),
    (["bill payment", "bill jama", "bijli ka bill jama"], TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.BILL_PAYMENT),
    (
        ["pickup", "drop", "hospital le jana", "airport chhodna"],
        TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.PICKUP_DROP,
    ),
    (
        ["queue", "line me khada", "line lagana", "line me khada rehna padega"],
        TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.QUEUE_ASSISTANCE,
    ),

    # --- BOOKING / SUPPORT / DISCOVERY ---
    (
        ["book kar", "booking karna", "appointment", "slot chahiye", "appointment fix karo"],
        TopLevelIntent.BOOKING, None,
    ),
    (
        ["booking status", "mera booking", "booking kaha tak", "mera order kaha hai", "booking track karni"],
        TopLevelIntent.BOOKING_STATUS, None,
    ),
    (
        ["human se baat", "talk to human", "customer care", "agent", "koi insaan se baat"],
        TopLevelIntent.HUMAN_SUPPORT, None,
    ),
    (
        ["provider dikhao", "nearby", "paas me kaun", "kaun kaun available"],
        TopLevelIntent.SERVICE_DISCOVERY, None,
    ),
]


@dataclass
class IntentResult:
    intent: TopLevelIntent
    category: Optional[ServiceCategory]
    confidence: float
    matched_rule_keywords: Optional[List[str]] = None


async def classify_with_llm(message: str) -> Optional["IntentResult"]:
    """
    Last-resort classifier for messages that neither exact nor fuzzy
    keyword matching could classify. Asks the LLM to pick the closest
    TopLevelIntent (and category, if applicable) from a strict allowed
    list, so we never accept an intent/category the LLM invents.

    Returns None (never raises) if the LLM is unavailable, mocked, or
    returns something we can't confidently parse - callers should treat
    None as "fall back to the existing rule-based result."
    """
    from app.ai.llm import get_llm_client, LLMUnavailableError

    allowed_intents = ", ".join(i.value for i in TopLevelIntent)
    allowed_categories = ", ".join(c.value for c in ServiceCategory)

    prompt = (
        "Classify the user's message into exactly one intent and, if applicable, one category.\n"
        f"Allowed intents: {allowed_intents}\n"
        f"Allowed categories (or NONE): {allowed_categories}\n"
        f"User message: {message}\n"
        "Respond with EXACTLY two lines, nothing else:\n"
        "INTENT: <one allowed intent>\n"
        "CATEGORY: <one allowed category or NONE>"
    )

    llm_client = get_llm_client()
    try:
        raw = await llm_client.generate(prompt)
    except LLMUnavailableError:
        return None

    intent = None
    category = None
    for line in raw.splitlines():
        line = line.strip()
        if line.upper().startswith("INTENT:"):
            value = line.split(":", 1)[1].strip().upper()
            for i in TopLevelIntent:
                if i.value == value:
                    intent = i
        elif line.upper().startswith("CATEGORY:"):
            value = line.split(":", 1)[1].strip().upper()
            if value != "NONE":
                for c in ServiceCategory:
                    if c.value == value:
                        category = c

    if intent is None:
        return None

    return IntentResult(
        intent=intent,
        category=category,
        confidence=0.55,
        matched_rule_keywords=["llm_fallback"],
    )
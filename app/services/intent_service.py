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

classify() runs first (fast, deterministic, two-pass: exact match then
fuzzy match for typos). If it can't classify anything (GENERAL_QUERY/
UNKNOWN), chat_service falls back to classify_with_llm() as a last resort.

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
            "ac ", "ac me", "ac ki", "cooling nahi", "air conditioner", "split ac", "window ac",
            "room thanda nahi", "garmi lag rahi", "garam ho gaya", "bahut garmi",
            "ac se paani tapak", "ac awaaz kar raha", "ac chal nahi raha",
            "à¤à¤¸à¥€", "à¤.à¤¸à¥€.", "à¤à¤¯à¤° à¤•à¤‚à¤¡à¥€à¤¶à¤¨à¤°", "à¤à¤¸à¥€ à¤¸à¤°à¥à¤µà¤¿à¤¸",
        ],
        TopLevelIntent.HOME_REPAIR, ServiceCategory.AC_SERVICE,
    ),
    (
        [
            "fan chal", "fan nahi", "fan kharab", "pankha", "fan slow",
            "fan awaaz kar raha", "fan", "washing machine", "kapde dhone wali machine",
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
            "naali block", "nal kharab", "plumber", "water leakage", "water leak", "leakage",
            "à¤ªà¥à¤²à¤‚à¤¬à¤°", "à¤¨à¤²", "à¤²à¥€à¤•à¥‡à¤œ",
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
            "sar dard", "sir dard", "sir me dard", "sar me dard",
            "khansi ho rahi", "khaansi", "cough",
            "pet dard", "pet me dard", "stomach pain", "stomach ache",
            "ulti ho rahi", "ulti aa rahi", "vomiting",
            "weakness lag rahi", "kamzori lag rahi", "badan dard", "body pain",
            "gala kharab", "gale me jalan", "gale mein jalan", "throat pain",
            "sore throat", "jalan ho rahi", "jalan mehsoos",
            "chakkar aa rahe", "dizziness", "headache", "sir dard ho raha",
            "dast lag", "loose motion", "diarrhea",
            "saans lene me dikkat", "saans lene mein dikkat",
            "saas lene me dikkat", "saas lene mein dikkat",
            "saans phulna", "breathing difficulty", "difficulty breathing",
            "shortness of breath", "saans phool rahi",
        ],
        TopLevelIntent.HEALTHCARE, ServiceCategory.MEDICINE_INFORMATION,
    ),
    (
        [
            "doctor", "clinic", "checkup", "tabiyat kharab", "tabiyat theek nahi",
            "tabiyat achi nahi", "consult karna hai", "dikhana hai doctor ko",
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
    (
        ["grocery", "kirana", "raashan mangwana", "ghar ka saman", "saman mangwana", "samaan", "bartan", "soap", "sabun", "shampoo", "milk", "doodh", "sabzi", "sabji", "vegetables", "fruits", "bread", "egg", "eggs", "anda", "tel", "oil", "ration", "rashon", "rashan"],
        TopLevelIntent.DAILY_ASSISTANCE, ServiceCategory.GROCERY,
    ),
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


def classify(message: str) -> IntentResult:
    """
    Two-pass rule-based classification:
    1. Exact substring match (case-insensitive) against _RULES, top to
       bottom - first match wins. High confidence since it's a direct hit.
    2. If no exact match, fuzzy match: for EVERY keyword phrase, EVERY
       word in that phrase must find a match in the message before the
       phrase counts as matched at all.
         - Short words (<=3 chars, like "ac", "ro", "se") must match
           EXACTLY - they're too short for reliable fuzzy comparison.
         - Longer words may match fuzzily (typo tolerance, e.g.
           "cooling" ~ "cooling", "nahi" ~ "nai").
       This whole-phrase requirement matters: matching on just one shared
       word is NOT enough.
    3. If neither finds anything, return GENERAL_QUERY (or UNKNOWN for
       very short messages) - chat_service can then try
       classify_with_llm() as a last resort.
    """
    lowered = message.lower()

    # Pass 1: exact substring match
    for keywords, intent, category in _RULES:
        matched = [kw for kw in keywords if kw in lowered]
        if matched:
            return IntentResult(
                intent=intent,
                category=category,
                confidence=0.85,
                matched_rule_keywords=matched,
            )

    # Pass 2: fuzzy match - whole-phrase, short words exact-only
    all_message_words = lowered.split()
    long_message_words = [w for w in all_message_words if len(w) > 3]
    best_ratio = 0.0
    best_match: Optional[Tuple[List[str], TopLevelIntent, Optional[ServiceCategory], str]] = None

    for keywords, intent, category in _RULES:
        for keyword in keywords:
            keyword_words = keyword.split()
            if not keyword_words:
                continue

            phrase_ratios = []
            phrase_fully_matched = True

            for keyword_word in keyword_words:
                if len(keyword_word) <= 3:
                    if keyword_word in all_message_words:
                        phrase_ratios.append(1.0)
                    else:
                        phrase_fully_matched = False
                        break
                else:
                    best_word_ratio = 0.0
                    for message_word in long_message_words:
                        if message_word in ("karana", "karna", "krna", "karne", "karani", "karo", "kare"):
                            continue
                        ratio = difflib.SequenceMatcher(None, keyword_word, message_word).ratio()
                        best_word_ratio = max(best_word_ratio, ratio)
                    if best_word_ratio < 0.8:
                        phrase_fully_matched = False
                        break
                    phrase_ratios.append(best_word_ratio)

            if phrase_fully_matched and phrase_ratios:
                avg_ratio = sum(phrase_ratios) / len(phrase_ratios)
                if avg_ratio > best_ratio:
                    best_ratio = avg_ratio
                    best_match = (keywords, intent, category, keyword)

    if best_match:
        _, intent, category, matched_keyword = best_match
        return IntentResult(
            intent=intent,
            category=category,
            confidence=0.55,
            matched_rule_keywords=[f"fuzzy:{matched_keyword}"],
        )

    # Pass 3: nothing matched at all. Very short messages (like "??" or a
    # stray tap) are UNKNOWN rather than GENERAL_QUERY - there's not
    # enough content to even attempt a general answer.
    if len(message.strip()) <= 3:
        return IntentResult(
            intent=TopLevelIntent.UNKNOWN,
            category=None,
            confidence=0.2,
            matched_rule_keywords=None,
        )

    return IntentResult(
        intent=TopLevelIntent.GENERAL_QUERY,
        category=None,
        confidence=0.3,
        matched_rule_keywords=None,
    )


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
    # UNKNOWN is an internal fallback value, not a real category - don't
    # even offer it to the LLM as a choice, so it can't pick it literally.
    allowed_categories = ", ".join(c.value for c in ServiceCategory if c != ServiceCategory.UNKNOWN)

    prompt = (
        "Classify the user's message into exactly one intent and, if applicable, one category.\n"
        f"Allowed intents: {allowed_intents}\n"
        f"Allowed categories (or NONE): {allowed_categories}\n\n"
        "IMPORTANT: only choose HUMAN_SUPPORT if the user is explicitly asking to "
        "speak with a person, agent, or customer support. Do NOT choose HUMAN_SUPPORT "
        "for emotional, personal, or off-topic messages that don't relate to any "
        "service above - use GENERAL_QUERY for those instead.\n\n"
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
            # Treat both "NONE" and "UNKNOWN" as "no category" - UNKNOWN is
            # an internal fallback value, never a real answer to accept here.
            if value not in ("NONE", "UNKNOWN"):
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



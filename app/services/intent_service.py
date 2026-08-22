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
from typing import Any, Dict, List, Optional, Tuple
from app.utils.enums import ServiceCategory, TopLevelIntent

# Each entry: (keywords, TopLevelIntent, Optional[ServiceCategory])
_RULES: List[Tuple[List[str], TopLevelIntent, Optional[ServiceCategory]]] = [
    # --- HOME REPAIR ---
    (
        [
            "ac ", "ac me", "ac ki", "cooling nahi", "air conditioner", "split ac", "window ac",
            "room thanda nahi", "garmi lag rahi", "garam ho gaya", "bahut garmi",
            "ac se paani tapak", "ac awaaz kar raha", "ac chal nahi raha",
            "एसी", "ए.सी.", "एयर कंडीशनर", "एसी सर्विस",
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
            "प्लंबर", "नल", "लीकेज",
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
            "samagri", "pooja ka saman", "सामगरी", "सामग्री",
            "पूजा की सामग्री", "पूजा की सामगरी", "पूजा सामग्री", "पूजा सामगरी",
            "पूजा की लिस्ट", "पूजा लिस्ट", "सामग्री लिस्ट", "सामगरी लिस्ट"
        ],
        TopLevelIntent.POOJA, ServiceCategory.POOJA_SAMAGRI,
    ),
    (
        [
            "pooja", "puja", "griha pravesh", "muhurat", "havan",
            "naya ghar liya", "satyanarayan katha", "mundan karwana",
            "pandit", "पूजा", "पुजा", "हवन", "गनेज", "गनेज़", "गणेश", "लक्ष्मी", "सत्यनारायण"
        ],
        TopLevelIntent.POOJA, ServiceCategory.PANDIT,
    ),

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
    crop: Optional[str] = None
    needs_rag: Optional[bool] = None
    needs_clarification: Optional[bool] = None
    reason: Optional[str] = None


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
                        if message_word in ("karana", "karna", "krna", "karne", "karani", "karo", "kare", "rahe", "rahi", "raha", "ho", "hai", "hain", "gaya", "gaye", "gayi", "hue", "hua"):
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


async def classify_with_llm(
    message: str,
    history: Optional[List[Any]] = None,
    memory_slots: Optional[Dict[str, Any]] = None,
) -> Optional["IntentResult"]:
    """
    Last-resort classifier for messages that neither exact nor fuzzy
    keyword matching could classify. Asks the LLM to pick the closest
    intent from the allowed list in JSON format, per user specification.
    Supports conversation history and slot tracking.
    """
    from app.ai.llm import get_llm_client, LLMUnavailableError
    import json

    history_str = ""
    if history:
        for msg in history[-5:]:
            role = getattr(msg, "role", None) or (msg.get("role") if isinstance(msg, dict) else "")
            text = getattr(msg, "text", None) or (msg.get("text") or msg.get("content") if isinstance(msg, dict) else "")
            if role in ("user", "assistant") and text:
                role_label = "User" if role == "user" else "Assistant"
                history_str += f"{role_label}: {text}\n"

    slots_str = ""
    if memory_slots:
        slots_str = ", ".join(f"{k}={v}" for k, v in memory_slots.items() if v)

    prompt = (
        "You are the intent detection and routing engine for Servone24 AI Assistant.\n\n"
        "Your job is NOT to force every user message into the available Servone24 service categories.\n"
        "Users can ask ANY type of question. You must first understand the actual meaning and intent of the user's message.\n\n"
        "Available service intents:\n"
        "- CROP_INFORMATION (general interest or asking about a crop without a specific topic)\n"
        "- CROP_CULTIVATION (how to grow, crop farming method, etc.)\n"
        "- CROP_PRODUCTION (crop yield is low, production decrease, etc.)\n"
        "- CROP_DISEASE (spots on leaves, yellowing leaves, rot, plant disease, etc.)\n"
        "- CROP_PEST (insects, bugs, pest infestation, etc.)\n"
        "- FERTILIZER (fertilizer recommendation, manure, etc.)\n"
        "- IRRIGATION (watering schedule, irrigation methods, etc.)\n"
        "- SOIL_TESTING (soil test, soil check, soil health, zameen ki upjaau shakti, etc.)\n"
        "- AGRI_EXPERT (consult agri expert, talk to expert about farming, expert advice, etc.)\n"
        "- TRACTOR_MACHINERY_BOOKING (book tractor, tractor hire, farm machinery, etc.)\n"
        "- AGRICULTURE_GENERAL (any other general farming/agricultural query)\n"
        "- HOME_REPAIR (AC repair, plumber, electrician, appliance fix, etc.)\n"
        "- BOOKING (create appointment, book booking, reserve slots, etc.)\n"
        "- POOJA (pandit booking, puja, muhurat, havan, satyanarayan katha, etc.)\n"
        "- PARLOUR (salon, parlour service, makeup, facial, haircut, beauty, etc.)\n"
        "- HEALTHCARE (symptom guidance, medicine info, checkup, blood test, nurse, doctor, etc.)\n"
        "- OTHER_SUPPORTED_SERVICES (other discovery, nearby providers, list options, etc.)\n"
        "- GENERAL_QUERY (general conversational talk, greetings, general knowledge e.g. 'Python kya hai', 'What is photosynthesis', etc.)\n\n"
        "Rules:\n"
        "1. Extract the crop name (e.g. wheat, soybean, rice) separate from the intent as an entity under 'crop'. If no crop name is explicitly mentioned or cannot be inferred from context, set 'crop' to null.\n"
        "2. Do NOT classify a message as AGRI_EXPERT only because a crop name is mentioned. For example, 'Wheat' on its own is CROP_INFORMATION.\n"
        "3. Consider conversation history and memory slots to infer missing context (e.g. if previous message was 'Wheat' and current message is 'Production is low', the crop is 'wheat' and intent is 'CROP_PRODUCTION').\n"
        "4. Always select the most specific intent matching the message. For general queries or greetings, use GENERAL_QUERY.\n"
        "5. The response language should match the user's language (Hindi, Hinglish, English, or Mixed).\n"
    )
    if history_str:
        prompt += f"\nConversation History:\n{history_str}"
    if slots_str:
        prompt += f"\nCurrent Memory Slots:\n{slots_str}"

    prompt += (
        f"\nUser Message: \"{message}\"\n\n"
        "Return structured output as a JSON object, exactly like this format:\n"
        "{\n"
        '  "intent": "<one of the available service intents listed above>",\n'
        '  "confidence": 0.0 to 1.0,\n'
        '  "crop": "<extracted crop name or null>",\n'
        '  "needs_rag": true/false,\n'
        '  "needs_clarification": true/false,\n'
        '  "reason": "<short reason for your classification and slot extraction>"\n'
        "}"
    )

    llm_client = get_llm_client()
    try:
        raw = await llm_client.generate(prompt)
    except LLMUnavailableError:
        return None

    try:
        raw_clean = raw.strip()
        if "```json" in raw_clean:
            raw_clean = raw_clean.split("```json", 1)[1].split("```", 1)[0].strip()
        elif "```" in raw_clean:
            raw_clean = raw_clean.split("```", 1)[1].split("```", 1)[0].strip()
        
        data = json.loads(raw_clean)
        intent_str = data.get("intent", "").upper().strip()
        confidence = float(data.get("confidence", 0.55))
        crop_entity = data.get("crop")
        if crop_entity:
            crop_entity = str(crop_entity).lower().strip()
            if crop_entity == "null" or crop_entity == "none":
                crop_entity = None
        else:
            crop_entity = None
        needs_rag = bool(data.get("needs_rag", True))
        needs_clarification = bool(data.get("needs_clarification", False))
        reason = data.get("reason", "")
    except Exception as exc:
        import logging
        logger = logging.getLogger("app.services.intent_service")
        logger.warning("Failed to parse LLM intent response JSON: %s. Raw: %r", exc, raw)
        return None

    # Map LLM intents back to system intents/categories
    intent = TopLevelIntent.GENERAL_QUERY
    category = None

    agri_intents = {
        "CROP_INFORMATION", "CROP_CULTIVATION", "CROP_PRODUCTION",
        "CROP_DISEASE", "CROP_PEST", "FERTILIZER", "IRRIGATION", "AGRICULTURE_GENERAL"
    }

    if intent_str in agri_intents:
        intent = TopLevelIntent.AGRICULTURE
        category = ServiceCategory.AGRI_EXPERT
    elif intent_str == "SOIL_TESTING":
        intent = TopLevelIntent.AGRICULTURE
        category = ServiceCategory.SOIL_TESTING
    elif intent_str == "AGRI_EXPERT":
        intent = TopLevelIntent.AGRICULTURE
        category = ServiceCategory.AGRI_EXPERT
    elif intent_str == "TRACTOR_MACHINERY_BOOKING":
        intent = TopLevelIntent.AGRICULTURE
        category = ServiceCategory.TRACTOR
    elif intent_str == "HOME_REPAIR":
        intent = TopLevelIntent.HOME_REPAIR
        category = None
    elif intent_str == "BOOKING":
        intent = TopLevelIntent.BOOKING
        category = None
    elif intent_str == "POOJA":
        intent = TopLevelIntent.POOJA
        category = ServiceCategory.PANDIT
    elif intent_str == "PARLOUR":
        intent = TopLevelIntent.SKINCARE_BEAUTY
        category = ServiceCategory.SALON
    elif intent_str == "HEALTHCARE":
        intent = TopLevelIntent.HEALTHCARE
        category = None
    elif intent_str == "OTHER_SUPPORTED_SERVICES":
        intent = TopLevelIntent.SERVICE_DISCOVERY
        category = None
    elif intent_str == "GENERAL_QUERY":
        intent = TopLevelIntent.GENERAL_QUERY
        category = None

    return IntentResult(
        intent=intent,
        category=category,
        confidence=confidence,
        matched_rule_keywords=["llm_fallback"],
        crop=crop_entity,
        needs_rag=needs_rag,
        needs_clarification=needs_clarification,
        reason=intent_str
    )
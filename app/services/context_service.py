"""
Context understanding and conversational memory - pipeline step 4 per the spec.
Extracts and maintains dialogue memory slots (appliance type, preferred time,
crop names, locations, healthcare symptoms/duration, previous confirmations)
and resolves conversational follow-ups across turns.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from app.utils.enums import ServiceCategory, TopLevelIntent

_STATUS_CHECK_KEYWORDS = [
    "status", "kya status", "ho gaya", "hua kya", "kab aayega",
    "kab tak", "confirm hua", "book hua kya", "kya hua mera", "update do",
]

_CONFIRMATION_BOOKING_KEYWORDS = [
    "book kar do", "book kardo", "technician bhej do", "bhej do", "send technician",
    "haan book karo", "ha book kardo", "kardo book", "appointment bana do",
    "haa book", "yes book", "kar do", "theek hai book",
]

_PENDING_ANSWER_KEYWORDS: Dict[ServiceCategory, set] = {
    ServiceCategory.AC_SERVICE: {"split", "window", "inverter", "central", "split ac", "window ac", "à¤¸à¥à¤ªà¥à¤²à¤¿à¤Ÿ", "à¤µà¤¿à¤‚à¤¡à¥‹", "à¤¸à¥à¤ªà¥à¤²à¤¿à¤Ÿ à¤à¤¸à¥€", "à¤µà¤¿à¤‚à¤¡à¥‹ à¤à¤¸à¥€"},
    ServiceCategory.APPLIANCE_REPAIR: {"front load", "top load", "semi automatic", "fully automatic", "double door", "single door"},
}

_TIMING_PATTERNS = [
    r"\b(kal|aaj|parson|tomorrow|today|urgent|abhi|morning|evening|afternoon|shaam|dopahar|subah)\b",
    r"\b(\d{1,2}\s*(?:am|pm|baje|bje|o'clock))\b",
]

_DURATION_PATTERNS = [
    r"\b(\d+\s*(?:din|days|day|ghante|hours|hrs|mahine|months|weeks|hafta|haphte)\s*(?:se|for|ago)?)\b",
    r"\b(kal\s*se|aaj\s*se|parson\s*se|2-3\s*din|kuch\s*din)\b",
]

_APPLIANCE_TYPES = {
    "split ac": "Split AC",
    "window ac": "Window AC",
    "split": "Split AC",
    "window": "Window AC",
    "à¤¸à¥à¤ªà¥à¤²à¤¿à¤Ÿ à¤à¤¸à¥€": "Split AC",
    "à¤µà¤¿à¤‚à¤¡à¥‹ à¤à¤¸à¥€": "Window AC",
    "à¤¸à¥à¤ªà¥à¤²à¤¿à¤Ÿ": "Split AC",
    "à¤µà¤¿à¤‚à¤¡à¥‹": "Window AC",
    "front load": "Front Load Washing Machine",
    "top load": "Top Load Washing Machine",
    "double door": "Double Door Refrigerator",
    "single door": "Single Door Refrigerator",
    "ro": "RO Water Purifier",
    "water purifier": "Water Purifier",
    "geyser": "Geyser",
    "microwave": "Microwave",
    "ceiling fan": "Ceiling Fan",
}

_CROPS = [
    "gehu", "wheat", "chawal", "rice", "dhaan", "tamatar", "tomato", "cotton", "kapaas",
    "sarson", "mustard", "soyabean", "soybean", "makka", "corn", "aalu", "potato",
    "pyaz", "onion", "ganna", "sugarcane",
]

_HEALTHCARE_EMERGENCY_KEYWORDS = [
    "saans lene me dikkat", "shortness of breath", "breathing difficulty",
    "chest pain", "seene me dard", "unconscious", "behoshi"
]


@dataclass
class ContextAdjustment:
    intent: TopLevelIntent
    category: Optional[ServiceCategory]
    confidence: float
    note: Optional[str] = None  # for debug logging only, never shown to the user
    memory_slots: Dict[str, Any] = field(default_factory=dict)


def extract_memory_slots(
    user_message: str,
    existing_slots: Optional[Dict[str, Any]] = None,
    intent: Optional[TopLevelIntent] = None,
    category: Optional[ServiceCategory] = None,
) -> Dict[str, Any]:
    """
    Extracts structured factual memory slots from the user's message and merges
    them with existing conversation slots.
    """
    slots = dict(existing_slots or {})
    lowered = user_message.lower().strip()

    # 1. Appliance Subtype
    for keyword, label in _APPLIANCE_TYPES.items():
        if re.search(rf"\b{re.escape(keyword)}\b", lowered):
            slots["appliance_type"] = label
            break

    # 2. Timing / Availability Preference
    for pattern in _TIMING_PATTERNS:
        match = re.search(pattern, lowered, re.IGNORECASE)
        if match:
            found_time = match.group(1).strip()
            if "preferred_time" in slots:
                if found_time not in str(slots["preferred_time"]):
                    slots["preferred_time"] = f"{slots['preferred_time']} {found_time}"
            else:
                slots["preferred_time"] = found_time

    # 3. Healthcare Duration extraction
    for pattern in _DURATION_PATTERNS:
        match = re.search(pattern, lowered, re.IGNORECASE)
        if match:
            slots["symptom_duration"] = match.group(1).strip()
            slots["duration"] = match.group(1).strip()
            break

    # Overwrite symptom_text if it's a new healthcare symptom query rather than a short follow-up
    _symptom_keywords = [
        "khansi", "zukam", "cold", "cough", "gala", "throat",
        "pet", "stomach", "acidity", "gas", "dast", "loose motion", "vomit",
        "sar dard", "headache", "migraine",
        "skin", "chehra", "pimple", "acne", "khujli", "rash",
        "fever", "bukhar", "temperature", "temp"
    ]
    _is_new_symptom = any(kw in lowered for kw in _symptom_keywords)

    if _is_new_symptom or "symptom_text" not in slots:
        if len(user_message.strip().split()) > 1:
            slots["symptom_text"] = user_message.strip()


    # 4. Crop Name (for Agriculture)
    for crop in _CROPS:
        if re.search(rf"\b{re.escape(crop)}\b", lowered):
            slots["crop"] = crop.capitalize()
            break

    # 5. Affirmation / Negation for healthcare follow-ups
    if lowered in ["haa", "ha", "yes", "haan", "yep"]:
        slots["additional_symptoms"] = True
    elif lowered in ["nahi", "no", "nah", "nahi hai", "na"]:
        slots["additional_symptoms"] = False

    # 6. Save category / intent if known
    if category and category != ServiceCategory.UNKNOWN:
        slots["last_service_category"] = category.value
    if intent and intent not in (TopLevelIntent.UNKNOWN, TopLevelIntent.GENERAL_QUERY):
        slots["last_intent"] = intent.value

    return slots


def apply_context(
    intent: TopLevelIntent,
    category: Optional[ServiceCategory],
    confidence: float,
    user_message: str,
    context: Dict[str, Any],
) -> ContextAdjustment:
    """
    Adjusts intent/category using conversation history and memory slots:
    0. Affirmation to book previous service -> BOOKING intent for previous category
    1. Direct answer to pending clarifying question (e.g. "window") -> High confidence category
    2. Active booking + status check phrasing -> BOOKING_STATUS
    3. Selected service from active screen -> Overrides ambiguous intent
    4. Short follow-up reply -> Carries previous intent & category forward
    """
    booking_id = context.get("booking_id")
    selected_service = context.get("selected_service")
    screen = context.get("screen")
    previous_intent = context.get("previous_intent")
    previous_category = context.get("previous_category")
    existing_slots = context.get("memory_slots", {})
    lowered_msg = user_message.lower().strip()

    # Extract updated memory slots
    memory_slots = extract_memory_slots(
        user_message=user_message,
        existing_slots=existing_slots,
        intent=intent,
        category=category,
    )

    # 0. Check Emergency / Red Flag Symptoms (Healthcare Priority)
    if any(emerg in lowered_msg for emerg in _HEALTHCARE_EMERGENCY_KEYWORDS):
        return ContextAdjustment(
            intent=TopLevelIntent.HEALTHCARE,
            category=ServiceCategory.MEDICINE_INFORMATION,
            confidence=0.99,
            note="context: emergency symptom detected -> HEALTHCARE",
            memory_slots=memory_slots,
        )

    # 1. User wants to proceed with booking for previously discussed service
    if (
        (previous_category or memory_slots.get("last_service_category"))
        and _looks_like_booking_confirmation(user_message)
    ):
        resolved_category = _safe_category(
            previous_category or memory_slots.get("last_service_category")
        )
        return ContextAdjustment(
            intent=TopLevelIntent.BOOKING,
            category=resolved_category,
            confidence=0.95,
            note="context: user confirmed booking request for previous category",
            memory_slots=memory_slots,
        )

    # 2. Answer to pending clarifying question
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
            memory_slots=memory_slots,
        )

    # 3. Active booking status inquiry
    if booking_id and _looks_like_status_check(user_message):
        return ContextAdjustment(
            intent=TopLevelIntent.BOOKING_STATUS,
            category=category,
            confidence=max(confidence, 0.9),
            note="context: active booking_id + status-like phrasing -> BOOKING_STATUS",
            memory_slots=memory_slots,
        )

    # 4. Selected service from screen context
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
                memory_slots=memory_slots,
            )

    # 5. Follow-up continuity for Healthcare / Medicine Information
    if previous_intent in (TopLevelIntent.HEALTHCARE.value, "HEALTHCARE") or previous_category in (ServiceCategory.MEDICINE_INFORMATION.value, "MEDICINE_INFORMATION"):
        if _looks_like_short_followup(user_message):
            return ContextAdjustment(
                intent=TopLevelIntent.HEALTHCARE,
                category=ServiceCategory.MEDICINE_INFORMATION,
                confidence=0.9,
                note=f"context: short healthcare follow-up carried previous context",
                memory_slots=memory_slots,
            )

    # 6. General Short Follow-up continuity
    if (
        previous_intent
        and _looks_like_short_followup(user_message)
        and category is None
        and intent in (TopLevelIntent.GENERAL_QUERY, TopLevelIntent.UNKNOWN)
    ):
        carried_intent = _safe_intent(previous_intent) or intent
        carried_category = _safe_category(previous_category) if previous_category else category
        return ContextAdjustment(
            intent=carried_intent,
            category=carried_category,
            confidence=confidence,
            note=f"context: short follow-up, carried previous_intent={previous_intent}",
            memory_slots=memory_slots,
        )

    # 7. Explicit booking request with a detected category
    lowered_msg = user_message.lower()
    booking_keywords = ["book", "appointment", "slot", "schedule", "order", "reserve", "resrv", "apointment", "bok"]
    if category and category != ServiceCategory.UNKNOWN:
        if any(kw in lowered_msg for kw in booking_keywords):
            return ContextAdjustment(
                intent=TopLevelIntent.BOOKING,
                category=category,
                confidence=0.95,
                note="context: user explicitly requested booking for detected category",
                memory_slots=memory_slots,
            )

    return ContextAdjustment(
        intent=intent,
        category=category,
        confidence=confidence,
        note=None,
        memory_slots=memory_slots,
    )



def _looks_like_booking_confirmation(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _CONFIRMATION_BOOKING_KEYWORDS)


def _resolve_pending_category_answer(
    user_message: str, previous_category: Optional[str]
) -> Optional[ServiceCategory]:
    """
    If the previous turn's category has known expected answer-words (e.g.
    AC_SERVICE expects "split" or "window"), and this message IS one of
    those words, resolve it immediately.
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
    if lowered in answer_words or any(w in lowered.split() for w in answer_words):
        return category
    return None


def _looks_like_status_check(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _STATUS_CHECK_KEYWORDS)


def _looks_like_short_followup(message: str) -> bool:
    lowered = message.strip().lower()
    short_phrases = ["haa", "ha", "yes", "nahi", "no", "3 din se", "kal se", "2 hours", "aaj se", "haan"]
    if lowered in short_phrases or any(p in lowered for p in ["din se", "se", "hours", "ghante"]):
        return True
    return len(lowered.split()) <= 4


def _safe_category(value: str) -> Optional[ServiceCategory]:
    try:
        return ServiceCategory(value)
    except (ValueError, TypeError):
        return None


def _safe_intent(value: str) -> Optional[TopLevelIntent]:
    try:
        return TopLevelIntent(value)
    except (ValueError, TypeError):
        return None


def generate_contextual_suggestions(
    context: Optional[Dict[str, Any]],
    intent: TopLevelIntent,
    category: Optional[ServiceCategory] = None,
    is_escalation: bool = False,
) -> tuple[List[str], List[Dict[str, Any]]]:
    """
    Generates context-aware quick reply chips and action buttons based on:
    1. Active booking state (e.g. "Technician assigned hai")
    2. Current screen (home, service_detail, booking, orders)
    3. Active intent / category domain.
    """
    ctx = context or {}
    screen = ctx.get("screen", "").lower()
    booking_id = ctx.get("booking_id")
    booking_status = ctx.get("booking_status", "").lower()

    quick_replies: List[str] = []
    suggested_actions: List[Dict[str, Any]] = []

    # 1. Escalation / Complaint context
    if is_escalation:
        quick_replies = ["Call 1800-SARVAN", "Request Instant Callback", "Check Ticket Status"]
        suggested_actions = [
            {"title": "Call Helpline", "type": "DIAL", "payload": {"phone": "1800727826"}},
            {"title": "Track Ticket", "type": "NAVIGATE_TICKET", "payload": {}},
        ]
        return quick_replies, suggested_actions

    # 2. Active booking state
    if booking_id or booking_status in ("assigned", "in_progress", "pending"):
        quick_replies = [
            "Call Technician",
            "Track on Live Map",
            "Reschedule Slot",
            "Cancel Booking",
        ]
        suggested_actions = [
            {"title": "Call Technician", "type": "DIAL", "payload": {"booking_id": booking_id}},
            {"title": "Live Map Tracking", "type": "MAP_TRACKING", "payload": {"booking_id": booking_id}},
        ]
        return quick_replies, suggested_actions

    # 3. Domain-specific Quick Replies & Actions
    if intent == TopLevelIntent.POOJA or category in (ServiceCategory.PANDIT, ServiceCategory.POOJA_SAMAGRI):
        quick_replies = [
            "Griha Pravesh Samagri",
            "Book Verified Pandit",
            "Satyanarayan Katha Vidhi",
            "Ask Muhurat Timing",
        ]
        suggested_actions = [
            {"title": "Book Pandit Ji", "type": "BOOK_SERVICE", "payload": {"category": "PANDIT"}},
            {"title": "Order Samagri Kit", "type": "ORDER_KIT", "payload": {"category": "POOJA_SAMAGRI"}},
        ]
    elif intent == TopLevelIntent.AGRICULTURE or category in (
        ServiceCategory.SOIL_TESTING, ServiceCategory.TRACTOR, ServiceCategory.AGRI_EXPERT
    ):
        quick_replies = [
            "Soil Health Test (â‚¹299)",
            "Book Tractor (â‚¹650/hr)",
            "Patte Par Daag Remedy",
            "Talk to Agri Expert",
        ]
        suggested_actions = [
            {"title": "Book Soil Test", "type": "BOOK_SERVICE", "payload": {"category": "SOIL_TESTING"}},
            {"title": "Rent Machinery", "type": "BOOK_SERVICE", "payload": {"category": "TRACTOR"}},
        ]
    elif intent == TopLevelIntent.HEALTHCARE or category in (
        ServiceCategory.DOCTOR, ServiceCategory.NURSE, ServiceCategory.LAB, ServiceCategory.MEDICINE_INFORMATION
    ):
        quick_replies = [
            "Consult Doctor (â‚¹349)",
            "Book Home Nurse",
            "Home Blood Test",
            "Emergency Helpline 108",
        ]
        suggested_actions = [
            {"title": "Doctor Tele-Consult", "type": "BOOK_DOCTOR", "payload": {"category": "DOCTOR"}},
            {"title": "Book Lab Test", "type": "BOOK_LAB", "payload": {"category": "LAB"}},
        ]
    elif category == ServiceCategory.AC_SERVICE or intent == TopLevelIntent.HOME_REPAIR:
        quick_replies = [
            "Book AC Deep Clean (â‚¹499)",
            "Check DIY Troubleshooting",
            "Gas Leakage Check",
            "Compare AC Packages",
        ]
        suggested_actions = [
            {"title": "Book AC Inspection", "type": "BOOK_SERVICE", "payload": {"category": "AC_SERVICE"}},
            {"title": "View Rate Card", "type": "VIEW_RATE_CARD", "payload": {"category": "AC_SERVICE"}},
        ]
    elif category == ServiceCategory.SALON:
        quick_replies = [
            "Dry Skin Care Tips",
            "Book Cleanup / Facial",
            "Hair Fall Routine",
            "Doorstep Salon Services",
        ]
        suggested_actions = [
            {"title": "Book Salon Visit", "type": "BOOK_SERVICE", "payload": {"category": "SALON"}},
        ]
    elif screen == "home":
        quick_replies = [
            "Book AC Repair",
            "Plumber / Electrician",
            "Pooja Guidance & Pandit",
            "Fasal Rog & Agriculture",
        ]
        suggested_actions = [
            {"title": "Explore Services", "type": "NAVIGATE_SERVICES", "payload": {}},
        ]
    else:
        quick_replies = [
            "Explore All Services",
            "Talk to Support",
            "Book Doorstep Repair",
        ]
        suggested_actions = [
            {"title": "Explore Services", "type": "NAVIGATE_SERVICES", "payload": {}},
        ]

    return quick_replies, suggested_actions


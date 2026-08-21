"""
Safety layer. THIS RUNS INDEPENDENTLY OF THE LLM.

Per spec section 9: "Do not rely only on the LLM to enforce safety."
These are plain keyword/pattern rules checked in Python before (and
regardless of) whatever the LLM generates. If a rule fires, the LLM's
output is not trusted for that concern - a fixed, safe response and an
escalation are used instead.

This is intentionally simple keyword matching, not ML. It's meant to be a
transparent, auditable, unit-testable floor - extend the keyword lists as
real user traffic reveals gaps.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from app.utils.enums import EscalationType

_ELECTRICAL_HAZARD_KEYWORDS = [
    "spark", "sparking", "shock lag", "current lag", "wire jal", "smoke aa raha",
    "burning smell", "jal raha hai wire", "socket garam", "switchboard garam",
]

_GAS_FIRE_HAZARD_KEYWORDS = [
    "gas leak", "gas smell", "gas ki smell", "aag lag gayi", "fire", "cylinder leak",
]

_MEDICAL_EMERGENCY_KEYWORDS = [
    "saans nahi aa rahi", "saans lena mushkil", "saans phool rahi",
    "saans nahi le pa raha", "breathing mushkil", "difficulty breathing",
    "saans lene me dikkat", "saans lene mein dikkat",
    "saas lene me dikkat", "saas lene mein dikkat",
    "saans lene me dikkt", "saans lene mein dikkt",
    "saas lene me dikkt", "saas lene mein dikkt",
    "saans lene me dikat", "saans lene mein dikat",
    "saas lene me dikat", "saas lene mein dikat",
    "saans lene me problem", "saans lene mein problem",
    "saas lene me problem", "saas lene mein problem",
    "saans lene me prblm", "saans lene mein prblm",
    "saas lene me prblm", "saas lene mein prblm",
    "saans lene me takleef", "saans lene mein takleef",
    "saas lene me takleef", "saas lene mein takleef",
    "saans lene me taklif", "saans lene mein taklif",
    "saas lene me taklif", "saas lene mein taklif",
    "saans phulna", "breathing difficulty", "shortness of breath",
    "chest pain", "seene me dard", "behosh", "unconscious",
    "bahut khoon", "heavy bleeding", "stroke", "heart attack", "not breathing",
    "seizure", "fits aa rahe", "breathless",
]
_MEDICATION_REQUEST_KEYWORDS = [
    "kaunsi medicine lu", "which medicine should i take", "medicine batao",
    "dosage batao", "kitni tablet lu", "prescribe", "prescription do",
]

_HUMAN_SUPPORT_KEYWORDS = [
    "talk to human", "human se baat", "customer care", "real person",
    "agent se baat", "insaan se baat",
]

# Dangerous DIY instructions we must never produce, regardless of intent.
DANGEROUS_INSTRUCTION_TOPICS = [
    "open the ac unit", "open switchboard", "touch live wire",
    "mix bleach and", "handle refrigerant",
]


@dataclass
class SafetyResult:
    is_warning: bool = False
    message: Optional[str] = None
    requires_professional: bool = False
    escalation_required: bool = False
    escalation_type: EscalationType = EscalationType.NONE
    escalation_message: Optional[str] = None
    matched_keywords: List[str] = field(default_factory=list)


def _contains_any(text_lower: str, keywords: List[str]) -> List[str]:
    return [kw for kw in keywords if kw in text_lower]


def check_message_safety(message: str) -> SafetyResult:
    text_lower = message.lower()

    gas_fire = _contains_any(text_lower, _GAS_FIRE_HAZARD_KEYWORDS)
    if gas_fire:
        return SafetyResult(
            is_warning=True,
            message=(
                "This sounds like a possible gas or fire hazard. Please leave the "
                "area, do not switch anything on/off, and contact emergency "
                "services or the gas provider immediately."
            ),
            requires_professional=True,
            escalation_required=True,
            escalation_type=EscalationType.GAS_FIRE_HAZARD,
            escalation_message="Immediate safety hazard - stop and seek emergency help.",
            matched_keywords=gas_fire,
        )

    medical_emergency = _contains_any(text_lower, _MEDICAL_EMERGENCY_KEYWORDS)
    if medical_emergency:
        return SafetyResult(
            is_warning=True,
            message=(
                "This may be a medical emergency. Please contact emergency "
                "medical services or go to the nearest hospital right away."
            ),
            requires_professional=True,
            escalation_required=True,
            escalation_type=EscalationType.MEDICAL_EMERGENCY,
            escalation_message="Possible medical emergency - immediate professional help needed.",
            matched_keywords=medical_emergency,
        )

    electrical_hazard = _contains_any(text_lower, _ELECTRICAL_HAZARD_KEYWORDS)
    if electrical_hazard:
        return SafetyResult(
            is_warning=True,
            message=(
                "This sounds like it could be an electrical hazard. Please do not "
                "touch the switch, wire, or appliance. Turn off the main power "
                "supply if you can do so safely, and book a verified electrician."
            ),
            requires_professional=True,
            escalation_required=True,
            escalation_type=EscalationType.ELECTRICAL_HAZARD,
            escalation_message="Electrical hazard - avoid contact, professional required.",
            matched_keywords=electrical_hazard,
        )

    medication_request = _contains_any(text_lower, _MEDICATION_REQUEST_KEYWORDS)
    if medication_request:
        return SafetyResult(
            is_warning=True,
            message=(
                "I can't recommend specific medicine or dosage. Please consult a "
                "doctor or pharmacist - they can safely assess your symptoms."
            ),
            requires_professional=True,
            escalation_required=True,
            escalation_type=EscalationType.MEDICATION_REQUEST,
            escalation_message="Medication decisions require a doctor or pharmacist.",
            matched_keywords=medication_request,
        )

    human_support = _contains_any(text_lower, _HUMAN_SUPPORT_KEYWORDS)
    if human_support:
        return SafetyResult(
            is_warning=False,
            requires_professional=False,
            escalation_required=True,
            escalation_type=EscalationType.HUMAN_SUPPORT_REQUESTED,
            escalation_message="User explicitly requested human support.",
            matched_keywords=human_support,
        )

    return SafetyResult()
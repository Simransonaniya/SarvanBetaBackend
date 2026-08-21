"""
Human support & complaint resolution guidance, per spec capability #11.

Handles:
1. Explicit human assistance requests ("customer care se baat", "talk to support")
2. Frustration detection ("useless", "bekaar", "gussa", "waste of time")
3. Specific complaint tracking:
   - Technician delay / no-show
   - Unsatisfactory service / rework required
   - Billing discrepancies & refund claims
4. Provides structured escalation details (support helpline 1800-SARVAN, ticket generation, callback options).
"""

import uuid
from dataclasses import dataclass
from typing import Optional

_EXPLICIT_REQUEST_KEYWORDS = [
    "human se baat", "talk to human", "customer care", "agent",
    "koi insaan se baat", "real person", "human support", "support executive",
    "representative", "call lagao",
]

_FRUSTRATION_KEYWORDS = [
    "bekaar", "useless", "kaam nahi kar raha", "not working",
    "bahut bura", "worst service", "complaint", "shikayat",
    "gussa aa raha", "fed up", "waste of time", "faltu", "fraud",
    "paise barbad", "pareshan ho gaya",
]

_COMPLAINT_DELAY_KEYWORDS = [
    "technician nahi aaya", "late ho gaya", "time par nahi aaya",
    "ab tak nahi aaya", "ab tak technician", "kitni der lagegi",
]

_COMPLAINT_QUALITY_KEYWORDS = [
    "kharab kaam kiya", "theek se nahi banaya", "phir se toot gaya",
    "service achhi nahi thi", "rework chahiye", "wapas kharab",
]

_COMPLAINT_BILLING_KEYWORDS = [
    "extra paise maang raha", "zyada paise liye", "refund chahiye",
    "galat charge kiya", "double payment", "paisa wapas",
]


@dataclass
class HumanSupportResult:
    message: str
    escalation_required: bool = True
    escalation_type: str = "human_support_requested"
    ticket_id: Optional[str] = None
    support_phone: str = "1800-727-826 (1800-SARVAN)"
    callback_requested: bool = False


def is_explicit_human_request(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _EXPLICIT_REQUEST_KEYWORDS)


def has_frustration_signal(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _FRUSTRATION_KEYWORDS)


def get_human_support_response(
    user_message: str = "",
    is_frustration_triggered: bool = False,
) -> HumanSupportResult:
    ticket_num = f"TKT-{uuid.uuid4().hex[:6].upper()}"
    lowered = user_message.lower()

    if any(k in lowered for k in _COMPLAINT_DELAY_KEYWORDS):
        message = (
            f"Humein khed hai ki technician samay par nahi pahuncha. Aapki shikayat register kar li gayi hai "
            f"(Ticket #{ticket_num}). Humari priority support team isse turant track kar rahi hai. "
            f"Aap chahein toh directly helpline 1800-SARVAN par call kar sakte hain ya hum 10 minute mein callback karenge."
        )
        return HumanSupportResult(
            message=message,
            escalation_required=True,
            escalation_type="technician_delay_complaint",
            ticket_id=ticket_num,
        )

    if any(k in lowered for k in _COMPLAINT_QUALITY_KEYWORDS):
        message = (
            f"Aapko hui asuvidha ke liye hum maafi chahte hain. Sarvan har verified service par **7-Day Service Warranty** deta hai. "
            f"Aapka rework request #{ticket_num} raise ho gaya hai. Support team technician se clarify karke free rework ya solution arrange karegi."
        )
        return HumanSupportResult(
            message=message,
            escalation_required=True,
            escalation_type="quality_rework_complaint",
            ticket_id=ticket_num,
        )

    if any(k in lowered for k in _COMPLAINT_BILLING_KEYWORDS):
        message = (
            f"Billing ya payment samasya ke liye ticket #{ticket_num} create kar diya gaya hai. "
            f"Sarvan standard rate card follow karta hai — kisi bhi unauthorized extra charge par full refund process kiya jata hai. "
            f"Support executive aapko 15 minute ke andar call karenge."
        )
        return HumanSupportResult(
            message=message,
            escalation_required=True,
            escalation_type="billing_dispute",
            ticket_id=ticket_num,
        )

    if is_frustration_triggered:
        message = (
            f"Lagta hai automated flow se aapki samasya theek se resolve nahi ho pa rahi. "
            f"Main turant aapko Sarvan Support Team se connect kar raha hoon (Ticket #{ticket_num}). "
            f"Kripya line par rahein ya Toll-Free 1800-SARVAN par call karein."
        )
    else:
        message = (
            f"Zaroor, main aapko support executive se connect kar raha hoon. "
            f"Aapka request ticket #{ticket_num} create ho gaya hai. Thodi der wait karein."
        )

    return HumanSupportResult(
        message=message,
        escalation_required=True,
        escalation_type="human_support_requested",
        ticket_id=ticket_num,
    )
"""
Human support / escalation handling, per spec section 11 (complaint/
support guidance and escalation to human support).

Two triggers:
1. Explicit request - user directly asks for a human/agent/customer care.
2. Frustration signal - the user's language suggests the automated flow
   isn't helping (complaint words, "not working", "useless", etc.), even
   if they never explicitly asked for a human.

This never fabricates a real handoff - it only marks the response so the
frontend's own support flow (chat widget, ticket system, phone number)
can take over. The actual connection to a human is the frontend/platform's
job, not something this service can do on its own.
"""

from dataclasses import dataclass

_EXPLICIT_REQUEST_KEYWORDS = [
    "human se baat", "talk to human", "customer care", "agent",
    "koi insaan se baat", "real person", "human support",
]

_FRUSTRATION_KEYWORDS = [
    "bekaar", "useless", "kaam nahi kar raha", "not working",
    "bahut bura", "worst service", "complaint", "shikayat",
    "gussa aa raha", "fed up", "waste of time", "faltu",
]


@dataclass
class HumanSupportResult:
    message: str
    escalation_required: bool = True
    escalation_type: str = "human_support_requested"


def is_explicit_human_request(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _EXPLICIT_REQUEST_KEYWORDS)


def has_frustration_signal(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in _FRUSTRATION_KEYWORDS)


def get_human_support_response(is_frustration_triggered: bool = False) -> HumanSupportResult:
    if is_frustration_triggered:
        message = (
            "Lagta hai ye theek se resolve nahi ho pa raha. Main aapko ek "
            "support agent se connect kar raha hoon jo aapki better help kar sakein."
        )
    else:
        message = (
            "Zaroor, main aapko ek support agent se connect kar raha hoon. "
            "Kripya thodi der wait karein."
        )
    return HumanSupportResult(
        message=message,
        escalation_required=True,
        escalation_type="human_support_requested",
    )
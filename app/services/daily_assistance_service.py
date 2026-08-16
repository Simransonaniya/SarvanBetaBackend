"""
Daily assistance handling, per spec section 15: medicine pickup, grocery,
document delivery, hospital pickup/drop, bill payment, queue assistance.

Collects required information (location, timing, item/request details)
before handing off to booking - never invents pricing or fabricates a
real request, just prepares the details a real service would need.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from app.utils.enums import ServiceCategory

_REQUIRED_DETAILS: Dict[ServiceCategory, List[str]] = {
    ServiceCategory.GROCERY: ["Item list", "Delivery location", "Preferred delivery time"],
    ServiceCategory.DELIVERY: [
        "What needs to be delivered", "Pickup location", "Drop location", "Preferred time",
    ],
    ServiceCategory.BILL_PAYMENT: [
        "Which bill (electricity/water/gas/etc)", "Amount (if known)", "Due date",
    ],
    ServiceCategory.PICKUP_DROP: ["Pickup location", "Drop location", "Preferred time"],
    ServiceCategory.QUEUE_ASSISTANCE: ["Which office/service", "Location", "Preferred time"],
}

_MESSAGES: Dict[ServiceCategory, str] = {
    ServiceCategory.GROCERY: (
        "Grocery request ke liye mujhe ye batayein: {details}. Ye details milte hi "
        "main aapko delivery service se connect kar sakta hoon."
    ),
    ServiceCategory.DELIVERY: (
        "Delivery request ke liye mujhe ye batayein: {details}. Fir main aapko "
        "delivery service se connect kar dunga."
    ),
    ServiceCategory.BILL_PAYMENT: (
        "Bill payment assistance ke liye ye batayein: {details}. Main aapko bill "
        "payment service se connect kar sakta hoon."
    ),
    ServiceCategory.PICKUP_DROP: (
        "Pickup/drop request ke liye ye batayein: {details}. Fir main aapko service "
        "se connect kar dunga."
    ),
    ServiceCategory.QUEUE_ASSISTANCE: (
        "Queue assistance ke liye ye batayein: {details}. Main aapko is service se "
        "connect kar sakta hoon."
    ),
}


@dataclass
class DailyAssistanceGuidance:
    message: str
    required_details: List[str] = field(default_factory=list)


def get_daily_assistance_guidance(category: Optional[ServiceCategory]) -> DailyAssistanceGuidance:
    """
    Returns a message asking for the specific details needed for this
    category of daily assistance. Falls back to a general "what do you
    need?" prompt if category wasn't resolved.
    """
    if category is None or category not in _REQUIRED_DETAILS:
        return DailyAssistanceGuidance(
            message=(
                "Main aapki daily assistance mein help kar sakta hoon - grocery, "
                "delivery, bill payment, pickup/drop, ya queue assistance. Aapko kya chahiye?"
            ),
            required_details=[],
        )

    details = _REQUIRED_DETAILS[category]
    return DailyAssistanceGuidance(
        message=_MESSAGES[category].format(details=", ".join(details)),
        required_details=details,
    )
"""
Turns a detected (intent, category) pair into a user-facing service
recommendation card. Purely deterministic - no LLM involved, so labels
and reasons are always predictable and testable.
"""

from typing import List, Optional

from app.schemas.chat import ServiceRecommendationOut
from app.utils.enums import ServiceCategory

_CATEGORY_LABELS = {
    ServiceCategory.AC_SERVICE: "AC Service",
    ServiceCategory.ELECTRICIAN: "Electrician",
    ServiceCategory.PLUMBER: "Plumber",
    ServiceCategory.RO_SERVICE: "RO Service",
    ServiceCategory.APPLIANCE_REPAIR: "Appliance Repair",
    ServiceCategory.WATERPROOFING: "Waterproofing",
    ServiceCategory.DOCTOR: "Doctor Consultation",
    ServiceCategory.NURSE: "Home Nursing",
    ServiceCategory.LAB: "Lab Test",
    ServiceCategory.SALON: "Salon",
    ServiceCategory.PANDIT: "Pandit Booking",
    ServiceCategory.POOJA_SAMAGRI: "Pooja Samagri",
    ServiceCategory.SOIL_TESTING: "Soil Testing",
    ServiceCategory.TRACTOR: "Tractor Service",
    ServiceCategory.AGRI_EXPERT: "Agriculture Expert",
    ServiceCategory.MEDICINE_INFORMATION: "Medicine Information",
    ServiceCategory.DELIVERY: "Delivery",
    ServiceCategory.GROCERY: "Grocery",
    ServiceCategory.PICKUP_DROP: "Pickup / Drop",
    ServiceCategory.BILL_PAYMENT: "Bill Payment Assistance",
    ServiceCategory.QUEUE_ASSISTANCE: "Queue Assistance",
}

_CATEGORY_REASONS = {
    ServiceCategory.AC_SERVICE: "Self-help checks didn't fully resolve the cooling issue.",
    ServiceCategory.ELECTRICIAN: "This involves electrical wiring/switches, which needs a professional.",
    ServiceCategory.PLUMBER: "This is a plumbing issue that typically needs a professional visit.",
    ServiceCategory.DOCTOR: "A doctor can properly assess your symptoms.",
    ServiceCategory.AGRI_EXPERT: "An expert can give a reliable assessment of your crop issue.",
    ServiceCategory.PANDIT: "A pandit can guide you on the ceremony and exact muhurat.",
}


def build_recommendation(category: Optional[ServiceCategory]) -> List[ServiceRecommendationOut]:
    if category is None or category == ServiceCategory.UNKNOWN:
        return []

    label = _CATEGORY_LABELS.get(category, category.value.replace("_", " ").title())
    reason = _CATEGORY_REASONS.get(category, "Based on what you've described, this service fits best.")

    return [ServiceRecommendationOut(category=category, label=label, reason=reason)]

"""
Service recommendation, pricing transparency, and service comparison,
per spec capability #3 & #10.

Deterministic and transparent:
- Suggests primary service categories with rationale
- Provides upfront pricing breakdown (inspection fee, base starting price, rate card policies)
- Delivers side-by-side service comparison cards to help users pick the right package
"""

from typing import List, Optional

from app.schemas.chat import PricingInfoOut, ServiceComparisonOut, ServiceRecommendationOut
from app.utils.enums import ServiceCategory

_CATEGORY_LABELS = {
    ServiceCategory.AC_SERVICE: "AC Service & Repair",
    ServiceCategory.ELECTRICIAN: "Electrician",
    ServiceCategory.PLUMBER: "Plumber",
    ServiceCategory.RO_SERVICE: "RO Water Purifier Service",
    ServiceCategory.APPLIANCE_REPAIR: "Appliance Repair",
    ServiceCategory.WATERPROOFING: "Waterproofing & Seelan Treatment",
    ServiceCategory.DOCTOR: "Doctor Consultation",
    ServiceCategory.NURSE: "Home Nursing & Care",
    ServiceCategory.LAB: "Diagnostic Lab Test",
    ServiceCategory.SALON: "Salon & Grooming",
    ServiceCategory.PANDIT: "Pandit Booking",
    ServiceCategory.POOJA_SAMAGRI: "Pooja Samagri Kit",
    ServiceCategory.SOIL_TESTING: "Soil Health Testing",
    ServiceCategory.TRACTOR: "Tractor & Machinery Service",
    ServiceCategory.AGRI_EXPERT: "Agriculture Expert Advisory",
    ServiceCategory.MEDICINE_INFORMATION: "Medicine Information",
    ServiceCategory.DELIVERY: "Delivery",
    ServiceCategory.GROCERY: "Grocery & Kirana",
    ServiceCategory.PICKUP_DROP: "Pickup / Drop",
    ServiceCategory.BILL_PAYMENT: "Bill Payment Assistance",
    ServiceCategory.QUEUE_ASSISTANCE: "Queue Assistance",
}

_CATEGORY_REASONS = {
    ServiceCategory.AC_SERVICE: "Self-help checks didn't fully resolve the cooling/airflow issue.",
    ServiceCategory.ELECTRICIAN: "This involves electrical wiring/switches, which needs a verified professional.",
    ServiceCategory.PLUMBER: "This is a plumbing issue that requires specialized tools and doorstep visit.",
    ServiceCategory.DOCTOR: "A qualified doctor can properly assess your health symptoms and advise safely.",
    ServiceCategory.AGRI_EXPERT: "A certified agronomist can diagnose crop health and soil balance reliably.",
    ServiceCategory.PANDIT: "A knowledgeable pandit can guide you on the ceremony, muhurat, and rituals.",
    ServiceCategory.SOIL_TESTING: "Accurate N-P-K & pH testing prevents fertilizer wastage and boosts harvest.",
    ServiceCategory.TRACTOR: "Verified local tractor operators with ploughing/rotavator equipment.",
    ServiceCategory.SALON: "Hygienic doorstep salon and skincare treatments by certified beauticians.",
}

_PRICING_CATALOG = {
    ServiceCategory.AC_SERVICE: PricingInfoOut(
        starting_price=399.0,
        inspection_charge=149.0,
        pricing_terms="Inspection charge of ₹149 adjusted in final repair bill. Standard rate card for spare parts.",
    ),
    ServiceCategory.ELECTRICIAN: PricingInfoOut(
        starting_price=149.0,
        inspection_charge=99.0,
        pricing_terms="Visiting fee ₹99 includes minor diagnosis. Fixed rate card for switches, wiring, and fixtures.",
    ),
    ServiceCategory.PLUMBER: PricingInfoOut(
        starting_price=149.0,
        inspection_charge=99.0,
        pricing_terms="Visiting charge ₹99. Detailed quotation provided before starting work.",
    ),
    ServiceCategory.RO_SERVICE: PricingInfoOut(
        starting_price=299.0,
        inspection_charge=99.0,
        pricing_terms="Filter replacement and membrane service as per genuine brand pricing.",
    ),
    ServiceCategory.APPLIANCE_REPAIR: PricingInfoOut(
        starting_price=249.0,
        inspection_charge=149.0,
        pricing_terms="Covers washing machine, refrigerator, microwave, and geyser inspection.",
    ),
    ServiceCategory.DOCTOR: PricingInfoOut(
        starting_price=349.0,
        inspection_charge=0.0,
        pricing_terms="Verified MD/MBBS tele-consultation with digital prescription and 3-day free follow-up.",
    ),
    ServiceCategory.NURSE: PricingInfoOut(
        starting_price=199.0,
        inspection_charge=0.0,
        pricing_terms="Certified nurse visit for injections, wound dressings, vitals check, or IV therapy.",
    ),
    ServiceCategory.LAB: PricingInfoOut(
        starting_price=199.0,
        inspection_charge=0.0,
        pricing_terms="NABL accredited labs with free home sample collection and report within 24 hours.",
    ),
    ServiceCategory.PANDIT: PricingInfoOut(
        starting_price=1100.0,
        inspection_charge=0.0,
        pricing_terms="Pandit ji dakshina and vidhi execution included. No hidden charges.",
    ),
    ServiceCategory.POOJA_SAMAGRI: PricingInfoOut(
        starting_price=499.0,
        inspection_charge=0.0,
        pricing_terms="Complete authentic 100% pure samagri kit packed for your specific ritual.",
    ),
    ServiceCategory.SOIL_TESTING: PricingInfoOut(
        starting_price=299.0,
        inspection_charge=0.0,
        pricing_terms="12-parameter soil health report (N, P, K, pH, Zinc, Organic Carbon) in 3 days.",
    ),
    ServiceCategory.TRACTOR: PricingInfoOut(
        starting_price=650.0,
        inspection_charge=0.0,
        pricing_terms="Hourly rate includes tractor, fuel/diesel, and experienced driver operator.",
    ),
    ServiceCategory.SALON: PricingInfoOut(
        starting_price=299.0,
        inspection_charge=0.0,
        pricing_terms="Single-use disposable kit and branded beauty products with strict hygiene.",
    ),
}

_COMPARISONS_CATALOG = {
    ServiceCategory.AC_SERVICE: [
        ServiceComparisonOut(
            service_name="AC Jet Foam Wash (Deep Clean)",
            description="High-pressure foam cleaning for indoor and outdoor coils. Boosts cooling and saves power.",
            starting_price=499.0,
            ideal_for="Seasonal maintenance & low cooling",
        ),
        ServiceComparisonOut(
            service_name="AC Repair & Inspection",
            description="Diagnosis of water leakage, noise, compressor cut-off, or electrical issues.",
            starting_price=299.0,
            ideal_for="Faulty operation or error codes",
        ),
        ServiceComparisonOut(
            service_name="Complete AC Gas Refill",
            description="Nitrogen leak testing followed by 100% pure refrigerant refill with 60-day warranty.",
            starting_price=1800.0,
            ideal_for="Zero cooling due to refrigerant leakage",
        ),
    ],
    ServiceCategory.PANDIT: [
        ServiceComparisonOut(
            service_name="Pandit Booking (Vidhi Only)",
            description="Experienced Pandit arrives for auspicious muhurat pooja execution.",
            starting_price=1100.0,
            ideal_for="Families arranging their own samagri",
        ),
        ServiceComparisonOut(
            service_name="All-Inclusive Puja Package (Pandit + Samagri)",
            description="Pandit ji + complete 35-item authentic samagri kit delivered directly to your doorstep.",
            starting_price=2499.0,
            ideal_for="Hassle-free ceremony without market runs",
        ),
    ],
    ServiceCategory.DOCTOR: [
        ServiceComparisonOut(
            service_name="Online Video/Audio Consult",
            description="Connect in 15 mins with a general physician for quick prescription and advice.",
            starting_price=349.0,
            ideal_for="Non-emergency symptoms, cold, fever, second opinion",
        ),
        ServiceComparisonOut(
            service_name="Doctor Home Visit",
            description="Doctor visits patient at home for physical examination and detailed checkup.",
            starting_price=799.0,
            ideal_for="Elderly patients or severe mobility issues",
        ),
    ],
    ServiceCategory.SOIL_TESTING: [
        ServiceComparisonOut(
            service_name="Basic Soil Health Test (NPK + pH)",
            description="Checks soil acidity and primary nutrients to avoid over-purchasing urea.",
            starting_price=299.0,
            ideal_for="Pre-sowing routine field check",
        ),
        ServiceComparisonOut(
            service_name="Comprehensive Micro-Nutrient Test (12 Parameters)",
            description="Checks N, P, K, Carbon, Zinc, Boron, Iron, Manganese, and EC levels with crop advisory.",
            starting_price=699.0,
            ideal_for="High-value horticulture and repeat crop issues",
        ),
    ],
}


def build_recommendation(category: Optional[ServiceCategory]) -> List[ServiceRecommendationOut]:
    if category is None or category == ServiceCategory.UNKNOWN:
        return []

    label = _CATEGORY_LABELS.get(category, category.value.replace("_", " ").title())
    reason = _CATEGORY_REASONS.get(category, "Based on what you've described, this service fits best.")

    return [ServiceRecommendationOut(category=category, label=label, reason=reason)]


def build_pricing_info(category: Optional[ServiceCategory]) -> Optional[PricingInfoOut]:
    if category is None:
        return None
    return _PRICING_CATALOG.get(category)


def build_service_comparison(category: Optional[ServiceCategory]) -> List[ServiceComparisonOut]:
    if category is None:
        return []
    return _COMPARISONS_CATALOG.get(category, [])


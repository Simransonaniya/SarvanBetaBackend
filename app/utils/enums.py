"""
Central place for every intent / category / language / rating enum.

Why this file exists: the spec explicitly says "make this configurable
rather than scattering strings everywhere." Every service, schema, and
route imports from here instead of writing raw strings like "AC_SERVICE".
"""

from enum import Enum


class TopLevelIntent(str, Enum):
    HOME_REPAIR = "HOME_REPAIR"
    HEALTHCARE = "HEALTHCARE"
    AGRICULTURE = "AGRICULTURE"
    POOJA = "POOJA"
    SKINCARE_BEAUTY = "SKINCARE_BEAUTY"
    AYURVEDA_WELLNESS = "AYURVEDA_WELLNESS"
    DAILY_ASSISTANCE = "DAILY_ASSISTANCE"
    SERVICE_DISCOVERY = "SERVICE_DISCOVERY"
    BOOKING = "BOOKING"
    BOOKING_STATUS = "BOOKING_STATUS"
    HUMAN_SUPPORT = "HUMAN_SUPPORT"
    GENERAL_QUERY = "GENERAL_QUERY"
    UNKNOWN = "UNKNOWN"


class ServiceCategory(str, Enum):
    AC_SERVICE = "AC_SERVICE"
    ELECTRICIAN = "ELECTRICIAN"
    PLUMBER = "PLUMBER"
    RO_SERVICE = "RO_SERVICE"
    APPLIANCE_REPAIR = "APPLIANCE_REPAIR"
    WATERPROOFING = "WATERPROOFING"
    DOCTOR = "DOCTOR"
    NURSE = "NURSE"
    LAB = "LAB"
    SALON = "SALON"
    PANDIT = "PANDIT"
    POOJA_SAMAGRI = "POOJA_SAMAGRI"
    SOIL_TESTING = "SOIL_TESTING"
    TRACTOR = "TRACTOR"
    AGRI_EXPERT = "AGRI_EXPERT"
    MEDICINE_INFORMATION = "MEDICINE_INFORMATION"
    DELIVERY = "DELIVERY"
    GROCERY = "GROCERY"
    PICKUP_DROP = "PICKUP_DROP"
    BILL_PAYMENT = "BILL_PAYMENT"
    QUEUE_ASSISTANCE = "QUEUE_ASSISTANCE"
    UNKNOWN = "UNKNOWN"


class Language(str, Enum):
    HINDI = "hindi"
    HINGLISH = "hinglish"
    ENGLISH = "english"


class FeedbackRating(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"


class EscalationType(str, Enum):
    NONE = "none"
    ELECTRICAL_HAZARD = "electrical_hazard"
    GAS_FIRE_HAZARD = "gas_fire_hazard"
    MEDICAL_EMERGENCY = "medical_emergency"
    MEDICATION_REQUEST = "medication_request"
    UNKNOWN_HIGH_RISK = "unknown_high_risk"
    HUMAN_SUPPORT_REQUESTED = "human_support_requested"


class BookingStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

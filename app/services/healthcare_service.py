"""
Healthcare specialized handling, per spec section 10.

Hard rule enforced here (independent of whatever the LLM might generate):
never present medicine names, dosages, or a diagnosis. This module always
routes toward a doctor/pharmacist for anything beyond general education.
"""

from dataclasses import dataclass
from typing import List

GENERAL_FEVER_INFO = (
    "Fever is generally a sign the body is responding to some kind of "
    "infection or illness. It's not possible to safely tell you which "
    "medicine to take without a proper assessment."
)

WARNING_SIGNS = [
    "Fever lasting more than 2-3 days",
    "Very high fever",
    "Fever in an infant",
    "Difficulty breathing or chest pain",
    "Confusion or a stiff neck",
    "Any symptom that feels severe or unusual",
]


@dataclass
class HealthcareGuidance:
    message: str
    warning_signs: List[str]
    recommend_doctor: bool = True


def get_medication_request_guidance() -> HealthcareGuidance:
    return HealthcareGuidance(
        message=(
            "I can't recommend or prescribe specific medicine - that needs a "
            "proper assessment by a doctor or pharmacist. I can share general "
            "information and help you book a doctor consultation."
        ),
        warning_signs=WARNING_SIGNS,
        recommend_doctor=True,
    )


def get_general_symptom_guidance(symptom_keyword: str = "fever") -> HealthcareGuidance:
    return HealthcareGuidance(
        message=GENERAL_FEVER_INFO if "fever" in symptom_keyword.lower() else (
            "Here is some general information, not a diagnosis. For anything "
            "beyond general guidance, please consult a doctor."
        ),
        warning_signs=WARNING_SIGNS,
        recommend_doctor=True,
    )

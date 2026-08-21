"""
Healthcare specialized guidance, per spec capability #9.

Enforces strict medical safety boundaries:
- Never prescribes medicine names, dosages, or definitive diagnosis.
- Provides cautious, general wellness and symptom education.
- Navigates users to verified healthcare services:
  1. Doctor Consultation (General Physician / Specialists)
  2. Diagnostic Lab Tests (Blood, Sugar, Thyroid, Urine)
  3. Home Nursing (Injections, Dressings, Elder care, IV support)
- Emergency red flags provide immediate hotline advice (108 / 112).
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

EMERGENCY_RED_FLAGS = [
    "Difficulty breathing (saas lene mein takleef)",
    "Severe chest pain or pressure (seene mein tez dard)",
    "Fainting / Unconsciousness (behoshi)",
    "Severe blood loss (zyada khoon behna)",
    "Fever in an infant under 3 months",
    "Sudden weakness, confusion, or slurred speech",
]

EMERGENCY_SYMPTOM_KEYWORDS = [
    "saans lene me dikkat", "saans lene mein takleef", "saans nahi aa rahi",
    "shortness of breath", "breathing difficulty", "cant breathe", "can't breathe",
    "chest pain", "seene me dard", "seene mein dard", "unconscious", "behoshi",
    "behosh", "bahut khoon", "heavy bleeding",
]

SYMPTOM_GUIDANCE_CATALOG: Dict[str, Dict[str, Any]] = {
    "fever": {
        "title": "Bukhar (Fever) Guidance",
        "info": (
            "Bukhar aam taur par shareer ka infection se ladne ka natural response hota hai. "
            "Paryapt aaram karein aur hydrated rahein (ORS, nariyal paani, ya gunguna paani piyein). "
            "Bina doctor ke paramarsh ke koi dawa na lein."
        ),
        "warning_signs": ["Bukhar 3 din se zyada rehna", "103°F se zyada tez bukhar", "Saas lene mein takleef ya gale mein dard"],
        "recommended_services": ["Doctor Consultation", "Complete Blood Count (CBC) Lab Test"],
    },
    "cough_cold": {
        "title": "Khansi & Zukam (Cough & Cold)",
        "info": (
            "Mausam badalne par viral sardi-khansi aam hai. Gunguna paani piyein, namak ke paani ke garare "
            "karein aur steam (bhaap) lein. Dawa ki jankari ya prescription ke liye doctor se consult karein."
        ),
        "warning_signs": ["Khansi mein khoon aana", "10 din se zyada khansi rehna", "Chhati mein tez dard"],
        "recommended_services": ["General Physician Consultation"],
    },
    "acidity_stomach": {
        "title": "Pet Dard / Acidity (Stomach & Digestion)",
        "info": (
            "Halka, supaachya khana (khichdi, dahi) lein. Tel-masale aur caffeine se bachein. "
            "Agar pet dard asahniya ho ya ulti band na ho rahi ho, toh turant doctor se milein."
        ),
        "warning_signs": ["Lagaatar ulti ya dehydration", "Mal (stool) mein khoon", "Tez achanak pet dard"],
        "recommended_services": ["Gastroenterologist / Physician Consultation"],
    },
    "headache": {
        "title": "Sar Dard (Headache)",
        "info": (
            "Screen time kam karein, paani piyein, aur andhere kamre mein aaram karein. "
            "Stress aur neend ki kami aam kaaran hain. Bina doctor ki salah ke heavy painkillers na lein."
        ),
        "warning_signs": ["Achanak bahut tez dard (Thunderclap headache)", "Aankhon ke aage dhundhlapan", "Ulti aur gardan mein jakdan"],
        "recommended_services": ["Doctor Consultation"],
    },
    "throat_irritation": {
        "title": "Gale me Jalan/Takleef (Throat Irritation)",
        "info": (
            "Gunguna namak paani se garare karein, thanda/tikha khana avoid karein, aur paryapt paani piyein. "
            "Agar nigalne mein takleef ho ya awaaz baith jaye, doctor se consult karein."
        ),
        "warning_signs": ["Nigalne mein bahut takleef", "Saans lene mein dikkat", "3 din se zyada takleef rehna"],
        "recommended_services": ["General Physician Consultation", "ENT Consultation"],
    },
}


@dataclass
class HealthcareGuidance:
    message: str
    warning_signs: List[str] = field(default_factory=list)
    recommended_services: List[str] = field(default_factory=list)
    recommend_doctor: bool = True
    is_emergency: bool = False


def get_medication_request_guidance() -> HealthcareGuidance:
    return HealthcareGuidance(
        message=(
            "Main dawa ka naam ya dose nahi bata sakta — kisi bhi dawa ke liye registered doctor ya "
            "pharmacist ka assessment zaroori hota hai taaki koi side-effect ya galat dose na ho. "
            "Main aapke liye online/doorstep Doctor Consultation ya Lab Test book karne mein madad kar sakta hoon."
        ),
        warning_signs=EMERGENCY_RED_FLAGS,
        recommended_services=["Doctor Consultation", "Home Nursing", "Diagnostic Lab Test"],
        recommend_doctor=True,
    )


def _is_emergency_symptom(message: str) -> bool:
    lowered = message.lower()
    return any(keyword in lowered for keyword in EMERGENCY_SYMPTOM_KEYWORDS)


def _detect_symptom_key(message: str) -> Optional[str]:
    """
    Plain substring matching, but with common spelling variants included
    directly in each list - this is intentionally NOT fuzzy-matched here,
    unlike intent_service's classifier. That means a variant only gets
    caught if it's explicitly listed below. Add new variants as they come
    up rather than switching to fuzzy matching, to keep this function fast
    and its behavior fully predictable/testable.
    """
    lowered = message.lower()
    if any(w in lowered for w in [
        "fever", "bukhar", "bukhaar", "temperature", "tez bukhar",
    ]):
        return "fever"
    if any(w in lowered for w in [
        "cough", "khansi", "khaansi", "khasi", "khaasi", "cold", "zukam", "jukam", "jukham",
    ]):
        return "cough_cold"
    if any(w in lowered for w in [
        "stomach", "pet", "pait", "acidity", "gas", "dast", "loose motion", "diarrhea",
        "ulti", "vomiting",
    ]):
        return "acidity_stomach"
    if any(w in lowered for w in [
        "sar dard", "sir dard", "sardard", "headache", "migraine", "chakkar",
    ]):
        return "headache"
    if any(w in lowered for w in [
        "gala", "gale", "throat", "jalan", "jalan ho", "gale me", "gale mein",
    ]):
        return "throat_irritation"
    return None


def get_general_symptom_guidance(user_message: str) -> HealthcareGuidance:
    if _is_emergency_symptom(user_message):
        return HealthcareGuidance(
            message=(
                "Ye symptoms serious ho sakte hain. Kripya turant 108/112 par emergency call karein "
                "ya nazdeeki hospital jaayein. Main isse general advice se cover nahi kar sakta."
            ),
            warning_signs=EMERGENCY_RED_FLAGS,
            recommended_services=["Emergency / Doctor Consultation"],
            recommend_doctor=True,
            is_emergency=True,
        )

    matched_key = _detect_symptom_key(user_message)

    if matched_key is None:
        return HealthcareGuidance(
            message=(
                "Aap thoda aur bata sakte hain - kya symptom hai, kab se hai, aur koi aur symptom "
                "bhi hai kya? Isse main aapko sahi guidance de sakta hoon."
            ),
            warning_signs=EMERGENCY_RED_FLAGS,
            recommended_services=["Doctor Consultation"],
            recommend_doctor=True,
        )

    symptom = SYMPTOM_GUIDANCE_CATALOG[matched_key]

    message = (
        f"**{symptom['title']}**\n\n"
        f"{symptom['info']}\n\n"
        f"⚠️ **Kab Doctor ko zaroor dikhayein (Warning Signs):**\n"
        + "\n".join(f"• {sign}" for sign in symptom["warning_signs"]) + "\n\n"
        f"Sarvan par aap qualified Doctor consultation, Lab test (ghar se sample collection), "
        f"ya Home Nursing (injections/dressings) book kar sakte hain."
    )

    return HealthcareGuidance(
        message=message,
        warning_signs=symptom["warning_signs"],
        recommended_services=symptom["recommended_services"],
        recommend_doctor=True,
    )
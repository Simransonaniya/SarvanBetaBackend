"""
Home repair specialized handling: distinguishes SAFE BASIC SELF-HELP from
PROFESSIONAL SERVICE REQUIRED, per spec section 11.

Self-help steps here are intentionally conservative and non-electrical.
"""

from typing import List, Optional

from app.utils.enums import ServiceCategory

_SELF_HELP_STEPS = {
    ServiceCategory.AC_SERVICE: [
        "Check the remote/thermostat is set to 'Cool' mode.",
        "Check the temperature is set lower than the current room temperature.",
        "Check the outdoor unit isn't blocked by leaves or dust (don't touch internals).",
        "Check doors and windows in the room are closed.",
    ],
    ServiceCategory.PLUMBER: [
        "Check if the tap washer looks visibly worn (only if easily visible, don't force anything).",
        "Check the shut-off valve under the sink isn't loose.",
    ],
    ServiceCategory.RO_SERVICE: [
        "Check the RO is plugged in and the power indicator light is on.",
        "Check the inlet water supply valve is open.",
    ],
    ServiceCategory.APPLIANCE_REPAIR: [
        "Check the wall switch and socket.",
        "Check if other appliances on the same switchboard work (helps isolate the issue).",
        "Check the circuit breaker/MCB hasn't tripped.",
    ],
}

_NEVER_ELECTRICAL_DISCLAIMER = (
    "For safety, never open the appliance body or touch internal wiring "
    "yourself. If you notice sparks, burning smell, or unusual heat, stop "
    "immediately and book a verified professional."
)


def get_home_repair_guidance(
    category: Optional[ServiceCategory],
    language: str = "hinglish",
    memory_slots: Optional[dict] = None,
) -> str:
    """
    Generates natural, safe conversational guidance for home repair tasks
    in Hindi, Hinglish, or English, incorporating extracted slots (e.g. Split vs Window).
    """
    slots = memory_slots or {}
    appliance_type = slots.get("appliance_type") or "AC"
    lang = language.lower() if isinstance(language, str) else getattr(language, "value", "hinglish")

    if category == ServiceCategory.AC_SERVICE:
        if lang == "hindi":
            return (
                f"आपके {appliance_type} के लिए कुछ ज़रूरी सेल्फ़-हेल्प स्टेप्स:\n"
                f"1. रिमोट में 'Cool' मोड चेक करें और तापमान 24°C या कम सेट करें।\n"
                f"2. इनडोर यूनिट के एयर फ़िल्टर साफ़ करें (धूल से हवा रुक जाती है)।\n"
                f"3. आउटडोर यूनिट के आसपास कोई रुकावट न हो।\n\n"
                f"अगर फिर भी कूलिंग नहीं हो रही, तो आप वेरिफ़ाइड एसी टेक्नीशियन बुक कर सकते हैं (विज़िटिंग चार्ज ₹149)।"
            )
        elif lang == "english":
            return (
                f"For your {appliance_type}, here are quick self-help checks:\n"
                f"1. Ensure the remote is in 'Cool' mode and temperature is set below room temperature.\n"
                f"2. Check and clean the indoor air filters.\n"
                f"3. Ensure the outdoor unit airflow is not blocked.\n\n"
                f"If cooling still doesn't improve, I can connect you with a verified technician (Inspection fee ₹149)."
            )
        else:  # hinglish
            return (
                f"Aapke {appliance_type} ke liye kuch zaroori self-help checks:\n"
                f"1. Remote mein Mode 'Cool' aur temperature 24°C ya kam set karein.\n"
                f"2. Indoor unit ke air filters saaf karein (dust se airflow ruk jata hai).\n"
                f"3. Outdoor unit ke aage koi rukawat na ho.\n\n"
                f"Agar phir bhi cooling nahi ho rahi hai, toh main verified technician book kar sakta hoon (Inspection charge ₹149)."
            )

    if category == ServiceCategory.PLUMBER:
        if lang == "hindi":
            return (
                "प्लंबिंग समस्या के लिए पहले मुख्य इनलेट वॉल्व चेक करें। यदि लीकेज लगातार हो रहा है या पाइप ब्लॉक है, "
                "तो आप वेरिफ़ाइड प्लंबर बुक कर सकते हैं (विज़िटिंग चार्ज ₹99)।"
            )
        elif lang == "english":
            return (
                "For plumbing issues, please check the main water shut-off valve. If the leak persists, "
                "you can book a verified plumber for doorstep repair (Inspection fee ₹99)."
            )
        else:
            return (
                "Plumbing problem ke liye pehle main inlet shut-off valve check karein. Agar leak tap ya pipe se hai, "
                "toh main verified plumber book kar sakta hoon (Inspection charge ₹99)."
            )

    if category == ServiceCategory.ELECTRICIAN:
        if lang == "hindi":
            return (
                "इलेक्ट्रिकल सुरक्षा सबसे महत्वपूर्ण है। एमसीबी या फ़्यूज़ चेक करें। नंगे तारों या स्विचबोर्ड को खुद न खोलें। "
                "सुरक्षित रिपेयर के लिए वेरिफ़ाइड इलेक्ट्रीशियन बुक करें (विज़िटिंग चार्ज ₹99)।"
            )
        elif lang == "english":
            return (
                "Electrical safety is top priority. Check if the MCB has tripped. Never handle live wiring yourself. "
                "You can book a verified electrician (Visiting fee ₹99)."
            )
        else:
            return (
                "Electrical safety sabse zaroori hai. Circuit breaker/MCB check karein. Live wires ko khud na chhuein. "
                "Main verified electrician book kar sakta hoon (Visiting charge ₹99)."
            )

    if category == ServiceCategory.RO_SERVICE:
        if lang == "hindi":
            return (
                "आरओ वाटर प्यूरीफायर के लिए पावर स्विच और पानी का इनलेट वॉल्व चेक करें। "
                "यदि फ़िल्टर चोक है या स्वाद बदल गया है, तो आप सर्विस विज़िट बुक कर सकते हैं (विज़िटिंग चार्ज ₹99)।"
            )
        elif lang == "english":
            return (
                "For your RO purifier, check that the power socket and water inlet valve are open. "
                "If filters are choked, you can book a service technician (Inspection fee ₹99)."
            )
        else:
            return (
                "RO Purifier ke liye power socket aur water inlet valve open hona check karein. "
                "Agar filter choke hai ya paani ka swaad badla hai, toh technician visit book kar sakte hain (Visiting charge ₹99)."
            )

    # General Appliance Repair
    appliance_name = slots.get("appliance_type") or "Appliance"
    if lang == "hindi":
        return (
            f"आपके {appliance_name} के लिए पावर सप्लाई, प्लग सॉकेट और एमसीबी चेक करें। "
            f"डोरस्टेप इंस्पेक्शन के लिए वेरिफ़ाइड टेक्नीशियन बुक कर सकते हैं।"
        )
    elif lang == "english":
        return (
            f"For your {appliance_name}, please check the power switch, plug socket, and circuit breaker. "
            f"You can book a verified technician for doorstep diagnosis."
        )
    else:
        return (
            f"Aapke {appliance_name} ke liye power supply, plug socket aur MCB check karein. "
            f"Doorstep inspection ke liye main verified technician book kar sakta hoon."
        )


def get_self_help(category: Optional[ServiceCategory]) -> List[str]:
    if category is None or category not in _SELF_HELP_STEPS:
        return []
    steps = list(_SELF_HELP_STEPS[category])
    steps.append(_NEVER_ELECTRICAL_DISCLAIMER)
    return steps



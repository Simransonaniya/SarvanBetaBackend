"""
Ayurveda & Home Remedies module - spec section 10.

Provides traditional wellness and home-care guidance with strict safety
boundaries:
- Clearly distinguishes traditional use from medically proven treatment.
- Never recommends replacing prescribed medicine with home remedies.
- Adds caution notes to every suggestion.
- Escalates persistent/worsening symptoms to healthcare professional.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


AYURVEDA_CATALOG: Dict[str, Dict[str, Any]] = {
    "cough_cold": {
        "title": "Khansi & Zukam ke liye Gharelu Nuskhe",
        "remedy": (
            "Gunguna paani mein shahed (honey) aur adrak (ginger) mila kar piyein — yeh gale ko "
            "aaraam deta hai. Tulsi ke 4-5 patte ubaal kar paani piyein. "
            "Steam (bhaap) lena naak band hone mein madad karta hai. "
            "Raat ko sone se pehle ek glass garm doodh mein haldi (turmeric) milayein."
        ),
        "caution": (
            "Yaad rakhein: yeh traditional nuskhe hain, medically proven treatment nahi. "
            "Agar 5 din se zyada khansi rahe, bukhar aa jaye, ya saans lene mein takleef ho "
            "toh turant doctor se milein."
        ),
        "escalate_if": ["5 din se zyada khansi", "bukhar ke saath khansi", "khansi mein khoon"],
    },
    "fever": {
        "title": "Bukhar ke liye Gharelu Rahat",
        "remedy": (
            "Thanda paani ka kapda mathe par rakhein. ORS ya nariyal paani piyein — "
            "dehydration se bachna zaroori hai. Paryapt aaram karein aur halka khana lein. "
            "Haldi wala doodh immune system ko support karta hai."
        ),
        "caution": (
            "Agar bukhar 101°F se zyada ho, 3 din se zyada rahe, ya bachche mein ho "
            "toh yeh traditional nuskhe kaafi nahi hain — doctor zaroor dikhayein. "
            "Natural ka matlab safe nahi hota."
        ),
        "escalate_if": ["103°F se zyada bukhar", "3 din se zyada bukhar", "bachche mein tej bukhar"],
    },
    "stomach": {
        "title": "Pet Dard & Acidity ke Gharelu Upay",
        "remedy": (
            "Ajwain (carom seeds) aur kala namak garm paani mein piyein — acidity mein rahat milti hai. "
            "Saunf (fennel) chaba kar pani piyein. Khichdi aur dahi jaise supaachya khane lein. "
            "Tel-masale, caffeine aur zyada meetha avoid karein."
        ),
        "caution": (
            "Agar pet mein tez, asahniya dard ho, ulti band na ho, ya stool mein khoon dikhe "
            "toh yeh ghar ka ilaj kaafi nahi hai — doctor se turant milein."
        ),
        "escalate_if": ["tez pet dard", "lagaatar ulti", "stool mein khoon"],
    },
    "headache": {
        "title": "Sar Dard ke Gharelu Nuskhe",
        "remedy": (
            "2-3 glass paani piyein — dehydration sar dard ka sabse aam kaaran hai. "
            "Pudinay ka tel (peppermint oil) mathe par lagayein. "
            "Andhere, shant kamre mein aaram karein. Screen time kam karein. "
            "Adrak ki chai piyein."
        ),
        "caution": (
            "Agar sar dard achanak bahut tez ho (thunderclap), aankhon ke aage andhera aa jaye, "
            "ya gardan mein jakdan ho toh yeh emergency ho sakta hai — 108 par call karein."
        ),
        "escalate_if": ["achanak tez sar dard", "aankhon ke aage andhera", "gardan mein jakdan"],
    },
    "skin": {
        "title": "Twacha (Skin) ke liye Gharelu Rahat",
        "remedy": (
            "Aloe vera gel sunburn aur mild rashes mein aaraam deta hai. "
            "Nariyal tel (coconut oil) dry skin ke liye moisturizer ki tarah use karein. "
            "Haldi + doodh ka paste mild inflammation mein madadgar ho sakta hai. "
            "Koi bhi new ingredient patch test zaroor karein."
        ),
        "caution": (
            "Skin pe koi bhi naya mixture lagane se pehle patch test karein. "
            "Agar swelling, infection ke signs (pus, tez dard), ya rash tezi se fail ho "
            "toh dermatologist se milein — ghar ka ilaj mat karein."
        ),
        "escalate_if": ["infection ke signs", "tezi se failta rash", "tez swelling ya dard"],
    },
    "general": {
        "title": "Swasthya ke liye Aam Ayurvedic Tips",
        "remedy": (
            "Subah khali pet gunguna paani piyein. Turmeric (haldi) regular diet mein shaamil karein. "
            "Amla (Indian gooseberry) immunity ke liye faydemand hai. "
            "Paryapt neend (7-8 ghante) aur regular walk swasthya ke liye zaroor hai. "
            "Tnaav (stress) kam karne ke liye pranayam ya deep breathing try karein."
        ),
        "caution": (
            "Yaad rakhein: yeh general wellness tips hain, kisi bhi bimari ka ilaj nahi. "
            "Koi bhi naya supplement ya herb shuru karne se pehle doctor se poochein — "
            "kuch cheezein dawa ke saath react kar sakti hain."
        ),
        "escalate_if": ["koi bhi symptom zyada ho jaye", "2 hafte mein sudhaar na ho"],
    },
}

AYURVEDA_KEYWORDS = {
    "cough_cold": ["khansi", "zukam", "sardi", "jukam", "cough", "cold"],
    "fever": ["bukhar", "fever", "temperature", "bukhaar"],
    "stomach": ["pet", "pait", "acidity", "gas", "ulti", "dast", "digestion", "stomach"],
    "headache": ["sar dard", "sir dard", "headache", "sardard", "migraine"],
    "skin": ["skin", "twacha", "rash", "kharish", "sunburn", "dry skin", "chehre"],
}


@dataclass
class AyurvedaGuidance:
    message: str
    caution: str
    escalate_if: List[str] = field(default_factory=list)
    recommended_services: List[str] = field(default_factory=list)


def _detect_topic(message: str) -> str:
    lowered = message.lower()
    for topic, keywords in AYURVEDA_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            return topic
    return "general"


def get_ayurveda_guidance(user_message: str) -> AyurvedaGuidance:
    topic = _detect_topic(user_message)
    entry = AYURVEDA_CATALOG[topic]

    message = (
        f"**{entry['title']}**\n\n"
        f"{entry['remedy']}\n\n"
        f"⚠️ **Savdhani (Caution):** {entry['caution']}\n\n"
        f"🏥 **Kab Professional se Milein:**\n"
        + "\n".join(f"• {sign}" for sign in entry["escalate_if"]) + "\n\n"
        f"Sarvan par aap Doctor Consultation, Lab Test ya Home Nursing book kar sakte hain."
    )

    return AyurvedaGuidance(
        message=message,
        caution=entry["caution"],
        escalate_if=entry["escalate_if"],
        recommended_services=["Doctor Consultation", "Home Nursing"],
    )

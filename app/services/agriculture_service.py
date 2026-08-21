"""
Agriculture assistance specialized handling, per spec capability #8.

Provides:
- Crop-related general guidance with safe, non-prescriptive framing
- Equipment & machinery discovery (tractor, cultivator, harvester, sprayer)
- Soil-testing guidance (N-P-K, pH, electrical conductivity, lab discovery)
- Certified Agri-expert consultation connection
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

POSSIBLE_LEAF_SPOT_CAUSES = [
    "Fungal infection (Cercospora / Alternaria)",
    "Bacterial blight",
    "Micro-nutrient deficiency (Zinc / Iron / Magnesium)",
    "Pest damage (Mites / Thrips)",
    "Environmental or moisture stress",
]

POSSIBLE_PEST_CAUSES = [
    "Sucking pests (Aphids, Jassids, Whiteflies)",
    "Stem / Fruit borers (Sundi / Keede)",
    "Improper spacing or weed infestation",
    "Nearby infected vegetation",
]

CLARIFYING_FIELDS = ["Crop Name", "Growth Stage (sowing, vegetative, flowering)", "Symptom Start Date", "Soil Type"]

TOPIC_KEYWORDS: Dict[str, List[str]] = {
    "equipment": [
        "tractor", "khet jotna", "ploughing", "harvester", "rotavator", "trolley",
        "kiraye par tractor", "combine harvester", "sprayer", "kheti ke upkaran",
    ],
    "soil_testing": [
        "soil test", "mitti test", "mitti ki jaanch", "soil testing", "mitti lab",
        "soil health card", "mitti check", "zameen ki jaanch",
    ],
    "leaf_spot": [
        "leaf spot", "patto pe daag", "patti pe daag", "spots on leaves",
        "daag aa rahe", "patto par daag", "patti peeli", "patta sookh raha",
    ],
    "pest": [
        "keeda", "pest", "keede lag", "keede", "insect", "sundi", "illiyari",
        "keet patange", "mahun", "safed makkhi",
    ],
    "irrigation": [
        "irrigation", "sinchai", "paani kitna", "watering", "drip irrigation",
        "fawara sinchai", "paani kab lagayein",
    ],
    "fertilizer": [
        "fertilizer", "khaad", "urvarak", "urea", "dap", "potash", "organik khaad", "gobar khaad",
    ],
}


@dataclass
class AgricultureGuidance:
    message: str
    topic: Optional[str] = None
    possible_causes: List[str] = field(default_factory=list)
    crop_guidance_tips: List[str] = field(default_factory=list)
    soil_testing_info: Optional[Dict[str, Any]] = None
    equipment_options: List[Dict[str, Any]] = field(default_factory=list)
    recommend_expert: bool = True
    needs_crop_info: bool = False


def _detect_topic(message: str) -> Optional[str]:
    lowered = message.lower()
    for topic, keywords in TOPIC_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return topic
    return None


def get_agriculture_guidance(user_message: str) -> AgricultureGuidance:
    """
    Main entry point - routes agricultural queries to crop care, equipment,
    soil testing, or agri-expert connection.
    """
    topic = _detect_topic(user_message)

    if topic == "equipment":
        return AgricultureGuidance(
            topic="equipment",
            message=(
                "Sarvan par kheti ke sabhi equipment (Tractor, Rotavator, Cultivator, "
                "Harvester, aur Sprayer) verified providers ke through book kiye ja sakte hain. "
                "Aapko kab aur kis location par machinery chahiye?"
            ),
            equipment_options=[
                {"name": "Tractor with Plumber/Cultivator", "use": "Land preparation & ploughing", "rate_approx": "₹600 - ₹900/hour"},
                {"name": "Rotavator Service", "use": "Soil pulverization & seedbed preparation", "rate_approx": "₹700 - ₹1000/hour"},
                {"name": "Combine Harvester", "use": "Crop harvesting & threshing", "rate_approx": "₹1500 - ₹2200/acre"},
                {"name": "Battery / Power Sprayer", "use": "Safe pesticide/nutrient spraying", "rate_approx": "₹300 - ₹500/day"},
            ],
            recommend_expert=False,
            needs_crop_info=False,
        )

    if topic == "soil_testing":
        return AgricultureGuidance(
            topic="soil_testing",
            message=(
                "Mitti jaanch (Soil Testing) se zameen ke N-P-K (Nitrogen, Phosphorus, Potassium), "
                "pH value, aur Organic Carbon ka pata chalta hai. Isse fasal ki upaj badhti hai aur "
                "fertilizer ka sahi kharcha hota hai. Main aapko paas ki certified Soil Testing Lab se connect kar sakta hoon."
            ),
            soil_testing_info={
                "parameters_checked": ["pH value", "EC (Salinity)", "Organic Carbon", "Available N, P, K", "Zinc & Micronutrients"],
                "sample_collection_tip": "Khet ke 4-5 jagahon se 'V' shape mein 6 inch gehraai se mitti lein aur milayein.",
                "report_time": "3 se 5 din",
            },
            recommend_expert=True,
            needs_crop_info=False,
        )

    if topic == "leaf_spot":
        return AgricultureGuidance(
            topic="leaf_spot",
            message=(
                "Patton par daag (Leaf Spot) fungal infection, bacterial rog, ya micro-nutrient "
                "ki kami se ho sakte hain. Bina fasal aur lakshan dekhe koi pakki dava batana sahi nahi hoga. "
                "Aap apni fasal ka naam aur growth stage batayein, aur main certified Agriculture Expert se "
                "sampark karwa deta hoon."
            ),
            possible_causes=POSSIBLE_LEAF_SPOT_CAUSES,
            crop_guidance_tips=[
                "Sankramit patton ko alag karein taaki rog na faile",
                "Subah ke samay paani dekar patton ko sukha rakhein",
                "Bina expert salah ke teekhi chemicals ka spray na karein",
            ],
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "pest":
        return AgricultureGuidance(
            topic="pest",
            message=(
                "Keede ya sundi ke prakop se fasal ko bachane ke liye pehle keet ka prakar pehchanna "
                "zaroori hai (jaise mahun, tiddi, ya tana chhedak). Ek kheti visheshagya (Agri Expert) "
                "sahi organic ya chemical nivaaran bata sakte hain."
            ),
            possible_causes=POSSIBLE_PEST_CAUSES,
            crop_guidance_tips=[
                "Neem oil spray (1500 ppm) shuruati daur mein prabhavi hota hai",
                "Yellow/Blue sticky traps lagakar keeton ki sankhya dekhein",
                "Agronomist se batch-wise dosage confirm karein",
            ],
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "irrigation":
        return AgricultureGuidance(
            topic="irrigation",
            message=(
                "Sinchai ka sahi samay fasal ke stage, mitti ke prakar aur mausam par depend karta hai. "
                "Phool aane aur daana bante samay nami banaye rakhna sabse zaroori hota hai."
            ),
            crop_guidance_tips=[
                "Dopahar ki tez dhoop mein sinchai se bachein",
                "Drip ya Sprinkler se 40% tak paani ki bachat hoti hai",
            ],
            recommend_expert=True,
            needs_crop_info=True,
        )

    if topic == "fertilizer":
        return AgricultureGuidance(
            topic="fertilizer",
            message=(
                "Fasal mein bina mitti parikshan ke zyada khaad (jaise Urea) dalne se paudha kamzor ho sakta hai. "
                "Santulit maatra (Balanced NPK + Gobar ki khaad) use karein aur Soil Test report ke anusaar hi dosage lein."
            ),
            crop_guidance_tips=[
                "Khaad hamesha nami ke samay dalein",
                "Bio-fertilizers (Azotobacter, PSB) ka prayog zameen ki sehat sudharta hai",
            ],
            recommend_expert=True,
            needs_crop_info=True,
        )

    return AgricultureGuidance(
        topic="general",
        message=(
            "Kheti sambandhi kisi bhi jankari (Fasal rog, Tractor/Machinery booking, Soil Testing, "
            "ya Agri Expert paramarsh) ke liye main aapki madad kar sakta hoon. Aap apni fasal aur samasya batayein."
        ),
        recommend_expert=True,
        needs_crop_info=True,
    )


def get_leaf_spot_guidance() -> AgricultureGuidance:
    """Backward compatibility with existing direct callers."""
    return get_agriculture_guidance("patto pe daag")
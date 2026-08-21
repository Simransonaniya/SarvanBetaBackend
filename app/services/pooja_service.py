"""
Pooja and ritual specialized guidance, per spec capability #7.

Provides comprehensive traditional information:
- Purpose and significance of the pooja
- Primary and associated deities
- Essential traditional samagri checklist
- Step-by-step general procedure
- Auspicious timing, day, and muhurat considerations (advising confirmation with a Pandit)
- Seamless handoff to book verified Pandits or order Pooja Samagri kits
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class PoojaInfo:
    key: str
    display_name: str
    purpose: str
    deity: str
    samagri: List[str]
    procedure_steps: List[str]
    timing_muhurat_note: str


@dataclass
class PoojaGuidance:
    message: str
    purpose: Optional[str] = None
    deity: Optional[str] = None
    samagri: List[str] = field(default_factory=list)
    procedure: List[str] = field(default_factory=list)
    muhurat_guidance: Optional[str] = None
    route_to_pandit_for_muhurat: bool = True
    needs_occasion_clarification: bool = False
    suggested_occasions: List[str] = field(default_factory=list)


POOJA_CATALOG: Dict[str, PoojaInfo] = {
    "griha_pravesh": PoojaInfo(
        key="griha_pravesh",
        display_name="Griha Pravesh (Housewarming Ceremony)",
        purpose="Naye ghar mein shanti, samriddhi aur sakaratmak urja (positive energy) ke pravesh ke liye Vastu dosh nivaran aur ishwar ka aashirwad lena.",
        deity="Lord Ganesha, Goddess Lakshmi, and Vastu Purusha",
        samagri=[
            "Kalash (tamba/peetal) with nariyal (coconut) aur aam ke patte (mango leaves)",
            "Ghee, dhoop, agarbatti, aur deepak",
            "Haldi, kumkum, chandan, akshat (sabut chawal)",
            "Ganga jal, panchamrit (doodh, dahi, ghee, madhu, shakkar)",
            "Havan kund, havan samagri, aam ki lakdi, aur samidha",
            "Lal kapda, janeu, supari, paan ke patte, phool mala",
        ],
        procedure_steps=[
            "1. Dwar Poojan: Mukhyadwar par swastik banakar poojan karna aur daayein pair se pravesh.",
            "2. Ganpati & Gauri Sthapana: Nirvighna karyakram ke liye pratham poojya Ganesha ki sthapana.",
            "3. Kalash Poojan: Varun devta aur tirthon ka aavahan.",
            "4. Vastu Shanti & Navgraha Havan: Grah shanti aur vastu devta ka aashirwad.",
            "5. Aarti aur Prasad Vitaran: Parivar sahit aarti aur sabhi ko prasad.",
        ],
        timing_muhurat_note=(
            "Shukla paksha, auspicious nakshatras (e.g. Rohini, Uttara Phalguni) aur Shubh Muhurat mein "
            "karna shreshth mana jata hai. Exact muhurat local panchang aur kundli ke hisaab se Pandit ji se nikalwayein."
        ),
    ),
    "satyanarayan": PoojaInfo(
        key="satyanarayan",
        display_name="Shree Satyanarayan Katha",
        purpose="Parivar mein sukh, shanti, manokamna purti aur satya ke marg par chalne ka sankalp lene hetu.",
        deity="Lord Vishnu (as Satyanarayan)",
        samagri=[
            "Panchamrit (doodh, dahi, ghee, shahad, chini)",
            "Panjiri prasad (gehu ka aata bhuna hua, chini, kela)",
            "Kele ke patte ya kele ke khambhe mandap ke liye",
            "Tulsi dal (patte), phool mala, peela kapda",
            "Supari, paan, laung, elaichi, dhoop-deep",
            "Kalash, nariyal, chandan, roli, akshat",
        ],
        procedure_steps=[
            "1. Ganpati, Gauri aur Navgraha poojan.",
            "2. Bhagwan Satyanarayan ki sthapana aur panchamrit abhishek.",
            "3. Satyanarayan Katha ke paanch adhyay ka shravan.",
            "4. Havan (yadi parivar ki pratha ho).",
            "5. Maha Aarti aur Panjiri-Panchamrit prasad vitaran.",
        ],
        timing_muhurat_note="Purnima (full moon), Ekadashi, Guruwar (Thursday), ya kisi bhi shubh avasar par shaam ke samay shreshth hoti hai.",
    ),
    "ganesh_puja": PoojaInfo(
        key="ganesh_puja",
        display_name="Ganesh Pooja",
        purpose="Kisi bhi naye karya ki shuruaat, business inauguration, ya sankat nivaran hetu vighnaharta ka aashirwad lena.",
        deity="Lord Ganesha",
        samagri=[
            "Modak ya laddu (motichoor/besan)",
            "Durva ghas (21 durva ki jodi)",
            "Lal phool (jaswand/hibiscus ya genda)",
            "Roli, chandan, sindoor, akshat, janeu",
            "Dhoop, diya, aur kapur",
        ],
        procedure_steps=[
            "1. Dhyan aur aavahan.",
            "2. Snan aur vastra/janeu arpan.",
            "3. Chandan, sindoor, akshat tilak.",
            "4. Durva aur modak bhog samarpit karna.",
            "5. Sankatnashan Ganesh Stotra paath aur aarti.",
        ],
        timing_muhurat_note="Chaturthi tithi, Budhwar (Wednesday), ya kisi bhi shubh karya ke shubh aarambh par.",
    ),
    "navratri": PoojaInfo(
        key="navratri",
        display_name="Navratri Durga Pooja & Ghatasthapana",
        purpose="Maa Durga ke nau roopon ki aashirwad prapti, shakti, arogya aur sankat nashan hetu.",
        deity="Goddess Durga (Navdurga)",
        samagri=[
            "Mitti ka kunda, saaf mitti, saptadhanya (jau/wheat seeds)",
            "Kalash, aam ke patte, nariyal lal kapde mein lipta hua",
            "Maa Durga ki murti/tasveer, lal chunri, shringaar samagri",
            "Akhand jyot ke liye diya, baati, aur shuddh ghee/tel",
            "Durga Saptashati pustak, havan samagri",
        ],
        procedure_steps=[
            "1. Ghatasthapana (Kalash sthapana) aur Jau bona.",
            "2. Akhand Jyot prajwalan.",
            "3. Pratidin roop-vishesh Devi poojan aur Durga Saptashati paath.",
            "4. Ashtami/Navami par havan aur Kanya Poojan.",
            "5. Visarjan aur aashirwad grahan.",
        ],
        timing_muhurat_note="Chaitra aur Sharadiya Navratri ke Pratipada tithi ko Abhijit muhurat mein Ghatasthapana shreshth mani jati hai.",
    ),
    "lakshmi_puja": PoojaInfo(
        key="lakshmi_puja",
        display_name="Lakshmi-Ganesh Pooja",
        purpose="Dhan, aishwarya, vaibhav aur shubh-labh ki prapti hetu.",
        deity="Goddess Lakshmi, Lord Ganesha, and Lord Kuber",
        samagri=[
            "Lakshmi-Ganesh ji ki murti/tasveer, kamal ka phool",
            "Kheel, batashe, mithaai, panchamrit",
            "Chandi ke sikke/rupaye, roli, chandan, akshat",
            "Tel aur ghee ke diye, dhoop, rangoli rang",
        ],
        procedure_steps=[
            "1. Puja sthal ki shuddhi aur rangoli nirmaan.",
            "2. Lakshmi-Ganesh sthapana aur dhyan.",
            "3. Abhishek, vastra, aabhooshan aur pushpa arpan.",
            "4. Kheel-batashe ka bhog aur Kuber poojan.",
            "5. Lakshmi Aarti aur deepak sthapana pure ghar mein.",
        ],
        timing_muhurat_note="Diwali ki shaam Pradosh Kaal aur Sthir Lagna (Vrishabh Lagna) mein pooja sarvadhik shubh mani jati hai.",
    ),
    "rudrabhishek": PoojaInfo(
        key="rudrabhishek",
        display_name="Rudrabhishek & Shiv Pooja",
        purpose="Grah dosh shanti, lambi aayu, swasthya, aur Bhagwan Bholenath ki kripa prapti ke liye.",
        deity="Lord Shiva (Mahadev)",
        samagri=[
            "Shivling (yadi ghar par ho), gangajal, kachha doodh, dahi, ghee, shahad, shakkar",
            "Belpatra (bina kate-fate), dhatura, aak ke phool, bhang",
            "Chandan (safed), bhasma, janeu, akshat",
        ],
        procedure_steps=[
            "1. Ganpati aur Gauri dhyan.",
            "2. Panchamrit aur Jal se Rudri paath sahit abhishek.",
            "3. Bhasma, chandan aur belpatra arpan.",
            "4. Shiv Tandav / Mahamrityunjaya jaap aur Shiv Aarti.",
        ],
        timing_muhurat_note="Somwar (Monday), Pradosh Vrat, Shivratri, ya Sawan maas mein atyant prabhavshali.",
    ),
    "mundan": PoojaInfo(
        key="mundan",
        display_name="Mundan Sanskar (Chudakarana)",
        purpose="Bachhe ke poorva janm ke ashuddh sanskaron ko hatakar shuddh aayu aur buddhi vardhan ke liye sanskar.",
        deity="Kuldevta, Ishtadevta, and Lord Ganesha",
        samagri=[
            "Pooja thali, haldi, kumkum, akshat",
            "Naya kapda bachhe ke liye, lal kapda baal baandhne ke liye",
            "Ghee ka diya, nariyal, mithai",
        ],
        procedure_steps=[
            "1. Kuldevi/Kuldevta aur Ganpati poojan.",
            "2. Havan aur sankalp.",
            "3. Kesh chhedan (baal mundan) vidhi.",
            "4. Ganga jal/dahi se sir ki shuddhi aur chandan lep.",
            "5. Aashirwad aur daan.",
        ],
        timing_muhurat_note="Bachhe ke 1st, 3rd ya 5th varsh mein shubh muhurat, tithi aur nakshatra dekhkar kiya jata hai.",
    ),
}

OCCASION_KEYWORDS: Dict[str, List[str]] = {
    "griha_pravesh": ["griha pravesh", "grah pravesh", "housewarming", "naya ghar", "new home", "pravesh pooja"],
    "satyanarayan": ["satyanarayan", "satyanarayana", "satya narayan", "katha karwani"],
    "ganesh_puja": ["ganesh puja", "ganesh pooja", "ganpati puja", "ganpati pooja", "ganesh sthapana"],
    "navratri": ["navratri", "navratra", "durga puja", "durga pooja", "ghatasthapana", "khetri"],
    "lakshmi_puja": ["lakshmi puja", "lakshmi pooja", "diwali puja", "diwali pooja", "laxmi puja", "dhanteras"],
    "rudrabhishek": ["rudrabhishek", "rudra abhishek", "shiv puja", "shiv pooja", "mahamrityunjaya", "bholenath puja"],
    "mundan": ["mundan", "chudakaran", "bachhe ka mundan", "head shave ritual"],
}


def _detect_occasion(message: str) -> Optional[str]:
    lowered = message.lower()
    for occasion, keywords in OCCASION_KEYWORDS.items():
        if any(keyword in lowered for keyword in keywords):
            return occasion
    return None


def get_pooja_guidance(user_message: str) -> PoojaGuidance:
    """
    Main entry point - detects the occasion from the user's message and
    returns detailed structured traditional guidance, samagri, procedure,
    and muhurat advice.
    """
    occasion_key = _detect_occasion(user_message)

    if occasion_key is None:
        occasion_list = ", ".join(info.display_name for info in POOJA_CATALOG.values())
        return PoojaGuidance(
            message=(
                f"Aap kaunsi pooja ke baare mein jaanna chahte hain? Kuch pramukh poojas: "
                f"{occasion_list}. Aap occasion batayein, main samagri, vidhi aur muhurat guidance de dunga."
            ),
            samagri=[],
            procedure=[],
            route_to_pandit_for_muhurat=True,
            needs_occasion_clarification=True,
            suggested_occasions=list(POOJA_CATALOG.keys()),
        )

    info = POOJA_CATALOG[occasion_key]
    formatted_message = (
        f"**{info.display_name}**\n\n"
        f"🎯 **Uddeshya (Purpose):** {info.purpose}\n"
        f"🙏 **Pradhan Devta:** {info.deity}\n\n"
        f"📋 **Pramukh Samagri:**\n" + "\n".join(f"• {item}" for item in info.samagri[:5]) + "\n\n"
        f"✨ **Vidhi (Procedure):**\n" + "\n".join(info.procedure_steps) + "\n\n"
        f"⏰ **Muhurat Guidance:** {info.timing_muhurat_note}\n\n"
        f"Aap chahein toh main Sarvan ke verified Pandit ji book kar sakta hoon ya pooja samagri kit order karwa sakta hoon."
    )

    return PoojaGuidance(
        message=formatted_message,
        purpose=info.purpose,
        deity=info.deity,
        samagri=info.samagri,
        procedure=info.procedure_steps,
        muhurat_guidance=info.timing_muhurat_note,
        route_to_pandit_for_muhurat=True,
        needs_occasion_clarification=False,
    )


def get_griha_pravesh_guidance() -> PoojaGuidance:
    """Backward compatibility with existing callers."""
    return get_pooja_guidance("griha pravesh")
"""
Tests for all 12 Primary AI Capabilities from the SarvanBeta Module Specification.
"""

import pytest

from app.schemas.chat import ChatRequest, TopLevelIntent
from app.services.chat_service import ChatService
from app.services import (
    pooja_service,
    agriculture_service,
    skincare_service,
    healthcare_service,
    human_support_service,
    recommendation_service,
    context_service,
)
from app.utils.enums import ServiceCategory


@pytest.fixture
async def chat_service():
    from app.db.seed import seed_mock_providers, seed_mock_availability
    await seed_mock_providers()
    await seed_mock_availability()
    return ChatService()


# ---------------------------------------------------------------------------
# Capability 1: Natural-Language Understanding (Hindi, Hinglish, English)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_capability_1_multilingual_understanding(chat_service):
    # Hindi
    req_hi = ChatRequest(message="नमस्ते, मेरा एसी काम नहीं कर रहा है")
    res_hi = await chat_service.handle_chat(req_hi)
    assert res_hi.language == "hindi"
    assert res_hi.category == ServiceCategory.AC_SERVICE


    # Hinglish
    req_hng = ChatRequest(message="bhai AC cooling nahi kar raha bilkul")
    res_hng = await chat_service.handle_chat(req_hng)
    assert res_hng.language == "hinglish"
    assert res_hng.category == ServiceCategory.AC_SERVICE

    # English
    req_en = ChatRequest(message="I need a plumber to fix water leakage from kitchen sink")
    res_en = await chat_service.handle_chat(req_en)
    assert res_en.language == "english"
    assert res_en.category == ServiceCategory.PLUMBER


# ---------------------------------------------------------------------------
# Capability 2: Voice Input & Voice-Friendly Interaction
# ---------------------------------------------------------------------------
def test_capability_2_voice_text_cleaning():
    from app.api.routes.voice import _clean_for_speech

    markdown_text = (
        "**AC Service**\n"
        "• Check power supply\n"
        "• Clean filters #1\n"
        "For details visit [here](file:///link)"
    )
    cleaned = _clean_for_speech(markdown_text)
    assert "**" not in cleaned
    assert "•" not in cleaned
    assert "#" not in cleaned
    assert "Check power supply Clean filters 1" in cleaned


# ---------------------------------------------------------------------------
# Capability 3: Problem-Based Service Discovery
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_capability_3_problem_based_discovery(chat_service):
    # "nal se paani tapak raha hai" -> PLUMBER
    res = await chat_service.handle_chat(ChatRequest(message="Nal se paani tapak raha hai continuously"))
    assert res.category == ServiceCategory.PLUMBER
    assert len(res.service_recommendations) > 0


# ---------------------------------------------------------------------------
# Capability 4: Nearby Provider Discovery & Multi-Factor Ranking
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_capability_4_provider_discovery_with_location(chat_service):
    req = ChatRequest(
        message="split AC technician chahiye",
        location={"latitude": 23.25, "longitude": 77.40},
    )
    res = await chat_service.handle_chat(req)
    assert len(res.nearby_providers) > 0
    first_prov = res.nearby_providers[0]
    assert first_prov.verified is True
    assert first_prov.distance_km is not None




# ---------------------------------------------------------------------------
# Capability 5: Safe Self-Help Instructions (Hazard suppression)
# ---------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_capability_5_self_help_and_safety_suppression(chat_service):
    # Safe query: AC cooling issue -> Self-help present
    res_safe = await chat_service.handle_chat(ChatRequest(message="AC is not cooling properly"))
    assert res_safe.self_help.available is True
    assert len(res_safe.self_help.steps) > 0

    # Hazardous query: Sparking switch -> Safety warning, self-help suppressed
    res_hazard = await chat_service.handle_chat(ChatRequest(message="Switch board se spark nikal raha hai aur smell aa rahi hai"))
    assert res_hazard.safety.is_warning is True
    assert res_hazard.self_help.available is False


# ---------------------------------------------------------------------------
# Capability 6: Home-Care & Beauty Guidance
# ---------------------------------------------------------------------------
def test_capability_6_home_care_and_beauty():
    # Skincare
    skin = skincare_service.get_skincare_guidance("meri skin bohot dry ho gayi hai winter me")
    assert skin.topic == "dryness"
    assert len(skin.routine_tips) > 0
    assert skin.patch_test_reminder is True

    # Haircare
    hair = skincare_service.get_skincare_guidance("dandruff aur baal jhad rahe hain")
    assert hair.topic == "haircare"
    assert len(hair.routine_tips) > 0

    # Household Cleaning
    home = skincare_service.get_skincare_guidance("kitchen sink aur tile saaf karne ki baking soda tip")
    assert home.topic == "household_care"
    assert "Baking soda" in home.message


# ---------------------------------------------------------------------------
# Capability 7: Pooja Information (Purpose, Samagri, Vidhi, Muhurat)
# ---------------------------------------------------------------------------
def test_capability_7_pooja_information():
    pooja = pooja_service.get_pooja_guidance("griha pravesh pooja ki vidhi aur samagri")
    assert pooja.purpose is not None
    assert pooja.deity is not None
    assert len(pooja.samagri) >= 4
    assert len(pooja.procedure) >= 4
    assert pooja.muhurat_guidance is not None
    assert pooja.route_to_pandit_for_muhurat is True


# ---------------------------------------------------------------------------
# Capability 8: Agriculture Assistance (Crops, Equipment, Soil Test, Expert)
# ---------------------------------------------------------------------------
def test_capability_8_agriculture_assistance():
    # Crop guidance
    crop = agriculture_service.get_agriculture_guidance("tamatar ke patto pe daag aa rahe hain")
    assert crop.topic == "leaf_spot"
    assert len(crop.possible_causes) > 0
    assert crop.recommend_expert is True

    # Equipment discovery
    eq = agriculture_service.get_agriculture_guidance("khet jotne ke liye tractor chahiye kiraye par")
    assert eq.topic == "equipment"
    assert len(eq.equipment_options) > 0

    # Soil Testing
    soil = agriculture_service.get_agriculture_guidance("soil test karwana hai mitti ki jaanch")
    assert soil.topic == "soil_testing"
    assert soil.soil_testing_info is not None


# ---------------------------------------------------------------------------
# Capability 9: Healthcare Information & Navigation (Non-Prescriptive)
# ---------------------------------------------------------------------------
def test_capability_9_healthcare_navigation_and_safety():
    # Symptom guidance
    hc = healthcare_service.get_general_symptom_guidance("halka bukhar aur gale me dard hai")
    assert len(hc.warning_signs) > 0
    assert len(hc.recommended_services) > 0
    assert hc.recommend_doctor is True

    # Medication refusal
    med = healthcare_service.get_medication_request_guidance()
    assert "dawa ka naam ya dose nahi bata sakta" in med.message
    assert med.recommend_doctor is True


# ---------------------------------------------------------------------------
# Capability 10: Booking Assistance, Service Comparison & Pricing
# ---------------------------------------------------------------------------
def test_capability_10_pricing_and_comparisons():
    pricing = recommendation_service.build_pricing_info(ServiceCategory.AC_SERVICE)
    assert pricing is not None
    assert pricing.starting_price == 399.0
    assert pricing.inspection_charge == 149.0

    comparisons = recommendation_service.build_service_comparison(ServiceCategory.AC_SERVICE)
    assert len(comparisons) >= 2
    assert any("Jet Foam" in c.service_name for c in comparisons)


# ---------------------------------------------------------------------------
# Capability 11: Complaint/Support Guidance & Escalation
# ---------------------------------------------------------------------------
def test_capability_11_human_support_and_complaint_escalation():
    # Delay complaint
    delay = human_support_service.get_human_support_response(user_message="technician ab tak nahi aaya late ho gaya")
    assert delay.escalation_required is True
    assert delay.escalation_type == "technician_delay_complaint"
    assert delay.ticket_id is not None
    assert "1800-SARVAN" in delay.support_phone

    # Quality complaint
    quality = human_support_service.get_human_support_response(user_message="kharab kaam kiya wapas kharab ho gaya")
    assert quality.escalation_type == "quality_rework_complaint"
    assert quality.ticket_id is not None


# ---------------------------------------------------------------------------
# Capability 12: Context-Aware Suggestions (Screen, Service & Booking State)
# ---------------------------------------------------------------------------
def test_capability_12_context_aware_suggestions():
    # 1. Booking State context
    qr_book, act_book = context_service.generate_contextual_suggestions(
        context={"booking_id": "bk_123", "booking_status": "assigned"},
        intent=TopLevelIntent.BOOKING,
    )
    assert "Call Technician" in qr_book
    assert "Track on Live Map" in qr_book
    assert any(a["type"] == "MAP_TRACKING" for a in act_book)

    # 2. Pooja domain context
    qr_pooja, act_pooja = context_service.generate_contextual_suggestions(
        context={},
        intent=TopLevelIntent.POOJA,
        category=ServiceCategory.PANDIT,
    )
    assert "Book Verified Pandit" in qr_pooja
    assert any(a["type"] == "BOOK_SERVICE" for a in act_pooja)

    # 3. Agriculture domain context
    qr_agri, act_agri = context_service.generate_contextual_suggestions(
        context={},
        intent=TopLevelIntent.AGRICULTURE,
        category=ServiceCategory.SOIL_TESTING,
    )
    assert "Soil Health Test (₹299)" in qr_agri

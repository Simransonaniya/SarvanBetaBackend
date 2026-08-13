from app.services import intent_service
from app.utils.enums import ServiceCategory, TopLevelIntent


def test_ac_home_repair_intent():
    result = intent_service.classify("mere AC me cooling nahi aa rahi")
    assert result.intent == TopLevelIntent.HOME_REPAIR
    assert result.category == ServiceCategory.AC_SERVICE


def test_medicine_healthcare_intent():
    result = intent_service.classify("Mujhe bukhar hai, kaunsi medicine lu?")
    assert result.intent == TopLevelIntent.HEALTHCARE


def test_agriculture_intent():
    result = intent_service.classify("Meri fasal ke patte pe daag aa rahe hain.")
    assert result.intent == TopLevelIntent.AGRICULTURE


def test_pooja_intent():
    result = intent_service.classify("Ghar me naya pravesh hai, kya pooja karni chahiye?")
    assert result.intent == TopLevelIntent.POOJA


def test_skincare_intent():
    result = intent_service.classify("Face pe dryness hai, ghar pe kya karu?")
    assert result.intent == TopLevelIntent.SKINCARE_BEAUTY


def test_unknown_short_message():
    result = intent_service.classify("??")
    assert result.intent == TopLevelIntent.UNKNOWN


def test_general_query_fallback():
    result = intent_service.classify("Tell me something interesting")
    assert result.intent == TopLevelIntent.GENERAL_QUERY

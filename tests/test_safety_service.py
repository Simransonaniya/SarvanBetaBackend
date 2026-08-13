from app.services import safety_service
from app.utils.enums import EscalationType


def test_electrical_hazard_detected():
    result = safety_service.check_message_safety("switchboard garam ho gaya hai aur spark ho raha hai")
    assert result.is_warning is True
    assert result.escalation_type == EscalationType.ELECTRICAL_HAZARD
    assert result.requires_professional is True


def test_gas_hazard_detected():
    result = safety_service.check_message_safety("mujhe gas smell aa rahi hai ghar me")
    assert result.escalation_type == EscalationType.GAS_FIRE_HAZARD


def test_medical_emergency_detected():
    result = safety_service.check_message_safety("mujhe chest pain ho raha hai bahut")
    assert result.escalation_type == EscalationType.MEDICAL_EMERGENCY


def test_medication_request_detected():
    result = safety_service.check_message_safety("kaunsi medicine lu bukhar ke liye")
    assert result.escalation_type == EscalationType.MEDICATION_REQUEST
    assert "consult a doctor" in result.message.lower() or "pharmacist" in result.message.lower()


def test_safe_message_has_no_warning():
    result = safety_service.check_message_safety("mere AC me cooling nahi aa rahi")
    assert result.is_warning is False
    assert result.escalation_required is False

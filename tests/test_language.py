from app.utils.enums import Language
from app.utils.language import detect_language


def test_detects_hindi_devanagari():
    assert detect_language("मेरे AC में कूलिंग नहीं आ रही") == Language.HINDI


def test_detects_hinglish():
    assert detect_language("mere AC me cooling nahi aa rahi") == Language.HINGLISH


def test_detects_english():
    assert detect_language("My AC is not cooling") == Language.ENGLISH


def test_respects_explicit_hint():
    assert detect_language("hello", hint="hindi") == Language.HINDI


def test_empty_message_defaults_to_english():
    assert detect_language("") == Language.ENGLISH

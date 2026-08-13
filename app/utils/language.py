"""
Lightweight language detection: hindi / hinglish / english.

Approach (deliberately simple and explainable for a fresher, no heavy
ML model needed for this):
1. If the text contains Devanagari script characters -> "hindi".
2. Else, if it contains a good number of common Romanized Hindi words
   ("hai", "nahi", "kya", "mera", "kar", ...) -> "hinglish".
3. Else -> "english".

This is intentionally rule-based and fast (no network call, no model
load) so it can run on every single message with near-zero latency.
"""

import re
from typing import Optional

from app.utils.enums import Language

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

# A small, extensible seed list of very common Romanized Hindi words.
# Add more as you observe real user traffic.
_HINGLISH_MARKERS = {
    "hai", "hain", "nahi", "nahin", "kya", "kyu", "kyun", "mera", "meri",
    "mere", "aap", "tum", "kaise", "kaha", "kahan", "karo", "kar", "karna",
    "chahiye", "raha", "rahi", "rahe", "wala", "wali", "lo", "liye",
    "thik", "theek", "acha", "accha", "bhai", "didi", "ghar", "paisa",
    "abhi", "kal", "aaj", "bahut", "bohot", "sirf", "lekin", "matlab",
}


def detect_language(text: str, hint: Optional[str] = None) -> Language:
    """Detect the language of `text`.

    If `hint` is provided by the client (e.g. the user explicitly picked
    a language in the app), we trust it as long as it's a valid value -
    we don't override an explicit user choice.
    """
    if hint:
        hint_normalized = hint.strip().lower()
        for lang in Language:
            if lang.value == hint_normalized:
                return lang

    if not text or not text.strip():
        return Language.ENGLISH

    if _DEVANAGARI_RE.search(text):
        return Language.HINDI

    words = re.findall(r"[a-zA-Z']+", text.lower())
    if not words:
        return Language.ENGLISH

    hinglish_hits = sum(1 for w in words if w in _HINGLISH_MARKERS)
    # If a meaningful fraction of words are known Hinglish markers,
    # classify as Hinglish rather than English.
    if hinglish_hits >= 1 and (hinglish_hits / max(len(words), 1)) >= 0.15:
        return Language.HINGLISH
    if hinglish_hits >= 2:
        return Language.HINGLISH

    return Language.ENGLISH

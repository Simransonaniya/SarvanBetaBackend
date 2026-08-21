"""
Query normalization module.

Corrects common spelling mistakes, Hinglish typos, and chat abbreviations
(e.g., 'khasi' -> 'khansi', 'pet drd' -> 'pet dard') to ensure accurate
intent classification and high-quality context retrieval from the vector database.
"""

import re

# Simple mapping of common Hinglish typos to correct normalized spellings
HINGLISH_REPLACEMENTS = {
    "khasi": "khansi",
    "khassi": "khansi",
    "khaansi": "khansi",
    "khanssi": "khansi",
    "glabh": "gala",
    "gla": "gala",
    "jukam": "zukam",
    "jukham": "zukam",
    "zukham": "zukam",
    "drd": "dard",
    "dikkt": "dikkat",
    "dikat": "dikkat",
    "prblm": "problem",
    "h": "hai",
    "sardi": "cold",
    "pankha": "fan",
    "bijli": "electricity",
}

def normalize_query(query: str) -> str:
    """
    Normalizes spelling and wording in the query without changing meaning.
    """
    if not query:
        return query
        
    normalized = query
    for typo, correction in HINGLISH_REPLACEMENTS.items():
        # Match whole word to avoid replacing parts of larger words
        normalized = re.sub(rf"\b{typo}\b", correction, normalized, flags=re.IGNORECASE)
        
    return normalized

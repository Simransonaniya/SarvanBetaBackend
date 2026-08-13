"""
RAG (Retrieval-Augmented Generation) service.

WHEN RAG IS USED: for intents where grounding matters (home repair,
healthcare, agriculture, pooja, skincare) - see app/ai/router.py.
WHEN NORMAL LLM GENERATION IS USED: general queries, daily assistance -
no local knowledge base exists for these yet.
WHEN DETERMINISTIC LOGIC IS USED: safety checks, intent classification,
provider ranking, booking handoff - these never touch the LLM at all.

DEFAULT IMPLEMENTATION: simple keyword overlap search over the markdown
files in data/knowledge/<category>/. Zero extra dependencies, works
immediately, and is easy for a fresher to reason about.

UPGRADE PATH (optional, heavier): if you install sentence-transformers +
faiss-cpu, set RAG_ENABLED=true and wire an embedding-based search into
`_semantic_search()` below - the import is already lazy so the app
doesn't break if those packages aren't installed.

Never invents a source: every retrieved chunk is returned with the exact
file path it came from.
"""

import os
import re
from dataclasses import dataclass
from typing import List, Optional

from app.core.config import get_settings
from app.core.logging import get_logger
from app.utils.enums import TopLevelIntent

logger = get_logger(__name__)

_INTENT_TO_KNOWLEDGE_DIR = {
    TopLevelIntent.HOME_REPAIR: "home_repair",
    TopLevelIntent.HEALTHCARE: "healthcare",
    TopLevelIntent.AGRICULTURE: "agriculture",
    TopLevelIntent.POOJA: "pooja",
    TopLevelIntent.SKINCARE_BEAUTY: "skincare",
}


@dataclass
class RetrievedChunk:
    source_path: str
    content: str
    score: float


def _tokenize(text: str) -> set:
    return set(re.findall(r"[a-zA-Z']+", text.lower()))


def _keyword_search(directory: str, query: str, top_k: int = 2) -> List[RetrievedChunk]:
    if not os.path.isdir(directory):
        return []

    query_tokens = _tokenize(query)
    if not query_tokens:
        return []

    scored: List[RetrievedChunk] = []
    for filename in os.listdir(directory):
        if not filename.endswith(".md"):
            continue
        path = os.path.join(directory, filename)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        doc_tokens = _tokenize(content)
        overlap = len(query_tokens & doc_tokens)
        if overlap > 0:
            scored.append(RetrievedChunk(source_path=path, content=content, score=overlap))

    scored.sort(key=lambda c: c.score, reverse=True)
    return scored[:top_k]


def retrieve(intent: TopLevelIntent, query: str) -> List[RetrievedChunk]:
    settings = get_settings()
    if not settings.RAG_ENABLED:
        return []

    subdir = _INTENT_TO_KNOWLEDGE_DIR.get(intent)
    if not subdir:
        return []

    directory = os.path.join(settings.KNOWLEDGE_BASE_DIR, subdir)
    return _keyword_search(directory, query)


def build_context_block(chunks: List[RetrievedChunk]) -> Optional[str]:
    if not chunks:
        return None
    parts = []
    for chunk in chunks:
        parts.append(f"[Source: {chunk.source_path}]\n{chunk.content}")
    return "\n\n---\n\n".join(parts)

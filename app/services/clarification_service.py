"""
Decides whether the AI should ask a clarifying question before giving a
recommendation, and if so, what to ask. Kept as simple per-category rules
so it's easy for a fresher to extend.

NOTE: PANDIT intentionally has NO entry here. Unlike AC_SERVICE or
AGRI_EXPERT (which always need one specific missing piece of info),
pooja questions don't share a single universal gap - sometimes it's the
occasion, sometimes nothing extra is needed. pooja_service.py already
handles this itself (asks "which pooja?" only when the occasion can't be
detected), so this module should stay out of the way for PANDIT and let
pooja_service make that call.
"""

from dataclasses import dataclass, field
from typing import List, Optional

from app.utils.enums import ServiceCategory, TopLevelIntent

_CATEGORY_QUESTIONS = {
    ServiceCategory.AC_SERVICE: ["Aapke paas kis type ka AC hai - split ya window?"],
    ServiceCategory.AGRI_EXPERT: [
        "Kaunsi fasal hai?",
        "Fasal kis stage me hai (buwai, growth, ya katai ke kareeb)?",
    ],
    ServiceCategory.MEDICINE_INFORMATION: [
        "Symptoms kab se hain, aur kya koi aur symptom bhi hai (jaise saans lene me dikkat)?"
    ],
}

_LOW_CONFIDENCE_THRESHOLD = 0.55
MAX_CONSECUTIVE_CLARIFICATIONS = 2


@dataclass
class ClarificationResult:
    needs_clarification: bool = False
    questions: List[str] = field(default_factory=list)


def check_clarification_needed(
    intent: TopLevelIntent,
    category: Optional[ServiceCategory],
    confidence: float,
    context: Optional[dict] = None,
    prior_clarification_count: int = 0,
) -> ClarificationResult:
    context = context or {}

    # Cap consecutive clarifying questions - if we've already asked this many
    # times in a row without a clear answer, stop asking and let the rest of
    # the pipeline proceed with its best-effort guess instead (spec: "ask a
    # maximum practical number of clarifying questions").
    if prior_clarification_count >= MAX_CONSECUTIVE_CLARIFICATIONS:
        return ClarificationResult(needs_clarification=False)

    # If context already has the answer (e.g. selected_service is set), skip asking again.
    if context.get("selected_service"):
        return ClarificationResult(needs_clarification=False)

    if category and category in _CATEGORY_QUESTIONS:
        return ClarificationResult(
            needs_clarification=True, questions=_CATEGORY_QUESTIONS[category]
        )

    if confidence < _LOW_CONFIDENCE_THRESHOLD and intent not in (
        TopLevelIntent.GENERAL_QUERY,
        TopLevelIntent.UNKNOWN,
    ):
        return ClarificationResult(
            needs_clarification=True,
            questions=["Aap thoda aur detail me bata sakte hain ki exact problem kya hai?"],
        )

    return ClarificationResult(needs_clarification=False)
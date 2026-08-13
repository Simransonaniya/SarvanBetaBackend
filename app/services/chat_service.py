"""
The core AI pipeline orchestrator, per spec section 8:

User Message
  -> Language Detection
  -> Safety Check
  -> Intent Detection
  -> Context Understanding
  -> Clarification Check
  -> RAG / Knowledge Retrieval (only when useful)
  -> Response Generation
  -> Service Recommendation
  -> Self-help generation (only when safe)
  -> Provider discovery (only when needed)
  -> Booking handoff (only when requested)
  -> Structured Response
  -> Conversation persistence

Every step is a separate, independently-testable function call into a
dedicated service - this function just sequences them. That's the
"router" from the spec's example graph, implemented as plain async
Python instead of LangGraph (see README for why).
"""

import time
import uuid
from typing import Any, Dict, Optional

from app.ai import prompts, router as ai_router
from app.ai.llm import LLMUnavailableError, get_llm_client
from app.ai.response_parser import clean_llm_text
from app.core.config import get_settings
from app.core.logging import get_logger
from app.repositories.conversation_repository import ConversationRepository
from app.schemas.chat import (
    BookingHandoffOut,
    ChatContextIn,
    ChatRequest,
    ChatResponse,
    EscalationOut,
    LocationIn,
    ProviderCardOut,
    SafetyOut,
    SelfHelpOut,
)
from app.services import (
    agriculture_service,
    clarification_service,
    context_service,
    healthcare_service,
    home_repair_service,
    intent_service,
    pooja_service,
    rag_service,
    recommendation_service,
    safety_service,
)

from app.services.provider_service import ProviderService
from app.utils.enums import EscalationType, ServiceCategory, TopLevelIntent
from app.utils.language import detect_language
from app.utils.validators import validate_message_length

logger = get_logger(__name__)


class ChatService:
    def __init__(
        self,
        conversation_repository: Optional[ConversationRepository] = None,
        provider_service: Optional[ProviderService] = None,
    ):
        self.conversation_repository = conversation_repository or ConversationRepository()
        self.provider_service = provider_service or ProviderService()

    async def handle_chat(self, request: ChatRequest) -> ChatResponse:
        started_at = time.perf_counter()
        settings = get_settings()

        validate_message_length(request.message)

        conversation_id = request.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"
        context: Dict[str, Any] = request.context.model_dump() if request.context else {}

        # 1. Language detection
        language = detect_language(request.message, hint=request.language)

        # 2. Safety check (independent of the LLM - runs first, can short-circuit everything)
        safety_result = safety_service.check_message_safety(request.message)

        # 3. Intent detection - rule-based first (exact, then fuzzy, both
        # inside classify()); if that comes up empty, ask the LLM as a
        # last resort before giving up on structured classification.
        intent_result = intent_service.classify(request.message)

        if intent_result.intent in (TopLevelIntent.GENERAL_QUERY, TopLevelIntent.UNKNOWN):
            llm_result = await intent_service.classify_with_llm(request.message)
            if llm_result is not None:
                intent_result = llm_result

        intent = intent_result.intent
        category = intent_result.category
        confidence = intent_result.confidence
        # If the safety layer detected a medication request, force-align the category.
        if safety_result.escalation_type == EscalationType.MEDICATION_REQUEST:
            intent = TopLevelIntent.HEALTHCARE
            category = ServiceCategory.MEDICINE_INFORMATION

        # 4. Context understanding - uses screen/selected_service/booking_id/
        # previous_intent to resolve ambiguity BEFORE clarification runs, so
        # we don't ask the user something the app already knows (spec section 21).
        context_adjustment = context_service.apply_context(
            intent=intent,
            category=category,
            confidence=confidence,
            user_message=request.message,
            context=context,
        )
        intent = context_adjustment.intent
        category = context_adjustment.category
        confidence = context_adjustment.confidence

        # 5. Clarification check
        clarification = clarification_service.check_clarification_needed(
            intent=intent, category=category, confidence=confidence, context=context
        )

        # 5. Generate the natural-language message
        message_text = await self._generate_message(
            intent=intent,
            category=category,
            language=language,
            user_message=request.message,
            safety_result=safety_result,
            clarification=clarification,
        )

        # 6. Self-help (only for home repair, and only if no hazard was flagged)
        self_help = SelfHelpOut()
        if intent == TopLevelIntent.HOME_REPAIR and not safety_result.is_warning:
            steps = home_repair_service.get_self_help(category)
            self_help = SelfHelpOut(available=bool(steps), steps=steps)

        # 7. Service recommendations
        recommendations = recommendation_service.build_recommendation(category)

        # 8. Provider discovery (only if we have a category AND user shared location)
        nearby_providers = []
        if category and request.location and not clarification.needs_clarification:
            ranked = await self.provider_service.find_nearby(
                latitude=request.location.latitude,
                longitude=request.location.longitude,
                service=category.value,
            )
            nearby_providers = [
                ProviderCardOut(
                    provider_id=r.provider.provider_id,
                    business_name=r.provider.business_name,
                    role=r.provider.role,
                    verified=r.provider.verified,
                    rating=r.provider.rating,
                    distance_km=r.distance_km,
                    starting_price=r.provider.starting_price,
                    availability=r.provider.availability,
                    completed_jobs=r.provider.completed_jobs,
                )
                for r in ranked[:5]
            ]

        # 9. Booking handoff payload (only when the user is explicitly in a booking intent
        #    and we have enough info - otherwise leave None and let the frontend collect it)
        booking_handoff = None
        if intent == TopLevelIntent.BOOKING and category:
            booking_handoff = BookingHandoffOut(
                selected_service=category.value,
                problem_description=request.message,
                conversation_id=conversation_id,
                location=request.location,
                preferred_time=context.get("preferred_time"),
            )

        # 10. Structured response assembly
        response = ChatResponse(
            conversation_id=conversation_id,
            message=message_text,
            language=language.value,
            intent=intent,
            category=category,
            confidence=confidence,
            needs_clarification=clarification.needs_clarification,
            clarifying_questions=clarification.questions,
            self_help=self_help,
            service_recommendations=recommendations,
            nearby_providers=nearby_providers,
            safety=SafetyOut(
                is_warning=safety_result.is_warning,
                message=safety_result.message,
                requires_professional=safety_result.requires_professional,
            ),
            booking_handoff=booking_handoff,
            escalation=EscalationOut(
                required=safety_result.escalation_required,
                type=safety_result.escalation_type if safety_result.escalation_required else None,
                message=safety_result.escalation_message,
            ),
        )

        if not settings.is_production:
            latency_ms = int((time.perf_counter() - started_at) * 1000)
            response.debug = {
                "latency_ms": latency_ms,
                "matched_keywords": intent_result.matched_rule_keywords,
                "strategy": ai_router.choose_strategy(intent, request.message),
                "context_adjustment": context_adjustment.note,
            }

        # 11. Conversation persistence
        await self.conversation_repository.append_message_and_update(
            conversation_id=conversation_id,
            user_text=request.message,
            assistant_text=message_text,
            intent=intent,
            category=category,
            language=language,
            context=context,
        )

        return response

    async def _generate_message(
        self,
        intent: TopLevelIntent,
        category: Optional[ServiceCategory],
        language,
        user_message: str,
        safety_result,
        clarification,
    ) -> str:
        # Safety short-circuit: if a hazard/escalation was detected, use the
        # fixed safety message directly - do NOT let the LLM improvise here.
        if safety_result.is_warning and safety_result.message:
            return safety_result.message

        if clarification.needs_clarification:
            return clarification.questions[0]

        # Specialized deterministic modules for known-sensitive intents.
        if intent == TopLevelIntent.HEALTHCARE:
            guidance = healthcare_service.get_general_symptom_guidance(user_message)
            return guidance.message
        if intent == TopLevelIntent.AGRICULTURE and category is None:
            return agriculture_service.get_leaf_spot_guidance().message
        if intent == TopLevelIntent.POOJA:
            return pooja_service.get_griha_pravesh_guidance().message

        strategy = ai_router.choose_strategy(intent, user_message)

        if strategy == "deterministic":
            return "Namaste! Main SarvanBeta ka Smart Saathi hoon. Aap mujhe apni problem bata sakte hain."

        context_block = None
        if strategy == "rag":
            chunks = rag_service.retrieve(intent, user_message)
            context_block = rag_service.build_context_block(chunks)

        prompt = prompts.build_prompt(intent.value, user_message, language.value)
        if context_block:
            prompt = f"Reference knowledge (use only if relevant, don't copy verbatim):\n{context_block}\n\n{prompt}"

        llm_client = get_llm_client()
        try:
            raw_text = await llm_client.generate(prompt, system_prompt=prompts.BASE_SYSTEM_PROMPT)
        except LLMUnavailableError as exc:
            logger.error("LLM unavailable, falling back to safe generic message: %s", exc)
            return (
                "I'm having trouble generating a detailed response right now. "
                "Please try again in a moment, or I can connect you with a professional."
            )

        return clean_llm_text(raw_text)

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
    daily_assistance_service,
    healthcare_service,
    home_repair_service,
    human_support_service,
    intent_service,
    pooja_service,
    rag_service,
    recommendation_service,
    safety_service,
    skincare_service,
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

        # Frustration override - even if intent detection didn't catch it,
        # frustration language should escalate to human support.
        if human_support_service.has_frustration_signal(request.message):
            intent = TopLevelIntent.HUMAN_SUPPORT
            category = None
            confidence = max(confidence, 0.8)

        # If the safety layer detected a medication request, force-align the category.
        if safety_result.escalation_type == EscalationType.MEDICATION_REQUEST:
            intent = TopLevelIntent.HEALTHCARE
            category = ServiceCategory.MEDICINE_INFORMATION

        # 4. Context understanding - uses screen/selected_service/booking_id/
        # previous_intent/previous_category to resolve ambiguity BEFORE
        # clarification runs (spec section 21). previous_intent/category
        # come from the SERVER'S OWN conversation history, not from
        # client-supplied context - this way conversation continuity works
        # correctly even if the frontend never sends it back explicitly.
        existing_conversation = await self.conversation_repository.get(conversation_id)
        if existing_conversation and existing_conversation.intent:
            context.setdefault("previous_intent", existing_conversation.intent)
        if existing_conversation and existing_conversation.category:
            context.setdefault("previous_category", existing_conversation.category)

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

        # 5. Clarification check - capped by how many times we've already
        # asked in a row for this conversation, to avoid an endless loop.
        # Skipped entirely if context understanding just resolved a pending
        # clarifying question (e.g. user answered "window" to "split ya
        # window?") - no point re-asking what was just answered.
        prior_clarification_count = (
            existing_conversation.clarification_count if existing_conversation else 0
        )
        if context_adjustment.note and "resolved pending answer" in context_adjustment.note:
            clarification = clarification_service.ClarificationResult(needs_clarification=False)
        else:
            clarification = clarification_service.check_clarification_needed(
                intent=intent,
                category=category,
                confidence=confidence,
                context=context,
                prior_clarification_count=prior_clarification_count,
            )
        new_clarification_count = (
            prior_clarification_count + 1 if clarification.needs_clarification else 0
        )

        # 6. Generate the natural-language message
        message_text = await self._generate_message(
            intent=intent,
            category=category,
            language=language,
            user_message=request.message,
            safety_result=safety_result,
            clarification=clarification,
        )

        # 7. Self-help (only for home repair, and only if no hazard was flagged)
        self_help = SelfHelpOut()
        if intent == TopLevelIntent.HOME_REPAIR and not safety_result.is_warning:
            steps = home_repair_service.get_self_help(category)
            self_help = SelfHelpOut(available=bool(steps), steps=steps)

        # 8. Service recommendations
        recommendations = recommendation_service.build_recommendation(category)

        # 9. Provider discovery (only if we have a category AND user shared location)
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

        # 10. Booking handoff payload (only when the user is explicitly in a booking intent
        #     and we have enough info - otherwise leave None and let the frontend collect it)
        booking_handoff = None
        if intent == TopLevelIntent.BOOKING and category:
            booking_handoff = BookingHandoffOut(
                selected_service=category.value,
                problem_description=request.message,
                conversation_id=conversation_id,
                location=request.location,
                preferred_time=context.get("preferred_time"),
            )

        # 11. Structured response assembly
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
                required=safety_result.escalation_required or (intent == TopLevelIntent.HUMAN_SUPPORT),
                type=(
                    safety_result.escalation_type if safety_result.escalation_required
                    else ("human_support_requested" if intent == TopLevelIntent.HUMAN_SUPPORT else None)
                ),
                message=(
                    safety_result.escalation_message if safety_result.escalation_required
                    else (message_text if intent == TopLevelIntent.HUMAN_SUPPORT else None)
                ),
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

        await self.conversation_repository.append_message_and_update(
            conversation_id=conversation_id,
            user_text=request.message,
            assistant_text=message_text,
            intent=intent,
            category=category,
            language=language,
            context=context,
            user_id=request.user_id,
            clarification_count=new_clarification_count,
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
            return agriculture_service.get_agriculture_guidance(user_message).message
        if intent == TopLevelIntent.POOJA:
            return pooja_service.get_pooja_guidance(user_message).message
        if intent == TopLevelIntent.SKINCARE_BEAUTY:
            return skincare_service.get_skincare_guidance(user_message).message
        if intent == TopLevelIntent.DAILY_ASSISTANCE:
            return daily_assistance_service.get_daily_assistance_guidance(category).message
        if intent == TopLevelIntent.HUMAN_SUPPORT:
            explicit_request = human_support_service.is_explicit_human_request(user_message)
            frustrated = human_support_service.has_frustration_signal(user_message)
            # Only show the "connecting you to an agent" message for genuine
            # signals - never purely because the LLM fallback guessed this
            # label for an off-topic/emotional message with no better fit.
            if explicit_request or frustrated:
                return human_support_service.get_human_support_response(frustrated).message
            # Otherwise, fall through to a normal, in-scope response instead
            # of fabricating a support handoff for something we can't act on.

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
            fallback_messages = {
                "english": "I'm having trouble generating a detailed response right now. Please try again in a moment, or I can connect you with a professional.",
                "hinglish": "Mujhe abhi detailed response generate karne mein dikkat ho rahi hai. Thodi der baad try karein, ya main aapko ek professional se connect kar sakta hoon.",
                "hindi": "मुझे अभी विस्तृत जवाब देने में परेशानी हो रही है। कृपया थोड़ी देर बाद फिर कोशिश करें, या मैं आपको किसी विशेषज्ञ से जोड़ सकता हूँ।",
            }
            return fallback_messages.get(language.value, fallback_messages["hinglish"])
        return clean_llm_text(raw_text)
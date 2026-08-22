import re
import time
import uuid
from typing import Any, Dict, Optional

from fastapi import HTTPException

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
from app.utils.query_normalizer import normalize_query

logger = get_logger(__name__)

# Maps a category-button tap directly to its intent, bypassing text-based
# intent classification entirely. This is what fixes the bug: previously
# button taps were sent through the free-text `message` field (e.g. the
# literal string "Healthcare"), which the keyword classifier didn't
# recognize as a real problem description and fell back to GENERAL_QUERY.
_BUTTON_ACTION_MAP: Dict[str, TopLevelIntent] = {
    "HEALTHCARE": TopLevelIntent.HEALTHCARE,
    "HOME_REPAIR": TopLevelIntent.HOME_REPAIR,
    "BOOKING": TopLevelIntent.BOOKING,
    "POOJA": TopLevelIntent.POOJA,
    "AGRICULTURE": TopLevelIntent.AGRICULTURE,
}

# Immediate, relevant follow-up question shown the moment a category
# button is tapped - not a generic welcome message.
_BUTTON_ACTION_FOLLOWUP: Dict[str, Dict[str, str]] = {
    "HEALTHCARE": {
        "hindi": "आपको किस तरह की स्वास्थ्य समस्या हो रही है?",
        "english": "What kind of health problem are you experiencing?",
        "hinglish": "Aapko kis tarah ki health problem ho rahi hai?",
    },
    "HOME_REPAIR": {
        "hindi": "आपके घर में किस चीज़ में समस्या आ रही है? (जैसे AC, पानी का नल, बिजली)",
        "english": "What needs repair at home? (e.g. AC, plumbing, electrical)",
        "hinglish": "Ghar mein kis cheez mein problem aa rahi hai? (jaise AC, plumbing, electrical)",
    },
    "BOOKING": {
        "hindi": "आप किस सेवा के लिए बुकिंग करना चाहते हैं?",
        "english": "Which service would you like to book?",
        "hinglish": "Aap kis service ke liye booking karna chahte hain?",
    },
    "POOJA": {
        "hindi": "आपको किस पूजा या अनुष्ठान के लिए पंडित जी चाहिए?",
        "english": "Which pooja or ritual do you need a pandit for?",
        "hinglish": "Aapko kis pooja ya anushthan ke liye pandit ji chahiye?",
    },
    "AGRICULTURE": {
        "hindi": "आपकी फसल या खेती से जुड़ी क्या समस्या है?",
        "english": "What issue are you facing with your crop or farming?",
        "hinglish": "Aapki fasal ya kheti se juda kya problem hai?",
    },
}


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

        button_action = (request.button_action or "").strip().upper() or None

        logger.info(
            "chat request received | button_action=%s | message=%r",
            button_action, request.message,
        )

        if not button_action and not request.message.strip():
            raise HTTPException(
                status_code=422,
                detail="Either 'message' or 'button_action' must be provided.",
            )

        if button_action:
            validate_message_length(request.message or button_action)
        else:
            validate_message_length(request.message)

        conversation_id = request.conversation_id or f"conv_{uuid.uuid4().hex[:12]}"
        context: Dict[str, Any] = request.context.model_dump() if request.context else {}

        existing_conversation = await self.conversation_repository.get(conversation_id)

        # ── Button-tap path: bypass text classification entirely ──────────
        if button_action:
            mapped_intent = _BUTTON_ACTION_MAP.get(button_action)
            logger.info(
                "button_action mapped | button_action=%s -> intent=%s",
                button_action, mapped_intent,
            )

            if mapped_intent is None:
                raise HTTPException(
                    status_code=422,
                    detail=f"Unknown button_action '{button_action}'. "
                           f"Expected one of: {', '.join(_BUTTON_ACTION_MAP.keys())}",
                )

            lang_hint = request.language
            if not lang_hint and existing_conversation and existing_conversation.language:
                lang_hint = (
                    existing_conversation.language.value
                    if hasattr(existing_conversation.language, "value")
                    else str(existing_conversation.language)
                )
            language = detect_language(request.message or button_action, hint=lang_hint)
            lang_key = getattr(language, "value", str(language)).lower()
            if lang_key not in _BUTTON_ACTION_FOLLOWUP[button_action]:
                lang_key = "hinglish"

            message_text = _BUTTON_ACTION_FOLLOWUP[button_action][lang_key]
            intent = mapped_intent
            category = None
            confidence = 1.0

            logger.info(
                "button_action conversation_state | conversation_id=%s | intent=%s | response=%r",
                conversation_id, intent, message_text,
            )

            response = ChatResponse(
                conversation_id=conversation_id,
                message=message_text,
                language=language.value,
                intent=intent,
                category=category,
                confidence=confidence,
                needs_clarification=False,
                clarifying_questions=[],
                self_help=SelfHelpOut(),
                service_recommendations=[],
                service_comparison=[],
                pricing_info=None,
                nearby_providers=[],
                safety=SafetyOut(),
                booking_handoff=None,
                escalation=EscalationOut(),
                quick_replies=[],
                suggested_actions=[],
            )

            if get_settings().ENVIRONMENT != "production":
                latency_ms = int((time.perf_counter() - started_at) * 1000)
                response.debug = {
                    "latency_ms": latency_ms,
                    "source": "button_action",
                    "button_action": button_action,
                }

            # Persist with intent/category set, so the NEXT typed message
            # (e.g. "khasi bahut ho rahi hai") continues in this flow via
            # existing_conversation.intent / context_service.apply_context,
            # exactly like a normal classified message would.
            await self.conversation_repository.append_message_and_update(
                conversation_id=conversation_id,
                user_text=f"[button:{button_action}]",
                assistant_text=message_text,
                intent=intent,
                category=category,
                language=language,
                context=context,
                user_id=request.user_id,
                clarification_count=0,
            )

            return response

        # ── Normal free-text path (unchanged from here down) ──────────────
        normalized_message = normalize_query(request.message)

        lang_hint = request.language
        if not lang_hint and existing_conversation and existing_conversation.language:
            is_devanagari = bool(re.search(r"[\u0900-\u097F]", normalized_message))
            if len(normalized_message.strip().split()) <= 3 and not is_devanagari:
                lang_hint = existing_conversation.language.value if hasattr(existing_conversation.language, "value") else str(existing_conversation.language)

        language = detect_language(normalized_message, hint=lang_hint)

        safety_result = safety_service.check_message_safety(normalized_message)

        # Prepare context and slots from existing conversation early
        history_window = (
            existing_conversation.get_recent_messages(limit=10) if existing_conversation else []
        )
        context.setdefault("memory_slots", {})
        if existing_conversation:
            if existing_conversation.intent:
                context.setdefault("previous_intent", existing_conversation.intent)
            if existing_conversation.category:
                context.setdefault("previous_category", existing_conversation.category)
            if existing_conversation.context.get("memory_slots"):
                for k, v in existing_conversation.context["memory_slots"].items():
                    context["memory_slots"].setdefault(k, v)

        intent_result = intent_service.classify(normalized_message)
        intent = intent_result.intent
        category = intent_result.category
        confidence = intent_result.confidence
        llm_classified = None

        if intent in (TopLevelIntent.GENERAL_QUERY, TopLevelIntent.UNKNOWN) or confidence < 0.85:
            llm_result = await intent_service.classify_with_llm(
                normalized_message,
                history=history_window,
                memory_slots=context["memory_slots"],
            )
            if llm_result is not None:
                intent = llm_result.intent
                category = llm_result.category
                confidence = llm_result.confidence
                llm_classified = llm_result
                if llm_result.crop:
                    context["memory_slots"]["crop"] = llm_result.crop
                if llm_result.reason:
                    context["memory_slots"]["agri_sub_intent"] = llm_result.reason

        logger.info(
            "text classified | conversation_id=%s | intent=%s | category=%s | confidence=%s",
            conversation_id, intent, category, confidence,
        )

        if human_support_service.has_frustration_signal(normalized_message):
            intent = TopLevelIntent.HUMAN_SUPPORT
            category = None
            confidence = max(confidence, 0.8)

        if safety_result.escalation_type == EscalationType.MEDICATION_REQUEST:
            intent = TopLevelIntent.HEALTHCARE
            category = ServiceCategory.MEDICINE_INFORMATION

        context_adjustment = context_service.apply_context(
            intent=intent,
            category=category,
            confidence=confidence,
            user_message=normalized_message,
            context=context,
        )
        intent = context_adjustment.intent
        category = context_adjustment.category
        confidence = context_adjustment.confidence
        context["memory_slots"] = context_adjustment.memory_slots

        # Integrate LLM entity mapping back to context adjustment slots
        if llm_classified:
            if llm_classified.crop and "crop" not in context_adjustment.memory_slots:
                context_adjustment.memory_slots["crop"] = llm_classified.crop
            if llm_classified.reason and "agri_sub_intent" not in context_adjustment.memory_slots:
                context_adjustment.memory_slots["agri_sub_intent"] = llm_classified.reason

        # If the crop has changed, reset the agriculture sub-intent
        old_crop = (existing_conversation.context.get("memory_slots") or {}).get("crop") if existing_conversation else None
        new_crop = context_adjustment.memory_slots.get("crop")
        if old_crop and new_crop and old_crop.lower() != new_crop.lower():
            context_adjustment.memory_slots["agri_sub_intent"] = "CROP_INFORMATION"

        if "preferred_time" in context_adjustment.memory_slots and "preferred_time" not in context:
            context["preferred_time"] = context_adjustment.memory_slots["preferred_time"]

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
            prior_clarification_count + 1 if clarification.needs_clarification
            # Keep the count > 0 while still in the healthcare follow-up
            # flow so that a DB miss on memory_slots can't re-trigger the
            # same question a third time on the next turn.
            else prior_clarification_count if (
                prior_clarification_count > 0
                and category == ServiceCategory.MEDICINE_INFORMATION
            )
            else 0
        )

        message_text = await self._generate_message(
            intent=intent,
            category=category,
            language=language,
            user_message=normalized_message,
            safety_result=safety_result,
            clarification=clarification,
            history=history_window,
            memory_slots=context_adjustment.memory_slots,
        )

        self_help = SelfHelpOut()
        if intent == TopLevelIntent.HOME_REPAIR and not safety_result.is_warning:
            steps = home_repair_service.get_self_help(category)
            self_help = SelfHelpOut(available=bool(steps), steps=steps)

        recommendations = recommendation_service.build_recommendation(category)
        pricing_info = recommendation_service.build_pricing_info(category)
        service_comparison = recommendation_service.build_service_comparison(category)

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

        # 10. Booking handoff payload
        booking_handoff = None
        if intent == TopLevelIntent.BOOKING and category and not clarification.needs_clarification:
            booking_handoff = BookingHandoffOut(
                selected_service=category.value,
                problem_description=request.message,
                conversation_id=conversation_id,
                location=request.location,
                preferred_time=context.get("preferred_time"),
            )

        is_escalation = safety_result.escalation_required or (intent == TopLevelIntent.HUMAN_SUPPORT)
        quick_replies, suggested_actions = context_service.generate_contextual_suggestions(
            context=context,
            intent=intent,
            category=category,
            is_escalation=is_escalation,
        )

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
            service_comparison=service_comparison,
            pricing_info=pricing_info,
            nearby_providers=nearby_providers,
            safety=SafetyOut(
                is_warning=safety_result.is_warning,
                message=safety_result.message,
                requires_professional=safety_result.requires_professional,
            ),
            booking_handoff=booking_handoff,
            escalation=EscalationOut(
                required=is_escalation,
                type=(
                    safety_result.escalation_type if safety_result.escalation_required
                    else ("human_support_requested" if intent == TopLevelIntent.HUMAN_SUPPORT else None)
                ),
                message=(
                    safety_result.message if safety_result.escalation_required
                    else ("Support team connection initiated." if intent == TopLevelIntent.HUMAN_SUPPORT else None)
                ),
            ),
            quick_replies=quick_replies,
            suggested_actions=suggested_actions,
        )

        if get_settings().ENVIRONMENT != "production":
            latency_ms = int((time.perf_counter() - started_at) * 1000)
            response.debug = {
                "latency_ms": latency_ms,
                "matched_keywords": intent_result.matched_rule_keywords,
                "strategy": ai_router.choose_strategy(intent, request.message),
                "context_adjustment": context_adjustment.note,
                "memory_slots": context_adjustment.memory_slots,
            }

        # Determine development debug logging values
        strategy_used = ai_router.choose_strategy(intent, request.message) if not clarification.needs_clarification else "deterministic"
        rag_used_log = "YES" if strategy_used == "rag" else "NO"
        clarification_required_log = "YES" if clarification.needs_clarification else "NO"
        
        crop_entity = context_adjustment.memory_slots.get("crop") or "None"
        extracted_entities = f"crop: {crop_entity}" if crop_entity != "None" else "None"
        
        final_route = intent.value if intent else "None"
        if category:
            final_route += f" / {category.value}"
            
        detected_intent_log = context_adjustment.memory_slots.get("agri_sub_intent") or intent.value

        logger.info(
            "\n[DEVELOPMENT DEBUG LOG]\n"
            "USER MESSAGE: %s\n"
            "DETECTED INTENT: %s\n"
            "CONFIDENCE: %s\n"
            "EXTRACTED ENTITIES: %s\n"
            "RAG USED: %s\n"
            "CLARIFICATION REQUIRED: %s\n"
            "FINAL ROUTE: %s\n"
            "-----------------------",
            request.message,
            detected_intent_log,
            confidence,
            extracted_entities,
            rag_used_log,
            clarification_required_log,
            final_route
        )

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
        history: Optional[list] = None,
        memory_slots: Optional[dict] = None,
    ) -> str:
        if safety_result.is_warning and safety_result.message:
            return safety_result.message

        if clarification.needs_clarification:
            return clarification.questions[0]

        if intent == TopLevelIntent.HEALTHCARE:
            # Use the accumulated symptom_text from memory (set on first turn) rather
            # than the raw current message which may be a short follow-up like "Nahi"
            # or "Aaj se" — that would cause wrong symptom matching (e.g. fever vs cough).
            symptom_source = (memory_slots or {}).get("symptom_text") or user_message
            last_shown = (memory_slots or {}).get("guidance_shown_for_symptom")

            if last_shown != symptom_source:
                guidance = healthcare_service.get_general_symptom_guidance(symptom_source)
                if memory_slots is not None:
                    memory_slots["guidance_shown_for_symptom"] = symptom_source
                return guidance.message
        if intent == TopLevelIntent.AGRICULTURE:
            sub_intent = (memory_slots or {}).get("agri_sub_intent")
            crop = (memory_slots or {}).get("crop")

            specific_sub_intents = {
                "CROP_CULTIVATION", "CROP_PRODUCTION", "CROP_DISEASE",
                "CROP_PEST", "FERTILIZER", "IRRIGATION", "SOIL_TESTING",
                "AGRI_EXPERT", "TRACTOR_MACHINERY_BOOKING"
            }

            if sub_intent in specific_sub_intents:
                # Bypass early return, let it fall through to RAG/LLM
                pass
            else:
                # For CROP_INFORMATION or AGRICULTURE_GENERAL, check if crop is known
                if crop:
                    last_shown_clarification = (memory_slots or {}).get("clarification_shown_for_crop")
                    if last_shown_clarification != crop:
                        if memory_slots is not None:
                            memory_slots["clarification_shown_for_crop"] = crop
                        lang = getattr(language, "value", str(language)).lower()
                        if lang == "hindi":
                            return f"{crop.capitalize()} के बारे में आप खेती (cultivation), खाद (fertilizer), बीमारी (disease) या उत्पादन (production) के बारे में जानना चाहते हैं?"
                        elif lang == "english":
                            return f"Regarding {crop.capitalize()}, would you like to know about cultivation, fertilizer, disease, or production?"
                        else:
                            return f"{crop.capitalize()} ke baare me aap cultivation, fertilizer, disease ya production ke baare me jaana chahte hain?"
                else:
                    topic = agriculture_service._detect_topic(user_message)
                    last_shown = (memory_slots or {}).get("guidance_shown_for_agri")

                    if topic is not None:
                        if last_shown != topic:
                            guidance = agriculture_service.get_agriculture_guidance(user_message)
                            if memory_slots is not None:
                                memory_slots["guidance_shown_for_agri"] = topic
                            return guidance.message
                    else:
                        current_crop = "general"
                        expected_state = f"general_{current_crop}"
                        if last_shown != expected_state:
                            guidance = agriculture_service.get_agriculture_guidance(user_message)
                            if memory_slots is not None:
                                memory_slots["guidance_shown_for_agri"] = expected_state
                            return guidance.message

        if intent == TopLevelIntent.POOJA:
            occasion = pooja_service._detect_occasion(user_message)
            last_shown = (memory_slots or {}).get("guidance_shown_for_pooja")

            if occasion is not None:
                if last_shown != occasion:
                    guidance = pooja_service.get_pooja_guidance(user_message)
                    if memory_slots is not None:
                        memory_slots["guidance_shown_for_pooja"] = occasion
                    return guidance.message
            elif last_shown is None:
                guidance = pooja_service.get_pooja_guidance(user_message)
                if memory_slots is not None:
                    memory_slots["guidance_shown_for_pooja"] = "general"
                return guidance.message
        if intent == TopLevelIntent.SKINCARE_BEAUTY:
            return skincare_service.get_skincare_guidance(user_message).message
        if intent == TopLevelIntent.DAILY_ASSISTANCE:
            return daily_assistance_service.get_daily_assistance_guidance(category).message
        if intent == TopLevelIntent.HUMAN_SUPPORT:
            frustrated = human_support_service.has_frustration_signal(user_message)
            return human_support_service.get_human_support_response(
                user_message=user_message,
                is_frustration_triggered=frustrated,
            ).message

        strategy = ai_router.choose_strategy(intent, user_message)

        if strategy == "deterministic":
            return self._get_fallback_message(intent, category, language, memory_slots)

        context_block = None
        if strategy == "rag":
            chunks = rag_service.retrieve(intent, user_message)
            context_block = rag_service.build_context_block(chunks)

        chat_messages = prompts.build_chat_messages(
            intent=intent.value,
            user_message=user_message,
            language=language.value,
            history=history,
            context_block=context_block,
            memory_slots=memory_slots,
        )

        llm_client = get_llm_client()
        try:
            raw_text = await llm_client.generate_chat(chat_messages)
            return clean_llm_text(raw_text)
        except LLMUnavailableError as exc:
            logger.warning("LLM unavailable, using rich domain fallback: %s", exc)
            return self._get_fallback_message(intent, category, language, memory_slots)

    def _get_fallback_message(
        self,
        intent: TopLevelIntent,
        category: Optional[ServiceCategory],
        language,
        memory_slots: Optional[dict] = None,
    ) -> str:
        lang = getattr(language, "value", str(language)).lower()

        if intent == TopLevelIntent.HOME_REPAIR or category in (
            ServiceCategory.AC_SERVICE, ServiceCategory.PLUMBER,
            ServiceCategory.ELECTRICIAN, ServiceCategory.RO_SERVICE,
            ServiceCategory.APPLIANCE_REPAIR, ServiceCategory.WATERPROOFING,
        ):
            return home_repair_service.get_home_repair_guidance(category, lang, memory_slots)

        if intent == TopLevelIntent.BOOKING:
            if lang == "hindi":
                return "जी बिल्कुल, मैं आपकी बुकिंग करने में मदद करूँगा। कृपया अपना पसंदीदा समय और पता कन्फ़र्म करें।"
            elif lang == "english":
                return "Certainly, I can help schedule your booking. Please confirm your preferred time slot and address."
            else:
                return "Ji bilkul, main aapki booking arrange kar deta hoon. Kripya apna preferred time slot aur location confirm karein."

        if intent == TopLevelIntent.BOOKING_STATUS:
            if lang == "hindi":
                return "आपकी बुकिंग एक्टिव है और टेक्नीशियन असाइन हो चुका है। आप मैप पर लाइव स्टेटस देख सकते हैं।"
            elif lang == "english":
                return "Your booking is currently active and a technician has been assigned. You can track status on the map."
            else:
                return "Aapki booking active hai aur technician assign ho chuka hai. Aap live status track kar sakte hain."

        if intent == TopLevelIntent.SERVICE_DISCOVERY:
            if lang == "hindi":
                return "सर्वोन पर आप होम रिपेयर, पूजा, खेती, ब्यूटी और हेल्थकेयर सेवाएँ वेरिफ़ाइड प्रोफेशनल्स से बुक कर सकते हैं।"
            elif lang == "english":
                return "On Servone24, you can explore verified professionals for Home Repair, Pooja, Agriculture, Salon, and Healthcare."
            else:
                return "Sarvan par aap Home Repair, Pooja, Kheti, Beauty aur Healthcare services verified providers se book kar sakte hain."

        if lang == "hindi":
            return "नमस्ते! मैं सर्वोन असिस्टेंट हूँ। मैं होम रिपेयर, बुकिंग, पूजा, खेती या स्वास्थ्य सेवाओं में आपकी मदद कर सकता हूँ। अपनी समस्या बताइए।"
        elif lang == "english":
            return "Hello! I am your Servone24 Assistant. I can help with Home Repair, Bookings, Pooja rituals, Agriculture, and Healthcare. How can I help you today?"
        else:
            return "Namaste! Main Sarvan Assistant hoon. Main aapki Home Repair, Booking, Pooja, Kheti ya Healthcare me madad kar sakta hoon. Aap apni samasya batayein."
"""
The chat API contract. This is the most important file in the project -
the frontend never has to parse free text; every field here is typed and
predictable.
"""

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, model_validator

from app.utils.enums import EscalationType, ServiceCategory, TopLevelIntent


class LocationIn(BaseModel):
    latitude: float
    longitude: float


class ChatContextIn(BaseModel):
    screen: Optional[str] = None
    selected_service: Optional[str] = None
    booking_id: Optional[str] = None
    previous_intent: Optional[str] = None


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = Field(
        default=None, description="Omit to start a new conversation."
    )
    user_id: Optional[str] = None
    message: str = Field(
        default="", description="Raw user message, any supported language. "
                                 "May be empty when button_action is set."
    )
    button_action: Optional[str] = Field(
        default=None,
        description="Set when the user tapped a category button instead of "
                    "typing free text. One of: HEALTHCARE, HOME_REPAIR, "
                    "BOOKING, POOJA, AGRICULTURE. Maps directly to that "
                    "intent, bypassing text-based intent classification.",
    )
    language: Optional[str] = Field(
        default=None, description="Optional hint: 'hindi' | 'hinglish' | 'english'."
    )
    location: Optional[LocationIn] = None
    context: Optional[ChatContextIn] = None

    @model_validator(mode="after")
    def _require_message_or_button_action(self) -> "ChatRequest":
        if not self.message.strip() and not (self.button_action or "").strip():
            raise ValueError("Either 'message' or 'button_action' must be provided.")
        return self

    model_config = {
        "json_schema_extra": {
            "example": {
                "conversation_id": None,
                "user_id": "user_123",
                "message": "mere AC me cooling nahi aa rahi",
                "button_action": None,
                "language": "hinglish",
                "location": {"latitude": 23.25, "longitude": 77.40},
                "context": {"screen": "home", "selected_service": None, "booking_id": None},
            }
        }
    }


class SelfHelpOut(BaseModel):
    available: bool = False
    steps: List[str] = Field(default_factory=list)


class ProviderCardOut(BaseModel):
    provider_id: str
    business_name: str
    role: str
    verified: bool
    rating: float
    distance_km: Optional[float] = None
    starting_price: float
    availability: str
    completed_jobs: int


class ServiceRecommendationOut(BaseModel):
    category: ServiceCategory
    label: str
    reason: str


class SafetyOut(BaseModel):
    is_warning: bool = False
    message: Optional[str] = None
    requires_professional: bool = False


class EscalationOut(BaseModel):
    required: bool = False
    type: Optional[EscalationType] = None
    message: Optional[str] = None


class BookingHandoffOut(BaseModel):
    selected_service: Optional[str] = None
    problem_description: Optional[str] = None
    conversation_id: Optional[str] = None
    location: Optional[LocationIn] = None
    preferred_time: Optional[str] = None


class PricingInfoOut(BaseModel):
    starting_price: Optional[float] = None
    inspection_charge: Optional[float] = None
    pricing_terms: Optional[str] = None


class ServiceComparisonOut(BaseModel):
    service_name: str
    description: str
    starting_price: float
    ideal_for: str


class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    language: str
    intent: TopLevelIntent
    category: Optional[ServiceCategory] = None
    confidence: float
    needs_clarification: bool = False
    clarifying_questions: List[str] = Field(default_factory=list)
    self_help: SelfHelpOut = Field(default_factory=SelfHelpOut)
    service_recommendations: List[ServiceRecommendationOut] = Field(default_factory=list)
    service_comparison: List[ServiceComparisonOut] = Field(default_factory=list)
    pricing_info: Optional[PricingInfoOut] = None
    nearby_providers: List[ProviderCardOut] = Field(default_factory=list)
    safety: SafetyOut = Field(default_factory=SafetyOut)
    booking_handoff: Optional[BookingHandoffOut] = None
    escalation: EscalationOut = Field(default_factory=EscalationOut)
    quick_replies: List[str] = Field(default_factory=list)
    suggested_actions: List[Dict[str, Any]] = Field(default_factory=list)
    debug: Optional[Dict[str, Any]] = Field(
        default=None, description="Only populated when ENVIRONMENT != production."
    )
    audio_url: Optional[str] = Field(
        default=None, description="Fetch the spoken reply via GET this path, when available."
    )
    transcript: Optional[str] = Field(
        default=None, description="STT transcript of the user's audio (voice/chat only)."
    )



class ConversationMessageOut(BaseModel):
    role: str
    text: str
    created_at: str


class ConversationOut(BaseModel):
    conversation_id: str
    user_id: Optional[str] = None
    messages: List[ConversationMessageOut]
    intent: Optional[TopLevelIntent] = None
    category: Optional[ServiceCategory] = None
    language: Optional[str] = None
    context: Dict[str, Any] = Field(default_factory=dict)
    created_at: str
    updated_at: str


class ConversationSummaryOut(BaseModel):
    conversation_id: str
    intent: Optional[TopLevelIntent] = None
    category: Optional[ServiceCategory] = None
    language: Optional[str] = None
    last_message_preview: str
    updated_at: str


class RecentConversationsResponse(BaseModel):
    count: int
    conversations: List[ConversationSummaryOut]
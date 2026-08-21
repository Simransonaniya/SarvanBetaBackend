import pytest
from app.ai import prompts
from app.models.conversation import ConversationRecord, MessageRecord
from app.repositories.conversation_repository import ConversationRepository
from app.services import context_service
from app.utils.enums import ServiceCategory, TopLevelIntent


@pytest.mark.asyncio
async def test_slot_extraction_appliance_and_timing():
    slots = context_service.extract_memory_slots(
        user_message="Mera split AC kharab hai, kal shaam 5 baje technician bhej do",
        existing_slots={},
        intent=TopLevelIntent.HOME_REPAIR,
        category=ServiceCategory.AC_SERVICE,
    )
    assert slots["appliance_type"] == "Split AC"
    assert "kal" in slots["preferred_time"] or "5 baje" in slots["preferred_time"]
    assert slots["last_service_category"] == "AC_SERVICE"


@pytest.mark.asyncio
async def test_multi_turn_booking_resolution_from_memory(client):
    # Turn 1: Problem statement
    turn1 = await client.post(
        "/api/v1/chat", json={"message": "Mera AC thanda nahi kar raha"}
    )
    assert turn1.status_code == 200
    data1 = turn1.json()
    conv_id = data1["conversation_id"]
    assert data1["intent"] == "HOME_REPAIR"
    assert data1["category"] == "AC_SERVICE"

    # Turn 2: Provide appliance subtype
    turn2 = await client.post(
        "/api/v1/chat",
        json={"conversation_id": conv_id, "message": "Split AC hai"},
    )
    assert turn2.status_code == 200
    data2 = turn2.json()
    assert data2["category"] == "AC_SERVICE"

    # Turn 3: Confirm booking with timing
    turn3 = await client.post(
        "/api/v1/chat",
        json={"conversation_id": conv_id, "message": "Haan technician bhej do kal 5pm"},
    )
    assert turn3.status_code == 200
    data3 = turn3.json()
    assert data3["intent"] == "BOOKING"
    assert data3["category"] == "AC_SERVICE"
    assert data3["booking_handoff"] is not None
    assert "kal" in data3["booking_handoff"]["preferred_time"].lower() or "5pm" in data3["booking_handoff"]["preferred_time"].lower()

    # Check conversation history endpoint
    history_resp = await client.get(f"/api/v1/conversations/{conv_id}")
    assert history_resp.status_code == 200
    hist = history_resp.json()
    assert len(hist["messages"]) == 6  # 3 user + 3 assistant turns
    assert "memory_slots" in hist["context"]
    assert hist["context"]["memory_slots"].get("appliance_type") == "Split AC"


def test_build_chat_messages_includes_history_and_memory():
    history = [
        MessageRecord(role="user", text="Mere paas split AC hai"),
        MessageRecord(role="assistant", text="Ji, split AC me kya problem aa rahi hai?"),
    ]
    slots = {"appliance_type": "Split AC", "preferred_time": "kal shaam"}

    messages = prompts.build_chat_messages(
        intent="HOME_REPAIR",
        user_message="Cooling nahi kar raha",
        language="hinglish",
        history=history,
        context_block="AC RAG Knowledge",
        memory_slots=slots,
    )

    # 1 system + 2 history + 1 current user message = 4
    assert len(messages) == 4
    assert messages[0]["role"] == "system"
    assert "Split AC" in messages[0]["content"]
    assert "AC RAG Knowledge" in messages[0]["content"]
    assert messages[1]["role"] == "user"
    assert messages[1]["content"] == "Mere paas split AC hai"
    assert messages[2]["role"] == "assistant"
    assert messages[3]["role"] == "user"
    assert messages[3]["content"] == "Cooling nahi kar raha"


@pytest.mark.asyncio
async def test_conversation_repository_memory_slots_merging():
    repo = ConversationRepository()
    conv_id = "test_memory_merge_conv"

    rec1 = await repo.append_message_and_update(
        conversation_id=conv_id,
        user_text="Turn 1",
        assistant_text="Reply 1",
        intent="HOME_REPAIR",
        category="AC_SERVICE",
        language="hinglish",
        context={"memory_slots": {"appliance_type": "Split AC"}},
    )
    assert rec1.context["memory_slots"]["appliance_type"] == "Split AC"

    rec2 = await repo.append_message_and_update(
        conversation_id=conv_id,
        user_text="Turn 2",
        assistant_text="Reply 2",
        intent="BOOKING",
        category="AC_SERVICE",
        language="hinglish",
        context={"memory_slots": {"preferred_time": "Tomorrow 10am"}},
    )
    # Check that both slots are preserved
    assert rec2.context["memory_slots"]["appliance_type"] == "Split AC"
    assert rec2.context["memory_slots"]["preferred_time"] == "Tomorrow 10am"


@pytest.mark.asyncio
async def test_follow_up_single_word_split_answer_flow_hinglish(client):
    # Turn 1: User asks about AC
    res1 = await client.post("/api/v1/chat", json={"message": "Mera AC work nahi kar raha hai"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["intent"] == "HOME_REPAIR"
    assert data1["category"] == "AC_SERVICE"
    assert data1["needs_clarification"] is True

    # Turn 2: User follow-up with single word "Split"
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Split"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["conversation_id"] == conv_id
    assert data2["category"] == "AC_SERVICE"
    assert data2["needs_clarification"] is False
    # Must NOT return the generic failure string
    assert "trouble generating a detailed response" not in data2["message"]
    assert "Split" in data2["message"] or len(data2["self_help"]["steps"]) > 0


@pytest.mark.asyncio
async def test_follow_up_single_word_split_answer_flow_hindi(client):
    # Turn 1: User asks about AC in Hindi
    res1 = await client.post("/api/v1/chat", json={"message": "मेरा एसी काम नहीं कर रहा है"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["category"] == "AC_SERVICE"

    # Turn 2: User follow-up with "स्प्लिट"
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "स्प्लिट"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["category"] == "AC_SERVICE"
    assert "trouble generating a detailed response" not in data2["message"]


@pytest.mark.asyncio
async def test_follow_up_single_word_split_answer_flow_english(client):
    # Turn 1: User asks about AC in English
    res1 = await client.post("/api/v1/chat", json={"message": "My AC is not cooling properly"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["category"] == "AC_SERVICE"

    # Turn 2: User follow-up with "Split"
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Split"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["category"] == "AC_SERVICE"
    assert "trouble generating a detailed response" not in data2["message"]


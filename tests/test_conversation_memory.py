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


@pytest.mark.asyncio
async def test_healthcare_symptom_guidance_no_loop(client):
    # Turn 1: User mentions symptoms
    res1 = await client.post("/api/v1/chat", json={"message": "Mujhe khasi ho rahi hai"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["intent"] == "HEALTHCARE"
    assert data1["needs_clarification"] is True
    assert "Symptoms kab se hain" in data1["message"]

    # Turn 2: User answers clarifying question ("Aaj se")
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Aaj se"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["intent"] == "HEALTHCARE"
    assert data2["needs_clarification"] is False
    assert "Khansi & Zukam (Cough & Cold)" in data2["message"]

    # Turn 3: User follow-up "Gharelu nuske bata dijiye" (should bypass guidance and fall through to RAG/LLM)
    res3 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Gharelu nuske bata dijiye"})
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["intent"] == "HEALTHCARE"
    # It must fall through to RAG/LLM. The response should NOT repeat the original guidance.
    assert "Khansi & Zukam" not in data3["message"]
    assert len(data3["message"]) > 0

    # Turn 4: User mentions new symptom "Mujhe bukhar ho gaya hai"
    res4 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Mujhe bukhar ho gaya hai"})
    assert res4.status_code == 200
    data4 = res4.json()
    assert data4["intent"] == "HEALTHCARE"
    # Should trigger the new symptom guidance (Fever)
    assert "Bukhar" in data4["message"]


@pytest.mark.asyncio
async def test_agriculture_guidance_no_loop(client):
    # Turn 1: User says Crops (triggers crop name clarification)
    res1 = await client.post("/api/v1/chat", json={"message": "Crops"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["intent"] == "AGRICULTURE"
    assert data1["needs_clarification"] is True
    assert "Kaunsi fasal hai" in data1["message"]

    # Turn 2: User answers clarifying question ("Wheat")
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["intent"] == "AGRICULTURE"
    assert data2["needs_clarification"] is False
    assert any(x in data2["message"].lower() for x in ("cultivation", "fertilizer", "production", "disease", "kheti sambandhi"))

    # Turn 3: User follow-up "Wheat production are very less" (should fall through to RAG/LLM)
    res3 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat production are very less"})
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["intent"] in ("AGRICULTURE", "GENERAL_QUERY")
    # Should not repeat the general welcome message
    assert "Kheti sambandhi" not in data3["message"]
    assert len(data3["message"]) > 0

    # Turn 4: User switches crop "Soyabean"
    res4 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Soyabean"})
    assert res4.status_code == 200
    data4 = res4.json()
    assert data4["intent"] in ("AGRICULTURE", "GENERAL_QUERY")
    # Shows crop-specific clarification if intent is AGRICULTURE
    if data4["intent"] == "AGRICULTURE":
        assert any(x in data4["message"].lower() for x in ("regarding", "cultivation", "fertilizer", "production", "disease", "kheti"))


@pytest.mark.asyncio
async def test_pooja_guidance_no_loop(client):
    # Turn 1: User asks Pooja (triggers general list welcome)
    res1 = await client.post("/api/v1/chat", json={"message": "Pooja"})
    assert res1.status_code == 200
    data1 = res1.json()
    conv_id = data1["conversation_id"]
    assert data1["intent"] == "POOJA"
    assert "kaunsi pooja ke baare mein" in data1["message"].lower()

    # Turn 2: User follow-up query "muhurat check" (should fall through to RAG/LLM)
    res2 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "muhurat check"})
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["intent"] == "POOJA"
    # Should not repeat the list welcome message
    assert "kaunsi pooja ke baare mein" not in data2["message"].lower()
    assert len(data2["message"]) > 0

    # Turn 3: User says specific occasion "Griha pravesh" (should trigger occasion guidance)
    res3 = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Griha pravesh"})
    assert res3.status_code == 200
    data3 = res3.json()
    assert data3["intent"] == "POOJA"
    assert "Housewarming" in data3["message"] or "pravesh" in data3["message"].lower()


@pytest.mark.asyncio
async def test_all_15_routing_scenarios(client):
    conv_id = "conv_15_scenarios_test"

    # Query 10: "Hello"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Hello"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "GENERAL_QUERY"

    # Query 11: "Python kya hai?"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Python kya hai?"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "GENERAL_QUERY"
    assert len(data["message"]) > 0

    # Query 12: "What is photosynthesis?"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "What is photosynthesis?"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "GENERAL_QUERY"

    # Query 1: "Wheat"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 2: "Mujhe wheat ke bare me janna hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Mujhe wheat ke bare me janna hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 3: "Wheat crop ka production kam ho raha hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat crop ka production kam ho raha hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 4: "Soyabean grow karna hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Soyabean grow karna hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 5: "Wheat kaise ugaye?"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat kaise ugaye?"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 6: "Wheat me fertilizer kaunsa dale?"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat me fertilizer kaunsa dale?"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 7: "Wheat ke patte peele ho rahe hain"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Wheat ke patte peele ho rahe hain"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "GENERAL_QUERY")

    # Query 8: "Mujhe tractor book karna hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Mujhe tractor book karna hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] in ("AGRICULTURE", "BOOKING")
    assert data["category"] == "TRACTOR"

    # Query 9: "Soil test karwana hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Soil test karwana hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "AGRICULTURE"
    assert data["category"] == "SOIL_TESTING"

    # Query 13: "Mujhe wheat ki farming me expert se baat karni hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Mujhe wheat ki farming me expert se baat karni hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "AGRICULTURE"
    assert data["category"] in ("AGRI_EXPERT", "SOIL_TESTING")

    # Query 14: "Production kam hai"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Production kam hai"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "AGRICULTURE"

    # Query 15: "Fertilizer"
    res = await client.post("/api/v1/chat", json={"conversation_id": conv_id, "message": "Fertilizer"})
    assert res.status_code == 200
    data = res.json()
    assert data["intent"] == "AGRICULTURE"

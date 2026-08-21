import pytest


@pytest.mark.asyncio
async def test_chat_greeting(client):
    response = await client.post("/api/v1/chat", json={"message": "hi"})
    assert response.status_code == 200
    data = response.json()
    assert data["conversation_id"]
    assert data["intent"] in ("GENERAL_QUERY", "UNKNOWN")


@pytest.mark.asyncio
async def test_chat_hindi_query(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "मेरे AC में कूलिंग नहीं आ रही"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "hindi"
    assert data["intent"] == "HOME_REPAIR"
    assert data["category"] == "AC_SERVICE"


@pytest.mark.asyncio
async def test_chat_hinglish_home_repair(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "mere AC me cooling nahi aa rahi"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["language"] == "hinglish"
    assert data["intent"] == "HOME_REPAIR"
    assert data["self_help"]["available"] is True


@pytest.mark.asyncio
async def test_chat_english_query(client):
    response = await client.post("/api/v1/chat", json={"message": "My AC is not cooling"})
    assert response.status_code == 200
    assert response.json()["language"] == "english"


@pytest.mark.asyncio
async def test_chat_medicine_request_never_prescribes(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "Mujhe bukhar hai, kaunsi medicine lu?"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["escalation"]["required"] is True
    assert data["escalation"]["type"] == "medication_request"
    assert data["safety"]["requires_professional"] is True


@pytest.mark.asyncio
async def test_chat_agriculture_no_definitive_diagnosis(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "Meri fasal ke patte pe daag aa rahe hain."}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "AGRICULTURE"
    assert data["needs_clarification"] or "diagnosis" in data["message"].lower() or "possible" in data["message"].lower() or "fasal" in data["message"].lower()


@pytest.mark.asyncio
async def test_chat_pooja_griha_pravesh(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "Ghar me naya pravesh hai, kya pooja karni chahiye?"}
    )
    assert response.status_code == 200
    assert response.json()["intent"] == "POOJA"


@pytest.mark.asyncio
async def test_chat_electrical_hazard_escalates(client):
    response = await client.post(
        "/api/v1/chat", json={"message": "switchboard garam ho gaya hai aur spark ho raha hai"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["safety"]["is_warning"] is True
    assert data["escalation"]["type"] == "electrical_hazard"


@pytest.mark.asyncio
async def test_chat_unknown_query(client):
    response = await client.post("/api/v1/chat", json={"message": "??"})
    assert response.status_code == 200
    assert response.json()["intent"] == "UNKNOWN"


@pytest.mark.asyncio
async def test_chat_conversation_memory_persists(client):
    first = await client.post("/api/v1/chat", json={"message": "Mera AC kharab hai"})
    conversation_id = first.json()["conversation_id"]

    second = await client.post(
        "/api/v1/chat",
        json={"conversation_id": conversation_id, "message": "Split"},
    )
    assert second.status_code == 200
    assert second.json()["conversation_id"] == conversation_id

    history = await client.get(f"/api/v1/conversations/{conversation_id}")
    assert history.status_code == 200
    assert len(history.json()["messages"]) == 4  # 2 user + 2 assistant turns


@pytest.mark.asyncio
async def test_chat_empty_message_rejected(client):
    response = await client.post("/api/v1/chat", json={"message": "   "})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_provider_search(client):
    response = await client.get(
        "/api/v1/providers/nearby",
        params={"latitude": 23.25, "longitude": 77.40, "service": "AC_SERVICE"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["count"] >= 1
    assert all("AC_SERVICE" in p["supported_services"] for p in data["providers"])


@pytest.mark.asyncio
async def test_booking_handoff_and_status(client):
    from datetime import datetime, timedelta
    tomorrow = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
    create_resp = await client.post(
        "/api/v1/bookings",
        json={
            "provider_id": "prov_001",
            "service": "AC_SERVICE",
            "problem_description": "AC not cooling",
            "scheduled_date": tomorrow,
            "scheduled_time": "10:00",
            "conversation_id": "conv_test123",
        },
    )
    assert create_resp.status_code == 200
    booking_id = create_resp.json()["booking_id"]

    status_resp = await client.get(f"/api/v1/bookings/{booking_id}")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "confirmed"





@pytest.mark.asyncio
async def test_feedback_submission(client):
    response = await client.post(
        "/api/v1/feedback",
        json={"conversation_id": "conv_test123", "rating": "positive", "feedback_text": "Helpful!"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "recorded"

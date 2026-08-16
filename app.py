"""
SarvanBeta Test Frontend - a Streamlit dev/testing tool, NOT the product
frontend. The real product frontend will be built separately (React/RN)
by someone else, per the backend spec's boundary. This exists purely so
you can manually test the chatbot conversationally instead of retyping
requests into Swagger every time.

Run with: streamlit run app.py
Requires the backend running at http://127.0.0.1:8000 (or edit BACKEND_URL below).
"""

import uuid

import requests
import streamlit as st

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="SarvanBeta Test Console", page_icon="🛠️", layout="wide")


def render_structured_response(data: dict) -> None:
    """
    Shows everything beyond the plain message text, so you can see the
    AI's full structured output during testing - not just what a real
    end user would see.
    """
    intent = data.get("intent")
    category = data.get("category")
    confidence = data.get("confidence")

    cols = st.columns(3)
    cols[0].metric("Intent", intent or "-")
    cols[1].metric("Category", category or "-")
    cols[2].metric("Confidence", f"{confidence:.2f}" if confidence is not None else "-")

    safety = data.get("safety") or {}
    if safety.get("is_warning"):
        st.error(f"⚠️ SAFETY WARNING: {safety.get('message')}")

    escalation = data.get("escalation") or {}
    if escalation.get("required"):
        st.warning(f"🚨 ESCALATION: type={escalation.get('type')}")

    if data.get("needs_clarification"):
        for q in data.get("clarifying_questions", []):
            st.info(f"❓ {q}")

    self_help = data.get("self_help") or {}
    if self_help.get("available"):
        with st.expander("🔧 Self-help steps"):
            for i, step in enumerate(self_help.get("steps", []), start=1):
                st.write(f"{i}. {step}")

    recommendations = data.get("service_recommendations") or []
    if recommendations:
        with st.expander(f"💡 Service recommendations ({len(recommendations)})"):
            for rec in recommendations:
                st.write(f"**{rec.get('label')}** ({rec.get('category')}) - {rec.get('reason')}")

    providers = data.get("nearby_providers") or []
    if providers:
        with st.expander(f"👷 Nearby providers ({len(providers)})"):
            for p in providers:
                verified_badge = "✅ Verified" if p.get("verified") else "⚠️ Not verified"
                st.write(
                    f"**{p.get('business_name')}** ({p.get('role')}) - "
                    f"⭐ {p.get('rating')} - {p.get('distance_km')} km - "
                    f"₹{p.get('starting_price')} - {verified_badge}"
                )
                st.caption(f"provider_id: `{p.get('provider_id')}`")

    booking_handoff = data.get("booking_handoff")
    if booking_handoff:
        with st.expander("📋 Booking handoff"):
            st.json(booking_handoff)

    debug = data.get("debug")
    if debug:
        with st.expander("🐛 Debug info"):
            st.json(debug)


# ---------- Session state ----------
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = None
if "messages" not in st.session_state:
    st.session_state.messages = []
if "user_id" not in st.session_state:
    st.session_state.user_id = f"test_user_{uuid.uuid4().hex[:6]}"


# ---------- Sidebar: test controls ----------
with st.sidebar:
    st.header("Test Controls")

    st.session_state.user_id = st.text_input("user_id", value=st.session_state.user_id)

    st.subheader("Location")
    latitude = st.number_input("Latitude", value=23.25, format="%.4f")
    longitude = st.number_input("Longitude", value=77.40, format="%.4f")

    st.subheader("Context")
    screen = st.selectbox("screen", ["home", "service_detail", "booking_form"], index=0)
    selected_service = st.text_input("selected_service (e.g. AC_SERVICE)", value="")

    if st.button("🔄 New Conversation", use_container_width=True):
        st.session_state.conversation_id = None
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.caption(f"Backend: {BACKEND_URL}")
    st.caption(f"conversation_id: `{st.session_state.conversation_id or 'not started'}`")

    try:
        health = requests.get(f"{BACKEND_URL}/health", timeout=3)
        if health.status_code == 200:
            st.success("Backend is reachable")
        else:
            st.error(f"Backend returned {health.status_code}")
    except requests.exceptions.RequestException:
        st.error("Backend not reachable - is `python run.py` running?")


# ---------- Main chat area ----------
st.title("🛠️ SarvanBeta Test Console")
st.caption("Dev testing tool - calls your real backend at `/api/v1/chat`. Not the product frontend.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["text"])
        if msg["role"] == "assistant" and msg.get("data"):
            render_structured_response(msg["data"])


# ---------- Chat input ----------
user_message = st.chat_input("Type a message (Hindi/Hinglish/English)...")

if user_message:
    st.session_state.messages.append({"role": "user", "text": user_message, "data": None})

    payload = {
        "conversation_id": st.session_state.conversation_id,
        "user_id": st.session_state.user_id,
        "message": user_message,
        "location": {"latitude": latitude, "longitude": longitude},
        "context": {
            "screen": screen,
            "selected_service": selected_service or None,
        },
    }

    try:
        response = requests.post(f"{BACKEND_URL}/api/v1/chat", json=payload, timeout=30)
        response.raise_for_status()
        data = response.json()

        st.session_state.conversation_id = data.get("conversation_id")
        st.session_state.messages.append(
            {"role": "assistant", "text": data.get("message", ""), "data": data}
        )

    except requests.exceptions.RequestException as e:
        st.session_state.messages.append(
            {"role": "assistant", "text": f"⚠️ Request failed: {e}", "data": None}
        )

    st.rerun()
# SarvanBeta / ServOne — AI Assistance Backend

Backend for **"SarvanBeta – Har Sawaal Ka Smart Saathi"**. This repo is
**backend only** — no frontend/React/Flutter code. It exposes REST APIs
that any frontend can call.

Core flow implemented: `ASK → UNDERSTAND → CLARIFY → GUIDE → SUGGEST →
CONNECT → BOOK → TRACK → SUPPORT`.

---

## 1. What we built and why (architecture in one page)

```
Frontend
   |
   |  POST /api/v1/chat
   v
FastAPI route (app/api/routes/chat.py)
   |
   v
ChatService.handle_chat()   <-- app/services/chat_service.py, the orchestrator
   |
   ├─ 1. Language detection        (app/utils/language.py)
   ├─ 2. Safety check              (app/services/safety_service.py)   <- runs BEFORE the LLM, can override everything
   ├─ 3. Intent classification     (app/services/intent_service.py)
   ├─ 4. Clarification check       (app/services/clarification_service.py)
   ├─ 5. Message generation        (app/ai/llm.py + app/ai/prompts.py + app/services/rag_service.py)
   ├─ 6. Self-help steps           (app/services/home_repair_service.py)
   ├─ 7. Service recommendation    (app/services/recommendation_service.py)
   ├─ 8. Nearby providers          (app/services/provider_service.py -> app/repositories/provider_repository.py)
   ├─ 9. Booking handoff payload   (app/services/booking_service.py)
   └─ 10. Save to conversation     (app/repositories/conversation_repository.py)
   |
   v
Structured JSON (app/schemas/chat.py) -> Frontend renders cards, never parses text
```

**Why this shape, not LangGraph:** the spec allows LangGraph "only if it
provides a clear benefit." For a linear pipeline like this, a graph
library adds a dependency and a new mental model without adding anything
plain `async` Python function calls don't already give you. If the
pipeline later grows branches/loops (e.g. multi-turn tool-calling), this
is the natural point to introduce LangGraph — the node names in the spec
(`safety_check → intent_router → clarification → rag → response_generator
→ recommendation`) map 1:1 onto the steps above, so migrating later is
mostly mechanical.

**Why MongoDB is optional at first:** every repository talks to
`app/db/database.py::get_collection()`, which returns a real Motor
(MongoDB) collection if `MONGODB_URI` is set, or an in-memory Python-dict
mock otherwise. You can build and test the entire API before installing
MongoDB. Flip one `.env` variable later — zero code changes.
**Assumption — needs confirmation from company.**

**Why Hugging Face, mock-by-default:** `LLM_PROVIDER=huggingface` calls
the real Hugging Face Inference API. If `HF_TOKEN` is empty, the app
automatically uses a clearly-labeled `MockLLMClient` instead, so you can
verify the whole pipeline (routes, safety, intent, providers, booking,
persistence) before you have real model credentials.

---

## 2. Folder structure

```
SarvanBetaBackend/
├── app/
│   ├── main.py                 # FastAPI app factory, middleware, routers, error handlers
│   ├── api/routes/              # One file per resource: chat, health, providers, bookings, conversations, feedback
│   ├── core/                    # config.py (.env), logging.py, security.py (CORS, request-ID, auth stub)
│   ├── models/                  # DB document shapes (pydantic)
│   ├── schemas/                 # API request/response shapes (pydantic) — the public contract
│   ├── services/                # All business logic: safety, intent, clarification, recommendation,
│   │                             #   provider ranking, booking, healthcare/agriculture/pooja/home-repair, RAG
│   ├── ai/                      # llm.py (HF client + mock), prompts.py, router.py (strategy chooser), response_parser.py
│   ├── repositories/            # DB access only — services never touch the DB directly
│   ├── db/                      # database.py (Mongo/in-memory switch), seed.py (mock provider data)
│   └── utils/                   # enums.py (all intent/category strings), language.py, location.py, validators.py
├── data/
│   ├── knowledge/                # Markdown knowledge base, one folder per category, used by RAG
│   └── providers/mock_providers.json   # MOCK provider data for local dev
├── tests/                        # pytest suite
├── .env.example
├── .gitignore
├── requirements.txt
├── pytest.ini
├── run.py
└── README.md   (this file)
```

---

## 3. Install & run in VS Code on Windows

**Step 1 — open the folder in VS Code**
File → Open Folder → select `SarvanBetaBackend`.

**Step 2 — create a virtual environment** (open a terminal in VS Code:
`` Ctrl+` ``, make sure it's PowerShell or Command Prompt):

```powershell
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` appear at the start of your terminal prompt.
If VS Code asks "Select interpreter", pick the one inside `venv`.

**Step 3 — install dependencies**

```powershell
pip install -r requirements.txt
```

**Step 4 — create your `.env` file**

```powershell
copy .env.example .env
```

Open `.env` in VS Code. For a first run you don't need to change
anything — `HF_TOKEN` and `MONGODB_URI` can stay empty; the app will use
the mock LLM and in-memory database automatically.

**Step 5 — run the server**

```powershell
python run.py
```

Expected output: uvicorn logs ending with something like
`Application startup complete.` and a line saying it's listening on
`http://127.0.0.1:8000`.

**Step 6 — open Swagger**

Go to: http://127.0.0.1:8000/docs

You should see every endpoint listed (health, chat, conversations,
providers, booking, feedback), each with a "Try it out" button.

---

## 4. Testing every API

### Swagger (easiest)
Open http://127.0.0.1:8000/docs, click an endpoint, "Try it out", fill
the example body, "Execute".

### curl
```bash
curl http://127.0.0.1:8000/health

curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"mere AC me cooling nahi aa rahi\"}"

curl "http://127.0.0.1:8000/api/v1/providers/nearby?latitude=23.25&longitude=77.40&service=AC_SERVICE"
```

### Postman
Import via URL `http://127.0.0.1:8000/openapi.json` (Postman: Import →
Link), which gives you every endpoint pre-configured.

### Automated tests (pytest)
```powershell
pytest -v
```
Expected: all tests pass (green). These cover health, chat in Hindi/
Hinglish/English, home repair, healthcare (never prescribes), agriculture
(never definitively diagnoses), pooja, safety escalation (electrical
hazard), unknown queries, conversation memory, provider search, booking
handoff, and feedback.

---

## 5. Example request/response

**Request:**
```json
POST /api/v1/chat
{
  "message": "mere AC me cooling nahi aa rahi",
  "location": { "latitude": 23.25, "longitude": 77.40 }
}
```

**Response (shape):**
```json
{
  "conversation_id": "conv_ab12cd34ef56",
  "message": "...",
  "language": "hinglish",
  "intent": "HOME_REPAIR",
  "category": "AC_SERVICE",
  "confidence": 0.8,
  "needs_clarification": true,
  "clarifying_questions": ["Aapke paas kis type ka AC hai - split ya window?"],
  "self_help": { "available": true, "steps": ["..."] },
  "service_recommendations": [{ "category": "AC_SERVICE", "label": "AC Service", "reason": "..." }],
  "nearby_providers": [],
  "safety": { "is_warning": false, "message": null, "requires_professional": false },
  "booking_handoff": null,
  "escalation": { "required": false, "type": null, "message": null }
}
```
(`nearby_providers` is empty here because `needs_clarification` is true —
by design we don't show providers until the clarifying question is
answered, to avoid noisy premature recommendations.)

---

## 6. Common errors & fixes

| Error | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'fastapi'` | You forgot to activate the venv, or forgot `pip install -r requirements.txt`. |
| `python run.py` does nothing / exits immediately | Check `.env` exists (copy from `.env.example`). |
| `422 Unprocessable Entity` on `/chat` | Your `message` field is empty or missing — it's required. |
| Hugging Face calls fail / timeout | Check `HF_TOKEN` is a valid token and you have internet access; otherwise leave it empty to use the mock LLM. |
| MongoDB connection errors | Leave `MONGODB_URI` empty to use the in-memory store, or double-check your connection string. |
| Port 8000 already in use | Change `PORT` in `.env`, or stop whatever else is using it. |

---

## 7. Performance notes

- Simple greetings ("hi", "namaste") skip the LLM and RAG entirely (see
  `app/ai/router.py::choose_strategy`).
- RAG only runs for intents where a local knowledge base exists and adds
  real value (home repair, healthcare, agriculture, pooja, skincare).
- Provider search only runs once category + location are known — it
  never runs speculatively.
- The LLM client uses a single `httpx.AsyncClient` per call with a
  configurable timeout (`LLM_TIMEOUT_SECONDS`) so one slow model call
  can't hang the whole request indefinitely.

---

## 8. Frontend integration contract

```
Frontend
   ↓ POST /api/v1/chat  (see request/response shape above)
Backend → AI processing → structured JSON
Frontend renders:
   - message              -> chat bubble
   - clarifying_questions -> quick-reply chips
   - self_help.steps      -> self-help checklist card
   - service_recommendations -> service card(s)
   - nearby_providers     -> provider card(s)
   - safety.message       -> warning banner (when safety.is_warning is true)
   - booking_handoff      -> "Book now" CTA, pre-fills the booking form
   - escalation           -> "Talk to a professional / human support" CTA
```

---

## 9. Deployment (Render — after local development is complete)

1. Push this repo to GitHub.
2. Render → New → Web Service → connect the GitHub repo.
3. **Build command:** `pip install -r requirements.txt`
4. **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. **Environment variables:** add everything from `.env.example` in
   Render's dashboard (never commit real secrets to GitHub).
   - Set `ENVIRONMENT=production`.
   - Set `CORS_ORIGINS` to your actual frontend domain(s) — do not leave
     it as `*` in production once auth is added.
   - Set a real `MONGODB_URI` (e.g. MongoDB Atlas) so data persists
     across deploys/restarts — the in-memory mock loses data on every
     restart, which is fine for a Render free-tier demo but not for
     real users.
6. **Health check path:** `/health` — Render will use this to know the
   service is alive.
7. Deploy, then confirm `https://<your-app>.onrender.com/docs` loads.

---

## 10. Explicitly out of scope / assumptions needing company confirmation

- **Authentication**: `app/core/security.py::get_current_user` is a
  placeholder that allows anonymous access. Wire real auth into that one
  function once the company defines the mechanism.
- **Real booking/marketplace API**: `/api/v1/booking/handoff` returns a
  clean handoff payload, not a real booking — no company booking API was
  provided.
- **Real provider data**: `data/providers/mock_providers.json` is
  clearly-labeled mock data for local development. Replace
  `ProviderRepository` with a call into the real platform data source
  when available — nothing else needs to change.
- **LangChain/LangGraph**: not used yet — see architecture note above for
  when to introduce them.

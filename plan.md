# Chat_Service — Implementation Plan

> **Purpose**: This document is a complete, executable specification for building the `Chat_Service` — a FastAPI microservice that manages chat conversations, message persistence, and proxies queries to the AI agent. It is written for Claude Code to implement end-to-end.

---

## 1. System context

```
┌──────────┐       ┌───────────────┐       ┌──────────────┐
│    FE    │──────▶│ Chat_Service  │──────▶│   BE (AI)    │
│ (React)  │◀──────│ (FastAPI)     │◀──────│ (FastAPI +   │
│          │  SSE  │ Port: 8001    │  SSE  │  LangChain)  │
│          │       │               │       │  Port: 8000  │
└──────────┘       │   ┌───────┐   │       └──────────────┘
                   │   │MongoDB│   │
                   │   └───────┘   │
                   └───────────────┘
```

- **Chat_Service** is the ONLY service the frontend talks to. It handles auth, conversation CRUD, message persistence, and proxies AI queries.
- **BE (AI agent)** lives on the same VPS. Chat_Service calls it at `http://localhost:8000`. The AI agent has NO authentication — it trusts calls from Chat_Service on localhost.
- **MongoDB** runs on the same customer VPS. The connection string is provided via environment variable. There is ONE database per deployment — no multi-tenant routing needed.
- **Firebase Auth** is a shared cloud service. The JWT provides `uid` (user_id) which is used to isolate conversations at the user level within the database.
- **No CORS** is needed — frontend and Chat_Service are served from the same domain.
- **Deployment model**: Each customer gets their own VPS running the full stack (FE, Chat_Service, BE, MongoDB). All services are co-located. The only shared cloud services are Firebase Auth and Pinecone/Neo4j.

---

## 2. Tech stack

| Component | Choice | Reason |
|-----------|--------|--------|
| Framework | FastAPI (Python 3.11+) | Matches BE stack, async-native, SSE support |
| MongoDB driver | Motor (async) | Non-blocking MongoDB operations for FastAPI |
| Auth | firebase-admin SDK | Validate Firebase JWTs, extract custom claims |
| HTTP client | httpx (async) | Async streaming support for proxying SSE from AI agent |
| Server | Uvicorn | ASGI server for FastAPI |
| Env config | pydantic-settings | Type-safe environment variable loading |
| ID generation | Python `uuid` | UUID4 for conversation and message IDs |

---

## 3. Project structure

```
Chat_Service/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app factory, lifespan, middleware
│   ├── config.py                  # Settings from environment variables
│   ├── dependencies.py            # Dependency injection (DB, auth)
│   │
│   ├── auth/
│   │   ├── __init__.py
│   │   └── firebase.py            # Firebase JWT validation, user extraction
│   │
│   ├── db/
│   │   ├── __init__.py
│   │   ├── mongodb.py             # Motor client manager, tenant DB resolver
│   │   └── indexes.py             # Index creation on startup
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── conversation.py        # Conversation document model
│   │   ├── message.py             # Message document model
│   │   └── api_schemas.py         # Request/response Pydantic models for API
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── conversations.py       # Conversation CRUD endpoints
│   │   ├── query.py               # Query proxy + SSE streaming endpoint
│   │   └── health.py              # Health check
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── conversation_service.py  # Business logic for conversations
│   │   ├── message_service.py       # Business logic for messages
│   │   └── agent_proxy.py          # HTTP proxy to AI agent with SSE forwarding
│   │
│   └── utils/
│       ├── __init__.py
│       └── id_gen.py               # UUID generation helpers
│
├── requirements.txt
├── .env.example
├── Dockerfile
└── README.md
```

---

## 4. Environment variables

Create `.env.example` with these variables. All are required unless marked optional.

```env
# ── MongoDB ──
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB_NAME=connexsosi
# Single database name — each customer VPS has its own MongoDB instance

# ── Firebase ──
FIREBASE_SERVICE_ACCOUNT_PATH=./firebase-service-account.json
# Path to the Firebase Admin SDK service account JSON file

# ── AI Agent ──
AGENT_BASE_URL=http://localhost:8000
AGENT_QUERY_ENDPOINT=/api/v1/query/stream
AGENT_QUERY_TIMEOUT=120
# Timeout in seconds for AI agent responses (LLM can be slow)

# ── Server ──
HOST=0.0.0.0
PORT=8001
LOG_LEVEL=info

# ── Limits (optional) ──
MAX_MESSAGE_LENGTH=2000
MAX_CONVERSATIONS_PER_USER=100
CONVERSATION_HISTORY_WINDOW=10
# Number of previous messages to send to the AI agent (max 10, since agent accepts 11 total including the new user message)
```

---

## 5. Configuration (`app/config.py`)

Use `pydantic-settings` to load and validate env vars:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # MongoDB
    mongodb_uri: str
    mongodb_db_name: str = "connexsosi"

    # Firebase
    firebase_service_account_path: str

    # AI Agent
    agent_base_url: str = "http://localhost:8000"
    agent_query_endpoint: str = "/api/v1/query/stream"
    agent_query_timeout: int = 120

    # Server
    host: str = "0.0.0.0"
    port: int = 8001
    log_level: str = "info"

    # Limits
    max_message_length: int = 2000
    max_conversations_per_user: int = 100
    conversation_history_window: int = 10

    class Config:
        env_file = ".env"
```

---

## 6. MongoDB design

### 6.1 Database connection

Each customer VPS has its own MongoDB instance. The connection string and database name come from environment variables — no dynamic resolution needed.

```python
db = motor_client[settings.mongodb_db_name]
# e.g. motor_client["connexsosi"]
```

User isolation is handled at the **query level**, not the database level. Every query to both collections MUST filter by `user_id` to prevent users within the same organization from seeing each other's data.

### 6.2 Collections

The database has TWO collections:

#### `conversations`

```json
{
  "_id": "conv_550e8400-e29b-41d4-a716-446655440000",
  "user_id": "firebase_uid_abc",
  "title": "What was Q3 revenue for proje",
  "message_count": 4,
  "created_at": "2026-04-15T10:00:00Z",
  "updated_at": "2026-04-15T10:05:00Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `_id` | string | `conv_` + UUID4 |
| `user_id` | string | Firebase UID (from JWT `uid`) |
| `title` | string | Auto-generated: first 50 chars of first user message |
| `message_count` | int | Running count of messages (incremented on each save) |
| `created_at` | datetime | ISO 8601, set on creation |
| `updated_at` | datetime | ISO 8601, updated on every new message |

#### `messages`

```json
{
  "_id": "msg_550e8400-e29b-41d4-a716-446655440001",
  "conversation_id": "conv_550e8400-e29b-41d4-a716-446655440000",
  "user_id": "firebase_uid_abc",
  "role": "assistant",
  "content": "Based on the data, Q3 revenue was...",
  "sources": [
    {
      "type": "collection",
      "name": "revenue_quarterly",
      "details": "Queried revenue collection filtered by Q3 2025"
    }
  ],
  "suggestions": [
    {
      "module": "Finance",
      "options": [
        {
          "kb_id": "6641a1b2c3d4e5f6a7b8c9d0",
          "display_question": "Show Q3 expenses breakdown",
          "module": "Finance"
        }
      ]
    }
  ],
  "metadata": {
    "intent": "database_query",
    "latency_ms": 1200
  },
  "created_at": "2026-04-15T10:05:00Z"
}
```

| Field | Type | Description |
|-------|------|-------------|
| `_id` | string | `msg_` + UUID4 |
| `conversation_id` | string | FK to conversations._id |
| `user_id` | string | Firebase UID (denormalized for security — queries always filter by user_id) |
| `role` | string | `"user"` or `"assistant"` |
| `content` | string | Message text. For user messages: the raw input. For assistant messages: the AI response |
| `sources` | array or null | Only for assistant messages. Matches the `Source` schema from the AI agent: `{ type, name, details }` |
| `suggestions` | array or null | Only for assistant messages. Matches `SuggestionGroup[]` from the AI agent |
| `metadata` | object or null | Only for assistant messages. Extensible dict for latency, intent, etc. |
| `created_at` | datetime | ISO 8601 |

**CRITICAL**: The `user_id` field is denormalized into messages intentionally. Every query to the messages collection MUST filter by `user_id` in addition to `conversation_id`. This prevents a user from reading another user's messages by guessing a conversation_id. This is a security requirement.

### 6.3 Indexes

Create these on startup (idempotent via `create_index`):

```python
# conversations collection
await conversations.create_index(
    [("user_id", 1), ("updated_at", -1)],
    name="user_conversations_sorted"
)

# messages collection
await messages.create_index(
    [("conversation_id", 1), ("user_id", 1), ("created_at", 1)],
    name="conversation_messages_sorted"
)
```

The compound index on messages ensures that the query `{ conversation_id: X, user_id: Y, sort: { created_at: 1 } }` is fully covered by the index.

---

## 7. Authentication (`app/auth/firebase.py`)

### 7.1 Firebase Admin initialization

On app startup, initialize Firebase Admin SDK:

```python
import firebase_admin
from firebase_admin import credentials, auth

cred = credentials.Certificate(settings.firebase_service_account_path)
firebase_admin.initialize_app(cred)
```

### 7.2 JWT validation dependency

Create a FastAPI dependency that:

1. Extracts the `Authorization: Bearer <token>` header
2. Calls `firebase_admin.auth.verify_id_token(token)` to validate the JWT
3. Extracts `uid` (the user_id) from the decoded token
4. Returns a `CurrentUser` dataclass

```python
from dataclasses import dataclass

@dataclass
class CurrentUser:
    user_id: str    # Firebase UID
    email: str      # From JWT (optional, may be None)
```

**Error handling**:
- Missing/malformed Authorization header → 401
- Expired token → 401 with message "Token expired"
- Invalid token → 401

Since each customer has their own VPS and MongoDB instance, there is no need for org-level routing. The `user_id` from Firebase is the sole isolation key — all database queries filter by it.

---

## 8. Database layer (`app/db/mongodb.py`)

### 8.1 Motor client manager

Create a singleton Motor client that initializes on app startup and closes on shutdown using FastAPI's lifespan:

```python
from motor.motor_asyncio import AsyncIOMotorClient

class MongoDB:
    client: AsyncIOMotorClient | None = None
    db = None

    def connect(self, uri: str, db_name: str):
        self.client = AsyncIOMotorClient(uri)
        self.db = self.client[db_name]

    def close(self):
        if self.client:
            self.client.close()

    def get_db(self):
        """Returns the single database for this deployment."""
        return self.db
```

### 8.2 Database dependency

Create a simple FastAPI dependency:

```python
async def get_db():
    """Returns the Motor database instance for this deployment."""
    return mongodb.get_db()
```

No tenant routing is needed — the database is fixed per deployment via the `MONGODB_DB_NAME` environment variable.

---

## 9. API schemas (`app/models/api_schemas.py`)

### 9.1 Request models

```python
class CreateConversationRequest(BaseModel):
    title: Optional[str] = None  # If not provided, auto-generated from first message

class UpdateConversationRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)

class SendMessageRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    # max_length should match settings.max_message_length
```

### 9.2 Response models

```python
class ConversationSummary(BaseModel):
    """Used in the sidebar conversation list."""
    id: str
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime

class ConversationListResponse(BaseModel):
    conversations: List[ConversationSummary]
    total: int
    page: int
    limit: int

class SourceResponse(BaseModel):
    type: str       # "collection", "document", "knowledge_base"
    name: str
    details: str

class SuggestionOptionResponse(BaseModel):
    kb_id: str
    display_question: str
    module: str

class SuggestionGroupResponse(BaseModel):
    module: str
    options: List[SuggestionOptionResponse]

class MessageResponse(BaseModel):
    id: str
    role: str       # "user" or "assistant"
    content: str
    sources: Optional[List[SourceResponse]] = None
    suggestions: Optional[List[SuggestionGroupResponse]] = None
    metadata: Optional[dict] = None
    created_at: datetime

class ConversationDetailResponse(BaseModel):
    """Used when loading a full conversation."""
    id: str
    title: str
    messages: List[MessageResponse]
    created_at: datetime
    updated_at: datetime
```

---

## 10. API endpoints (`app/routes/`)

All endpoints are prefixed with `/api`.

### 10.1 Conversations CRUD (`app/routes/conversations.py`)

```
POST   /api/conversations                Create a new conversation
GET    /api/conversations                List user's conversations (paginated)
GET    /api/conversations/{id}           Get conversation with all messages
PATCH  /api/conversations/{id}           Rename a conversation
DELETE /api/conversations/{id}           Delete conversation and all its messages
```

#### `POST /api/conversations`

- **Auth**: Required
- **Body**: `CreateConversationRequest` (optional title)
- **Logic**:
  1. Check if user has reached `max_conversations_per_user`. If yes → 409
  2. Generate `conv_` + UUID4 as `_id`
  3. Set `title` to provided value or `"New Chat"` (will be updated on first message)
  4. Set `message_count` to 0
  5. Insert into `conversations` collection
  6. Return `ConversationSummary`

#### `GET /api/conversations`

- **Auth**: Required
- **Query params**: `page` (default 1), `limit` (default 20, max 50)
- **Logic**:
  1. Query `conversations` where `user_id == current_user.user_id`
  2. Sort by `updated_at` descending
  3. Apply pagination with skip/limit
  4. Also run a count query for `total`
  5. Return `ConversationListResponse`

#### `GET /api/conversations/{id}`

- **Auth**: Required
- **Logic**:
  1. Find conversation where `_id == id AND user_id == current_user.user_id`. If not found → 404
  2. Query `messages` where `conversation_id == id AND user_id == current_user.user_id`, sorted by `created_at` ascending
  3. Return `ConversationDetailResponse` with all messages

#### `PATCH /api/conversations/{id}`

- **Auth**: Required
- **Body**: `UpdateConversationRequest`
- **Logic**:
  1. Update conversation where `_id == id AND user_id == current_user.user_id`. If not matched → 404
  2. Update `title` and `updated_at`
  3. Return updated `ConversationSummary`

#### `DELETE /api/conversations/{id}`

- **Auth**: Required
- **Logic**:
  1. Delete conversation where `_id == id AND user_id == current_user.user_id`. If not matched → 404
  2. Delete ALL messages where `conversation_id == id AND user_id == current_user.user_id`
  3. Return `204 No Content`

**IMPORTANT**: Both deletes (conversation + messages) must filter by `user_id`. Never delete by `conversation_id` alone.

### 10.2 Query + streaming (`app/routes/query.py`)

```
POST   /api/conversations/{id}/query     Send a message and get a streamed response
```

#### `POST /api/conversations/{id}/query`

- **Auth**: Required
- **Body**: `SendMessageRequest`
- **Response**: SSE stream (`text/event-stream`)
- **Logic** (this is the most complex endpoint):

```
Step 1: Validate
  - Find conversation where _id == id AND user_id == current_user.user_id → 404 if not found
  - Validate message length against max_message_length → 400 if too long

Step 2: Save user message
  - Generate msg_ + UUID4
  - Insert into messages collection:
    {
      _id, conversation_id, user_id,
      role: "user", content: request.message,
      sources: null, suggestions: null, metadata: null,
      created_at: now
    }
  - Increment conversation.message_count by 1
  - Update conversation.updated_at to now
  - If this is the FIRST message (message_count was 0 before increment),
    update conversation.title to first 50 chars of request.message

Step 3: Build AI agent payload
  - Fetch the last N messages for this conversation from MongoDB,
    where N = settings.conversation_history_window (default 10)
  - Query: conversation_id == id AND user_id == current_user.user_id,
    sorted by created_at descending, limit N
  - Reverse the result to get chronological order
  - The new user message is already included (just saved in step 2)
  - Transform to the AI agent's ChatRequest format:
    {
      "messages": [
        {"role": "user", "content": "..."},
        {"role": "assistant", "content": "..."},
        ...
        {"role": "user", "content": "<the new message>"}  ← last item
      ]
    }
  - NOTE: The AI agent accepts max 11 messages. With window=10,
    we send at most 10 previous + 0 because the new message IS in the 10.
    So window=10 means the last 10 messages total including the new one.
    Actually: fetch last 11 messages (to match agent max), the newest is the
    one we just saved. This gives the agent the maximum context it supports.

Step 4: Proxy to AI agent via SSE
  - POST to http://localhost:8000/api/v1/query/stream with the ChatRequest JSON
  - Stream the response back to the frontend as SSE
  - The AI agent emits these events:
      event: status   → pipeline progress (e.g., "Classifying intent...")
      event: result   → full ChatResponse JSON
      event: error    → error string
      event: done     → signals end of stream

Step 5: On receiving the "result" event from the AI agent
  - Parse the ChatResponse JSON
  - Save the assistant message to MongoDB:
    {
      _id: msg_ + UUID4,
      conversation_id, user_id,
      role: "assistant",
      content: response.response (could be null if suggestions-only),
      sources: response.sources,
      suggestions: response.suggestions,
      metadata: { "intent": "...", "latency_ms": ... },
      created_at: now
    }
  - Increment conversation.message_count by 1
  - Update conversation.updated_at
  - Forward the event to the frontend, but ENRICH it with the saved message_id:
    event: result
    data: {
      "message_id": "msg_...",
      "response": "...",
      "sources": [...],
      "suggestions": [...]
    }

Step 6: Forward all other events as-is
  - "status" events → forward directly to frontend
  - "error" events → forward to frontend, do NOT save a broken assistant message
  - "done" event → forward to frontend, close the stream
```

### 10.3 Health check (`app/routes/health.py`)

```
GET    /api/health
```

Returns `{ "status": "healthy", "service": "Chat_Service" }`. Optionally ping MongoDB to confirm connectivity.

---

## 11. Agent proxy service (`app/services/agent_proxy.py`)

This is the SSE proxy implementation. Use `httpx.AsyncClient` with streaming:

```python
import httpx
import json

async def stream_agent_query(
    messages: list[dict],
    settings: Settings,
) -> AsyncGenerator[dict, None]:
    """
    Sends a ChatRequest to the AI agent and yields parsed SSE events.
    Each yielded dict has: { "event": str, "data": dict }
    """
    url = f"{settings.agent_base_url}{settings.agent_query_endpoint}"
    payload = {"messages": messages}

    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            url,
            json=payload,
            timeout=httpx.Timeout(settings.agent_query_timeout, connect=5.0),
            headers={"Content-Type": "application/json"},
        ) as response:
            response.raise_for_status()

            event_name = "message"  # default SSE event type
            async for line in response.aiter_lines():
                if line.startswith("event:"):
                    event_name = line[len("event:"):].strip()
                elif line.startswith("data:"):
                    data_str = line[len("data:"):].strip()
                    try:
                        data = json.loads(data_str)
                    except json.JSONDecodeError:
                        data = {"raw": data_str}
                    yield {"event": event_name, "data": data}
                    event_name = "message"  # reset
                elif line == "":
                    pass  # SSE blank line separator
```

**Error handling in the proxy**:
- `httpx.ConnectError` → emit `event: error` with `"AI agent is unavailable"`, close stream
- `httpx.TimeoutException` → emit `event: error` with `"AI agent timed out"`, close stream
- `httpx.HTTPStatusError` → emit `event: error` with the status code, close stream
- Any other exception → emit `event: error` with generic message, close stream

---

## 12. SSE format sent to frontend

The frontend receives these events from Chat_Service:

```
event: status
data: {"type": "status", "message": "Classifying intent..."}

event: status
data: {"type": "status", "message": "Querying database..."}

event: result
data: {
  "type": "result",
  "message_id": "msg_550e8400-...",
  "response": "Based on the data, Q3 revenue was...",
  "sources": [
    {"type": "collection", "name": "revenue_quarterly", "details": "..."}
  ],
  "suggestions": null
}

event: done
data: {"type": "done"}
```

Or in error cases:

```
event: error
data: {"type": "error", "message": "AI agent timed out"}

event: done
data: {"type": "done"}
```

**Frontend responsibilities**:
- `status` events → show a typing/thinking indicator with the status message text
- `result` event → render the assistant message bubble, attach sources as expandable chips, render suggestion buttons if present
- `error` event → show inline error in the chat with a retry option
- `done` event → hide the thinking indicator, finalize the message

---

## 13. App factory and lifespan (`app/main.py`)

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # STARTUP
    settings = Settings()
    mongodb.connect(settings.mongodb_uri, settings.mongodb_db_name)
    initialize_firebase(settings.firebase_service_account_path)
    await ensure_indexes(mongodb.get_db())
    yield
    # SHUTDOWN
    mongodb.close()

app = FastAPI(
    title="Connex SoSi Chat Service",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(conversations_router, prefix="/api")
app.include_router(query_router, prefix="/api")
app.include_router(health_router, prefix="/api")
```

### 13.1 Index creation strategy

Since each deployment has a single fixed database, indexes are created on startup inside the lifespan. `create_index()` is idempotent — safe to call on every boot.

---

## 14. Security considerations

### 14.1 User isolation

Every database query MUST include `user_id == current_user.user_id` in the filter. This is the primary access control mechanism. Users within the same deployment cannot see each other's conversations. This applies to:
- Listing conversations
- Getting conversation detail
- Getting messages
- Updating conversations
- Deleting conversations and messages

### 14.2 Input validation

- Message content: max `MAX_MESSAGE_LENGTH` chars (default 2000), min 1 char
- Conversation title: max 200 chars
- Conversation ID format: validate it starts with `conv_` and is a valid UUID format
- Pagination: `limit` capped at 50, `page` minimum 1

### 14.3 No direct MongoDB exposure

The frontend NEVER receives raw MongoDB documents. All responses go through Pydantic response models that control exactly which fields are exposed.

### 14.4 AI agent is localhost-only

The AI agent (port 8000) should not be exposed to the internet. Only Chat_Service on the same VPS can call it. Use firewall rules (e.g., `ufw`) to block external access to port 8000.

---

## 15. Error responses

All errors follow a consistent format:

```json
{
  "detail": "Human-readable error message"
}
```

| Status | When |
|--------|------|
| 400 | Invalid input (empty message, message too long, bad request body) |
| 401 | Missing, expired, or invalid JWT |
| 403 | Forbidden — user attempting to access a resource they don't own |
| 404 | Conversation not found (or not owned by user) |
| 409 | Conversation limit reached for user |
| 500 | Unexpected server error |
| 502 | AI agent returned an error or is unreachable |
| 504 | AI agent timed out |

---

## 16. Dependencies (`requirements.txt`)

```
fastapi>=0.115.0
uvicorn[standard]>=0.30.0
motor>=3.5.0
firebase-admin>=6.5.0
httpx>=0.27.0
pydantic>=2.8.0
pydantic-settings>=2.4.0
python-dotenv>=1.0.0
```

---

## 17. Dockerfile

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

EXPOSE 8001

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
```

---

## 18. Implementation order

Execute in this order. Each step should be a working, testable increment.

```
Phase 1: Foundation
  1. Create project structure (all folders and __init__.py files)
  2. Implement config.py with Settings
  3. Implement db/mongodb.py (Motor client manager + tenant resolver)
  4. Implement db/indexes.py (ensure_indexes function)
  5. Implement auth/firebase.py (JWT validation + CurrentUser extraction)
  6. Implement dependencies.py (get_current_user, get_db)
  7. Implement main.py (app factory with lifespan)
  8. Implement routes/health.py

Phase 2: Data layer
  9. Implement models/conversation.py (document model)
  10. Implement models/message.py (document model)
  11. Implement models/api_schemas.py (all request/response models)
  12. Implement services/conversation_service.py (CRUD operations)
  13. Implement services/message_service.py (save, list, delete operations)

Phase 3: Conversation CRUD
  14. Implement routes/conversations.py (all 5 endpoints)
  15. Test conversation CRUD manually or with curl

Phase 4: Query proxy
  16. Implement services/agent_proxy.py (SSE proxy to AI agent)
  17. Implement routes/query.py (the /conversations/{id}/query endpoint)
  18. Test full flow: create conversation → send message → receive stream

Phase 5: Hardening
  19. Add request validation (message length, pagination limits)
  20. Add conversation count limits
  21. Add proper logging throughout
  22. Add Dockerfile
  23. Write README.md
```

---

## 19. Things the frontend engineer needs to know

After implementation, share this with the frontend engineer:

1. **Base URL**: `http://<domain>:8001/api`
2. **Auth**: Every request needs `Authorization: Bearer <firebase_jwt>`
3. **Token refresh**: After onboarding (when org_id claim is set), the frontend MUST call `firebase.auth().currentUser.getIdToken(true)` to force a token refresh
4. **SSE connection**: Use `fetch()` with `ReadableStream` (not `EventSource`, because `EventSource` only supports GET — this is POST)
5. **Suggestion handling**: When the `result` event contains `suggestions` and `response` is null, the frontend should render suggestion buttons instead of a text bubble. When clicked, send the `display_question` as a new message
6. **Conversation lifecycle**: Always create a conversation first (`POST /api/conversations`) before sending any messages
7. **Sidebar refresh**: After creating, deleting, or sending a message, re-fetch `GET /api/conversations` to update the sidebar
8. **Error recovery**: On 401 → refresh Firebase token and retry. On SSE `error` event → show retry button that re-POSTs the same message

---

## 20. Things to decide later (out of scope for now)

- **Message editing**: Can users edit a sent message? (Probably not for v1)
- **Regenerate response**: Can users ask the AI to retry? (Would need a `POST /api/conversations/{id}/regenerate` endpoint)
- **File uploads**: Will need `multipart/form-data` support on the query endpoint
- **WebSocket upgrade**: If SSE over POST becomes painful, consider WebSocket for the streaming endpoint
- **Rate limiting**: Add per-user rate limits (e.g., 10 queries per minute) once traffic patterns are understood
- **Message search**: Full-text search across messages within a conversation
- **Export**: Export conversation as PDF/text
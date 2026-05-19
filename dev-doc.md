# Core-BE — Developer Guide

This is the **on-prem Core-BE** for SoSi customer deployments. It's the single backend the chat frontend talks to, and the only on-prem service that holds auth, license, and request-routing concerns. It also fronts every shared cloud service that all customer instances call (Auth/License via Control Plane, Feedback, Analytics, Knowledge).

> **Heads-up on current vs target state.** The runtime today is **messaging-only** — conversation CRUD, SSE query proxy, Firebase JWT auth — implemented in [app/auth/firebase.py](app/auth/firebase.py), [app/routes/](app/routes/), [app/services/](app/services/), [app/models/](app/models/), [app/db/](app/db/), [app/utils/](app/utils/). Eight feature modules and a cloud-client layer are **scaffolded** under [app/core/](app/core/), [app/shared/](app/shared/), [app/modules/](app/modules/), [app/cloud/](app/cloud/) but not yet implemented. The migration is a 12-commit sequence that ships green at every step. Full plan: `~/.claude/plans/can-you-rewrite-omis-iium-intelligence-c-binary-grove.md`.

## What the Core-BE owns

1. **Authentication** — validates JWTs issued by the Central Control Plane (RS256, JWKS-based). No login/signup endpoints in Core-BE; the Control Plane owns that flow.
2. **Users (local cache)** — read-mostly local view of the org's users, populated on first login. Surfaces `GET /api/users/me`, `PATCH /api/users/me` (prefs), `GET /api/users` (admin-only).
3. **License enforcement** — verifies the signed license token, runs a heartbeat against the Control Plane, and gates non-health requests with a 503 "license_inactive" response when the instance enters locked state.
4. **Conversations + messages** — CRUD over the user's chat history.
5. **Query orchestration** — saves the user message, fetches recent context, proxies SSE from the AI Agent on port 8000, saves the assistant message, emits analytics events.
6. **Feedback** — records per-message thumbs up/down with optional comment; persists locally to an outbox and forwards to the cloud Feedback service.
7. **Analytics emission** — fire-and-forget event stream to the cloud Analytics service.
8. **Health** — `/api/health` (liveness), `/api/health/ready` (DB + license check).

## Deployment context

Each customer gets their own VPS running Connex ERP, the AI Agent, a self-hosted LLM, and Core-BE. All four communicate over localhost; only Core-BE makes outbound HTTPS calls to the cloud.

```
                 [ Customer VPS ]                                    [ Cloud ]
┌──────────────────────────────────────────────┐         ┌──────────────────────────────┐
│  Chat FE (Next.js :3000)                     │         │  Central Control Plane       │
│        │  Authorization: Bearer <CP JWT>     │ ◀──────▶│   • Auth (JWKS, RS256)       │
│        ▼                                     │         │   • License Manager          │
│  ┌──────────────────────────────────────┐    │         │   • Version / Update         │
│  │  Core-BE (FastAPI :8001) ◀── this    │ ───┼────────▶│  Feedback / Analytics        │
│  │   • auth (JWT)        users (cache)  │    │         │  Knowledge Service           │
│  │   • license (mw)      conversations  │    │         │                              │
│  │   • cloud clients     query (SSE)    │    │         │                              │
│  └──────────────────────────────────────┘    │         └──────────────────────────────┘
│        │  trusts localhost                   │
│        ▼                                     │
│  AI Agent (FastAPI :8000) ──▶ Self-hosted LLM│
│        │                                     │
│        ▼                                     │
│  Connex DB read replica (MongoDB)            │
└──────────────────────────────────────────────┘
```

Full topology, on-prem distribution model, license token mechanics, and onboarding lifecycle: [../deployment.md](../deployment.md).

## Module layout

```
app/
├── main.py                          # FastAPI app factory; mounts routers + middleware
├── bootstrap.py                     # startup orchestration (DB → CP probe → license → indexes)
│
├── core/                            # cross-cutting infrastructure (no business logic)
│   ├── config.py                    # Settings: env-driven pydantic model
│   ├── deps.py                      # DI re-exports: get_db, get_current_user, require_role, ...
│   ├── errors.py                    # AppError hierarchy + global FastAPI exception handler
│   ├── lifespan.py                  # FastAPI lifespan: connect → load → start tasks → tear down
│   └── logging.py                   # dictConfig + request_id correlation filter
│
├── shared/                          # reusable, used by ≥2 modules
│   ├── ids.py                       # prefixed UUIDs (conv_, msg_, fb_, ...)
│   ├── time.py                      # utcnow() (one place to mock)
│   ├── pagination.py                # page/limit + cursor query params + envelopes
│   ├── sse.py                       # SSE encode/parse helpers
│   └── http/
│       ├── base_client.py           # httpx wrapper: timeout, retry, breaker, stub mode
│       ├── retry.py                 # exponential backoff + jitter
│       └── breaker.py               # in-process circuit breaker
│
├── db/                              # MongoDB
│   ├── mongodb.py                   # Motor singleton + get_collection(name)
│   └── indexes.py                   # idempotent index ensure on startup
│
├── modules/                         # one folder per feature
│   ├── auth/                        # JWT validation
│   │   ├── jwks.py                  # JWKS fetch + cache + rotation
│   │   ├── service.py               # decode + verify + claims-to-CurrentUser
│   │   ├── deps.py                  # get_current_user, require_role, require_*_admin
│   │   ├── schemas.py               # CurrentUser, Role enum
│   │   ├── errors.py                # AuthError, RoleDeniedError, ...
│   │   └── router.py                # GET /api/auth/whoami (debug-only, env-gated)
│   ├── users/                       # local user cache
│   │   ├── repository.py            # Motor wrapper over 'users' collection
│   │   ├── service.py               # upsert_on_login, get_me, update_prefs, list_org_users
│   │   ├── schemas.py               # UserMe, UserSummary, UpdatePrefsRequest, UserListResponse
│   │   └── router.py                # /api/users/{me,} GET/PATCH/list
│   ├── license/                     # signed-token verify + locked state
│   │   ├── service.py               # cache, verify, status enum (ACTIVE/GRACE/LOCKED)
│   │   ├── repository.py            # persist last-known-good token + audit
│   │   ├── middleware.py            # 503s every non-health request when LOCKED
│   │   ├── tasks.py                 # heartbeat asyncio loop
│   │   └── schemas.py               # LicenseToken, LicenseStatus, HeartbeatRequest/Response
│   ├── conversations/               # CRUD over conversations collection
│   │   ├── router.py                # POST/GET/PATCH/DELETE /api/conversations
│   │   ├── service.py               # business logic (limits, auto-title, increments)
│   │   ├── repository.py            # Motor wrapper
│   │   ├── schemas.py               # CreateConversationRequest, ConversationSummary, ...
│   │   └── models.py                # MongoDB document factory
│   ├── messages/                    # message persistence + history window
│   │   ├── service.py               # save_user_message, save_assistant_message, get_recent
│   │   ├── repository.py
│   │   ├── schemas.py
│   │   └── models.py
│   ├── query/                       # AI Agent SSE proxy
│   │   ├── router.py                # POST /api/conversations/{id}/query
│   │   ├── service.py               # orchestration + analytics emit
│   │   ├── agent_proxy.py           # httpx SSE streaming to AI Agent on :8000
│   │   └── schemas.py               # SendMessageRequest + SSE payload shapes
│   ├── feedback/                    # /api/feedback + outbox
│   │   ├── router.py
│   │   ├── service.py
│   │   └── schemas.py
│   └── health/
│       └── router.py                # GET /api/health, /api/health/ready
│
└── cloud/                           # outbound HTTP clients (only place that imports httpx)
    ├── factory.py                   # builds CloudClients bundle (real or stub)
    ├── control_plane/
    │   ├── auth_client.py           # get_jwks, get_user, list_org_users
    │   ├── license_client.py        # get_license, heartbeat
    │   └── stubs.py                 # in-process deterministic responses for dev/test
    ├── feedback/{client.py, stubs.py}
    └── analytics/{client.py, stubs.py}
```

**Layout invariants:**
- `cloud/` is the only place that imports `httpx` for outbound calls.
- Dependency direction: `router → service → repository → db`. `service` may call `cloud/`. `service` may **not** call `router`.
- A module never reaches into another module's repository — only its service.
- `core/` is pure infrastructure. `shared/` is for code used by ≥2 modules.

## Existing code map (still authoritative for runtime today)

While the new module layout is scaffolded, every request in production today still flows through this code:

| File | Role |
|---|---|
| [app/main.py](app/main.py) | FastAPI app factory, lifespan (DB connect, Firebase init, index ensure), router mounts |
| [app/config.py](app/config.py) | Pydantic Settings + `@lru_cache get_settings()` |
| [app/dependencies.py](app/dependencies.py) | `get_db`, `get_authenticated_user`, `get_app_settings` |
| [app/auth/firebase.py](app/auth/firebase.py) | Firebase JWT verify + `CurrentUser` |
| [app/db/mongodb.py](app/db/mongodb.py) | Motor singleton |
| [app/db/indexes.py](app/db/indexes.py) | Compound indexes on `conversations` and `messages` |
| [app/models/conversation.py](app/models/conversation.py) | Conversation document factory |
| [app/models/message.py](app/models/message.py) | Message document factory |
| [app/models/api_schemas.py](app/models/api_schemas.py) | All Pydantic request/response models |
| [app/routes/conversations.py](app/routes/conversations.py) | `/api/conversations` CRUD endpoints |
| [app/routes/query.py](app/routes/query.py) | `/api/conversations/{id}/query` (SSE) |
| [app/routes/health.py](app/routes/health.py) | `/api/health` |
| [app/services/conversation_service.py](app/services/conversation_service.py) | Conversation business logic |
| [app/services/message_service.py](app/services/message_service.py) | Message persistence |
| [app/services/agent_proxy.py](app/services/agent_proxy.py) | httpx SSE streaming to AI Agent on port 8000 |
| [app/utils/id_gen.py](app/utils/id_gen.py) | Prefixed UUID generators |

The migration moves these to their target locations under `modules/`, `core/`, `shared/`, with re-export shims keeping every commit green. Each shim is deleted at the end of its window.

## Cloud-service integration surface (target state)

Conventions across all clients:
- `Authorization: Bearer <instance_jwt>` (per-instance credential, distinct from user JWTs)
- `X-Request-Id` propagated when present, otherwise generated
- Error envelope: `{ "error": { "code", "message", "retry_after_s"? } }`
- All timestamps RFC3339 UTC; clients ignore unknown response fields

| Service | Base URL | Endpoints | Notes |
|---|---|---|---|
| Control Plane Auth | `CP_BASE_URL` | `GET /.well-known/jwks.json`, `GET /api/v1/users/{id}`, `GET /api/v1/orgs/{org_id}/users` | JWKS-based local verification (RS256). No verify-token RPC on the hot path. |
| Control Plane License | `CP_BASE_URL` | `GET /api/v1/license`, `POST /api/v1/license/heartbeat` | Returns a signed JWT with `tier`, `features`, `seat_limit`, `exp`, `jti`. |
| Feedback | `FEEDBACK_URL` | `POST /api/v1/feedback` | Core-BE writes to local `feedback_outbox` first, then forwards. |
| Analytics | `ANALYTICS_URL` | `POST /api/v1/events` | Batched fire-and-forget. No persistence. |
| Knowledge | (used by AI Agent) | (out of Core-BE scope) | The AI Agent calls Knowledge Service directly; Core-BE only proxies to the AI Agent. |

Until those services exist, set `STUB_CLOUD_SERVICES=true` and the factory wires every client with an in-process stub. Stubs are stateful and introspectable — tests assert on `stub.received` and drive transitions like `LicenseStub.set_status("lapsed")`.

Full HTTP contracts (request/response schemas, JWT claim shapes, error codes) are in `~/.claude/plans/can-you-rewrite-omis-iium-intelligence-c-binary-grove.md` §3.

## Auth model

- **JWT validation** is JWKS-based (RS256). The Control Plane publishes `/.well-known/jwks.json`; Core-BE caches the document and verifies tokens locally. This keeps auth fast and resilient when CP is briefly unreachable.
- **`CurrentUser`** carries `user_id` (`sub`), `email`, `name`, `role` (Role enum), `org_id`, `raw_claims` (logging only). Frozen dataclass.
- **RBAC**: `super_admin > company_admin > user`. Encoded as a `require_role(*allowed)` factory; `super_admin` always implies the lower roles. There is no per-conversation ACL — user-level isolation via `user_id` filtering on every DB query is the access-control mechanism.
- **Local user cache** is a read-mostly view of the org's users, upserted on every successful login (fire-and-forget — auth never depends on it). No TTL; users are evicted only when their CP account is deactivated (which is enforced CP-side by withholding new tokens).

## License model

Two enforcement layers:
1. **Startup probe** ([app/bootstrap.py](app/bootstrap.py)) loads the cached license. Refreshes from CP near `renew_after`. CP unreachable + valid cached token → boot ACTIVE. CP unreachable + no valid cached token → boot LOCKED.
2. **Middleware** ([app/modules/license/middleware.py](app/modules/license/middleware.py)) gates every non-health request. LOCKED → 503 with `Retry-After: 3600` and body `{"error":{"code":"license_inactive","message":...,"support_contact":...,"since":...}}`. Whitelist: `/api/health`, `/api/health/ready`, `OPTIONS *`.

A background heartbeat task runs every `LICENSE_HEARTBEAT_INTERVAL_S` (default 6h). On `lapsed` → flip to LOCKED. On `renewed` → persist new token + flip ACTIVE.

`/api/health` always returns 200 (so Docker doesn't kill the process when locked); `/api/health/ready` is the deeper check.

## Running the service

```bash
# Install
python3 -m venv venv && venv/bin/pip install -r requirements.txt

# Configure
cp .env.example .env  # edit with real values

# Run (existing runtime — Firebase auth still active)
venv/bin/python main.py
# → http://localhost:8001
```

The new modules under `app/modules/` and `app/cloud/` are placeholders and contribute nothing to runtime yet.

## Running tests

```bash
venv/bin/pip install -r requirements-test.txt
venv/bin/python -m pytest test/ -v
```

Tests use a local MongoDB (`localhost:27017`, db `chat_service_test`). All dependencies (auth, db, settings) are overridden so no Firebase credentials are needed. The agent proxy is mocked in query tests — no AI Agent has to be running.

To use a remote MongoDB:

```bash
TEST_MONGODB_URI="mongodb://user:pass@host:port/" TEST_DB_NAME="my_test_db" \
  venv/bin/python -m pytest test/ -v
```

## API reference

### Working today

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/api/health` | Liveness | none |
| `POST` | `/api/conversations` | Create a conversation | Firebase JWT |
| `GET` | `/api/conversations` | List conversations (paginated) | Firebase JWT |
| `GET` | `/api/conversations/{id}` | Get conversation + all messages | Firebase JWT |
| `PATCH` | `/api/conversations/{id}` | Rename | Firebase JWT |
| `DELETE` | `/api/conversations/{id}` | Delete conversation + messages | Firebase JWT |
| `POST` | `/api/conversations/{id}/query` | Send message, stream SSE response | Firebase JWT |

### Scaffolded, not yet wired

| Method | Path | Description | Auth |
|---|---|---|---|
| `GET` | `/api/health/ready` | DB + license readiness | none |
| `GET` | `/api/users/me` | Current user profile + prefs | CP JWT |
| `PATCH` | `/api/users/me` | Update prefs (merge-patch) | CP JWT |
| `GET` | `/api/users` | List org users (cursor pagination) | CP JWT, company_admin or super_admin |
| `POST` | `/api/feedback` | Submit feedback on a message | CP JWT |
| `GET` | `/api/auth/whoami` | Decoded JWT claims (debug, env-gated) | CP JWT |

The auth header name (`Authorization: Bearer <jwt>`) is unchanged; only the token issuer migrates from Firebase to the Control Plane.

## SSE event format (preserved)

```
event: status
data: {"type": "status", "message": "Processing..."}

event: result
data: {"type": "result", "message_id": "msg_...", "response": "...", "sources": [...], "suggestions": [...]}

event: done
data: {"type": "done"}
```

On error:

```
event: error
data: {"type": "error", "message": "AI agent is unavailable"}
```

The query module emits `query_started` / `query_completed` / `query_failed` events to the cloud Analytics service alongside the SSE stream — this is additive and does not affect what the FE receives.

## Implementation roadmap

When implementation begins, follow the 12-commit migration sequence in `~/.claude/plans/can-you-rewrite-omis-iium-intelligence-c-binary-grove.md` §7. The 18 existing tests are the regression contract — every commit ships green. Highest-leverage files to nail first:

1. [app/modules/auth/deps.py](app/modules/auth/deps.py) — JWT validation + `require_role`. Everything access-controlled funnels through here.
2. [app/modules/license/middleware.py](app/modules/license/middleware.py) — locked-state enforcement.
3. [app/cloud/factory.py](app/cloud/factory.py) — single switch between real cloud calls and in-process stubs.
4. [app/main.py](app/main.py) — app composition; mounts every router, lifespan, middleware.
5. [test/conftest.py](test/conftest.py) — fixture surface that gates the existing tests through every commit.

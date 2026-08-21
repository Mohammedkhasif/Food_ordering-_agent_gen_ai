# Current State Architecture & Baseline Audit

## 1. Executive Summary
The `food-ordering-ai-agent` is currently implemented as a functional, single-instance prototype. It handles multi-turn natural language conversational ordering using LangGraph and Groq, with SQLite as the authoritative persistence store and Langfuse for observability.

While functionally complete for single-user interactive ordering, several architectural bottlenecks prevent it from operating safely under high concurrency, multi-user traffic, and production cloud environments.

---

## 2. Current Component Architecture

```
[ Browser / Vanilla UI ]
        │
   (HTTP Cookie)
        ▼
   [ Flask API ] ─── (session_id) ───► [ LangGraph Runtime ]
        │                                      │
   (Direct SQL)                           (Tool Execution)
        ▼                                      ▼
[ Services Layer ] ◄──────────────────── [ LangChain Tools ]
        │
[ SQLite (food_ordering.db) ]
```

---

## 3. Current Data & Execution Flows

### 3.1 Conversational Turn (`POST /chat`)
1. User sends message via browser UI.
2. Flask extracts `session_id` from HttpOnly cookie.
3. Flask initializes a Langfuse CallbackHandler (if configured).
4. Flask invokes `food_ordering_agent.invoke()` with `thread_id = session_id`.
5. LangGraph loads past state from `data/checkpoints.db` (SQLite checkpointer).
6. Agent invokes Groq LLM with bound tools.
7. `ToolNode` executes selected tools (`search_menu`, `add_to_cart`, `place_order`, etc.).
8. Service functions connect directly to `data/food_ordering.db` via `sqlite3.connect()`.
9. Agent produces final response; checkpointer writes new state to SQLite.
10. Flask parses response and returns JSON to client.

### 3.2 Database Flow
- Single database file at `data/food_ordering.db`.
- WAL mode enabled, `PRAGMA foreign_keys = ON`.
- Synchronous file-level locking on write operations (`BEGIN IMMEDIATE`).

---

## 4. Current Limitations & Architectural Gaps

| Area | Current Implementation | Limitation / Risk |
| :--- | :--- | :--- |
| **Database Concurrency** | SQLite file database | Write lock contention under 10+ concurrent checkouts; disk I/O bottlenecks; cannot scale horizontally across multiple instances. |
| **Identity Conflation** | Single `session_id` cookie used for user identity, conversation thread, and cart ownership | Unable to support authenticated users across multiple devices, distinct simultaneous carts, or separate conversation threads for the same user. |
| **Order Idempotency** | No client idempotency key; order created on every valid `place_order` call | Network retry or duplicate UI button clicks can create duplicate orders and double-decrement inventory. |
| **Audit History** | Orders table only stores latest `status` string | No audit trail of status changes, transition timestamps, or actor IDs (`PENDING` &rarr; `CONFIRMED` &rarr; `PREPARING` &rarr; etc.). |
| **Background Processing** | All operations (order creation, tracing, validation) run synchronously in HTTP thread | Request thread blocks waiting for LLM and database I/O; no async worker queue for notifications, analytics, or batch syncs. |
| **Caching** | No caching layer; all menu searches and lookups hit SQLite directly | Database queried on every keystroke/turn even for static menu items. |
| **API Modularity** | Frontend and chat bundled in monolith Flask routes | No standalone versioned REST domain endpoints (`/api/v1/cart`, `/api/v1/orders`) for third-party or mobile clients. |
| **LLM Provider Coupling** | Direct `ChatGroq` instantiation in `agent/nodes.py` | No fallback provider (OpenAI/Anthropic) if Groq experiences temporary rate limits or latency spikes; no circuit breaker. |
| **Observability** | Basic Langfuse handler without standardized request correlation | Missing unified `request_id` propagation across HTTP &rarr; LangGraph &rarr; Tools &rarr; Database &rarr; Logs. |
| **Production Server** | Flask `app.run()` development server | Not production-ready; lacks multi-worker WSGI server (Gunicorn) and container orchestration. |

---

## 5. Risk Assessment Summary
- **High Concurrency Risk**: High write load causes SQLite `database is locked` (`OperationalError`).
- **Financial / Inventory Risk**: Lack of idempotency keys risks double-charging or phantom order duplication on retries.
- **Reliability Risk**: Single LLM provider outage halts entire service without graceful fallback.

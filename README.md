# Food Ordering AI Agent — Scalable Production Architecture 🍛🤖

A production-grade, modular, horizontally scalable AI food-ordering platform orchestrated with **LangGraph**, powered by **Groq (`openai/gpt-oss-120b`)**, integrated with **Langfuse Observability**, supporting **PostgreSQL & SQLite**, **Redis Caching & Queue**, **Prometheus Metrics**, **v1 REST Domain APIs**, **Docker**, and a responsive web UI.

---

## 1. Core Architectural Principle

> **"The agent proposes, the backend disposes."**

- **Clean Architecture**: Strict separation of concerns (`Presentation -> API -> Application/Agent -> Domain/Services -> Repositories -> Infrastructure`).
- **Zero Hallucinated State**: The LLM is **never** the source of truth for *price, stock, availability, order IDs, order status, or monetary math*.
- **Idempotency & Concurrency**: Client `Idempotency-Key` headers prevent duplicate order creation on network retries. Transactions use row-level locking (`SELECT ... FOR UPDATE` in PostgreSQL, `BEGIN IMMEDIATE` in SQLite).
- **Stateless Application Servers**: Zero session or cart state stored in Python process memory; all state is persisted in PostgreSQL/SQLite, Redis, and LangGraph checkpointers.
- **Strict Unknown-Item Rule (§7)**: Off-menu items are never fabricated, never added to the cart, and automatically logged to `requested_items` with a demand counter.

---

## 2. Tech Stack

- **Python**: 3.11 / 3.12 / 3.14
- **Agent Orchestration**: LangGraph (StateGraph, tool execution, persistence checkpointers)
- **LLM Abstraction**: LangChain Core, LangChain Groq (`ChatGroq`) with model factory & provider routing (`llm/`)
- **Primary Model**: Groq (`openai/gpt-oss-120b`)
- **Observability**: Langfuse v4 (distributed trace correlation, request ID propagation, PII masking)
- **Databases**: SQLite (local development) & PostgreSQL 16+ (production) with repository abstraction (`database/`)
- **Caching & Jobs**: Redis 7+ (sub-50ms query caching, distributed locking, background worker queue)
- **Monitoring**: Prometheus operational metrics (`/metrics`) and health probes (`/health/live`, `/health/ready`)
- **API Server**: Flask with Gunicorn WSGI and modular v1 domain blueprints (`/api/v1/`)
- **Containerization**: Docker & Docker Compose (`web`, `postgres`, `redis`, `worker`)
- **Testing**: pytest (33 unit & integration tests), locust / benchmark scripts, and agent evaluation suite (`evals/`)

---

## 3. Project Structure

```
food-ordering-ai-agent/
├── app.py                     # Flask entrypoint with v1 blueprints, middleware & monitoring
├── main.py                    # Local server runner
├── config.py                  # Environment config loader & safe secret logger
├── requirements.txt           # Pinned dependency definitions
├── Dockerfile                 # Container image definition
├── docker-compose.yml         # Full local topology (App, Postgres, Redis, Worker)
├── .dockerignore
├── .gitignore
├── .env.example
│
├── api/
│   ├── middleware.py          # Request ID propagation (X-Request-ID) & access logging
│   ├── monitoring.py          # /health/live, /health/ready, /metrics (Prometheus)
│   └── v1/
│       ├── chat.py            # POST /api/v1/chat
│       ├── menu.py            # GET /api/v1/menu, POST /api/v1/menu/request-item
│       ├── cart.py            # GET, POST, PUT, DELETE /api/v1/cart
│       ├── orders.py          # POST /api/v1/orders (Idempotent), GET, Cancel, History
│       └── addresses.py       # GET, POST, PUT /api/v1/addresses
│
├── agent/
│   ├── graph.py               # StateGraph compilation & edge routing
│   ├── state.py               # AgentState TypedDict with user_id, session_id, thread_id
│   ├── nodes.py               # agent_node, tool_node, conditional router
│   ├── prompts.py             # System prompts & hard guardrails
│   ├── memory.py              # SqliteSaver checkpointer factory
│   └── observability.py       # Langfuse tracing handler with PII masking
│
├── database/
│   ├── base_repository.py     # BaseRepository abstract interface
│   ├── sqlite_repository.py   # SQLite concrete implementation
│   ├── postgres_repository.py # PostgreSQL concrete implementation (row-level locking)
│   ├── factory.py             # Repository factory (sqlite vs postgres)
│   ├── schema.py              # DDL schema & table auto-migrations
│   ├── seed.py                # Database seed script
│   └── migrations/            # SQL schema migration scripts (001, 002, 003)
│
├── cache/
│   ├── base.py                # BaseCache interface
│   ├── memory_cache.py        # Thread-safe in-memory cache with TTL
│   ├── redis_cache.py         # Production Redis cache
│   └── factory.py             # Cache singleton factory
│
├── jobs/
│   ├── tasks.py               # Background job definitions (audit, notifications, analytics)
│   ├── queue.py               # Background job queue (Redis / ThreadPool)
│   └── worker.py              # Standalone background worker process
│
├── llm/
│   ├── config.py              # LLM configuration, timeouts, retries
│   └── factory.py             # Model provider factory
│
├── services/                  # Pure domain service layer
│   ├── menu_service.py
│   ├── cart_service.py
│   ├── address_service.py
│   ├── checkout_service.py
│   └── order_service.py
│
├── tools/                     # LangChain tool definitions
├── templates/ & static/       # Responsive Chat UI & Dynamic Cart Drawer
├── evals/                     # Agent evaluation suite & benchmark dataset
├── load-tests/                # Concurrency load testing scripts (Locust / benchmark)
├── docs/                      # 10 comprehensive System Design Documents
└── tests/                     # 33 unit, integration, and checkout flow tests
```

---

## 4. Setup & Running

### Local Development (SQLite)
```bash
# 1. Activate environment
.venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed Database
python database/seed.py

# 4. Start Server
python main.py
```
Open **`http://127.0.0.1:5000`** in your browser.

---

### Production Deployment (Docker Compose)
```bash
docker-compose up --build -d
```
Starts:
- **`food_ordering_web`**: Flask + Gunicorn WSGI (4 workers) on port 5000
- **`food_ordering_postgres`**: PostgreSQL 16 on port 5432
- **`food_ordering_redis`**: Redis 7 on port 6379
- **`food_ordering_worker`**: Background worker consuming Redis queue

---

## 5. Verification & Testing

### Run Pytest Suite (33 Tests)
```bash
pytest -v
```

### Run Concurrency Load Benchmark
```bash
python load-tests/benchmark.py
```

### Run Agent Evaluation Benchmark
```bash
python evals/evaluator.py
```

---

## 6. System Design Documentation (`docs/`)
Comprehensive architectural documents are available in the [`docs/`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/) folder:
- [`docs/CURRENT_STATE.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/CURRENT_STATE.md): Baseline audit and architectural gaps
- [`docs/SYSTEM_DESIGN.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/SYSTEM_DESIGN.md): Target modular monolith system architecture
- [`docs/ARCHITECTURE_DECISIONS.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/ARCHITECTURE_DECISIONS.md): Formal Architecture Decision Records (ADRs)
- [`docs/DATA_MODEL.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/DATA_MODEL.md): ER schema and indexing strategy
- [`docs/API_DESIGN.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/API_DESIGN.md): REST v1 API catalog & envelope specifications
- [`docs/AGENT_DESIGN.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/AGENT_DESIGN.md): LangGraph state lifecycle and tool authorizations
- [`docs/SCALABILITY_PLAN.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/SCALABILITY_PLAN.md): Horizontal scaling, caching matrix, and concurrency safety
- [`docs/SECURITY_DESIGN.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/SECURITY_DESIGN.md): Threat modeling, prompt injection defense, and PII masking
- [`docs/OBSERVABILITY.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/OBSERVABILITY.md): Structured logs, Prometheus metrics, and Langfuse tracing
- [`docs/DEPLOYMENT.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/DEPLOYMENT.md): WSGI Gunicorn, Docker, and environment topologies
- [`docs/FAILURE_MODES.md`](file:///c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent/docs/FAILURE_MODES.md): Failure Modes and Effects Analysis (FMEA)

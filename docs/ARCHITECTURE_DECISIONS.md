# Architecture Decision Records (ADRs)

## ADR-001: SQLite (Development) vs. PostgreSQL (Production)

### Context
The application needs local simplicity without external daemon setup, but must scale to thousands of concurrent users, transactions, and read/write operations in production.

### Decision
Implement a generic Repository Interface (`database/base_repository.py`) with dual implementations:
- **`SQLiteRepository`**: Local development, CI testing, and offline execution (file-based or `:memory:`).
- **`PostgresRepository`**: Staging and production deployments with row-level locking (`SELECT ... FOR UPDATE`), transaction isolation, and connection pooling.

### Alternatives Considered
- *SQLite Only*: Causes write-lock contention under concurrent checkout traffic.
- *PostgreSQL Only*: Complicates quick local setup for lightweight development.

### Tradeoffs & Strategy
Abstract repository interfaces prevent coupling business logic to specific SQL dialects.

---

## ADR-002: Modular Monolith vs. Microservices

### Context
Evaluating whether to split Cart, Order, Menu, and Agent into separate microservices.

### Decision
Adopt a **Modular Monolith** pattern. All domains reside in a single codebase with distinct service boundaries, communicating via internal Python interfaces rather than network RPCs.

### Rationale
Eliminates distributed transaction complexity (2PC/Sagas), reduces network latency, simplifies local testing, and allows horizontal scaling by spinning up additional stateless API container instances behind a load balancer.

### When to Revisit
Revisit only if independent team ownership or drastically different scaling characteristics (e.g. 100,000 requests/sec on menu queries vs 50 orders/sec) demand separate microservices.

---

## ADR-003: Redis for Caching and Background Queue

### Context
The application requires sub-50ms menu queries, session state caching, distributed rate-limiting, and non-blocking background task execution.

### Decision
Use **Redis** as a unified caching, distributed locking, and lightweight background queue layer. Provide an in-memory TTL fallback for standalone development.

### Tradeoffs
- *Pros*: Low latency (<2ms), built-in TTL, atomic counter incrementing, simple queue structures (LPUSH/RPOPLPUSH).
- *Cons*: Additional infrastructure dependency in production.

---

## ADR-004: Idempotency Keys for Order Placement

### Context
Network timeouts and duplicate UI button clicks during `place_order` risk duplicate order creation and double inventory decrements.

### Decision
Require an `idempotency_key` (UUID or client-supplied unique token) on all order placement calls. Store `idempotency_key` with a `UNIQUE` database constraint in `orders`. If a duplicate request arrives, return the existing order record without re-executing stock reduction or order insertion.

---

## ADR-005: LLM Provider Factory & Circuit Breakers

### Context
Hardcoding a single LLM provider (Groq) creates a single point of failure if the provider experiences downtime or rate limits.

### Decision
Implement an `llm/` factory pattern with pluggable providers (`GroqProvider`, `OpenAIProvider`, `FallbackProvider`). Wrap provider calls with timeouts (30s) and exponential backoff retry policies.

---

## ADR-006: Langfuse Observability with Strict PII Redaction

### Context
AI agents process user addresses, phone numbers, and names. Tracing must record token costs, tool calls, and latencies without leaking PII to observability logs.

### Decision
Integrate Langfuse v4 with automatic OpenTelemetry spans. Mask all phone numbers (`+91-98XXXXXX21`) and filter out API keys, passwords, and sensitive headers before exporting traces.

# Target System Design — Modular Scalable AI Platform

## 1. Architectural Philosophy

The target system architecture follows **Clean Architecture & Domain-Driven Design (DDD)** packaged as a **Modular Monolith**. It provides horizontal scalability, zero-downtime deployments, strict data integrity, and multi-tier observability.

```
                             [ CLIENTS ]
                    Web Browser / Mobile App / API
                                  │
                           (HTTPS / JSON)
                                  ▼
                         [ LOAD BALANCER ]
                       (TLS Termination / NGINX)
                                  │
          ┌───────────────────────┼───────────────────────┐
          ▼                       ▼                       ▼
   [ API Node 1 ]          [ API Node 2 ]          [ API Node 3 ]
 (Gunicorn / Flask)      (Gunicorn / Flask)      (Gunicorn / Flask)
          │                       │                       │
          └───────────────────────┼───────────────────────┘
                                  │
              ┌───────────────────┴───────────────────┐
              ▼                                       ▼
    [ Application Layer ]                  [ Domain REST APIs ]
  - LangGraph Agent Runtime               - /api/v1/cart
  - State Checkpointer                    - /api/v1/orders
  - Tool Execution & Validation           - /api/v1/menu
  - Circuit Breakers                      - /api/v1/addresses
              │                                       │
              ▼                                       ▼
      [ Service Layer ]                     [ Service Layer ]
  - CartService                         - OrderService
  - MenuService                         - CheckoutService
  - AddressService                      - PaymentService
              │                                       │
              └───────────────────┬───────────────────┘
                                  │
                                  ▼
                     [ Repository Interfaces ]
                     (IRepository Abstraction)
                                  │
          ┌───────────────────────┴───────────────────────┐
          ▼                                               ▼
[ Primary Database ]                             [ In-Memory Cache & Queue ]
  PostgreSQL 16+                                   Redis 7+
  - Users & Addresses                              - Menu & Category Cache
  - Menu & Requested Items                         - Session Metadata
  - Carts & Cart Items                             - Distributed Locks
  - Orders & Snapshots                             - Rate Limiting
  - Order Status History                           - Async Background Job Queue
  - Idempotency Keys                                      │
  - Checkpointer State (PostgresSaver)                    ▼
                                                 [ Background Workers ]
                                                 - Order Audit Exporter
                                                 - Notification Dispatcher
                                                 - Demand Aggregator

                                  +

                      [ Observability Tri-Pillar ]
  1. Structured Logs (JSON + Correlation Request IDs)
  2. Metrics (Prometheus /metrics endpoint)
  3. AI Traces (Langfuse v4 with OTEL & PII Masking)
```

---

## 2. Component Boundaries & Responsibilities

### 2.1 API & Presentation Layer
- **Responsibilities**: Request routing, TLS termination, session cookie management, CORS, input sanitization, rate-limiting, and error-to-HTTP response serialization.
- **Stateless Principle**: API nodes maintain zero in-memory session or cart state. Any request can be served by any node behind the load balancer.

### 2.2 Application & Agent Layer
- **Responsibilities**: LangGraph state orchestration, message history assembly, prompt injection defense, LLM provider routing (`llm/`), and tool execution.
- **Persistence**: Uses external checkpointers (`PostgresSaver` in production, `SqliteSaver` in local development).

### 2.3 Domain & Service Layer
- **Responsibilities**: Pure business logic, pricing math, stock validation, address format checks, state transition validation, and transaction boundaries.
- **Zero Framework Dependency**: Service functions do not depend on Flask, HTTP request contexts, or UI formatting.

### 2.4 Repository & Data Layer
- **Responsibilities**: Data access abstraction, SQL execution, row-level locking (`FOR UPDATE`), schema migrations, and connection pooling (`psycopg2` / `SQLAlchemy` pool).

---

## 3. Synchronous vs. Asynchronous Workflows

| Operation | Execution Path | Latency Target | Guarantee |
| :--- | :--- | :--- | :--- |
| **Menu Search** | Synchronous (Cache &rarr; DB fallback) | < 50ms | Fast read |
| **Cart Operations** | Synchronous (DB Transaction) | < 100ms | Immediate consistency |
| **Agent Chat Turn** | Synchronous Streaming (LLM &rarr; Tools) | < 1.5s | Interactive UX |
| **Order Placement** | Synchronous Atomic Transaction | < 150ms | Strict Consistency + Idempotency |
| **Order Status Audit** | Synchronous in DB + Async in Background Queue | < 10ms (Queue push) | At-least-once logging |
| **Notifications & Analytics** | Asynchronous Worker Process (Redis Queue) | Eventual | Non-blocking |
| **Langfuse AI Tracing** | Asynchronous Background Flusher | Non-blocking | Zero user latency impact |

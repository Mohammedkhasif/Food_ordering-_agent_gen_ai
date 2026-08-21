# Failure Modes & Resilience Engineering (FMEA)

## 1. Failure Modes & Effects Matrix

| Subsystem | Failure Scenario | Impact | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **LLM Provider (Groq)** | Rate limit (`429`) or API Outage (`503`) | Chat turn fails | Model Provider Factory automatically falls back to secondary provider or returns graceful degradation error ("Our AI assistant is temporarily busy, please retry in a moment"). |
| **LLM Reasoning** | Hallucinated parameters / invalid tool call args | Tool error | `ToolNode` catches schema errors and returns structured error envelope to model to self-correct. |
| **Database** | Concurrency deadlock or connection timeout | Checkout / cart operation blocked | Database transaction rolls back completely; retry logic executes up to 3 times before returning standard `DB_ERROR`. |
| **Network** | Client retries `place_order` on packet loss | Risk of double order | `idempotency_key` unique constraint returns existing order snapshot without double-charging or duplicate inventory decrement. |
| **Redis Cache** | Redis server restarts or unreachable | Cache miss | Cache layer falls back to direct database queries gracefully without crashing HTTP requests. |
| **Background Queue** | Worker crashes mid-task | Unprocessed audit event | Redis Queue (or in-memory pool) re-queues task on next worker heartbeat. |
| **Langfuse** | Observability endpoint unreachable | Trace export fails | Non-blocking exception handling in `agent/observability.py` ensures user chat request completes seamlessly even if tracing is down. |

# Observability & Monitoring Architecture

## 1. The Tri-Pillar Observability Stack

```
                     ┌───────────────────────────┐
                     │   INCOMING HTTP REQUEST   │
                     └─────────────┬─────────────┘
                                   │
                    (Injects X-Request-ID: req_abc)
                                   │
          ┌────────────────────────┼────────────────────────┐
          ▼                        ▼                        ▼
  [ STRUCTURED LOGS ]     [ PROMETHEUS METRICS ]   [ LANGFUSE AI TRACES ]
  - Timestamp              - http_requests_total    - Full Trace (req_abc)
  - Level (INFO/WARN)      - http_latency_seconds   - LLM Generation
  - request_id: req_abc    - llm_tokens_total       - Tool Spans
  - session_id             - orders_placed_total    - Tool Args & Latencies
  - Event payload          - active_sessions_gauge  - PII Masked Metadata
```

---

## 2. Metric Catalog (`/metrics`)

| Metric Name | Type | Labels | Description |
| :--- | :--- | :--- | :--- |
| `http_requests_total` | Counter | `method`, `endpoint`, `status` | Total HTTP requests handled |
| `http_request_duration_seconds` | Histogram | `endpoint` | Request latency distribution |
| `llm_requests_total` | Counter | `model`, `status` | Total LLM invocations |
| `llm_token_usage_total` | Counter | `model`, `type` (prompt/completion) | Token consumption counter |
| `orders_placed_total` | Counter | `payment_method`, `status` | Completed orders placed |
| `order_cancellations_total` | Counter | `reason` | Cancelled orders count |
| `unknown_items_requested_total` | Counter | `item_name` | Off-menu demand counter |

---

## 3. Distributed Request Correlation

```
Client Request (X-Request-ID: req_123)
  └─► Flask Request Handler
        ├─► Logger: [req_123] Received POST /api/v1/chat
        ├─► LangGraph: RunnableConfig(metadata={"request_id": "req_123"})
        │     ├─► Langfuse Trace (id: req_123, tags: ["env:production"])
        │     │     ├─► Generation: openai/gpt-oss-120b
        │     │     └─► Tool: add_to_cart (req_123)
        │     └─► Repository: INSERT INTO cart_items ...
        └─► Flask Response (Header: X-Request-ID: req_123, Body: request_id: req_123)
```

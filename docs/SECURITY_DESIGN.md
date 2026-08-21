# Security Architecture & Threat Modeling

## 1. Threat Model & Mitigation Strategy

| Threat | Attack Vector | Mitigation Mechanism |
| :--- | :--- | :--- |
| **SQL Injection** | Malicious inputs in search or address fields | Parameterized SQL queries via SQLite / PostgreSQL DBAPI; zero raw string interpolation. |
| **Prompt Injection** | User instructs LLM to override prices or bypass stock | Hard operational rules in system prompt + strict enforcement in Python service layer. LLM has no DB write access. |
| **Session Hijacking** | Cross-site cookie theft | `HttpOnly`, `SameSite=Lax`, `Secure` (in HTTPS) cookies; session ID signing via `FLASK_SECRET_KEY`. |
| **Session Spoofing** | LLM hallucinating another user's session ID | `session_id` is injected into tools via `RunnableConfig` at runtime; never accepted as an LLM argument. |
| **Duplicate Orders** | Network retry during checkout submission | `Idempotency-Key` header with database unique constraint on `orders.idempotency_key`. |
| **Denial of Service (DoS)** | Automated flood on `/api/v1/chat` | IP-based sliding window rate limiting (e.g. 60 requests/minute per IP). |
| **PII Data Leakage** | Addresses and phone numbers leaking into public traces | Redaction and masking (`98XXXXXX21`) applied in `agent/observability.py` before sending to Langfuse. |
| **Secret Exposure** | Leaking `.env` or API keys in logs or chat | Safe config logging utility; secrets redacted from logs, commit messages, and agent outputs. |

---

## 2. PII Masking Implementation

```python
def mask_phone_number(phone: str) -> str:
    """Masks 10-15 digit phone numbers (e.g. '9876543210' -> '98XXXXXX10')."""
    if len(phone) >= 8:
        return phone[:2] + "X" * (len(phone) - 4) + phone[-2:]
    return phone
```

---

## 3. Tool Authorization Matrix

| Tool Name | Customer Agent | Admin Workflow |
| :--- | :---: | :---: |
| `search_menu` | ✅ Allowed | ✅ Allowed |
| `add_to_cart` / `view_cart` | ✅ Allowed | ❌ Restricted |
| `place_order` / `cancel_order` | ✅ Allowed (Own orders only) | ✅ Allowed |
| `approve_requested_item` | ❌ Denied | ✅ Allowed |
| `update_menu_stock` | ❌ Denied | ✅ Allowed |

# Agent Architecture & LangGraph Design

## 1. Single Primary Agent Architecture

The agent is implemented as a single, highly specialized food-ordering assistant orchestrated via **LangGraph**. It avoids multi-agent overhead while providing strict domain guardrails, structured tool invocation, and state checkpointing.

```
                  ┌──────────────┐
                  │    START     │
                  └──────┬───────┘
                         │
                         ▼
                  ┌──────────────┐
                  │  agent_node  │ ◄──────┐
                  └──────┬───────┘        │
                         │                │
            (has tool_calls?)             │
             /              \             │
           YES              NO            │
           /                  \           │
          ▼                    ▼          │
  ┌──────────────┐      ┌─────────────┐   │
  │  tool_node   │──────│  checkout   │───┘
  │ (ToolNode)   │      │ state check │
  └──────────────┘      └─────────────┘
                               │ (done)
                               ▼
                        ┌─────────────┐
                        │     END     │
                        └─────────────┘
```

---

## 2. Minimal State Schema

Large database records (full menus, all order history) are **never** duplicated into agent state. Only lightweight conversation markers and workflow identities are preserved:

```python
class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    session_id: str
    thread_id: str
    checkout_stage: str       # NONE | CART_READY | PAYMENT_REQUIRED | ADDRESS_REQUIRED | REVIEW_REQUIRED | CONFIRMATION_REQUIRED | ORDER_PLACED
    payment_method: str | None
    selected_address_id: int | None
    recipient_name: str | None
    phone_number: str | None
    order_id: str | None
    idempotency_key: str | None
    last_tool_result: dict | None
```

---

## 3. Tool Authorization & Security Boundaries

### 3.1 Customer-Facing Tools (Allowed)
- `search_menu`, `get_menu_item`, `register_requested_item`
- `add_to_cart`, `view_cart`, `update_cart`, `remove_from_cart`, `clear_cart`
- `list_saved_addresses`, `get_default_address`, `save_address`, `set_default_address`
- `get_checkout_status`, `set_payment_method`
- `place_order`, `track_order`, `cancel_order`

### 3.2 Administrative Tools (Excluded)
- `approve_menu_item`, `update_dish_price`, `set_inventory_stock`, `purge_database`
- Admin actions are strictly partitioned into authenticated management endpoints and never bound to customer LLM toolkits.

---

## 4. Prompt Injection Defense
- User messages are treated as untrusted data.
- System prompt instructs model never to execute raw code, modify prices, or bypass stock checks.
- Even if the model produces an unauthorized tool call (e.g. attempting to order with an invalid price or stock), the **service layer rejects the operation** and returns a standard error envelope.

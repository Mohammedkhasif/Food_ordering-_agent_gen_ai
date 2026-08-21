# Food Ordering AI Agent (Antigravity Edition) 🍛🤖

A production-grade, stateful conversational food-ordering agent orchestrated with **LangGraph**, powered by **Groq (Llama-3.3-70B)**, integrated with **Langfuse Observability**, backed by **SQLite** as the authoritative source of truth, and featuring a modern vanilla HTML/CSS/JS frontend.

---

## 1. Core Architectural Principle

> **"The agent proposes, the backend disposes."**

- The LLM decides *what the user wants*.
- The LLM is **never** the source of truth for *price, stock, availability, order IDs, order status, or monetary math*.
- All business validations, inventory decrements, pricing snapshots, and address verifications are executed deterministically in pure Python service layers inside atomic SQLite transactions.
- Strict **Unknown-Item Rule (§7)**: Off-menu or unavailable items are never fabricated, never added to the cart, and automatically logged to `requested_items` with a demand counter for admin review.

---

## 2. Tech Stack

- **Python**: 3.12+
- **Orchestration**: LangGraph (StateGraph, tool routing, memory checkpointing)
- **LLM Abstractions**: LangChain Core, LangChain Groq (`ChatGroq`)
- **LLM Provider**: Groq (`llama-3.3-70b-versatile`)
- **Observability**: Langfuse (tracing, token latency, PII-masked session spans)
- **Database**: SQLite (WAL mode, Foreign Keys ON, schema migrations, performance indexes)
- **Validation**: Pydantic v2 (strongly typed tool input schemas & standard result envelopes)
- **API Server**: Flask (thin API layer, session cookie management)
- **Frontend**: Vanilla HTML5, CSS3, JavaScript (no external framework, responsive UI with structured interactive cards)
- **Testing**: pytest (isolated temp-file SQLite database fixtures)

---

## 3. Project Structure

```
food-ordering-ai-agent/
├── app.py                     # Flask thin API server (GET /, POST /chat, /api/session, /api/menu)
├── main.py                    # Application launch script
├── config.py                  # Fail-fast configuration loader & safe secret logger
├── requirements.txt           # Pinned dependency definitions
├── README.md                  # System documentation & usage guide
├── .env.example               # Environment variables template
├── .env                       # Gitignored environment secrets
├── .gitignore
│
├── agent/
│   ├── __init__.py
│   ├── graph.py               # StateGraph compilation & edge routing
│   ├── state.py               # AgentState TypedDict definition
│   ├── nodes.py               # agent_node, tool_node, conditional router
│   ├── prompts.py             # System prompts & hard guardrails (§12)
│   ├── memory.py              # SqliteSaver checkpointer factory
│   └── observability.py       # Langfuse tracing handler with PII masking
│
├── tools/
│   ├── __init__.py            # Exported tool catalog (ALL_TOOLS)
│   ├── schemas.py             # Pydantic schemas & standard response envelope helpers
│   ├── menu_tools.py          # search_menu, get_menu_item, register_requested_item
│   ├── cart_tools.py          # add_to_cart, view_cart, update_cart, remove_from_cart, clear_cart
│   ├── address_tools.py       # list_saved_addresses, get_default_address, save_address, set_default_address
│   ├── checkout_tools.py      # get_checkout_status, set_payment_method
│   └── order_tools.py         # place_order, track_order, cancel_order
│
├── services/
│   ├── __init__.py
│   ├── menu_service.py        # Menu search, fuzzy text normalization, unknown-item demand logger
│   ├── cart_service.py        # Real-time cart calculations, quantity & stock checks
│   ├── address_service.py     # Address format validation, phone/pincode checks, default toggles
│   ├── checkout_service.py    # Checkout prerequisite verification & review summaries
│   └── order_service.py       # Atomic order placement, price snapshotting, tracking & cancellation
│
├── database/
│   ├── __init__.py
│   ├── connection.py          # Connection factory, WAL mode, foreign key enforcement
│   ├── schema.py              # SQLite DDL schema & performance indexes
│   ├── repository.py          # String normalization & transactional context manager
│   └── seed.py                # Standalone seed script (13 realistic dishes across 4 categories)
│
├── data/
│   └── food_ordering.db       # Primary SQLite database (gitignored)
│
├── templates/
│   └── index.html             # Chat UI, session indicator, cart drawer & modal cards
│
├── static/
│   ├── style.css              # Modern responsive CSS styling
│   └── script.js              # Multi-turn chat logic, dynamic cart drawer, quick action chips
│
└── tests/
    ├── conftest.py            # Isolated temp-file SQLite DB fixture per test
    ├── test_database.py       # Schema, foreign keys, cascade deletes, WAL mode
    ├── test_services.py       # Comprehensive unit tests for all 5 services
    ├── test_tools.py          # Tool invocation & standard envelope tests
    ├── test_agent.py          # Agent state, routing, and PII masking tests
    └── test_checkout_flow.py  # End-to-end scripted acceptance dialogues (§14)
```

---

## 4. Setup & Installation

### Step 1: Clone or Navigate to Directory
```bash
cd c:/Users/khasif.mohammed/Desktop/Food_oderting_gen_ai_agent
```

### Step 2: Create & Activate Virtual Environment
```bash
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1

# Linux/macOS:
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy `.env.example` to `.env` and configure your API keys:
```bash
cp .env.example .env
```

Edit `.env`:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile

LANGFUSE_PUBLIC_KEY=your_langfuse_public_key
LANGFUSE_SECRET_KEY=your_langfuse_secret_key
LANGFUSE_HOST=https://cloud.langfuse.com

DATABASE_PATH=data/food_ordering.db
FLASK_SECRET_KEY=dev_secret_key_change_in_production
FLASK_ENV=development
LOG_LEVEL=INFO

CURRENCY_SYMBOL=₹
DEFAULT_PAYMENT_METHOD=CASH_ON_DELIVERY
CANCELLABLE_STATUSES=PENDING,CONFIRMED
```

---

## 5. Running the Application

### Initialize Database & Seed Menu
```bash
python database/seed.py
```

### Start Application Server
```bash
python main.py
```
Open your browser at **`http://127.0.0.1:5000`**.

---

## 6. Running Tests

The test suite runs with isolated SQLite databases per test:
```bash
pytest -v
```

### Test Coverage Highlights:
- **`tests/test_database.py`**: Schema integrity, WAL mode, foreign key enforcement, cascade deletions, and normalized name indexing.
- **`tests/test_services.py`**: Menu search, unknown-item demand counters, cart quantity/stock limits, address validation, atomic `place_order` transactions, and order cancellation stock replenishment.
- **`tests/test_tools.py`**: Verifies all LangChain tools return standard envelopes (`success`, `data`, `error`) and receive `RunnableConfig`.
- **`tests/test_agent.py`**: Conditional graph routing, system prompt guardrails, and Langfuse PII masking.
- **`tests/test_checkout_flow.py`**: End-to-end scripted reproductions of all 4 Acceptance Criteria dialogues (§14).

---

## 7. Worked Example Dialogues (Acceptance Criteria §14)

### Dialogue 1: Happy Path
```
User: Order a chicken biryani
Agent: Your cart — Chicken Biryani × 1 — ₹250.00. Total: ₹250.00.
       Place the order now, add anything else, or make changes?
User: yes
Agent: Cash on Delivery is selected by default. Continue with COD?
User: yes
Agent: I found your saved delivery address. Use it, or add a new one?
User: use saved address
Agent: [Order Summary] Chicken Biryani × 1 — Total ₹250.00 — COD — [address]
       Place the order?
User: yes
Agent: Order confirmed! Order ID: ORD-20260821-AB12. Total ₹250.00. Status: CONFIRMED.
```

### Dialogue 2: Unknown Item
```
User: Order chicken shawarma
Agent: Chicken Shawarma is currently unavailable and isn't part of our active menu.
       I've logged the request for future review. It was not added to your cart.
```

### Dialogue 3: Mixed Available / Unavailable Order
```
User: 2 chicken burgers, 1 coke and 1 chicken shawarma
Agent: Added to your cart: 2 × Chicken Burger, 1 × Coke.
       Chicken Shawarma is currently unavailable, so it wasn't added.
       Total: ₹350.00
```

### Dialogue 4: Multi-item Cart Edit in One Turn
```
User: Make the burgers 3 and remove the coke.
Agent: Updated: 3 × Chicken Burger. Coke removed. Total: ₹450.00
```

---

## 8. Definition of Done Checklist

| Feature | Status | Verification |
| :--- | :---: | :--- |
| **Natural-language ordering, multi-item, quantity understanding** | ✅ Done | `test_checkout_flow.py` |
| **Cart add/update/remove, real-time computed totals** | ✅ Done | `test_services.py::test_cart_operations` |
| **Unknown-item detection, logged not fabricated, never added to cart** | ✅ Done | `test_services.py::test_register_requested_item_rule` |
| **Repeat-request demand counter** | ✅ Done | `requested_items` counter increment verified |
| **Stock + availability validation enforced in Python, not just prompt** | ✅ Done | `test_services.py::test_cart_stock_validation` |
| **Saved + new addresses, default address flow** | ✅ Done | `test_services.py::test_address_management` |
| **COD default with explicit confirmation, payment selection** | ✅ Done | `test_checkout_flow.py` |
| **Full checkout state machine via LangGraph orchestration** | ✅ Done | `agent/graph.py` & `agent/nodes.py` |
| **`place_order` is transactional with rollback on failure** | ✅ Done | `test_services.py::test_place_order_rollback_on_failure` |
| **Order IDs generated in Python, never by LLM** | ✅ Done | `ORD-YYYYMMDD-XXXX` in `order_service.py` |
| **`track_order` reflects real DB status only** | ✅ Done | `test_services.py::test_place_order_transaction_and_stock_decrement` |
| **`cancel_order` respects cancellable-status rules & restores stock** | ✅ Done | `test_services.py::test_order_cancellation_and_stock_restoration` |
| **Session isolation (no cross-session data leakage)** | ✅ Done | Session-scoped cookies & `thread_id` injection |
| **Langfuse traces for every conversation turn, no secrets logged** | ✅ Done | `agent/observability.py` |
| **Passing pytest suite covering services, tools, and end-to-end dialogues** | ✅ Done | **26 / 26 tests passing** |
| **README complete and independently reproducible** | ✅ Done | Complete top-to-bottom guide |

---

## 9. Known Limitations (v1)

- **Session Isolation vs. User Authentication**: In v1, sessions are keyed by an opaque, cryptographically random `session_id` stored in an `HttpOnly` cookie. User accounts and passwords are not implemented in v1.
- **Payment Gateway**: Orders support Cash on Delivery (COD) and simulate payment selection; external payment gateways (e.g. Razorpay/Stripe) are reserved for v2.

---

## 10. Future Extensions

- Multi-restaurant and multi-outlet menu catalogs
- Real payment gateway webhook integration (UPI / Cards / Net Banking)
- Delivery partner tracking API & driver geofencing
- AI-powered personalized dish recommendations based on past order history
- Admin dashboard for approving / reviewing off-menu `requested_items`
- Voice ordering & WhatsApp integration

# API Design & REST Specification (v1)

## 1. Core Principles

- **Standard Envelope**: All API responses use a predictable JSON envelope.
- **Request ID Correlation**: Every request receives/generates an `X-Request-ID` header included in response headers and response body.
- **Idempotency**: Mutating requests (e.g. `POST /api/v1/orders`) support the `Idempotency-Key` header.
- **HTTP Status Codes**: Explicit error mapping (`200 OK`, `201 Created`, `400 Bad Request`, `404 Not Found`, `409 Conflict`, `429 Too Many Requests`, `500 Internal Server Error`).

---

## 2. Standard Envelope Structure

### Success Response
```json
{
  "success": true,
  "data": { ... },
  "error": null,
  "request_id": "req_01a02475-b57a-7643-a039-3b7db159c18d"
}
```

### Error Response
```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "OUT_OF_STOCK",
    "message": "Insufficient stock for 'Chicken Burger'."
  },
  "request_id": "req_01a02475-b57a-7643-a039-3b7db159c18d"
}
```

---

## 3. Endpoints Catalog (v1)

### 3.1 Conversational AI
- `POST /api/v1/chat`: Conversational agent interaction turn.
  - Body: `{"message": "Order a chicken biryani"}`
  - Response: Assistant message, updated cart payload, and structured card data.

### 3.2 Menu Domain
- `GET /api/v1/menu`: List available menu items.
  - Query Params: `query` (optional search string), `category` (optional category filter).
- `GET /api/v1/menu/<item_id>`: Retrieve item details by ID.
- `POST /api/v1/menu/request-item`: Register an off-menu requested item.

### 3.3 Cart Domain
- `GET /api/v1/cart`: View current session cart and computed totals.
- `POST /api/v1/cart/items`: Add item to cart.
  - Body: `{"item_id": 1, "quantity": 2}`
- `PUT /api/v1/cart/items/<item_id>`: Update item quantity in cart.
  - Body: `{"quantity": 3}`
- `DELETE /api/v1/cart/items/<item_id>`: Remove item from cart.
- `DELETE /api/v1/cart`: Clear entire cart.

### 3.4 Address Domain
- `GET /api/v1/addresses`: List saved addresses for session.
- `POST /api/v1/addresses`: Save a new delivery address.
- `PUT /api/v1/addresses/<address_id>/default`: Set address as default.

### 3.5 Order Domain
- `POST /api/v1/orders`: Place an order with idempotency protection.
  - Headers: `Idempotency-Key: <unique_uuid>`
  - Body: `{"payment_method": "CASH_ON_DELIVERY", "recipient_name": "...", "phone_number": "...", "delivery_address": "..."}`
- `GET /api/v1/orders/<order_id>`: Track order status and item snapshots.
- `POST /api/v1/orders/<order_id>/cancel`: Cancel an eligible order and restore stock.
- `GET /api/v1/orders/<order_id>/history`: Retrieve lifecycle status transition history.

### 3.6 System & Health
- `GET /health/live`: Process liveness check (`{"status": "ok"}`).
- `GET /health/ready`: Database & cache readiness probe.
- `GET /metrics`: Prometheus formatted operational metrics.

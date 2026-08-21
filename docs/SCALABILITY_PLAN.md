# Scalability & Concurrency Plan

## 1. Scale Progression & Targets

| Target Metric | Baseline Prototype | Scaled Stage 1 | High-Volume Production |
| :--- | :--- | :--- | :--- |
| **Concurrent Chat Users** | 1 - 5 | 100 - 500 | 2,000+ |
| **Concurrent Checkouts** | 1 - 2 | 50 - 100 | 500+ |
| **Menu Items** | 13 items | 1,000 items | 50,000+ items |
| **Daily Orders** | ~10 | 10,000 | 100,000+ |
| **p95 Chat Response** | ~2.5s | < 1.5s | < 1.0s |
| **p95 Order Placement** | ~150ms | < 100ms | < 50ms |

---

## 2. Horizontal Scaling Architecture

```
                    [ HTTPS Traffic ]
                            │
                            ▼
                  [ Round-Robin / NGINX ]
                            │
      ┌─────────────────────┼─────────────────────┐
      ▼                     ▼                     ▼
[ API Node 1 ]        [ API Node 2 ]        [ API Node 3 ]
(4 Gunicorn Workers)  (4 Gunicorn Workers)  (4 Gunicorn Workers)
      │                     │                     │
      └─────────────────────┼─────────────────────┘
                            │
            ┌───────────────┴───────────────┐
            ▼                               ▼
    [ PostgreSQL 16 ]               [ Redis Cluster ]
  - Read/Write Primary            - L1/L2 Cache (TTL 5m)
  - Read Replicas (for Menu)      - Checkpointer Cache
  - Connection Pool (PgBouncer)   - Distributed Rate Limits
```

---

## 3. Concurrency Controls & Inventory Safety

### 3.1 Row-Level Locking in PostgreSQL
```sql
-- PostgreSQL Order Placement Transaction
BEGIN;
SELECT id, price, stock, available 
FROM menu 
WHERE id IN (SELECT menu_item_id FROM cart_items WHERE cart_id = :cart_id)
FOR UPDATE;

-- Validate stock >= cart_items.quantity in Python
-- Insert order with Idempotency Key
-- Decrement stock
UPDATE menu SET stock = stock - :qty WHERE id = :item_id;
COMMIT;
```

### 3.2 Redis Distributed Locking (Optional Heavy Operations)
For preventing double-submissions during external payment gateway settlement:
`SET lock:checkout:<session_id> <uuid> NX EX 10`

---

## 4. Cache Invalidation Matrix

| Cache Key Pattern | Cached Data | TTL | Invalidation Trigger |
| :--- | :--- | :--- | :--- |
| `cache:menu:all` | Full active menu items | 300s (5 min) | Admin menu update / seed |
| `cache:menu:category:<cat>` | Category item list | 300s (5 min) | Admin category modification |
| `cache:item:<id>` | Item metadata & description | 600s (10 min) | Price / description update |
| `ratelimit:<ip>:<min>` | IP Request counts | 60s | Sliding window expiration |

> **Critical Rule**: Stock levels, order status, and payment state are **never** served from stale caches during checkout.

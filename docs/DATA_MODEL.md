# Data Model & Schema Specification

## 1. Entity-Relationship Overview

```
 [ users ] 1 ─── N [ addresses ]
     │ 1
     ├─── N [ carts ] 1 ─── N [ cart_items ] N ─── 1 [ menu ]
     │                                                   ▲
     └─── N [ orders ] 1 ─── N [ order_items ] N ────────┘
                 │ 1
                 ├─── N [ order_status_history ]
                 │
                 └─── 1 [ payments ]
```

---

## 2. Table Specifications

### 2.1 `users`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | User identifier |
| `external_id` | VARCHAR(64) | UNIQUE NOT NULL | Anonymous session UUID or auth user ID |
| `name` | VARCHAR(128) | NULL | Optional user display name |
| `email` | VARCHAR(255) | UNIQUE NULL | Optional user email |
| `phone` | VARCHAR(32) | NULL | Optional user phone |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Registration timestamp |

### 2.2 `addresses`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | Address identifier |
| `user_id` | VARCHAR(64) | NOT NULL (INDEX) | Session ID or User ID reference |
| `label` | VARCHAR(64) | DEFAULT 'Home' | 'Home', 'Work', etc. |
| `recipient_name` | VARCHAR(128) | NOT NULL | Delivery recipient |
| `phone_number` | VARCHAR(32) | NOT NULL | Contact phone number |
| `address_line` | VARCHAR(255) | NOT NULL | Street & building |
| `city` | VARCHAR(128) | NOT NULL | City |
| `state` | VARCHAR(128) | NOT NULL | State |
| `pincode` | VARCHAR(32) | NOT NULL | Postal code |
| `is_default` | BOOLEAN / INTEGER | DEFAULT 0 | Default address flag |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |

### 2.3 `menu`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | Menu item ID |
| `name` | VARCHAR(128) | UNIQUE NOT NULL | Public item name |
| `normalized_name` | VARCHAR(128) | NOT NULL (INDEX) | Lowercased, stripped, punctuation-free |
| `category` | VARCHAR(64) | NOT NULL (INDEX) | Menu category |
| `description` | TEXT | NULL | Item description |
| `price` | NUMERIC(10,2) / REAL | NULL | Price (NULL when pending review) |
| `stock` | INTEGER | NOT NULL DEFAULT 0 | Inventory quantity |
| `available` | BOOLEAN / INTEGER | NOT NULL DEFAULT 0 | Whether item is active for ordering |
| `pending_review`| BOOLEAN / INTEGER | NOT NULL DEFAULT 0 | 1 for items logged via agent |
| `created_by` | VARCHAR(64) | DEFAULT 'system' | 'system', 'admin', 'agent' |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Creation timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Last updated timestamp |

### 2.4 `requested_items`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | Request ID |
| `name` | VARCHAR(128) | UNIQUE NOT NULL | Raw item name requested |
| `normalized_name` | VARCHAR(128) | NOT NULL (INDEX) | Normalized query string |
| `category` | VARCHAR(64) | NULL | Inferred or suggested category |
| `request_count` | INTEGER | NOT NULL DEFAULT 1 | Demand counter |
| `status` | VARCHAR(32) | DEFAULT 'PENDING_REVIEW' | PENDING_REVIEW, APPROVED, REJECTED |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Initial request timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Last requested timestamp |

### 2.5 `carts` & `cart_items`
- `carts`: `id`, `session_id` (UNIQUE NOT NULL), `created_at`, `updated_at`.
- `cart_items`: `id`, `cart_id` (FK carts(id) ON DELETE CASCADE), `menu_item_id` (FK menu(id)), `quantity` (CHECK quantity > 0), `UNIQUE(cart_id, menu_item_id)`.

### 2.6 `orders`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | Internal primary key |
| `order_id` | VARCHAR(64) | UNIQUE NOT NULL (INDEX) | Human-readable public ID (e.g. `ORD-YYYYMMDD-XXXX`) |
| `idempotency_key`| VARCHAR(128) | UNIQUE NULL (INDEX) | Client idempotency token |
| `session_id` | VARCHAR(64) | NOT NULL (INDEX) | Session ID |
| `total_amount` | NUMERIC(10,2) / REAL | NOT NULL | Authoritative total |
| `payment_method`| VARCHAR(64) | NOT NULL | 'CASH_ON_DELIVERY', etc. |
| `recipient_name`| VARCHAR(128) | NOT NULL | Recipient name |
| `phone_number` | VARCHAR(32) | NOT NULL | Contact phone |
| `delivery_address`| TEXT | NOT NULL | Formatted address snapshot |
| `status` | VARCHAR(32) | NOT NULL DEFAULT 'PENDING' | Current lifecycle status |
| `created_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Timestamp |
| `updated_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Timestamp |

### 2.7 `order_items`
- `id`, `order_id` (FK orders(id) ON DELETE CASCADE), `menu_item_id` (FK menu(id)), `item_name` (Snapshot), `quantity`, `unit_price` (Snapshot), `subtotal` (Snapshot).

### 2.8 `order_status_history`
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | BIGSERIAL / INTEGER | PRIMARY KEY | History ID |
| `order_id` | BIGINT / INTEGER | NOT NULL (FK orders(id) ON DELETE CASCADE) | Order reference |
| `status` | VARCHAR(32) | NOT NULL | Status entered |
| `changed_at` | TIMESTAMP WITH TIME ZONE | DEFAULT CURRENT_TIMESTAMP | Transition timestamp |
| `changed_by` | VARCHAR(64) | DEFAULT 'system' | 'system', 'agent', 'admin', 'customer' |
| `metadata` | TEXT | NULL | JSON string with details/reason |

---

## 3. Database Indexes

```sql
CREATE INDEX idx_menu_normalized ON menu(normalized_name);
CREATE INDEX idx_menu_category ON menu(category);
CREATE INDEX idx_requested_items_norm ON requested_items(normalized_name);
CREATE INDEX idx_addresses_user ON addresses(user_id);
CREATE INDEX idx_orders_session ON orders(session_id);
CREATE INDEX idx_orders_idempotency ON orders(idempotency_key);
CREATE INDEX idx_status_history_order ON order_status_history(order_id);
```

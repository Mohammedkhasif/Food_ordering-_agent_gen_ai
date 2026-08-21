-- Migration 002: Add Idempotency Keys and Order Status History Audit

ALTER TABLE orders ADD COLUMN IF NOT EXISTS idempotency_key VARCHAR(128) UNIQUE;
CREATE INDEX IF NOT EXISTS idx_orders_idempotency ON orders(idempotency_key);

CREATE TABLE IF NOT EXISTS order_status_history (
    id SERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    status VARCHAR(32) NOT NULL,
    changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    changed_by VARCHAR(64) DEFAULT 'system',
    metadata TEXT
);

CREATE INDEX IF NOT EXISTS idx_status_history_order ON order_status_history(order_id);

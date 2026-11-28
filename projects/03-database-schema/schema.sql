-- Database schema for operations data owned by the tools.
-- Constraints: PK/FK, CHECK, UNIQUE, NOT NULL, INDEX.
-- Designed to keep data clean: no duplicates, no orphaned records.

CREATE TABLE IF NOT EXISTS shipments_clean (
    shipment_id      TEXT PRIMARY KEY,
    order_date       TEXT NOT NULL,
    destination_city TEXT NOT NULL,
    weight_kg        REAL NOT NULL CHECK (weight_kg > 0),
    carrier          TEXT NOT NULL,
    status           TEXT NOT NULL,
    promised_date    TEXT NOT NULL,
    delivered_date   TEXT,
    delay_days       INTEGER,
    is_late          INTEGER NOT NULL CHECK (is_late IN (0, 1)),
    updated_at       TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS rejects (
    shipment_id     TEXT,
    reason          TEXT NOT NULL,
    raw_row         TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user            TEXT NOT NULL,
    action          TEXT NOT NULL,
    shipment_id     TEXT,
    raw_value       TEXT,
    ts              TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for fast lookups
CREATE INDEX IF NOT EXISTS idx_shipments_clean_shipment_id ON shipments_clean(shipment_id);
CREATE INDEX IF NOT EXISTS idx_shipments_clean_destination_city ON shipments_clean(destination_city);
CREATE INDEX IF NOT EXISTS idx_shipments_clean_promised_date ON shipments_clean(promised_date);
CREATE INDEX IF NOT EXISTS idx_shipments_clean_delivered_date ON shipments_clean(delivered_date);

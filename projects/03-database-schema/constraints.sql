-- Unique constraint to prevent duplicate shipment_ids at load time.
-- If a duplicate arrives, it goes to 'rejects' with reason 'duplicate_shipment_id'.

ALTER TABLE shipments_clean ADD CONSTRAINT uq_shipment_id UNIQUE (shipment_id);

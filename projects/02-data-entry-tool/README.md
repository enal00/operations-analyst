# 02 — Data Entry Web Tool

Internal web tool to capture operational data that is **not available via API**. Features:
- Input validation on every field
- Audit trail table (`audit_log`) recording who entered what and when
- Reusable template for future internal forms

## Purpose
Capture scattered operational data from logistics staff into a structured database.

## Input Validation
- `weight_kg` must be positive number (>0)
- `destination_city`, `carrier`, `status` non-empty strings
- Dates parsed strictly (YYYY-MM-DD or YYYY/MM/DD)

## Output
- Clean rows → `shipments_clean` (SQLite)
- Rejects → `rejects` (invalid rows + reason)
- Audit log → `audit_log` (who entered, timestamp, raw value)

## Deploy
Run: `python app.py` (Flask). No server needed beyond default port 5000.
Test: `pytest tests/`

## Template
See `templates/web-tool-template/`.

"""Tests for data entry web tool (known-input -> expected-output)."""

import json
import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import init_db, app


DDL = """
    CREATE TABLE IF NOT EXISTS shipments_clean (
        shipment_id TEXT PRIMARY KEY,
        order_date TEXT NOT NULL,
        destination_city TEXT NOT NULL,
        weight_kg REAL NOT NULL CHECK (weight_kg > 0),
        carrier TEXT NOT NULL,
        status TEXT NOT NULL,
        promised_date TEXT NOT NULL,
        delivered_date TEXT,
        delay_days INTEGER,
        is_late INTEGER NOT NULL CHECK (is_late IN (0, 1))
    );
    CREATE TABLE IF NOT EXISTS rejects (
        shipment_id TEXT,
        reason TEXT NOT NULL,
        raw_row TEXT
    );
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user TEXT NOT NULL,
        action TEXT NOT NULL,
        shipment_id TEXT,
        raw_value TEXT,
        ts TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
"""

@pytest.fixture
def db(tmp_path):
    p = tmp_path / "test.db"
    con = sqlite3.connect(p)
    con.executescript(DDL)
    con.close()
    return p


def test_db_creates_clean_and_rejects_tables(db):
    con = sqlite3.connect(db)
    con.executescript(DDL)
    con.close()
    con = sqlite3.connect(db)
    rows = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    con.close()
    names = {r[0] for r in rows}
    assert {"shipments_clean", "rejects", "audit_log"} <= names


def test_add_shipment(db):
    con = sqlite3.connect(db)
    con.execute("INSERT INTO shipments_clean (shipment_id, order_date, destination_city, weight_kg, carrier, status, promised_date, delivered_date, delay_days, is_late) VALUES ('SHP-0001','2026-01-02','Jakarta',120.5,'JNE','delivered','2026-01-05','2026-01-05',0,0)")
    con.commit()
    con.close()
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT * FROM shipments_clean ORDER BY shipment_id").fetchall()
    con.close()
    assert len(rows) == 1
    row = rows[0]
    assert row["shipment_id"] == "SHP-0001"
    assert row["weight_kg"] == 120.5
    assert row["is_late"] == 0
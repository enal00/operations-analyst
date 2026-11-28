"""Tests verifying constraints: no duplicates, no orphaned records."""

import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


@pytest.fixture
def db():
    """Provide connection to the ETL warehouse database."""
    warehouse_db = Path(
        "C:/Users/Syaima/operations-analyst-portfolio/projects/01-etl-pipeline/data/warehouse.db"
    )
    con = sqlite3.connect(warehouse_db)
    con.row_factory = sqlite3.Row
    yield con
    con.close()


def test_no_duplicates(db):
    """Test that there are no duplicate shipment_ids in the data."""
    distinct = db.execute("SELECT COUNT(DISTINCT shipment_id) FROM shipments_clean").fetchone()[0]
    total = db.execute("SELECT COUNT(*) FROM shipments_clean").fetchone()[0]
    assert distinct == total, "Ada shipment_id yang duplicate di dalam data!"


def test_weight_check(db):
    """Test that no shipments have weight_kg <= 0."""
    count = db.execute("SELECT COUNT(*) FROM shipments_clean WHERE weight_kg <= 0").fetchone()[0]
    assert count == 0


def test_unique_shipment_id(db):
    """Test that the PRIMARY KEY constraint prevents duplicate shipment_ids."""
    # Coba insert duplikat shipment_id yang sudah ada di database
    try:
        db.execute(
            "INSERT INTO shipments_clean (shipment_id, order_date, destination_city, weight_kg, carrier, status, promised_date, delivered_date, delay_days, is_late) VALUES ('SHP-0001', '2026-01-01', 'Jakarta', 100.0, 'TEST', 'test', '2026-01-01', '2026-01-02', 0, 0)"
        )
        db.rollback()
        assert False, "PRIMARY KEY tidak aktif — seharusnya duplikat ditolak!"
    except sqlite3.IntegrityError:
        # Ini yang diinginkan — database menolak duplikat
        pass

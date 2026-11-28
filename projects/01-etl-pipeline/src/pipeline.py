"""Deterministic ETL pipeline: raw shipments CSV -> SQLite clean table."""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RAW_CSV = HERE / "data" / "raw" / "shipments.csv"
DB_PATH = HERE / "data" / "warehouse.db"
REPORT_PATH = HERE / "data" / "reconciliation.json"

CLEAN_COLUMNS = [
    "shipment_id", "order_date", "destination_city", "weight_kg",
    "carrier", "status", "promised_date", "delivered_date",
    "delay_days", "is_late",
]
REJECT_COLUMNS = ["shipment_id", "reason", "raw_row"]

DDL = """CREATE TABLE IF NOT EXISTS shipments_clean (
    shipment_id TEXT PRIMARY KEY,
    order_date TEXT NOT NULL,
    destination_city TEXT NOT NULL,
    weight_kg REAL NOT NULL CHECK (weight_kg > 0),
    carrier TEXT NOT NULL,
    status TEXT NOT NULL,
    promised_date TEXT NOT NULL,
    delivered_date TEXT,
    delay_days INTEGER,
    is_late INTEGER NOT NULL CHECK (is_late IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS rejects (
    shipment_id TEXT,
    reason TEXT NOT NULL,
    raw_row TEXT
);"""


def _parse_date(value):
    value = (value or "").strip()
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _parse_ts(value):
    value = (value or "").strip()
    if not value:
        return datetime.min
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return datetime.min


@dataclass
class ExtractResult:
    rows: list[dict] = field(default_factory=list)


@dataclass
class TransformResult:
    clean: list[dict] = field(default_factory=list)
    rejects: list[dict] = field(default_factory=list)


def extract(csv_path):
    with csv_path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        return ExtractResult(rows=[dict(r) for r in reader])


def transform(rows):
    result = TransformResult()
    latest = {}
    for row in rows:
        sid = (row.get("shipment_id") or "").strip()
        if not sid:
            result.rejects.append({
                "shipment_id": None,
                "reason": "missing shipment_id",
                "raw_row": json.dumps(row, sort_keys=True),
            })
            continue
        prev = latest.get(sid)
        if prev is None or _parse_ts(row.get("updated_at")) >= _parse_ts(prev.get("updated_at")):
            latest[sid] = row

    for sid in sorted(latest):
        row = latest[sid]
        try:
            weight = float(row.get("weight_kg"))
        except (TypeError, ValueError):
            result.rejects.append({"shipment_id": sid,
                                   "reason": "weight_kg not numeric",
                                   "raw_row": json.dumps(row, sort_keys=True)})
            continue
        if weight <= 0:
            result.rejects.append({"shipment_id": sid,
                                   "reason": "weight_kg <= 0",
                                   "raw_row": json.dumps(row, sort_keys=True)})
            continue

        order_date = _parse_date(row.get("order_date"))
        promised = _parse_date(row.get("promised_date"))
        delivered = _parse_date(row.get("delivered_date"))
        if order_date is None or promised is None:
            result.rejects.append({"shipment_id": sid,
                                   "reason": "missing/invalid order_date or promised_date",
                                   "raw_row": json.dumps(row, sort_keys=True)})
            continue

        delay_days = None
        is_late = 0
        if delivered is not None:
            delay_days = (delivered - promised).days
            is_late = 1 if delay_days > 0 else 0

        result.clean.append({
            "shipment_id": sid,
            "order_date": order_date.isoformat(),
            "destination_city": (row.get("destination_city") or "").strip(),
            "weight_kg": round(weight, 2),
            "carrier": (row.get("carrier") or "").strip(),
            "status": (row.get("status") or "").strip(),
            "promised_date": promised.isoformat(),
            "delivered_date": delivered.isoformat() if delivered else None,
            "delay_days": delay_days,
            "is_late": is_late,
        })
    result.clean.sort(key=lambda r: r["shipment_id"])
    return result


def _row_checksum(rows):
    h = hashlib.sha256()
    for row in sorted(rows, key=lambda r: r["shipment_id"]):
        h.update(json.dumps(row, sort_keys=True, default=str).encode("utf-8"))
    return h.hexdigest()


def load(db_path, transformed):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    try:
        con.executescript(DDL)
        con.execute("DELETE FROM shipments_clean")
        con.execute("DELETE FROM rejects")
        con.executemany(
            "INSERT INTO shipments_clean ({}) VALUES ({})".format(
                ",".join(CLEAN_COLUMNS),
                ",".join(["?"] * len(CLEAN_COLUMNS))
            ),
            [[r[c] for c in CLEAN_COLUMNS] for r in transformed.clean],
        )
        con.executemany(
            "INSERT INTO rejects (shipment_id, reason, raw_row) VALUES (?,?,?)",
            [[r["shipment_id"], r["reason"], r["raw_row"]] for r in transformed.rejects],
        )
        con.commit()
    finally:
        con.close()


def reconcile(extracted, transformed, db_path):
    con = sqlite3.connect(db_path)
    try:
        target = [dict(zip(CLEAN_COLUMNS, row)) for row in con.execute(
            "SELECT {} FROM shipments_clean ORDER BY shipment_id".format(",".join(CLEAN_COLUMNS))
        )]
        target_rejects = con.execute("SELECT COUNT(*) FROM rejects").fetchone()[0]
    finally:
        con.close()

    expected = transformed.clean
    source_valid_weight = round(sum(r["weight_kg"] for r in expected), 2)
    target_weight = round(sum(r["weight_kg"] for r in target), 2)

    src_checksum = _row_checksum(expected)
    tgt_checksum = _row_checksum(target)

    report = {
        "source_rows_total": len(extracted.rows),
        "expected_clean_rows": len(expected),
        "target_clean_rows": len(target),
        "rejects": len(transformed.rejects),
        "target_rejects": target_rejects,
        "expected_weight": source_valid_weight,
        "target_weight": target_weight,
        "expected_checksum": src_checksum,
        "target_checksum": tgt_checksum,
    }
    report["ok"] = (
        len(expected) == len(target)
        and abs(source_valid_weight - target_weight) < 0.01
        and src_checksum == tgt_checksum
        and len(transformed.rejects) == target_rejects
    )
    return report


class ReconciliationError(RuntimeError):
    pass


def run():
    extracted = extract(RAW_CSV)
    transformed = transform(extracted.rows)
    load(DB_PATH, transformed)
    report = reconcile(extracted, transformed, DB_PATH)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if not report["ok"]:
        raise ReconciliationError(f"Reconciliation failed: {report}")
    return report


if __name__ == "__main__":
    rep = run()
    print(json.dumps(rep, indent=2))

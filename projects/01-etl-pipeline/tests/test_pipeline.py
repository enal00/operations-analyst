"""Tests for ETL pipeline (known-input -> expected-output)."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.pipeline import (  # noqa: E402
    CLEAN_COLUMNS,
    extract,
    load,
    reconcile,
    transform,
    RAW_CSV,
    DB_PATH,
)


@pytest.fixture(scope="module")
def fresh_run(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "wh.db"
    extracted = extract(RAW_CSV)
    transformed = transform(extracted.rows)
    load(db, transformed)
    return extracted, transformed, db


def test_transform_is_deterministic(fresh_run):
    extracted, transformed, _ = fresh_run
    again = transform(extracted.rows)
    assert [r["shipment_id"] for r in transformed.clean] == [r["shipment_id"] for r in again.clean]
    assert transformed.clean == again.clean


def test_dedupe_keeps_latest(fresh_run):
    _, transformed, _ = fresh_run
    ids = [r["shipment_id"] for r in transformed.clean]
    assert len(ids) == len(set(ids))  # no duplicates
    shp5 = next(r for r in transformed.clean if r["shipment_id"] == "SHP-0005")
    assert shp5["delivered_date"] == "2026-01-08"


def test_delay_and_late_flag(fresh_run):
    _, transformed, _ = fresh_run
    by_id = {r["shipment_id"]: r for r in transformed.clean}
    assert by_id["SHP-0002"]["delay_days"] == 2
    assert by_id["SHP-0002"]["is_late"] == 1
    assert by_id["SHP-0005"]["delay_days"] == 0
    assert by_id["SHP-0005"]["is_late"] == 0


def test_rejects(fresh_run):
    _, transformed, _ = fresh_run
    reasons = {r["reason"] for r in transformed.rejects}
    assert "missing shipment_id" in reasons
    assert "weight_kg <= 0" in reasons


def test_reconciliation_ok(fresh_run):
    extracted, transformed, db = fresh_run
    rep = reconcile(extracted, transformed, db)
    assert rep["ok"] is True
    assert rep["expected_clean_rows"] == rep["target_clean_rows"]
    assert rep["expected_checksum"] == rep["target_checksum"]


def test_end_to_end_report(tmp_path, monkeypatch):
    import src.pipeline as p
    monkeypatch.setattr(p, "DB_PATH", tmp_path / "wh.db")
    monkeypatch.setattr(p, "REPORT_PATH", tmp_path / "rep.json")
    rep = p.run()
    assert rep["ok"] is True
    assert (tmp_path / "rep.json").exists()
    saved = json.loads((tmp_path / "rep.json").read_text())
    assert saved["target_clean_rows"] == rep["expected_clean_rows"]

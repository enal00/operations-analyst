"""Tests for AI Workflow (known-input -> expected-output)."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

# Load module by file path to avoid 'src' package name collision with project 01
MODULE_PATH = Path(__file__).resolve().parent.parent / "src" / "ai_workflow.py"
_spec = importlib.util.spec_from_file_location("ai_workflow", MODULE_PATH)
_ai = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_ai)

classify_shipment = _ai.classify_shipment
classify_batch = _ai.classify_batch
validate_classification = _ai.validate_classification
run_checks = _ai.run_checks
ClassificationResult = _ai.ClassificationResult


class TestClassifyShipment:
    """Test single shipment classification rules."""

    def test_normal_shipment(self):
        """A standard shipment should be classified as 'normal'."""
        row = pd.Series({
            "shipment_id": "SHP-001",
            "weight_kg": 500.0,
            "carrier": "JNE",
            "destination_city": "Bandung",
            "promised_date": "2026-01-01",
            "delivered_date": "2026-01-01",
            "is_late": 0,
        })
        result = classify_shipment(row)
        assert result.category == "normal"
        assert result.confidence == 0.7
        assert "standard_shipment" in result.reasons

    def test_delayed_shipment(self):
        """A shipment with is_late=1 should be 'delayed'."""
        row = pd.Series({
            "shipment_id": "SHP-002",
            "weight_kg": 200.0,
            "carrier": "Anteraja",
            "destination_city": "Jakarta",
            "promised_date": "2026-01-01",
            "delivered_date": "2026-01-03",
            "is_late": 1,
        })
        result = classify_shipment(row)
        assert result.category == "delayed"
        assert result.confidence == 0.9
        assert "delivered_late" in result.reasons

    def test_priority_heavy_shipment(self):
        """A shipment over 1000kg should be 'priority'."""
        row = pd.Series({
            "shipment_id": "SHP-003",
            "weight_kg": 1500.0,
            "carrier": "JNE",
            "destination_city": "Bekasi",
            "promised_date": "2026-01-01",
            "delivered_date": "2026-01-01",
            "is_late": 0,
        })
        result = classify_shipment(row)
        assert result.category == "priority"
        assert result.confidence == 0.8
        assert "heavy_shipment" in result.reasons

    def test_priority_jne_surabaya_route(self):
        """A JNE shipment to Surabaya should be 'priority'."""
        row = pd.Series({
            "shipment_id": "SHP-004",
            "weight_kg": 300.0,
            "carrier": "JNE",
            "destination_city": "Surabaya",
            "promised_date": "2026-01-01",
            "delivered_date": "2026-01-01",
            "is_late": 0,
        })
        result = classify_shipment(row)
        assert result.category == "priority"
        assert result.confidence == 0.8
        assert "jne_surabaya_route" in result.reasons

    def test_anomaly_invalid_weight(self):
        """A shipment with weight <= 0 should be 'anomaly'."""
        row = pd.Series({
            "shipment_id": "SHP-005",
            "weight_kg": -10.0,
            "carrier": "Sicepat",
            "destination_city": "Medan",
            "promised_date": "2026-01-01",
            "delivered_date": "2026-01-01",
            "is_late": 0,
        })
        result = classify_shipment(row)
        assert result.category == "anomaly"
        assert result.confidence == 0.95
        assert "invalid_weight" in result.reasons

    def test_anomaly_missing_dates(self):
        """A shipment with missing dates should be 'anomaly'."""
        row = pd.Series({
            "shipment_id": "SHP-006",
            "weight_kg": 100.0,
            "carrier": "JNE",
            "destination_city": "Jakarta",
            "promised_date": None,
            "delivered_date": "2026-01-01",
            "is_late": 0,
        })
        result = classify_shipment(row)
        assert result.category == "anomaly"
        assert result.confidence == 0.9
        assert "missing_dates" in result.reasons


class TestClassifyBatch:
    """Test batch classification."""

    def test_batch_classification(self):
        """Batch classification should process multiple rows."""
        df = pd.DataFrame([
            {"shipment_id": "SHP-001", "weight_kg": 500.0, "carrier": "JNE", "destination_city": "Bandung", "promised_date": "2026-01-01", "delivered_date": "2026-01-01", "is_late": 0},
            {"shipment_id": "SHP-002", "weight_kg": 200.0, "carrier": "Anteraja", "destination_city": "Jakarta", "promised_date": "2026-01-01", "delivered_date": "2026-01-03", "is_late": 1},
            {"shipment_id": "SHP-003", "weight_kg": 1500.0, "carrier": "JNE", "destination_city": "Bekasi", "promised_date": "2026-01-01", "delivered_date": "2026-01-01", "is_late": 0},
        ])
        results = classify_batch(df)
        assert len(results) == 3
        assert results[0].category == "normal"
        assert results[1].category == "delayed"
        assert results[2].category == "priority"


class TestValidateClassification:
    """Test classification validation."""

    def test_valid_classifications(self):
        """Valid classifications should pass validation."""
        df = pd.DataFrame([
            {"shipment_id": "SHP-001", "weight_kg": 500.0, "carrier": "JNE", "destination_city": "Bandung", "promised_date": "2026-01-01", "delivered_date": "2026-01-01", "is_late": 0},
            {"shipment_id": "SHP-002", "weight_kg": 200.0, "carrier": "Anteraja", "destination_city": "Jakarta", "promised_date": "2026-01-01", "delivered_date": "2026-01-03", "is_late": 1},
        ])
        results = classify_batch(df)
        validation = validate_classification(df, results)
        assert validation["ok"] is True
        assert validation["total_checked"] == 2

    def test_invalid_delayed_classification(self):
        """Invalid 'delayed' classification should fail validation."""
        df = pd.DataFrame([
            {"shipment_id": "SHP-001", "weight_kg": 500.0, "carrier": "JNE", "destination_city": "Bandung", "promised_date": "2026-01-01", "delivered_date": "2026-01-01", "is_late": 0},
        ])
        # Manually create invalid result
        results = [ClassificationResult(shipment_id="SHP-001", category="delayed", confidence=0.9, reasons=["wrong"])]
        validation = validate_classification(df, results)
        assert validation["ok"] is False
        assert len(validation["issues"]) > 0


class TestRunChecks:
    """Test the full pipeline with the warehouse database."""

    def test_run_checks_on_warehouse(self):
        """run_checks should work on the actual warehouse database."""
        db_path = Path(r"C:\Users\Syaima\operations-analyst-portfolio\projects\01-etl-pipeline\data\warehouse.db")
        report = run_checks(db_path)
        assert report["total_shipments"] == 6
        assert "category_counts" in report
        assert "validation" in report
        assert report["validation"]["ok"] is True
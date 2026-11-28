"""AI Workflow: Classify shipments, validate outputs, and run checks.

This module provides:
- classify_shipment: rule-based classification of shipments into categories
- validate_classification: checks if classification is consistent with data
- run_checks: comprehensive validation pipeline
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pandas as pd
import sqlite3


# Classification categories
Category = Literal["normal", "priority", "delayed", "anomaly"]


@dataclass
class ClassificationResult:
    """Result of classifying a single shipment."""
    shipment_id: str
    category: Category
    confidence: float
    reasons: list[str]


def classify_shipment(row: pd.Series) -> ClassificationResult:
    """Classify a single shipment row into a category.

    Rules:
    - "anomaly": weight_kg <= 0 or > 5000, or missing required fields
    - "delayed": is_late == 1 (delivered after promised date)
    - "priority": weight_kg > 1000 OR carrier is "JNE" AND destination is "Surabaya"
    - "normal": everything else

    Args:
        row: A pandas Series with shipment data columns.

    Returns:
        ClassificationResult with category, confidence, and reasons.
    """
    reasons = []
    shipment_id = row.get("shipment_id", "UNKNOWN")

    # Check for anomaly first (data quality issues)
    weight = row.get("weight_kg", 0)
    if pd.isna(weight) or weight <= 0 or weight > 5000:
        return ClassificationResult(
            shipment_id=shipment_id,
            category="anomaly",
            confidence=0.95,
            reasons=["invalid_weight"],
        )

    if pd.isna(row.get("promised_date")) or pd.isna(row.get("delivered_date")):
        return ClassificationResult(
            shipment_id=shipment_id,
            category="anomaly",
            confidence=0.9,
            reasons=["missing_dates"],
        )

    # Check delayed
    is_late = row.get("is_late", 0)
    if is_late == 1:
        return ClassificationResult(
            shipment_id=shipment_id,
            category="delayed",
            confidence=0.9,
            reasons=["delivered_late"],
        )

    # Check priority
    carrier = row.get("carrier", "")
    city = row.get("destination_city", "")
    if weight > 1000 or (carrier == "JNE" and city == "Surabaya"):
        return ClassificationResult(
            shipment_id=shipment_id,
            category="priority",
            confidence=0.8,
            reasons=["heavy_shipment" if weight > 1000 else "jne_surabaya_route"],
        )

    # Default: normal
    return ClassificationResult(
        shipment_id=shipment_id,
        category="normal",
        confidence=0.7,
        reasons=["standard_shipment"],
    )


def classify_batch(df: pd.DataFrame) -> list[ClassificationResult]:
    """Classify a batch of shipments.

    Args:
        df: DataFrame with shipment data (shipments_clean schema).

    Returns:
        List of ClassificationResult for each row.
    """
    return [classify_shipment(row) for _, row in df.iterrows()]


def validate_classification(df: pd.DataFrame, results: list[ClassificationResult]) -> dict:
    """Validate that classifications are consistent with the data.

    Checks:
    1. Every row has a classification
    2. No "delayed" shipments have is_late == 0
    3. No "anomaly" shipments have valid weight and dates
    4. Confidence scores are in valid range [0, 1]

    Args:
        df: Original DataFrame with shipment data.
        results: List of ClassificationResult from classify_batch.

    Returns:
        Dict with validation status and any issues found.
    """
    issues = []

    if len(df) != len(results):
        issues.append(f"Row count mismatch: {len(df)} rows vs {len(results)} results")

    for i, (row, result) in enumerate(zip(df.iterrows(), results)):
        _, row_data = row

        # Check delayed classification matches is_late
        if result.category == "delayed" and row_data.get("is_late", 0) == 0:
            issues.append(f"Row {i}: classified 'delayed' but is_late=0")

        # Check anomaly classification is justified
        if result.category == "anomaly":
            weight = row_data.get("weight_kg", 0)
            if not (pd.isna(weight) or weight <= 0 or weight > 5000):
                if not (pd.isna(row_data.get("promised_date")) or pd.isna(row_data.get("delivered_date"))):
                    issues.append(f"Row {i}: classified 'anomaly' but data looks valid")

        # Check confidence range
        if not (0 <= result.confidence <= 1):
            issues.append(f"Row {i}: confidence {result.confidence} out of range [0,1]")

    return {
        "ok": len(issues) == 0,
        "total_checked": len(results),
        "issues": issues,
    }


def run_checks(db_path: Path) -> dict:
    """Run the full AI workflow pipeline on the warehouse database.

    Pipeline:
    1. Load shipments from database
    2. Classify each shipment
    3. Validate classifications
    4. Return summary report

    Args:
        db_path: Path to the warehouse SQLite database.

    Returns:
        Dict with classification summary and validation result.
    """
    con = sqlite3.connect(db_path)
    df = pd.read_sql("SELECT * FROM shipments_clean", con)
    con.close()

    results = classify_batch(df)
    validation = validate_classification(df, results)

    # Summary counts by category
    category_counts = {}
    for r in results:
        category_counts[r.category] = category_counts.get(r.category, 0) + 1

    return {
        "total_shipments": len(df),
        "category_counts": category_counts,
        "validation": validation,
        "sample_results": [
            {"shipment_id": r.shipment_id, "category": r.category, "confidence": r.confidence}
            for r in results[:5]
        ],
    }


if __name__ == "__main__":
    # Quick demo when run directly
    db_path = Path(r"C:\Users\Syaima\operations-analyst-portfolio\projects\01-etl-pipeline\data\warehouse.db")
    report = run_checks(db_path)
    print("=== AI Workflow Report ===")
    print(f"Total: {report['total_shipments']}")
    print(f"Categories: {report['category_counts']}")
    print(f"Validation OK: {report['validation']['ok']}")
    if not report["validation"]["ok"]:
        print(f"Issues: {report['validation']['issues']}")
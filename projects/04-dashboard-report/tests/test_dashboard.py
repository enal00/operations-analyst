"""Tests for Dashboard Report (known-input -> expected-output)."""

import json
import sys
from pathlib import Path

import pytest
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

PROJECT_DIR = Path(__file__).resolve().parent.parent
DASHBOARD_HTML = PROJECT_DIR / "dashboard_clean.html"


class TestAPIStatsResponse:
    """Test /api/stats endpoint returns expected structure."""

    def test_returns_json(self):
        """API should return valid JSON."""
        url = "http://127.0.0.1:5001/api/stats"
        with urllib.request.urlopen(url) as resp:
            data = json.loads(resp.read().decode())
        assert isinstance(data, dict)

    def test_has_required_fields(self):
        """Stats must have the core fields."""
        url = "http://127.0.0.1:5001/api/stats"
        with urllib.request.urlopen(url) as resp:
            data = json.loads(resp.read().decode())
        required = ["total", "on_time", "avg_weight", "carriers", "cities"]
        for field in required:
            assert field in data, f"Missing field: {field}"

    def test_chart_fields_exist(self):
        """Chart fields (base64 PNG) must exist."""
        url = "http://127.0.0.1:5001/api/stats"
        with urllib.request.urlopen(url) as resp:
            data = json.loads(resp.read().decode())
        for field in ["carrier_chart", "weight_chart", "late_chart"]:
            assert field in data, f"Missing chart field: {field}"
            assert data[field].startswith("data:image/png;base64,")


class TestDashboardHTML:
    """Test the clean static dashboard HTML."""

    def test_file_exists(self):
        """dashboard_clean.html must be readable."""
        assert DASHBOARD_HTML.exists(), f"Missing {DASHBOARD_HTML}"

    def test_contains_metrics(self):
        """HTML must contain the 4 metric cards with real values."""
        html = DASHBOARD_HTML.read_text(encoding="utf-8")
        assert "Total Pengiriman" in html
        assert "On-Time" in html
        assert "Late" in html
        assert "Rata-rata Berat" in html
        assert "6" in html
        assert "4" in html
        assert "2" in html
        assert "96.92" in html

    def test_no_loading_placeholders(self):
        """HTML must not contain 'Loading...' placeholders."""
        html = DASHBOARD_HTML.read_text(encoding="utf-8")
        assert "Loading..." not in html, (
            "HTML still contains Loading... placeholders - data not baked in"
        )


class TestChartImages:
    """Test that PNG charts are valid files."""

    PNG_NAMES = ["carrier_chart.png", "weight_chart.png", "late_chart.png"]

    @pytest.mark.parametrize("name", PNG_NAMES)
    def test_png_valid(self, name):
        """Each PNG chart must exist and be a valid PNG."""
        path = PROJECT_DIR / name
        assert path.exists(), f"Missing {path}"
        import subprocess
        result = subprocess.run(["file", str(path)], capture_output=True, text=True)
        assert "PNG" in result.stdout
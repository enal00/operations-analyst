"""Dashboard & Reporting: Generate reports and dashboards from operational data."""

import sqlite3
import json
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from flask import Flask, render_template, jsonify

WAREHOUSE_DB = Path("C:/Users/Syaima/operations-analyst-portfolio/projects/01-etl-pipeline/data/warehouse.db")

def get_db_connection():
    """Koneksi ke database warehouse."""
    con = sqlite3.connect(WAREHOUSE_DB)
    con.row_factory = sqlite3.Row
    return con

def get_shipments_data():
    """Ambil semua data shipment dari database."""
    con = get_db_connection()
    df = pd.read_sql("SELECT * FROM shipments_clean", con)
    con.close()
    return df

def get_carrier_chart():
    """Generate chart carrier performance as base64 string."""
    con = get_db_connection()
    cur = con.execute(
        "SELECT carrier, COUNT(*) as total, SUM(is_late) as late_count "
        "FROM shipments_clean GROUP BY carrier"
    )
    rows = cur.fetchall()
    con.close()
    carriers = [r["carrier"] for r in rows]
    totals = [r["total"] for r in rows]
    late = [r["late_count"] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(carriers))
    width = 0.35
    ax.bar(x - width / 2, totals, width, label="Total", color="#4E79A7")
    ax.bar(x + width / 2, late, width, label="Late", color="#F28E2B")
    ax.set_xticks(x)
    ax.set_xticklabels(carriers)
    ax.set_ylabel("Jumlah")
    ax.set_title("Performance Carrier")
    ax.legend()
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    import base64
    string = base64.b64encode(buf.read()).decode()
    return f"data:image/png;base64,{string}"

def get_weight_distribution_chart():
    """Generate weight distribution histogram."""
    con = get_db_connection()
    cur = con.execute("SELECT weight_kg FROM shipments_clean")
    weights = [r["weight_kg"] for r in cur.fetchall()]
    con.close()
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(weights, bins=5, color="#4E79A7", edgecolor="white")
    ax.set_xlabel("Weight (kg)")
    ax.set_ylabel("Frequency")
    ax.set_title("Distribution Weight")
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    import base64
    string = base64.b64encode(buf.read()).decode()
    return f"data:image/png;base64,{string}"

def get_late_shipments_chart():
    """Generate late shipment pie chart."""
    con = get_db_connection()
    cur = con.execute("SELECT is_late, COUNT(*) as cnt FROM shipments_clean GROUP BY is_late")
    rows = cur.fetchall()
    con.close()
    labels = ["On-Time" if r["is_late"] == 0 else "Late" for r in rows]
    values = [r["cnt"] for r in rows]
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(values, labels=labels, autopct="%1.1f%%", colors=["#6BCB77", "#ED556B"])
    ax.set_title("Late Shipment Alert")
    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    import base64
    string = base64.b64encode(buf.read()).decode()
    return f"data:image/png;base64,{string}"

def get_daily_summary():
    """Ambil ringkasan harian shipment."""
    con = get_db_connection()
    cur = con.execute(
        "SELECT promised_date, delivered_date, is_late, carrier "
        "FROM shipments_clean ORDER BY promised_date"
    )
    rows = cur.fetchall()
    con.close()
    summary = []
    for r in rows:
        summary.append({
            "promised": r["promised_date"],
            "delivered": r["delivered_date"],
            "late": "Yes" if r["is_late"] == 1 else "No",
            "carrier": r["carrier"],
        })
    return summary

# Flask app
app = Flask(__name__)

@app.route("/")
def index():
    """Halaman utama dashboard."""
    df = get_shipments_data()
    carrier_chart = get_carrier_chart()
    weight_chart = get_weight_distribution_chart()
    late_chart = get_late_shipments_chart()
    daily_summary = get_daily_summary()
    return render_template(
        "dashboard.html",
        carrier_chart=carrier_chart,
        weight_chart=weight_chart,
        late_chart=late_chart,
        daily_summary=daily_summary,
        total_shipments=len(df),
    )

@app.route("/api/stats")
def api_stats():
    """API endpoint untuk stats ringkas."""
    df = get_shipments_data()
    stats = {
        "total": len(df),
        "on_time": int((df["is_late"] == 0).sum()),
        "late": int((df["is_late"] == 1).sum()),
        "avg_weight": round(df["weight_kg"].mean(), 2),
        "carriers": df["carrier"].value_counts().to_dict(),
        "cities": df["destination_city"].value_counts().to_dict(),
        "carrier_chart": get_carrier_chart(),
        "weight_chart": get_weight_distribution_chart(),
        "late_chart": get_late_shipments_chart(),
    }
    return jsonify(stats)

if __name__ == "__main__":
    app.run(port=5001, debug=True)

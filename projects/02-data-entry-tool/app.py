"""Internal web tool: shipment entry form with input validation & audit trail."""

from flask import Flask, render_template_string, request, redirect, url_for, flash
import sqlite3
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DB_PATH = HERE / "data" / "warehouse.db"

app = Flask(__name__)


def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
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
        )
    """)
    con.commit()
    con.close()


@app.route("/", methods=["GET"])
def index():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    rows = con.execute(
        "SELECT * FROM shipments_clean ORDER BY shipment_id"
    ).fetchall()
    audit_rows = con.execute(
        "SELECT * FROM audit_log ORDER BY id DESC LIMIT 20"
    ).fetchall()
    con.close()
    return f"""
    <h1>Shipment Entry</h1>
    <form method="post" action="/add">
      <input type="text" name="user" placeholder="Your Name" required>
      <input type="text" name="shipment_id" placeholder="Shipment ID (e.g., SHP-0009)" required>
      <input type="text" name="destination_city" placeholder="Destination City" required>
      <input type="number" step="0.01" name="weight_kg" placeholder="Weight (kg)" required>
      <input type="text" name="carrier" placeholder="Carrier" required>
      <input type="text" name="status" placeholder="Status (e.g., delivered, in_transit)" required>
      <input type="date" name="promised_date" required>
      <input type="date" name="delivered_date">
      <input type="hidden" name="action" value="create">
      <button type="submit">Add Shipment</button>
    </form>

    <h2>Audit Log (latest 20)</h2>
    <pre>{__import__('json').dumps([dict(r) for r in audit_rows], indent=2)}</pre>

    <h2>Shipments</h2>
    <pre>{__import__('json').dumps([dict(r) for r in rows], indent=2)}</pre>
    """


@app.route("/add", methods=["POST"])
def add():
    user = request.form.get("user", "").strip()
    if not user:
        flash("Please enter your name.")
        return redirect(url_for("index"))

    action = request.form.get("action", "create")
    shipment_id = request.form.get("shipment_id", "").strip()
    destination_city = request.form.get("destination_city", "").strip()
    weight_str = request.form.get("weight_kg", "").strip()
    carrier = request.form.get("carrier", "").strip()
    status = request.form.get("status", "").strip()
    promised_date = request.form.get("promised_date", "").strip()
    delivered_date = request.form.get("delivered_date", "").strip()

    # validation
    errors = []
    if not all([shipment_id, destination_city, carrier, status]):
        errors.append("Shipment ID, destination, carrier, and status are required.")
    try:
        weight = float(weight_str) if weight_str else None
        if weight is None or weight <= 0:
            errors.append("weight_kg must be a positive number.")
    except ValueError:
        errors.append("weight_kg must be a valid number.")
    if not promised_date:
        errors.append("Promised date is required.")

    if errors:
        for e in errors:
            flash(e)
        return redirect(url_for("index"))

    # check duplicate
    con = sqlite3.connect(DB_PATH)
    existing = con.execute(
        "SELECT 1 FROM shipments_clean WHERE shipment_id = ?",
        (shipment_id,)
    ).fetchone()
    if existing:
        con.execute(
            "INSERT INTO rejects (shipment_id, reason, raw_row) VALUES (?,?,?)",
            (shipment_id, "duplicate_shipment_id",
             __import__('json').dumps({
                 "shipment_id": shipment_id,
                 "reason": "duplicate_shipment_id",
                 "raw_row": __import__('json').dumps({
                     "shipment_id": shipment_id,
                     "order_date": "",
                     "destination_city": destination_city,
                     "weight_kg": weight_str,
                     "carrier": carrier,
                     "status": status,
                     "promised_date": promised_date,
                     "delivered_date": delivered_date,
                     "updated_at": datetime.now().isoformat()
                 })
             }))
        )
        con.commit()
        con.close()
        flash(f"Duplicate shipment_id: {shipment_id}")
        return redirect(url_for("index"))

    # compute delay
    delay_days = None
    is_late = 0
    if delivered_date:
        try:
            promised = datetime.fromisoformat(promised_date).date()
            delivered = datetime.fromisoformat(delivered_date).date()
            delay_days = (delivered - promised).days
            is_late = 1 if delay_days > 0 else 0
        except ValueError:
            pass

    now_ts = datetime.now().isoformat()
    audit_data = {
        "shipment_id": shipment_id,
        "order_date": "",
        "destination_city": destination_city,
        "weight_kg": weight,
        "carrier": carrier,
        "status": status,
        "promised_date": promised_date,
        "delivered_date": delivered_date,
        "updated_at": now_ts
    }

    con.execute(
        "INSERT INTO audit_log (user, action, shipment_id, raw_value) VALUES (?, ?, ?, ?)",
        (user, action, shipment_id, __import__('json').dumps(audit_data))
    )
    con.execute(
        "INSERT INTO shipments_clean (shipment_id, order_date, destination_city, weight_kg, carrier, status, promised_date, delivered_date, delay_days, is_late) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (shipment_id, "", destination_city, weight, carrier, status, promised_date, delivered_date, delay_days, is_late)
    )
    con.commit()
    con.close()

    flash(f"Added {shipment_id}")
    return redirect(url_for("index"))


if __name__ == "__main__":
    init_db()
    app.run(port=5000, debug=True)